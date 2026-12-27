"""The expressive reference: the same section told in English by an expressive Sarvam storyteller.

Bengali voices may carry less feeling than English ones, so the final check needs something to compare
against. The whole section is translated into natural, expressive spoken English by Gemini in one call,
with the scene's context (Sarvam Translate, line by line, stands by), and each line is voiced by Girish
(Bulbul v4, English), with the line's emotion and a lively delivery. The reference is numbered
like the timeline (L1, L2…), so the final check can hear what feeling each line should carry and tell
the Bengali voice exactly how to get closer, or hand the line to the narrator.

Translations and clips are cached in the scene (each line's "en") and in the voice cache, so a section's
reference is paid for once.
"""
import json
from pathlib import Path

import numpy as np

from . import credits, dsp
from .client import get_client
from .voice import TTS_COST, render_line, uncached_chars

VOICE = {"model": "bulbul:v4-flash", "speaker": "girish_en_documentary", "pace": 1.0, "pitch": 0.0, "lang": "en-IN"}
PERF = {"pace": 0.97, "loudness": 1.05, "temperature": 0.8}   # livelier than the Bengali default
TRANSLATE_MODEL, TRANSLATE_MODE, TRANSLATE_LIMIT = "mayura:v1", "modern-colloquial", 1000
GAP = 0.45   # seconds between lines in the reference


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


def _translate(text: str) -> str:
    r = get_client().text.translate(input=text[:TRANSLATE_LIMIT], source_language_code="bn-IN",
                                    target_language_code="en-IN", model=TRANSLATE_MODEL, mode=TRANSLATE_MODE)
    credits.log_translate(min(len(text), TRANSLATE_LIMIT), "reference")
    return (r.translated_text or "").strip()


TRANSLATE_PROMPT = """You are translating a Bengali radio-drama scene so that an English storyteller can \
perform it as a reference for the actors. Translate each numbered line into natural, expressive spoken English \
that keeps exactly what is said and the feeling behind it (who speaks to whom, the warmth, the fear, the teasing). \
Keep names as they are (Ratan, Dadababu). Do not add or explain anything. Speaker and emotion are given for context.
LINES:
{{LINES}}
Return ONLY JSON: {"1": "<English>", "2": "<English>", ...}"""


def _translate_all(todo: list[dict]) -> dict[int, str]:
    """Gemini translates every line in one call; Sarvam Translate stands in, line by line."""
    from . import gemini
    numbered = "\n".join(f"{i}. [{ln['speaker']}, {ln['emotion']}] {ln['text']}" for i, ln in enumerate(todo, 1))
    if gemini.available():
        try:
            got = gemini.ask(TRANSLATE_PROMPT.replace("{{LINES}}", numbered), temperature=0.3)
            out = {i: str(got.get(str(i), "")).strip() for i in range(1, len(todo) + 1)}
            if all(out.values()):
                return out
        except Exception as e:
            print(f"Gemini translation failed ({e}); Sarvam Translate stands in")
    return {i: _translate(ln["text"]) for i, ln in enumerate(todo, 1)}


def estimate(scenes: list[dict]) -> float:
    """₹ for what is not cached yet: voicing the English (about 1.1× as long as the Bengali). Gemini's
    translation is not paid from Sarvam credits."""
    cost = 0.0
    for ln in lines(scenes):
        first = scenes[ln["events"][0][0]]["events"][ln["events"][0][1]]
        en = first.get("en")
        if not en:
            cost += 1.1 * len(ln["text"]) * TTS_COST[VOICE["model"]]
        else:
            cost += uncached_chars(en, VOICE, ln["emotion"], PERF) * TTS_COST[VOICE["model"]]
    return round(cost, 2)


def build(scenes: list[dict], out: Path) -> tuple[Path, list[dict]]:
    """Translate (cached in the scene), voice and assemble the reference. Returns (wav, rows); the scenes
    are updated in place with each line's English ("en" on its first phrase)."""
    rows, parts, t = [], [], 0.0
    all_lines = lines(scenes)
    todo = [ln for ln in all_lines if not scenes[ln["events"][0][0]]["events"][ln["events"][0][1]].get("en")]
    if todo:
        for i, en in _translate_all(todo).items():
            si, ei = todo[i - 1]["events"][0]
            scenes[si]["events"][ei]["en"] = en
    for ln in all_lines:
        si, ei = ln["events"][0]
        first = scenes[si]["events"][ei]
        en = first.get("en", "")
        if not en:
            continue
        clip = np.concatenate([dsp.load(p) for p in render_line(en, VOICE, ln["emotion"], PERF)])
        clip = dsp.trim_edges(dsp.rms_normalize(clip, -20))
        rows.append({"refs": ln["refs"], "speaker": ln["speaker"], "emotion": ln["emotion"], "en": en,
                     "bn": ln["text"], "t": round(t, 2)})
        parts += [clip, np.zeros((int(GAP * dsp.SR),) + clip.shape[1:], dtype=clip.dtype)]
        t += len(clip) / dsp.SR + GAP
    wav = out.with_name(out.stem + ".reference.wav")
    dsp.save_wav(wav, np.concatenate(parts) if parts else np.zeros((dsp.SR, 2)))
    wav.with_suffix(".json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    return wav, rows


def transcript(rows: list[dict]) -> str:
    def span(r):
        a, b = r["refs"][0], r["refs"][-1]
        return f"L{a}" if a == b else f"L{a}-L{b}"
    return "\n".join(f"{span(r)} {r['t']:6.1f}s  {r['speaker']} ({r['emotion']}): {r['en']}" for r in rows)
