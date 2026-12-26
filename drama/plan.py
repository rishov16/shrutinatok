"""Plan a drama before writing it: story → episodes → scenes, sized to the length the user wants.

    plan_story()      understand the story and lay it out (one story bible per episode)
    sections()        the layout as a list the user can choose from, with time and cost estimates
    write_section()   write, check and act the chosen scenes
    render_section()  voice the chosen scenes and edit them (Remotion by default)

A project folder holds plan.json and one folder per episode (epNN/: story.txt, bible.json,
scene_K.json). Characters, voices and the story so far carry over from episode to episode.
"""
import json
from pathlib import Path

from . import directions as D
from . import auditions, director, performance
from .bible import make_bible
from .chapters import split_chapters
from .mix import render
from .script import to_text, write_scene
from .voice import TTS_COST, series_cast, uncached_chars

WRITE_COST_PER_SCENE = 0.45      # draft, check, one rewrite, acting (GLM 5.3; estimated rate)
PLAN_COST_PER_1K_CHARS = 0.012   # story bible, input and output (GLM 5.3; estimated rate)
MIN_EPISODE_MINUTES = 5


def planning_cost(story: str) -> float:
    return round(max(0.05, len(story) / 1000 * PLAN_COST_PER_1K_CHARS), 2)


def _minutes_split(chapters: list[dict], total: int) -> list[int]:
    """Share the total length across episodes in proportion to their text, at least 5 minutes each."""
    chars = sum(len(c["text"]) for c in chapters) or 1
    mins = [max(MIN_EPISODE_MINUTES, round(total * len(c["text"]) / chars)) for c in chapters]
    return mins


def plan_story(story: str, total_minutes: int, folder: Path, on_progress=None) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "story.txt").write_text(story)
    chapters = split_chapters(story)
    minutes = _minutes_split(chapters, total_minutes)
    known, summaries, cast, episodes = [], [], {}, []
    for k, (ch, m) in enumerate(zip(chapters, minutes), start=1):
        if on_progress:
            on_progress(k, len(chapters))
        ep = folder / f"ep{k:02d}"
        ep.mkdir(exist_ok=True)
        (ep / "story.txt").write_text(ch["text"])
        bible = make_bible(ch["text"], m, known=known or None, previously="\n".join(summaries))
        (ep / "bible.json").write_text(json.dumps(bible, ensure_ascii=False, indent=1))
        ids = {c["id"] for c in known}
        known += [c for c in bible["characters"] if c["id"] not in ids]
        summaries.append(f"{k}. {bible.get('synopsis', '')}")
        cast = series_cast(bible, cast or None)
        episodes.append({"n": k, "title": ch["title"] or bible.get("title", ""), "minutes": m, "chars": len(ch["text"])})
    (folder / "cast.json").write_text(json.dumps(cast, ensure_ascii=False, indent=1))
    plan = {"total_minutes": total_minutes, "episodes": episodes}
    (folder / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1))
    return plan


def _bible(folder: Path, ep: int) -> dict:
    return json.loads((folder / f"ep{ep:02d}" / "bible.json").read_text())


def _scene_file(folder: Path, ep: int, n: int) -> Path:
    return folder / f"ep{ep:02d}" / f"scene_{n}.json"


def _spoken_estimate(bible: dict) -> int:
    seconds = bible.get("minutes", 10) * 60 / max(len(bible["scenes"]), 1)
    return int(seconds * 0.8 * D.CHARS_PER_SECOND)


def sections(folder: Path) -> list[dict]:
    """Every scene of every episode, with its status and estimates."""
    plan = json.loads((folder / "plan.json").read_text())
    cast = json.loads((folder / "cast.json").read_text())
    out = []
    for e in plan["episodes"]:
        bible = _bible(folder, e["n"])
        for s in bible["scenes"]:
            f = _scene_file(folder, e["n"], s["n"])
            written = json.loads(f.read_text()) if f.exists() else None
            if written:
                chars = sum(uncached_chars(x["text"], cast.get(x["speaker"], cast["narrator"]), x["emotion"], x.get("perf"))
                            * TTS_COST[cast.get(x["speaker"], cast["narrator"])["model"]]
                            for x in written["events"] if x["type"] == "line")
                voice_cost = round(chars, 2)
            else:
                voice_cost = round(_spoken_estimate(bible) * TTS_COST["bulbul:v4-flash"], 2)
            out.append({"episode": e["n"], "episode_title": e["title"], "scene": s["n"], "title": s["title"],
                        "purpose": s.get("purpose", ""), "minutes": round(bible.get("minutes", 10) / len(bible["scenes"]), 1),
                        "written": bool(written), "write_cost": 0.0 if written else WRITE_COST_PER_SCENE,
                        "voice_cost": voice_cost})
    return out


def write_section(folder: Path, ep: int, scene_ns: list[int], on_progress=None) -> list[dict]:
    """Write, check (Gemini, one rewrite) and act each chosen scene, in order."""
    bible = _bible(folder, ep)
    story = (folder / f"ep{ep:02d}" / "story.txt").read_text()
    done = []
    for i, n in enumerate(scene_ns):
        if on_progress:
            on_progress(i, len(scene_ns), n)
        prev_file = _scene_file(folder, ep, n - 1)
        prev = json.loads(prev_file.read_text()) if prev_file.exists() else None
        ending = "\n".join(x["text"] for x in prev["events"] if x["type"] == "line")[-400:] if prev else ""
        mood = (prev.get("arc") or [{}])[-1].get("mood", "") if prev else ""
        draft = write_scene(bible, n, ending, story=story)
        review = director.review_scene(bible, n, draft["events"], story)
        notes = "\n".join(review.get("problems", [])) + "\n" + review.get("notes", "")
        if review["verdict"] == "revise" or notes.strip():
            redo = write_scene(bible, n, ending, story=story, notes=notes)
            if redo["spoken_chars"] >= 0.5 * draft["spoken_chars"]:
                draft = redo
        try:
            performance.apply(draft, performance.direct(bible, draft, mood))
        except Exception:
            pass  # a scene without acting marks still voices with its emotion tags
        draft["review"] = {k: review.get(k) for k in ("fidelity", "bengali", "verdict")}
        _scene_file(folder, ep, n).write_text(json.dumps(draft, ensure_ascii=False, indent=1))
        done.append(draft)
    return done


