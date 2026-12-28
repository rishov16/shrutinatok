"""Gemini: the director's ears. Gemini can listen to audio, which no model on Sarvam's
Token Factory can, so it hears voice samples and rendered scenes. Billed by Google
(GEMINI_API_KEY in .env), not from Sarvam credits. REST only, no extra dependency."""
import base64
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from .client import _load_env
from .llm import _extract_json

API = "https://generativelanguage.googleapis.com/v1beta"


def _key() -> str:
    _load_env()
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set. Add it to .env.")
    return key


def available() -> bool:
    try:
        _key()
        return True
    except RuntimeError:
        return False


def _req(method: str, path: str, body: dict | None = None, timeout: int = 600) -> dict:
    req = urllib.request.Request(f"{API}/{path}", method=method,
                                 headers={"Content-Type": "application/json", "x-goog-api-key": _key()},
                                 data=json.dumps(body).encode() if body is not None else None)
    import time
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"Gemini {e.code}: {e.read().decode()[:300]}") from None
        except TimeoutError:  # a slow or overloaded model: let the caller try the next one
            raise
        except urllib.error.URLError:  # network blip (DNS, reset): wait and retry
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))


_current: list[str] = []


_names: list[str] = []


def candidates() -> list[str]:
    """GEMINI_MODEL from .env first; then the newest plain gemini-X.Y-flash models, the omni
    (audio-native) flash models, and the 'latest' aliases. Pro models are skipped: on the free
    tier they usually have no quota."""
    import re
    _load_env()
    if not _names:
        _names.extend(m["name"].split("/", 1)[1] for m in _req("GET", "models?pageSize=200").get("models", [])
                      if "generateContent" in m.get("supportedGenerationMethods", []))
    names = _names
    ver = lambda n: tuple(int(x) for x in re.findall(r"\d+", n))
    plain = sorted((n for n in names if re.fullmatch(r"gemini-\d+(\.\d+)?-flash", n)), key=ver, reverse=True)
    omni = sorted((n for n in names if re.fullmatch(r"gemini-omni-[\d.]+-flash", n)), key=ver, reverse=True)
    order = ([os.environ["GEMINI_MODEL"]] if os.environ.get("GEMINI_MODEL") else []) + plain + omni + \
        [n for n in ("gemini-flash-latest",) if n in names]
    return list(dict.fromkeys(order))


def model() -> str:
    if not _current:
        _current.append(candidates()[0])
    return _current[0]


def _listening_copy(path: Path) -> Path:
    """Long or large files get a mono 64 kbps MP3 copy: enough to judge voices, much faster to send."""
    import subprocess
    if path.stat().st_size < 1_500_000:
        return path
    small = path.with_name(path.stem + ".listen.mp3")
    if not small.exists() or small.stat().st_mtime < path.stat().st_mtime:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(path), "-ac", "1", "-ar", "32000",
                        "-b:a", "64k", str(small)], check=True)
    return small


def _audio_part(path: Path) -> dict:
    path = _listening_copy(path)
    mime = {".wav": "audio/wav", ".mp3": "audio/mp3", ".ogg": "audio/ogg", ".flac": "audio/flac"}[path.suffix.lower()]
    return {"inline_data": {"mime_type": mime, "data": base64.b64encode(path.read_bytes()).decode()}}


def text(prompt: str, temperature: float = 0.7, max_tokens: int = 32768) -> str:
    """Plain-text answer (no audio)."""
    return ask(prompt, (), temperature, as_json=False, max_tokens=max_tokens)


def ask(prompt: str, audio: list[tuple[str, Path]] = (), temperature: float = 0.3, as_json: bool = True,
        max_tokens: int = 32768):
    """Send a prompt plus labelled audio clips; returns parsed JSON (or text) and records token usage."""
    parts = []
    for label, path in audio:
        parts += [{"text": label}, _audio_part(path)]
    parts.append({"text": prompt})
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens,
                                 **({"responseMimeType": "application/json"} if as_json else {})}}
    tried = []
    for m in [model()] + [c for c in candidates() if c != model()]:
        try:
            r = _req("POST", f"models/{m}:generateContent", body, timeout=240 if audio else 120)
            _current[:] = [m]
            break
        except (RuntimeError, TimeoutError) as e:
            tried.append(f"{m}: {str(e)[:80]}")
            if not isinstance(e, TimeoutError) and not any(c in str(e) for c in ("429", "404", "500", "503")):
                raise
    else:
        raise RuntimeError("No Gemini model had quota: " + " | ".join(tried))
    usage = r.get("usageMetadata", {})
    _log(usage)
    out = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
    return _extract_json(out) if as_json else out


def _log(usage: dict) -> None:
    """Gemini isn't paid from Sarvam credits; keep a separate token log for the user."""
    from .client import ROOT
    with (ROOT / "gemini_usage.jsonl").open("a") as f:
        f.write(json.dumps({"model": model(), **{k: usage.get(k) for k in
                                                  ("promptTokenCount", "candidatesTokenCount", "totalTokenCount")}}) + "\n")
