"""The sound director: an agent (Gemini) that designs each scene's music and sound by listening.

The writer leaves rough sound cues in the script. The sound director listens to the music
library, the stings and the ambience loops, reads the scene line by line with its acting marks
and the cast (what the casting director heard in each voice), and returns the scene's sound plan:
which music starts where and how loud, where it swells, crossfades or stops, the stings, the
ambience under the scene and every one-shot sound, each anchored to a line. The plan is checked
against the sound library and written back into the scene, the score every agent works on.
"""
import json
import subprocess
from pathlib import Path

from . import directions as d
from . import gemini
from .client import ROOT
from .mix import find_asset

PREVIEWS = ROOT / "cache" / "previews"
PREVIEW_SECONDS = {"music": 9, "stings": 3, "sfx": 5}

SOUND_PROMPT = """You are the sound director of a Bengali radio-drama company. Above are the sounds you \
can use, each labelled with its kind and name: the music tracks, the stings and the ambience loops. \
Listen to them. Then design the sound for the scene below, the way a sound designer would for a \
broadcast drama:
- Music carries the emotion: choose the track whose feeling matches each part of the scene, start it \
softly under narration, swell it in the silences between lines, crossfade when the mood turns, and \
stop or fade it before a moment that needs silence. Do not bury dialogue: music under speech is "bed" \
or "low".
- Ambience makes the place: one loop that fits where the scene happens, low, from the start.
- One-shot sounds only where the action makes a sound (a door, footsteps, a match), right before the \
line they belong to.
- Stings only on a real shock or reveal. Less is more: a cue every two or three lines at most.
The cast (from the auditions): {{CAST}}. Keep music out of the way of deep voices.

STORY: {{TITLE}} ({{TONE}}; {{PERIOD}})
SCENE {{N}}: {{SCENE_TITLE}} — {{PURPOSE}}
THE SCENE, line by line (L = line number, with emotion and acting note):
{{LINES}}
THE WRITER'S ROUGH CUES (keep what works, change the rest): {{ROUGH}}

Anchor every cue to a line: "before": N means just before line N; use N = {{END}} for the very end.
Allowed: music start/crossfade with a track and level; music swell (level, ms); music sting (a sting \
name); music fade_out (ms); music stop; sfx loop (an ambience); sfx once (a one-shot); sfx stop (an \
ambience that is running). Levels: bed, low, mid, full.
Music tracks: {{MUSIC}}. Stings: {{STINGS}}. Ambience loops: {{LOOPS}}. One-shot sounds: {{ONCE}}.
Return ONLY JSON: {"cues": [{"before": 1, "type": "music", "action": "start", "name": "pastoral", "level": "low", "ms": 2000}, ...],
 "notes": "two sentences on the sound design"}"""


def _preview(category: str, name: str) -> Path | None:
    """A short listening copy of a library sound."""
    src = find_asset(category, name)
    if src is None:
        return None
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    out = PREVIEWS / f"{category}_{name}.mp3"
    if not out.exists():
        start = "2" if category == "music" else "0"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", start, "-t", str(PREVIEW_SECONDS[category]),
                        "-i", str(src), "-ac", "1", "-ar", "22050", "-b:a", "48k", str(out)], check=True)
    return out


def library() -> list[tuple[str, Path]]:
    clips = [(f"MUSIC TRACK: {n}", _preview("music", n)) for n in d.MUSIC_TRACKS] + \
            [(f"STING: {n}", _preview("stings", n)) for n in d.STINGS] + \
            [(f"AMBIENCE LOOP: {n}", _preview("sfx", n)) for n in d.SFX_LOOPS]
    return [(label, p) for label, p in clips if p is not None]


def _lines(scene: dict) -> list[dict]:
    return [e for e in scene["events"] if e["type"] == "line"]


def _rough_cues(scene: dict) -> list[dict]:
    out, k = [], 1
    for e in scene["events"]:
        if e["type"] == "line":
            k += 1
        elif e["type"] in ("music", "sfx"):
            out.append({"before": k, **{x: e[x] for x in ("type", "action", "name", "level", "ms") if x in e}})
    return out