def scripts(folder: Path, ep: int, scene_ns: list[int]) -> list[dict]:
    return [json.loads(_scene_file(folder, ep, n).read_text()) for n in scene_ns if _scene_file(folder, ep, n).exists()]


def render_section(folder: Path, ep: int, scene_ns: list[int], on_progress=None) -> Path:
    bible = _bible(folder, ep)
    cast = json.loads((folder / "cast.json").read_text())
    chosen = scripts(folder, ep, scene_ns)
    out = section_audio(folder, ep, scene_ns)
    render(bible, chosen, cast, out, on_progress=on_progress)
    return out


def section_audio(folder: Path, ep: int, scene_ns: list[int]) -> Path:
    return folder / f"ep{ep:02d}" / f"drama_scenes_{'-'.join(map(str, scene_ns))}.mp3"


def make_cost(folder: Path, ep: int, scene_ns: list[int]) -> dict:
    """What making a section costs: writing any scene not yet written, voicing, and (the first time
    anything is voiced) casting the voices."""
    rows = [r for r in sections(folder) if r["episode"] == ep and r["scene"] in scene_ns]
    w, v = sum(r["write_cost"] for r in rows), sum(r["voice_cost"] for r in rows)
    c = casting_cost(folder)
    return {"write": round(w, 2), "voice": round(v, 2), "cast": c, "total": round(w + v + c, 2),
            "minutes": round(sum(r["minutes"] for r in rows), 1), "scenes": len(rows)}


def make_section(folder: Path, ep: int, scene_ns: list[int], on_progress=None) -> Path:
    """Everything for a chosen section, behind the scenes: write, check and direct any scene not yet
    written; the first time anything is voiced, hold the auditions; then voice and edit.
    on_progress(fraction, message)."""
    say = on_progress or (lambda f, m: None)
    todo = [n for n in scene_ns if not _scene_file(folder, ep, n).exists()]
    if todo:
        write_section(folder, ep, todo, on_progress=lambda i, n, s: say(0.45 * i / n, f"Writing scene {s}…"))
    if not cast_ready(folder):
        say(0.47, "Casting the voices…")
        hold_auditions(folder, say=lambda m: say(0.5, "Casting the voices…"))
    return render_section(folder, ep, scene_ns,
                          on_progress=lambda i, n: say(0.55 + 0.45 * i / n, f"Voicing line {i} of {n}…"))


def script_text(folder: Path, ep: int, scene_ns: list[int]) -> str:
    return "\n\n".join(f"### SCENE {s['scene']}\n{to_text(s['events'])}" for s in scripts(folder, ep, scene_ns))


# ---------- auditions ----------
def _bibles(folder: Path) -> list[dict]:
    plan = json.loads((folder / "plan.json").read_text())
    return [_bible(folder, e["n"]) for e in plan["episodes"]]


CALLBACK_SHARE = 0.5   # the callbacks may spend up to half again the first hearing's cost


def audition_estimate(folder: Path) -> dict:
    """Before the audition lines exist: about 70 characters per take, plus the lines themselves.
    `first` is the first hearing; `most` adds the callbacks Gemini may ask for (capped)."""
    roles = auditions.roles(_bibles(folder))
    takes = len(roles) * auditions.TAKES_PER_ROLE
    first = round(takes * 70 * TTS_COST["bulbul:v4-flash"] * 1.2 + 0.03, 2)
    return {"first": first, "callbacks": round(first * CALLBACK_SHARE, 2), "most": round(first * (1 + CALLBACK_SHARE), 2)}


def cast_ready(folder: Path) -> bool:
    """The voices have been cast at the auditions (or the cast was fixed, as in the example)."""
    plan = json.loads((folder / "plan.json").read_text())
    return (folder / "auditions.json").exists() or bool(plan.get("cast_by"))


def casting_cost(folder: Path) -> float:
    return 0.0 if cast_ready(folder) else audition_estimate(folder)["most"]


def cast_report(folder: Path) -> dict | None:
    f = folder / "auditions.json"
    return json.loads(f.read_text()) if f.exists() else None


def prepare_auditions(folder: Path) -> dict:
    """Write the audition lines, record every candidate, build the audition packet (folder/auditions/)."""
    return auditions.prepare(_bibles(folder), (folder / "story.txt").read_text(), folder)


def apply_auditions(folder: Path, verdict: dict, by: str) -> dict:
    """Apply the casting decision: save cast.json and record who cast it."""
    cast, report = auditions.apply_verdict(folder, verdict, by)
    (folder / "cast.json").write_text(json.dumps(cast, ensure_ascii=False, indent=1))
    plan = json.loads((folder / "plan.json").read_text())
    plan["cast_by"] = by
    (folder / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1))
    return report


def hold_auditions(folder: Path, say=print) -> dict:
    """Record every candidate, let Gemini listen, call voices back with notes and cast; save the cast."""
    est = audition_estimate(folder)
    prepare_auditions(folder)
    from . import gemini
    verdict = auditions.cast_session(folder, budget=est["callbacks"], say=say)
    return apply_auditions(folder, verdict, by=f"Gemini ({gemini.model()})")
