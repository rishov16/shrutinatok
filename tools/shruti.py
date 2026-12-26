"""shruti: drive the whole audio-drama harness from the command line (or from your coding agent).

    shruti plan STORY.txt --minutes 10 --out DIR       understand the story; lay out episodes and scenes
    shruti status DIR                                   the layout: scenes, what is written, costs
    shruti audition prepare DIR                         record every candidate; write the audition packet
    shruti audition decide DIR --judge gemini           let Gemini cast (or write DIR/auditions/verdict.json yourself)
    shruti audition apply DIR                           apply DIR/auditions/verdict.json
    shruti write DIR --episode 1 --scenes 2,3           write, check and act the chosen scenes
    shruti render DIR --episode 1 --scenes 2,3          voice them and edit in Remotion → MP3
    shruti video DIR --episode 1 --scenes 2,3           the video (Remotion; free once voiced)

Every paid command prints its cost and runs only with --yes. Run as: .venv/bin/python tools/shruti.py …
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from drama import credits  # noqa: E402
from drama import plan as P  # noqa: E402


def arg(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


def scenes_of(d: Path, args) -> tuple[int, list[int]]:
    ep = int(arg(args, "--episode", 1))
    if arg(args, "--scenes"):
        return ep, [int(x) for x in arg(args, "--scenes").split(",")]
    return ep, [r["scene"] for r in P.sections(d) if r["episode"] == ep]


def confirm(args, cost: float, what: str) -> None:
    print(f"{what}: about ₹{cost:.2f} · {credits.line()}")
    if "--yes" not in args:
        raise SystemExit("Add --yes to run it.")


def main(args: list[str]) -> None:
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return
    cmd = args[0]
    if cmd == "plan":
        story = Path(args[1]).read_text()
        d = Path(arg(args, "--out", "out/project"))
        confirm(args, P.planning_cost(story), "Planning")
        P.plan_story(story, int(arg(args, "--minutes", 10)), d,
                     on_progress=lambda k, n: print(f"  understanding episode {k}/{n}…"))
        cmd, args = "status", ["status", str(d)]
    d = Path(args[1] if cmd != "audition" else args[2])
    if cmd == "status":
        plan = json.loads((d / "plan.json").read_text())
        print(f"{len(plan['episodes'])} episode(s), about {plan['total_minutes']} min · cast: {plan.get('cast_by', 'not chosen yet')}")
        for r in P.sections(d):
            state = "written" if r["written"] else f"write ₹{r['write_cost']:.2f}"
            print(f"  episode {r['episode']} · scene {r['scene']}: {r['title']} · {r['minutes']} min · {state} · voice ≈ ₹{r['voice_cost']:.2f}")
    elif cmd == "audition":
        step = args[1]
        if step == "prepare":
            confirm(args, P.audition_estimate(d), "Recording the auditions")
            m = P.prepare_auditions(d)
            print(f"Audition packet: {d / 'auditions'} ({len(m['takes'])} takes for {len(m['roles'])} roles). "
                  f"Listen, then write {d / 'auditions' / 'verdict.json'} (see README.md there), or run "
                  f"`audition decide --judge gemini`.")
        elif step == "decide":
            if arg(args, "--judge", "gemini") != "gemini":
                raise SystemExit("Built-in judge: gemini. Any other casting director writes auditions/verdict.json.")
            from drama import auditions, gemini
            v = auditions.decide_with_gemini(d)
            (d / "auditions" / "verdict.json").write_text(json.dumps(v, ensure_ascii=False, indent=1))
            rep = P.apply_auditions(d, v, by=f"Gemini ({gemini.model()})")
            print(json.dumps(rep["chosen"], ensure_ascii=False, indent=1))
        elif step == "apply":
            v = json.loads((d / "auditions" / "verdict.json").read_text())
            rep = P.apply_auditions(d, v, by=arg(args, "--by", "casting director"))
            print("Cast applied:", json.dumps(rep["chosen"], ensure_ascii=False))
    elif cmd == "write":
        ep, ns = scenes_of(d, args)
        todo = [r for r in P.sections(d) if r["episode"] == ep and r["scene"] in ns and not r["written"]]
        confirm(args, sum(r["write_cost"] for r in todo), f"Writing {len(todo)} scene(s)")
        P.write_section(d, ep, [r["scene"] for r in todo], on_progress=lambda i, n, s: print(f"  scene {s}…"))
        print(P.script_text(d, ep, ns))
    elif cmd == "render":
        ep, ns = scenes_of(d, args)
        rows = [r for r in P.sections(d) if r["episode"] == ep and r["scene"] in ns]
        if not all(r["written"] for r in rows):
            raise SystemExit("Write these scenes first.")
        if not P.cast_report(d):
            raise SystemExit("Choose the cast first (shruti audition …).")
        confirm(args, sum(r["voice_cost"] for r in rows), "Voicing")
        print(P.render_section(d, ep, ns))
    elif cmd == "video":
        ep, ns = scenes_of(d, args)
        from drama.edl import export
        bible = json.loads((d / f"ep{ep:02d}" / "bible.json").read_text())
        cast = json.loads((d / "cast.json").read_text())
        export(bible, P.scripts(d, ep, ns), cast, ROOT / "video" / "public")
        out = d / f"ep{ep:02d}" / f"video_scenes_{'-'.join(map(str, ns))}.mp4"
        subprocess.run(["npx", "remotion", "render", "src/index.ts", "DramaVideo", str(out.resolve())],
                       cwd=ROOT / "video", check=True)
        print(out)
    else:
        raise SystemExit(f"Unknown command {cmd}. See: shruti --help")


if __name__ == "__main__":
    main(sys.argv[1:])
