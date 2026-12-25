"""Gemini: the director's ears. Gemini can listen to audio, which no model on Sarvam's
Token Factory can, so it hears voice samples and rendered scenes. Billed by Google
(GEMINI_API_KEY in .env), not from Sarvam credits. REST only, no extra dependency."""
import base64
import json
import os
import urllib.error
import urllib.request
from functools import lru_cache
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


def _req(method: str, path: str, body: dict | None = None, timeout: int = 300) -> dict:
    req = urllib.request.Request(f"{API}/{path}", method=method,
                                 headers={"Content-Type": "application/json", "x-goog-api-key": _key()},
                                 data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Gemini {e.code}: {e.read().decode()[:300]}") from None


@lru_cache(maxsize=1)
def model() -> str:
    """GEMINI_MODEL from .env, else the newest 'pro' model that can generate content
    (best listener), else the newest 'flash'."""
    _load_env()
    if os.environ.get("GEMINI_MODEL"):
        return os.environ["GEMINI_MODEL"]
    names = [m["name"].split("/", 1)[1] for m in _req("GET", "models?pageSize=200").get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", [])]
    bad = ("image", "tts", "embedding", "live", "lite", "audio", "exp", "preview", "learnlm", "gemma")
    good = [n for n in names if n.startswith("gemini") and not any(b in n for b in bad)]
    for tier in ("pro", "flash"):
        tier_names = sorted((n for n in good if tier in n), reverse=True)
        if tier_names:
            return tier_names[0]
    raise RuntimeError(f"No suitable Gemini model found among: {names[:20]}")


def _audio_part(path: Path) -> dict:
    mime = {".wav": "audio/wav", ".mp3": "audio/mp3", ".ogg": "audio/ogg", ".flac": "audio/flac"}[path.suffix.lower()]
    return {"inline_data": {"mime_type": mime, "data": base64.b64encode(path.read_bytes()).decode()}}


def ask(prompt: str, audio: list[tuple[str, Path]] = (), temperature: float = 0.3) -> dict:
    """Send a prompt plus labelled audio clips; returns parsed JSON and records token usage."""
    parts = []
    for label, path in audio:
        parts += [{"text": label}, _audio_part(path)]
    parts.append({"text": prompt})
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": temperature, "responseMimeType": "application/json"}}
    r = _req("POST", f"models/{model()}:generateContent", body)
    usage = r.get("usageMetadata", {})
    _log(usage)
    text = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
    return _extract_json(text)


def _log(usage: dict) -> None:
    """Gemini isn't paid from Sarvam credits; keep a separate token log for the user."""
    from .client import ROOT
    with (ROOT / "gemini_usage.jsonl").open("a") as f:
        f.write(json.dumps({"model": model(), **{k: usage.get(k) for k in
                                                  ("promptTokenCount", "candidatesTokenCount", "totalTokenCount")}}) + "\n")
