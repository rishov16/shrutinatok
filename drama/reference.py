"""The expressive references: the same section performed by expressive storytellers in languages close
to Bengali, Hindi and Odia (Sarvam Bulbul v4).

Bengali voices can carry less feeling than the best storytelling voices, so the final check needs
something to compare against. The whole section is translated by Gemini in one call per language, with
the scene's context (Sarvam Translate, line by line, stands by), and each line is performed by the
language's storyteller with the line's emotion and a lively delivery. The references are numbered like
the timeline (L1, L2…). drama/prosody.py measures them against the Bengali, line by line, and the
final check (Gemini) hears the Hindi one.

Translations are kept in the scene (each line's "ref") and clips in the voice cache, so a section's
references are paid for once.
"""
import json
from pathlib import Path

import numpy as np

from . import credits, dsp
from .client import get_client
from .voice import TTS_COST, render_line, uncached_chars

LANGS = {
    "hi-IN": {"name": "Hindi", "script": "Devanagari",
              "voice": {"model": "bulbul:v4-flash", "speaker": "shubh_hi_stories_dramatic", "pace": 1.0, "pitch": 0.0, "lang": "hi-IN"}},
    "od-IN": {"name": "Odia", "script": "Odia",
              "voice": {"model": "bulbul:v4-flash", "speaker": "barsha_or_stories", "pace": 1.0, "pitch": 0.0, "lang": "od-IN"}},
}
LISTEN = "hi-IN"            # the reference the final check (Gemini) hears
PERF = {"pace": 0.97, "loudness": 1.05, "temperature": 0.8}   # livelier than the Bengali default
TRANSLATE_MODEL, TRANSLATE_MODE, TRANSLATE_LIMIT = "mayura:v1", "modern-colloquial", 1000
GAP = 0.45   # seconds between lines in an assembled reference


def lines(scenes: list[dict]) -> list[dict]:
    """Whole lines (phrases joined), each with the timeline numbers (L…) of its phrases."""
    out, n = [], 0
    for si, sc in enumerate(scenes):
        for ei, e in enumerate(sc["events"]):
            if e["type"] != "line":
                continue
            n += 1
            if e.get("phrase") and out and out[-1]["speaker"] == e["speaker"]:
                out[-1]["text"] += " " + e["text"]
                out[-1]["refs"].append(n)
                out[-1]["events"].append((si, ei))
            else:
                out.append({"speaker": e["speaker"], "emotion": e.get("emotion", "neutral"), "text": e["text"],
                            "refs": [n], "events": [(si, ei)]})
    return out


def _first(scenes: list[dict], ln: dict) -> dict:
    si, ei = ln["events"][0]
    return scenes[si]["events"][ei]


TRANSLATE_PROMPT = """You are translating a Bengali radio-drama scene into {{LANG}} ({{SCRIPT}} script) so that \
a {{LANG}} storyteller can perform it as a reference for the actors. Translate each numbered line into natural, \
expressive spoken {{LANG}} that keeps exactly what is said and the feeling behind it (who speaks to whom, the warmth, \
the fear, the teasing). Keep names as they are. Do not add or explain anything. Speaker and emotion are given for context.
LINES:
{{LINES}}
Return ONLY JSON: {"1": "<{{LANG}}>", "2": "<{{LANG}}>", ...}"""


def _sarvam_translate(text: str, lang: str) -> str:
    r = get_client().text.translate(input=text[:TRANSLATE_LIMIT], source_language_code="bn-IN",
                                    target_language_code=lang, model=TRANSLATE_MODEL, mode=TRANSLATE_MODE)
    credits.log_translate(min(len(text), TRANSLATE_LIMIT), f"reference {lang}")
    return (r.translated_text or "").strip()


def _translate_all(todo: list[dict], lang: str) -> dict[int, str]:
    """Gemini translates every line in one call; Sarvam Translate stands in, line by line."""
    from . import gemini
    info = LANGS[lang]
    numbered = "\n".join(f"{i}. [{ln['speaker']}, {ln['emotion']}] {ln['text']}" for i, ln in enumerate(todo, 1))
    if gemini.available():
        try:
            prompt = (TRANSLATE_PROMPT.replace("{{LANG}}", info["name"]).replace("{{SCRIPT}}", info["script"])
                      .replace("{{LINES}}", numbered))
            got = gemini.ask(prompt, temperature=0.3)
            out = {i: str(got.get(str(i), "")).strip() for i in range(1, len(todo) + 1)}
            if all(out.values()):
                return out
        except Exception as e:
            print(f"Gemini translation into {info['name']} failed ({e}); Sarvam Translate stands in")
    return {i: _sarvam_translate(ln["text"], lang) for i, ln in enumerate(todo, 1)}


def estimate(scenes: list[dict]) -> float:
    """₹ for what is not cached yet: voicing each reference (about 1.1× as long as the Bengali).
    Gemini's translations are not paid from Sarvam credits."""
    cost = 0.0
    for lang, info in LANGS.items():
        for ln in lines(scenes):
            t = (_first(scenes, ln).get("ref") or {}).get(lang)
            n = uncached_chars(t, info["voice"], ln["emotion"], PERF) if t else 1.1 * len(ln["text"])
            cost += n * TTS_COST[info["voice"]["model"]]
    return round(cost, 2)


def build(scenes: list[dict], out: Path, save=None) -> dict:
    """Translate (kept in the scenes), voice and assemble every reference. Returns
    {lang: {"wav": path, "rows": [{"line", "refs", "speaker", "emotion", "text", "bn", "clips", "t"}]}}.
    save(scenes) is called as soon as each language's translations exist, so they are never lost."""
    all_lines = lines(scenes)
    result = {}
    for lang, info in LANGS.items():
        todo = [ln for ln in all_lines if not (_first(scenes, ln).get("ref") or {}).get(lang)]
        if todo:
            for i, text in _translate_all(todo, lang).items():
                _first(scenes, todo[i - 1]).setdefault("ref", {})[lang] = text
            if save:
                save(scenes)
        rows, parts, t = [], [], 0.0
        for k, ln in enumerate(all_lines):
            text = (_first(scenes, ln).get("ref") or {}).get(lang, "")
            if not text:
                continue
            clips = render_line(text, info["voice"], ln["emotion"], PERF)
            clip = dsp.trim_edges(dsp.rms_normalize(np.concatenate([dsp.load(p) for p in clips]), -20))
            rows.append({"line": k, "refs": ln["refs"], "speaker": ln["speaker"], "emotion": ln["emotion"], "text": text,
                         "bn": ln["text"], "clips": [str(p) for p in clips], "t": round(t, 2)})
            parts += [clip, np.zeros((int(GAP * dsp.SR),) + clip.shape[1:], dtype=clip.dtype)]
            t += len(clip) / dsp.SR + GAP
        wav = out.with_name(f"{out.stem}.reference.{lang}.wav")
        dsp.save_wav(wav, np.concatenate(parts) if parts else np.zeros((dsp.SR, 2)))
        wav.with_suffix(".json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
        result[lang] = {"wav": wav, "rows": rows}
    return result


def transcript(rows: list[dict]) -> str:
    def span(r):
        a, b = r["refs"][0], r["refs"][-1]
        return f"L{a}" if a == b else f"L{a}-L{b}"
    return "\n".join(f"{span(r)} {r['t']:6.1f}s  {r['speaker']} ({r['emotion']}): {r['text']}" for r in rows)
