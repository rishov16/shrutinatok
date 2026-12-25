"""Render a written drama to a finished MP3 (voices + music + SFX).

    .venv/bin/python tools/render.py out/test
reads <dir>/bible.json and <dir>/scenes.json (and <dir>/cast.json if present),
writes <dir>/drama.mp3 and <dir>/drama.timeline.json
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama import credits  # noqa: E402
from drama.mix import render  # noqa: E402
from drama.voice import TTS_COST, cast, uncached_chars  # noqa: E402


def main(folder: str) -> None:
    d = Path(folder)
    bible = json.loads((d / "bible.json").read_text())
    scenes = json.loads((d / "scenes.json").read_text())
    cast_file = d / "cast.json"
    voices = json.loads(cast_file.read_text()) if cast_file.exists() else cast(bible)
    cast_file.write_text(json.dumps(voices, ensure_ascii=False, indent=1))

    # cost check before spending anything
    cost = 0.0
    for sc in scenes:
        for e in sc["events"]:
            if e["type"] == "line":
                v = voices.get(e["speaker"], voices["narrator"])
                cost += uncached_chars(e["text"], v, e["emotion"]) * TTS_COST[v["model"]]
    s = credits.summary()
    print(f"New speech to generate: about ₹{cost:.2f} · {credits.line()}")
    if cost > s["remaining"]:
        raise SystemExit("Not enough credits left for this render.")
    if cost > s["today_allowance"] - s["spent_today"] and "--yes" not in sys.argv:
        raise SystemExit("This would go over today's allowance. Re-run with --yes to go ahead.")
    t = time.time()
    info = render(bible, scenes, voices, d / "drama.mp3",
                  on_progress=lambda i, n: print(f"\r  voicing lines {i}/{n}", end="", flush=True))
    dur = info["duration"]
    print(f"\n{d / 'drama.mp3'}  {int(dur // 60)}:{int(dur % 60):02d}  (rendered in {time.time() - t:.0f}s)")
    for at, name in info["chapters"]:
        print(f"  {int(at // 60)}:{int(at % 60):02d}  {name}")
    print(credits.line())


if __name__ == "__main__":
    main(next((a for a in sys.argv[1:] if not a.startswith("--")), "out/test"))
