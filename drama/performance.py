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

CHUNK = 18   # lines marked per call; the director always reads the whole scene
# Words an actor may add to carry emotion the TTS can't be told about (interjections, tone particles).
PERF_WORDS = ["আহা", "আহ", "উঃ", "উফ", "ইস", "ওমা", "ও", "হুম", "আচ্ছা", "আরে", "এ্যাই", "এই", "হায়", "বাবা",
              "তো", "রে", "গো", "গা", "না", "কি", "যে", "ই", "বুঝি", "বইকি", "হ্যাঁ", "উঁহু", "ইশ"]
MAX_ADDED = 2

PROMPT = """You are the director of a Bengali radio drama, at the table read before recording. \
Read the WHOLE scene first and understand its emotional arc, then mark how the requested lines \
should be performed, the way a director marks a script for actors.

The actors are synthetic voices. They can only vary: pace (slow, measured, normal, brisk, fast), \
volume (whisper, soft, normal, raised, loud) and expressiveness (restrained, natural, expressive, \
heightened), plus the pause before a line and the line's punctuation.

Rules:
- Performance must be continuous. Each character's delivery evolves gradually through the scene; \
a sudden change only at a real turn in the story (a shock, a revelation, an outburst): mark turn yes.
- Begin from the mood the previous scene (or the previous marks) ended in.
- Pauses carry meaning: a beat before a painful answer, almost none in a quick exchange (0-2500 ms).
- The voices cannot take direction, so the WORDS must carry the emotion. In the last field you may \
give the line with (a) punctuation for delivery (commas for breath, "…" for hesitation or trailing \
off, "!" or "?" where the voice rises) and (b) at most TWO performance words that a real actor would \
add: an interjection or a tone particle from this list only: PERFWORDS, or a repeat of a word already \
in the line ("দিচ্ছি, দিচ্ছি"). Keep every original word, in order. Change nothing else. Use them \
the way a real actor would: in roughly one in three of the CHARACTERS' lines (never the narrator's), \
where they add feeling, e.g. "এ্যাই, তুই কী করছিস রে?", "ওমা, তোমারও দিদি আছে?", "হুম… আচ্ছা রতন, \
তোর মাকে মনে পড়ে?". Leave the field empty if the line is already right.
- If the emotion TURNS inside a line (e.g. a soft confession that brightens at the end), split it \
into phrases: write rows "<n>.1", "<n>.2" (… at most 3) instead of "<n>", each with its own marks \
and its own phrase text in the last field; together the phrases must contain the whole line. The \
pause of a later phrase is the small beat inside the line (100-600 ms).
- emotion is one of: EMOTIONS. intensity is 1-5.

Answer in this exact plain-text format and nothing else:
ARC: <from>-<to> <mood> ; <from>-<to> <mood> ; ...
<n or n.1> | <emotion> | <intensity> | <pace> | <volume> | <expressiveness> | <pause ms> | <turn yes/no> | <short acting note in English> | <performed text, or empty>
Example of a split line:
7.1 | tender | 3 | slow | soft | natural | 900 | no | soft confession | একটু একটু পড়ে, দাদাবাবু…
7.2 | tender | 3 | measured | normal | expressive | 300 | no | warmer, a small lift for the father | মায়ের চেয়ে বাপ আমাকে বেশি ভালোবাসত।
""".replace("EMOTIONS", ", ".join(d.EMOTIONS)).replace("PERFWORDS", ", ".join(PERF_WORDS))


def _words(text: str) -> list[str]:
    return re.findall(r"[^\s,।.!?…—\-–'\"“”‘’;:]+", text)


def performed_ok(original: str, performed: str) -> bool:
    """Every original word kept, in order; additions only from PERF_WORDS or repeats; at most MAX_ADDED."""
    orig, new = _words(original), _words(performed)
    i, added = 0, 0
    for w in new:
        if i < len(orig) and w == orig[i]:
            i += 1
        elif w in PERF_WORDS or w in orig:
            added += 1
        else:
            return False
    return i == len(orig) and added <= MAX_ADDED


def _parse(text: str) -> dict:
    arc, lines = [], []
    for raw in text.splitlines():
        line = raw.strip().strip("`")
        if line.upper().startswith("ARC:"):
            for part in line[4:].split(";"):
                m = re.match(r"\s*(\d+)\s*-\s*(\d+)\s+(.+)", part)
                if m:
                    arc.append({"from": int(m.group(1)), "to": int(m.group(2)), "mood": m.group(3).strip()})
            continue
        f = [x.strip() for x in line.split("|")]
        if len(f) >= 9 and re.fullmatch(r"\d+(\.\d+)?", f[0]):
            n, _, part = f[0].partition(".")
            lines.append({"n": int(n), "part": int(part) if part else 0, "emotion": f[1].lower(), "intensity": int(re.sub(r"\D", "", f[2]) or 3),
                          "pace": f[3].lower(), "volume": f[4].lower(), "expressiveness": f[5].lower(),
                          "pause_before_ms": int(re.sub(r"\D", "", f[6]) or 0), "turn": f[7].lower().startswith("y"),
                          "note": f[8], "text": f[9] if len(f) > 9 else ""})
    return {"arc": arc, "lines": lines}


