"""Write a drama from a story: story bible (if missing) + all scenes.

    .venv/bin/python tools/write.py out/postmaster --minutes 10
reads <dir>/story.txt, writes <dir>/bible.json and <dir>/scenes.json
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama import credits  # noqa: E402
from drama.bible import make_bible  # noqa: E402
from drama.ingest import from_text  # noqa: E402
from drama import director  # noqa: E402
from drama.script import to_text  # noqa: E402


def main(args: list[str]) -> None:
    d = Path(next(a for a in args if not a.startswith("--")))
    minutes = int(args[args.index("--minutes") + 1]) if "--minutes" in args else 10
    bible_file = d / "bible.json"
    t = time.time()
    if bible_file.exists() and "--new-bible" not in args:
        bible = json.loads(bible_file.read_text())
    else:
        bible = make_bible(from_text((d / "story.txt").read_text()), minutes)
        bible_file.write_text(json.dumps(bible, ensure_ascii=False, indent=1))
        print(f"story bible: {len(bible['characters'])} characters, {len(bible['scenes'])} scenes")
    story = (d / "story.txt").read_text()
    scenes, log = director.write_directed(
        bible, story=story, on_progress=lambda n, total, what: print(f"  scene {n}/{total}: {what}…", flush=True))
    (d / "scenes.json").write_text(json.dumps(scenes, ensure_ascii=False, indent=1))
    voices, notes = director.cast(bible)
    (d / "cast.json").write_text(json.dumps(voices, ensure_ascii=False, indent=1))
    (d / "director.json").write_text(json.dumps({**notes, "scene_reviews": log}, ensure_ascii=False, indent=1))
    for e in log:
        print(f"  director on scene {e['scene']}: {e['first_verdict']}" + (" → rewritten" if e.get("rewritten") else ""))
    print(f"  cast: " + ", ".join(f"{r}={v['speaker']}" for r, v in voices.items()))
    (d / "script.txt").write_text("\n\n".join(f"### SCENE {s['scene']}\n{to_text(s['events'])}" for s in scenes))
    print(f"done in {time.time() - t:.0f}s · spoken characters: {sum(s['spoken_chars'] for s in scenes)}")
    print(credits.line())


if __name__ == "__main__":
    main(sys.argv[1:])
