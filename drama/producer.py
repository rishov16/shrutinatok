"""The producer's final check: an agent (Gemini) that listens to the finished section and sends notes.

It hears the mixed section as an audience would, with the timeline beside it (every line L1, L2…
and every sound cue C1, C2… with its time), and addresses each note to the agent who can fix it:
- the sound director: change a cue's level, swap its sound, remove it, or add one;
- the editor: change the pause before a line;
- the voice: a retake of a line with new acting (pace, loudness, expressiveness, emotion).
The notes become edits to the scenes (the shared score). The section is then edited again in
Remotion, which is free; only retakes are voiced again, within a small budget.
"""
from pathlib import Path

from . import directions as d
from . import gemini
from . import sound
from .voice import TTS_COST, uncached_chars

RETAKE_BUDGET = 0.50   # ₹ per section for retakes the final check asks for
FIX_ROUNDS = 2
MAX_NOTES = 8

FINAL_PROMPT = """You are the producer of a Bengali radio-drama company, doing the final check before \
broadcast. Above is the finished section. Listen to all of it as the audience will, with the timeline \
below, and judge:
- the mix: can every line be heard clearly over the music and sound? Is any music too loud, too \
quiet, wrong for the moment, or ending badly? Does any sound feel out of place, or is one missing \
where the action clearly makes a sound?
- the pacing: does any line come too soon or leave a silence too long?
- the acting: does any line sound flat, wrong in feeling or unnatural for the moment?
Only note what a listener would really notice; if it is ready, say so. At most {{MAX}} notes, most \
important first. Address each note to who can fix it:
- {"to": "sound", "cue": "C3", "change": "level", "level": "bed|low|mid|full"}
- {"to": "sound", "cue": "C3", "change": "swap", "name": "<a sound of the same kind>"}
- {"to": "sound", "cue": "C3", "change": "remove"}
- {"to": "sound", "change": "add", "before": "L5", "type": "sfx|music", "action": "once|loop|sting", "name": "<name>", "level": "low"}
- {"to": "editor", "line": "L5", "pause_before": 900}
- {"to": "voice", "line": "L7", "emotion": "<emotion>", "pace": 0.9, "loudness": 1.0, "expressiveness": 0.6}
  (absolute values: pace 0.75-1.25, 1 is natural; loudness 0.5-1.8, 1 is normal; expressiveness 0.3 steady to 1.0 very lively)
Every note also has "why": a few words. {{FINAL}}
Music tracks: {{MUSIC}}. Stings: {{STINGS}}. Ambience loops: {{LOOPS}}. One-shot sounds: {{ONCE}}.
Emotions: {{EMOTIONS}}.
THE TIMELINE (seconds):
{{TIMELINE}}
Return ONLY JSON: {"verdict": "ready" or "fix", "summary": "one sentence", "notes": [...]}"""


def _index(scenes: list[dict], timeline: dict) -> tuple[list, list, str]:
    """Number every line (L1…) and sound cue (C1…) across the section, with their times."""
    starts = [(e["t"], e["dur"]) for e in timeline.get("events", []) if e.get("line")]
    lines, cues, rows, k, prev_end = [], [], [], 0, 0.0
    for si, sc in enumerate(scenes):
        for ei, e in enumerate(sc["events"]):
            if e["type"] == "line":
                t, dur = starts[k] if k < len(starts) else (prev_end, 0.0)
                lines.append((si, ei))
                rows.append(f"L{len(lines)} {t:6.1f}s  {e['speaker']} ({e.get('emotion', '')}): {e['text'][:80]}")
                prev_end, k = t + dur, k + 1
            elif e["type"] in ("music", "sfx"):
                cues.append((si, ei))
                what = " ".join(str(e[x]) for x in ("type", "action", "name", "level") if e.get(x))
                rows.append(f"C{len(cues)} ~{prev_end:5.1f}s  [{what}]")
    return lines, cues, "\n".join(rows)


def final_check(audio: Path, scenes: list[dict], timeline: dict, final: bool) -> dict:
    if not any(e.get("line") for e in timeline.get("events", [])):
        raise ValueError("the section has no speech; nothing to check")
    _, _, rows = _index(scenes, timeline)
    fill = {"MAX": MAX_NOTES, "TIMELINE": rows, "MUSIC": ", ".join(d.MUSIC_TRACKS), "STINGS": ", ".join(d.STINGS),
            "LOOPS": ", ".join(d.SFX_LOOPS), "ONCE": ", ".join(d.SFX_ONCE), "EMOTIONS": ", ".join(d.EMOTIONS),
            "FINAL": "This is the last round: note only what really matters." if final else ""}
    prompt = FINAL_PROMPT
    for k, v in fill.items():
        prompt = prompt.replace("{{" + k + "}}", str(v))
    out = gemini.ask(prompt, [("THE FINISHED SECTION", audio)], temperature=0.2)
    return {"verdict": out.get("verdict", "ready"), "summary": str(out.get("summary", ""))[:300],
            "notes": out.get("notes") if isinstance(out.get("notes"), list) else []}


