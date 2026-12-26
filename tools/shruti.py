"""shruti: drive the whole audio-drama harness from the command line, by hand or from any coding agent.

    shruti plan STORY.txt --minutes 10 --out DIR       understand the story; lay out episodes and scenes
    shruti status DIR                                   the layout: scenes, what is written, costs
    shruti audition DIR                                 auditions: Gemini listens, calls voices back, casts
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
    d = Path(args[1])
    if cmd == "status":
        plan = json.loads((d / "plan.json").read_text())
        print(f"{len(plan['episodes'])} episode(s), about {plan['total_minutes']} min · cast: {plan.get('cast_by', 'not chosen yet')}")
        for r in P.sections(d):
            state = "written" if r["written"] else f"write ₹{r['write_cost']:.2f}"
            print(f"  episode {r['episode']} · scene {r['scene']}: {r['title']} · {r['minutes']} min · {state} · voice ≈ ₹{r['voice_cost']:.2f}")
    elif cmd == "audition":
        est = P.audition_estimate(d)
        print(f"First hearing about ₹{est['first']:.2f}; Gemini's callbacks up to ₹{est['callbacks']:.2f} more.")
        confirm(args, est["most"], "Auditions (at most)")
        rep = P.hold_auditions(d)
        for role, take in rep["chosen"].items():
            sc = rep["scores"].get(take, {})
            print(f"  {role:12} → {take.split(':', 1)[1]:34} fit {sc.get('fit')} · {rep['notes'].get(role, '')}")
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
            raise SystemExit("Hold the auditions first (shruti audition DIR).")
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
