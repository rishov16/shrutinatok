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
from . import auditions, producer, reference, sound, writer_director
from .bible import make_bible
from .chapters import split_chapters
from .mix import render
from .script import to_text
from .voice import TTS_COST, series_cast, uncached_chars

WRITE_COST_PER_SCENE = 0.0       # Gemini writes and directs: no Sarvam credits (the Sarvam 105B standby costs about ₹0.30)
PLAN_COST_PER_1K_CHARS = 0.0     # Gemini plans: no Sarvam credits (the Sarvam 105B standby costs about ₹0.015 per 1K)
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
    """The writer-director (Sarvam 105B, reasoning on) writes and directs each chosen scene, in order,
    in one pass: the script from the original, every phrase marked, and the sound cues."""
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
        scene = writer_director.write(bible, n, story, ending, mood)
        _scene_file(folder, ep, n).write_text(json.dumps(scene, ensure_ascii=False, indent=1))
        done.append(scene)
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
    """What making a section costs in Sarvam credits: writing any scene not yet written, voicing,
    casting the voices (the first time anything is voiced) and the retakes the final check may ask
    for (capped). The sound director and the final check listen with Gemini, not Sarvam credits."""
    rows = [r for r in sections(folder) if r["episode"] == ep and r["scene"] in scene_ns]
    w, v = sum(r["write_cost"] for r in rows), sum(r["voice_cost"] for r in rows)
    c, rt = casting_cost(folder), producer.RETAKE_BUDGET
    rf = _reference_cost(folder, ep, scene_ns, rows) if producer.REFERENCE else 0.0
    return {"write": round(w, 2), "voice": round(v, 2), "cast": c, "reference": rf, "retakes": rt,
            "total": round(w + v + c + rf + rt, 2),
            "minutes": round(sum(r["minutes"] for r in rows), 1), "scenes": len(rows)}


def _reference_cost(folder: Path, ep: int, scene_ns: list[int], rows: list[dict]) -> float:
    """The English reference: exact for written scenes; for unwritten ones, from the target length."""
    written = scripts(folder, ep, scene_ns)
    est = reference.estimate(written) if written else 0.0
    unwritten = [r for r in rows if not r["written"]]
    if unwritten:
        target = _scene_chars_for(folder, ep)
        est += len(unwritten) * target * 1.1 * TTS_COST["bulbul:v4-flash"] * len(reference.LANGS)
    return round(est, 2)


def _scene_chars_for(folder: Path, ep: int) -> int:
    from .script import _scene_chars
    return _scene_chars(_bible(folder, ep))


def make_section(folder: Path, ep: int, scene_ns: list[int], on_progress=None) -> Path:
    """The producer runs the company for a chosen section, behind the scenes:
    1. the writer-director (Gemini) writes and directs any scene not yet written;
    2. the casting director casts the voices (the first time anything in the story is voiced);
    3. the sound director designs each scene's music and sound by listening to the library;
    4. the voices are recorded and Remotion edits and mixes the section;
    5. the final check listens to the finished section and sends notes to the sound director, the
       editor or the voice; the notes are applied and Remotion edits again (up to two rounds).
    on_progress(fraction, message)."""
    say = on_progress or (lambda f, m: None)
    todo = [n for n in scene_ns if not _scene_file(folder, ep, n).exists()]
    if todo:
        write_section(folder, ep, todo, on_progress=lambda i, n, s: say(0.35 * i / n, f"Writing and directing scene {s}…"))
    if not cast_ready(folder):
        say(0.36, "Casting the voices…")
        hold_auditions(folder, say=lambda m: say(0.4, "Casting the voices…"))
    bible = _bible(folder, ep)
    notes = sound.cast_notes(folder)
    for n in scene_ns:
        f = _scene_file(folder, ep, n)
        sc = json.loads(f.read_text())
        if not sc.get("sound"):
            say(0.43, f"Designing the sound for scene {n}…")
            try:
                f.write_text(json.dumps(sound.design(bible, sc, notes), ensure_ascii=False, indent=1))
            except Exception as e:  # the writer's cues still play
                print(f"sound director skipped scene {n}: {e}")
    out = render_section(folder, ep, scene_ns,
                         on_progress=lambda i, n: say(0.46 + 0.34 * i / n, f"Voicing line {i} of {n}…"))
    cast = json.loads((folder / "cast.json").read_text())
    ref, measured, log, spent, retaken = None, None, [], 0.0, set()
    if producer.REFERENCE:
        say(0.8, "Recording the Hindi and Odia references…")
        try:
            scenes = scripts(folder, ep, scene_ns)
            def keep(scs):
                for sc in scs:
                    _scene_file(folder, ep, sc["scene"]).write_text(json.dumps(sc, ensure_ascii=False, indent=1))
            ref = reference.build(scenes, out, save=keep)
            say(0.81, "Measuring every line against the references…")
            measured, spent = producer.measured_pass(scenes, cast, ref, producer.RETAKE_BUDGET)
            for sc in scenes:   # the translations and any re-voiced settings are kept in the score
                _scene_file(folder, ep, sc["scene"]).write_text(json.dumps(sc, ensure_ascii=False, indent=1))
            log.append({"round": "measured", **measured, "cost": spent})
            if measured["fixed"] or measured["short"]:
                out = render_section(folder, ep, scene_ns)
        except Exception as e:
            print(f"References or measurement skipped: {e}")
    for rnd in range(producer.FIX_ROUNDS):
        say(0.82 + 0.08 * rnd, "Final check: listening to the whole section…")
        scenes = scripts(folder, ep, scene_ns)
        timeline = json.loads(out.with_suffix(".timeline.json").read_text())
        try:
            verdict = producer.final_check(out, scenes, timeline, final=rnd == producer.FIX_ROUNDS - 1, reference=ref,
                                           measured=measured)
        except Exception as e:
            log.append({"round": rnd + 1, "error": str(e)[:200]})
            break
        entry = {"round": rnd + 1, **verdict}
        if verdict["verdict"] == "ready" or not verdict["notes"]:
            log.append(entry)
            break
        applied, skipped, cost = producer.apply_notes(scenes, timeline, verdict["notes"], cast,
                                                      producer.RETAKE_BUDGET - spent, retaken)
        spent += cost
        log.append({**entry, "applied": len(applied), "skipped": skipped, "retake_cost": cost})
        if not applied:
            break
        for sc in scenes:
            _scene_file(folder, ep, sc["scene"]).write_text(json.dumps(sc, ensure_ascii=False, indent=1))
        say(0.86 + 0.08 * rnd, "Applying the notes and editing again…")
        out = render_section(folder, ep, scene_ns)
    out.with_name(out.stem + ".production.json").write_text(json.dumps(log, ensure_ascii=False, indent=1))
    return out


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
    takes = sum(auditions.TAKES.get(r.get("importance"), 5) for r in roles)   # 8 a lead, 5 supporting, 3 minor
    first = round(takes * 70 * TTS_COST["bulbul:v3"] * 1.2 + 0.03, 2)        # priced as v3, the dearer model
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