def direct(bible: dict, scene: dict, previous_mood: str = "", save_raw=None, upto: int | None = None) -> dict:
    """Mark every line of one scene, in parts of CHUNK lines; the director reads the whole scene
    for every part. Returns {"arc": [...], "lines": [...]}."""
    who = {"narrator": "Narrator"} | {c["id"]: f"{c['name']} ({c['age_group']}, {c.get('personality', '')})"
                                      for c in bible["characters"]}
    lines = [e for e in scene["events"] if e["type"] == "line"]
    numbered = "\n".join(f"{i}. {e['speaker'].upper()} [{e['emotion']}]: {e['text']}"
                         for i, e in enumerate(lines, start=1))
    outline = next((s for s in bible["scenes"] if s["n"] == scene["scene"]), {})
    head = (f"{PROMPT}\nSTORY: {bible.get('title')} ({bible.get('genre')}; {bible.get('tone')})\n"
            f"CHARACTERS: {json.dumps(who, ensure_ascii=False)}\n"
            f"THIS SCENE: {outline.get('title', '')} — {outline.get('purpose', '')}\n"
            f"PREVIOUS SCENE ENDED: {previous_mood or 'this is the first scene'}\n\n"
            f"THE WHOLE SCENE (numbered spoken lines):\n{numbered}\n\n")
    result = {"arc": [], "lines": []}
    last = min(len(lines), upto or len(lines))
    for a in range(1, last + 1, CHUNK):
        b = min(last, a + CHUNK - 1)
        so_far = "\n".join(f"{m['n']} | {m['emotion']} | {m['pace']} | {m['volume']} | {m['expressiveness']} | {m['note']}"
                           for m in result["lines"][-6:])
        ask = head + (f"MARKS SO FAR (continue from these):\n{so_far}\n\n" if so_far else "") + \
            f"Now mark lines {a} to {b}." + (" Give the ARC for the whole scene." if a == 1 else " Do not repeat the ARC.")
        text, _ = chat(ACTING_MODEL, "You are a meticulous radio-drama director.", ask, thinking="light",
                       temperature=0.3, note=f"acting pass scene {scene['scene']} lines {a}-{b}", timeout=240)
        if save_raw:
            save_raw(f"lines {a}-{b}", text)
        part = _parse(text)
        result["arc"] = result["arc"] or part["arc"]
        result["lines"] += [m for m in part["lines"] if a <= m["n"] <= b]
    return result


def _perf(m: dict) -> dict:
    intensity = min(5, max(1, int(m.get("intensity", 3))))
    return {"pace": PACE.get(m.get("pace"), 1.0), "loudness": VOLUME.get(m.get("volume"), 1.0),
            "temperature": round(min(1.0, EXPRESSION.get(m.get("expressiveness"), 0.7) + 0.02 * (intensity - 3)), 2)}


def apply(scene: dict, marks: dict) -> dict:
    """Write the director's marks into the scene: emotion, delivery, pauses, notes, performed text,
    and phrase splits; then smooth each character's delivery for continuity."""
    by_n: dict[int, list] = {}
    for m in marks.get("lines", []):
        by_n.setdefault(m["n"], []).append(m)
    out, k = [], 0
    for e in scene["events"]:
        if e["type"] != "line":
            out.append(e)
            continue
        k += 1
        rows = sorted(by_n.get(k, []), key=lambda m: m.get("part", 0))
        if not rows:
            out.append(e)
            continue
        phrases = [r for r in rows if r.get("part")]
        joined = " ".join(str(r.get("text", "")).strip() for r in phrases)
        if len(phrases) >= 2 and performed_ok(e["text"], joined):
            for j, r in enumerate(phrases):
                out.append(_marked(dict(e), r, str(r.get("text", "")).strip(), first=(j == 0)))
        else:
            r = rows[0]
            new = str(r.get("text", "")).strip()
            out.append(_marked(e, r, new if new and performed_ok(e["text"], new) else e["text"], first=True))
    # continuity: a character's delivery moves by small steps unless the director marked a turn
    last: dict[str, dict] = {}
    for e in out:
        if e["type"] != "line" or "perf" not in e:
            continue
        prev = last.get(e["speaker"])
        if prev and not e.get("turn"):
            for key, step in STEP.items():
                e["perf"][key] = round(min(prev[key] + step, max(prev[key] - step, e["perf"][key])), 2)
        last[e["speaker"]] = e["perf"]
    scene["events"] = out
    scene["arc"] = marks.get("arc", [])
    return scene


def _marked(e: dict, m: dict, text: str, first: bool) -> dict:
    if m.get("emotion") in d.EMOTIONS:
        e["emotion"] = m["emotion"]
    e["perf"] = _perf(m)
    e["pause_before"] = min(2500, max(0, int(m.get("pause_before_ms", 0))))
    e["note"] = str(m.get("note", ""))[:120]
    e["marks"] = {k: m.get(k) for k in ("pace", "volume", "expressiveness") if m.get(k)}
    e["turn"] = bool(m.get("turn"))
    e["text"] = text
    return e


def end_mood(marks: dict) -> str:
    arc = marks.get("arc") or []
    return arc[-1].get("mood", "") if arc else ""
