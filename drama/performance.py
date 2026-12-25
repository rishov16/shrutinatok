"""The acting pass: the director reads a whole scene and marks how every line is performed.

Bulbul takes no written acting notes, so each mark is translated into what it does take:
pace, loudness and expressiveness (temperature), plus the pause before the line and the
line's punctuation (commas, "…", "!" and "?"; never the words). Pitch is never shifted: in a
side-by-side test it made questions fall flat.

Continuity: a character's performance can only change gradually from one of their lines to the
next, unless the director marks a deliberate turn (a shock, an outburst, a breakdown).
"""
import json
import re

from . import directions as d
from .llm import _extract_json, chat

ACTING_MODEL = "glm5.3"

PACE = {"slow": 0.86, "measured": 0.93, "normal": 1.0, "brisk": 1.07, "fast": 1.14}
VOLUME = {"whisper": 0.6, "soft": 0.8, "normal": 1.0, "raised": 1.3, "loud": 1.7}
EXPRESSION = {"restrained": 0.55, "natural": 0.7, "expressive": 0.85, "heightened": 0.95}
STEP = {"pace": 0.08, "loudness": 0.35, "temperature": 0.12}   # largest change between a character's lines

PROMPT = """You are the director of a Bengali radio drama, at the table read before recording. \
Read the WHOLE scene first and understand its emotional arc, then mark how every numbered line \
should be performed, the way a director marks a script for actors.

The actors are synthetic voices. They can only vary: pace (slow, measured, normal, brisk, fast), \
volume (whisper, soft, normal, raised, loud) and expressiveness (restrained, natural, expressive, \
heightened), plus the pause before a line and the line's punctuation.

Rules:
- Performance must be continuous. Each character's delivery evolves gradually through the scene; \
a sudden change is allowed only at a real turn in the story (a shock, a revelation, an outburst). \
Mark such a line with "turn": true.
- Begin from the mood the previous scene ended in.
- Pauses carry meaning: a beat before a painful answer, almost none in a quick exchange. \
pause_before_ms is 0-2500.
- "text": the same line with punctuation adjusted for delivery (commas for breath, "…" for \
hesitation or trailing off, "!" or "?" where the voice should rise). Do NOT change, add or remove \
any word.
- "note": a short acting note in English, the way a director writes it (e.g. "gently teasing", \
"holding back tears", "voice catching on বাপ").
- emotion is one of: EMOTIONS.

Return ONLY JSON:
{"arc": [{"from": 1, "to": 6, "mood": "..."}],
 "lines": [{"n": 1, "emotion": "...", "intensity": 1-5, "pace": "...", "volume": "...",
            "expressiveness": "...", "pause_before_ms": 0, "turn": false, "note": "...", "text": "..."}]}
""".replace("EMOTIONS", ", ".join(d.EMOTIONS))


def _words(text: str) -> list[str]:
    return re.findall(r"[^\s,।.!?…—\-–'\"“”‘’;:]+", text)


def direct(bible: dict, scene: dict, previous_mood: str = "") -> dict:
    """Mark every line of one scene. Returns {"arc": [...], "lines": [...]} as the director gave it."""
    who = {"narrator": "Narrator"} | {c["id"]: f"{c['name']} ({c['age_group']}, {c.get('personality', '')})"
                                      for c in bible["characters"]}
    lines = [e for e in scene["events"] if e["type"] == "line"]
    numbered = "\n".join(f"{i}. {e['speaker'].upper()} [{e['emotion']}]: {e['text']}"
                         for i, e in enumerate(lines, start=1))
    outline = next((s for s in bible["scenes"] if s["n"] == scene["scene"]), {})
    user = (f"{PROMPT}\nSTORY: {bible.get('title')} ({bible.get('genre')}; {bible.get('tone')})\n"
            f"CHARACTERS: {json.dumps(who, ensure_ascii=False)}\n"
            f"THIS SCENE: {outline.get('title', '')} — {outline.get('purpose', '')}\n"
            f"PREVIOUS SCENE ENDED: {previous_mood or 'this is the first scene'}\n\n"
            f"THE SCENE (numbered spoken lines):\n{numbered}")
    text, _ = chat(ACTING_MODEL, "You are a meticulous radio-drama director.", user, thinking="light",
                   temperature=0.3, note=f"acting pass scene {scene['scene']}", timeout=240)
    return _extract_json(text)


def apply(scene: dict, marks: dict) -> dict:
    """Write the director's marks into the scene's line events, with continuity smoothing."""
    lines = [e for e in scene["events"] if e["type"] == "line"]
    by_n = {m.get("n"): m for m in marks.get("lines", [])}
    last: dict[str, dict] = {}
    for i, e in enumerate(lines, start=1):
        m = by_n.get(i)
        if not m:
            continue
        if m.get("emotion") in d.EMOTIONS:
            e["emotion"] = m["emotion"]
        intensity = min(5, max(1, int(m.get("intensity", 3))))
        perf = {"pace": PACE.get(m.get("pace"), 1.0),
                "loudness": VOLUME.get(m.get("volume"), 1.0),
                "temperature": round(min(1.0, EXPRESSION.get(m.get("expressiveness"), 0.7) + 0.02 * (intensity - 3)), 2)}
        prev = last.get(e["speaker"])
        if prev and not m.get("turn"):
            for k, step in STEP.items():
                perf[k] = round(min(prev[k] + step, max(prev[k] - step, perf[k])), 2)
        last[e["speaker"]] = perf
        e["perf"] = perf
        e["pause_before"] = min(2500, max(0, int(m.get("pause_before_ms", 0))))
        e["note"] = str(m.get("note", ""))[:120]
        e["marks"] = {k: m.get(k) for k in ("pace", "volume", "expressiveness") if m.get(k)}
        new = str(m.get("text", "")).strip()
        if new and _words(new) == _words(e["text"]):   # punctuation only, never the words
            e["text"] = new
    scene["arc"] = marks.get("arc", [])
    return scene


def end_mood(marks: dict) -> str:
    arc = marks.get("arc") or []
    return arc[-1].get("mood", "") if arc else ""