def cast_notes(folder: Path) -> str:
    rep = folder / "auditions.json"
    if not rep.exists():
        return "not recorded"
    r = json.loads(rep.read_text())
    notes = r.get("notes") or {}
    return "narrator: bimal_bn_suspense (deep, a storyteller); " + \
        "; ".join(f"{role}: {take.split(':', 1)[1]} ({notes.get(role, '')})" for role, take in r.get("chosen", {}).items())


def check(cues: list, n_lines: int) -> list[dict]:
    """Keep only cues the mixer can perform, with sensible values."""
    out, running = [], set()
    for c in cues if isinstance(cues, list) else []:
        try:
            before = int(c.get("before", 1))
        except (TypeError, ValueError):
            continue
        typ, action, name = c.get("type"), c.get("action"), c.get("name")
        level = c.get("level") if c.get("level") in d.LEVELS else None
        e = {"type": typ, "action": action}
        if typ == "music" and action in ("start", "crossfade") and name in d.MUSIC_TRACKS:
            e.update(name=name, level=level or "bed")
        elif typ == "music" and action == "sting" and name in d.STINGS:
            e.update(name=name)
        elif typ == "music" and action == "swell":
            e.update(level=level or "full")
        elif typ == "music" and action in ("fade_out", "stop", "duck", "unduck"):
            pass
        elif typ == "sfx" and action == "loop" and name in d.SFX_LOOPS:
            e.update(name=name, level=level or "low")
            running.add(name)
        elif typ == "sfx" and action == "once" and name in d.SFX_ONCE:
            e.update(name=name, level=level or "mid")
        elif typ == "sfx" and action == "stop" and name in running:
            e.update(name=name)
        else:
            continue
        if "ms" in c and action in ("start", "crossfade", "swell", "fade_out", "stop"):
            try:
                e["ms"] = int(min(8000, max(200, int(c["ms"]))))
            except (TypeError, ValueError):
                pass
        out.append((min(max(1, before), n_lines + 1), e))
    return out


def rebuild(scene: dict, cues: list[tuple[int, dict]]) -> list[dict]:
    """The scene's events with its music and sound replaced by the cues: every line, its acting marks
    and the pauses before it stay exactly where they were."""
    pauses, k = {}, 1
    for e in scene["events"]:
        if e["type"] == "line":
            k += 1
        elif e["type"] == "pause":
            pauses.setdefault(k, []).append(e)
    events, k = [], 1
    for e in [x for x in scene["events"] if x["type"] == "line"] + [None]:
        events += pauses.get(k, []) + [c for b, c in cues if b == k]
        if e is not None:
            events.append(e)
        k += 1
    return events


def design(bible: dict, scene: dict, cast: str) -> dict:
    """Ask the sound director for the scene's sound plan and apply it. Returns the scene."""
    lines = _lines(scene)
    if not lines:
        raise ValueError(f"scene {scene.get('scene')} has no lines to design sound for")
    meta = next((s for s in bible["scenes"] if s["n"] == scene["scene"]), {})
    view = "\n".join(f"L{i}: {e['speaker']} · {e.get('emotion', '')}{' · ' + e['note'] if e.get('note') else ''}: {e['text']}"
                     for i, e in enumerate(lines, 1))
    fill = {"CAST": cast, "TITLE": bible.get("title"), "TONE": bible.get("tone", ""), "PERIOD": bible.get("period", ""),
            "N": scene["scene"], "SCENE_TITLE": meta.get("title", ""), "PURPOSE": meta.get("purpose", ""), "LINES": view,
            "ROUGH": json.dumps(_rough_cues(scene), ensure_ascii=False), "END": len(lines) + 1,
            "MUSIC": ", ".join(d.MUSIC_TRACKS), "STINGS": ", ".join(d.STINGS), "LOOPS": ", ".join(d.SFX_LOOPS),
            "ONCE": ", ".join(d.SFX_ONCE)}
    prompt = SOUND_PROMPT
    for k, v in fill.items():
        prompt = prompt.replace("{{" + k + "}}", str(v))
    plan = gemini.ask(prompt, library(), temperature=0.4)
    cues = check(plan.get("cues"), len(lines))
    if cues:  # an empty or unusable plan keeps the writer's cues
        scene["events"] = rebuild(scene, cues)
    scene["sound"] = {"by": f"Gemini ({gemini.model()})", "notes": str(plan.get("notes", ""))[:400], "cues": len(cues)}
    return scene