def _ref(tag: str, prefix: str, items: list):
    try:
        i = int(str(tag).strip().upper().lstrip(prefix)) - 1
        return items[i] if 0 <= i < len(items) else None
    except ValueError:
        return None


def apply_notes(scenes: list[dict], timeline: dict, notes: list, cast: dict, budget: float) -> tuple[list, list, float]:
    """Turn the notes into edits of the scenes. Returns (applied, skipped, retake cost)."""
    lines, cues, _ = _index(scenes, timeline)
    applied, skipped, spent = [], [], 0.0
    removed, adds = set(), []
    for note in notes[:MAX_NOTES]:
        to = note.get("to")
        ok = False
        if to == "sound" and note.get("change") == "add":
            ref = _ref(note.get("before"), "L", lines + [None])
            cue = sound.check([{"before": 1, **{k: note.get(k) for k in ("type", "action", "name", "level")}}], 1)
            if cue and (ref or str(note.get("before", "")).upper() == f"L{len(lines) + 1}"):
                adds.append((ref, cue[0][1]))
                ok = True
        elif to == "sound":
            ref = _ref(note.get("cue"), "C", cues)
            if ref and ref not in removed:
                e = scenes[ref[0]]["events"][ref[1]]
                ch = note.get("change")
                if ch == "level" and note.get("level") in d.LEVELS and "level" in e:
                    e["level"] = note["level"]
                    ok = True
                elif ch == "remove":
                    removed.add(ref)
                    ok = True
                elif ch == "swap":
                    kind = (d.MUSIC_TRACKS if e["type"] == "music" and e.get("action") in ("start", "crossfade") else
                            d.STINGS if e.get("action") == "sting" else
                            d.SFX_LOOPS if e.get("action") == "loop" else d.SFX_ONCE if e.get("action") == "once" else [])
                    if note.get("name") in kind:
                        e["name"] = note["name"]
                        ok = True
        elif to == "editor":
            ref = _ref(note.get("line"), "L", lines)
            if ref:
                try:
                    scenes[ref[0]]["events"][ref[1]]["pause_before"] = int(min(3000, max(0, int(note.get("pause_before")))))
                    ok = True
                except (TypeError, ValueError):
                    pass
        elif to == "voice":
            ref = _ref(note.get("line"), "L", lines)
            if ref:
                e = scenes[ref[0]]["events"][ref[1]]
                new = dict(e, perf=dict(e.get("perf") or {"pace": 0.95, "loudness": 1.0, "temperature": 0.7}))
                if note.get("emotion") in d.EMOTIONS:
                    new["emotion"] = note["emotion"]
                for k, lo, hi in (("pace", 0.75, 1.25), ("loudness", 0.5, 1.8)):
                    if isinstance(note.get(k), (int, float)):
                        new["perf"][k] = round(min(hi, max(lo, float(note[k]))), 2)
                if isinstance(note.get("expressiveness"), (int, float)):  # absolute, like pace and loudness
                    new["perf"]["temperature"] = round(min(1.0, max(0.3, float(note["expressiveness"]))), 2)
                v = cast.get(e["speaker"], cast["narrator"])
                cost = uncached_chars(new["text"], v, new["emotion"], new["perf"]) * TTS_COST[v["model"]]
                if spent + cost <= budget:
                    new["retake"] = str(note.get("why", ""))[:200]
                    e.clear()
                    e.update(new)
                    spent += cost
                    ok = True
        (applied if ok else skipped).append(note)
    skipped += notes[MAX_NOTES:]
    for si, sc in enumerate(scenes):  # removals and additions last, so the numbering above stays valid
        line_refs = [r for r in adds if r[0] and r[0][0] == si]
        events = []
        for ei, e in enumerate(sc["events"]):
            events += [c for r, c in line_refs if r[1] == ei]
            if (si, ei) not in removed:
                events.append(e)
        if si == len(scenes) - 1:
            events += [c for r, c in adds if r is None]
        sc["events"] = events
    return applied, skipped, round(spent, 2)
