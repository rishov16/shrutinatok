"""Write a drama from a story of any length: story → chapters → scenes → acting.

    .venv/bin/python tools/write.py out/mystory                 # short story, or chapter 1 of a long one
    .venv/bin/python tools/write.py out/mystory --chapter 3     # one chapter (credits are spent per chapter)
    .venv/bin/python tools/write.py out/mystory --all           # every chapter
    options: --minutes 5|10|15 (per chapter), --new-bible

Reads <dir>/story.txt. A short story is written in <dir> itself. A long story is broken into
chapters (drama/chapters.py); chapter k is written in <dir>/chNN/. <dir>/series.json keeps what
every chapter shares: the characters (same ids and names), their voices, and what happened in
earlier chapters.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama import credits, director  # noqa: E402
from drama.bible import make_bible  # noqa: E402
from drama.chapters import split_chapters  # noqa: E402
from drama.ingest import from_text  # noqa: E402
from drama.script import to_text  # noqa: E402
from drama.voice import series_cast  # noqa: E402


def write_chapter(d: Path, text: str, minutes: int, series: dict | None, new_bible: bool) -> dict:
    """Bible (reusing the series' characters), scenes with the writer–director loop, acting, cast."""
    d.mkdir(parents=True, exist_ok=True)
    (d / "story.txt").write_text(text)
    bible_file = d / "bible.json"
    if bible_file.exists() and not new_bible:
        bible = json.loads(bible_file.read_text())
    else:
        known = (series or {}).get("characters") or None
        before = [f"{k}. {v}" for k, v in sorted((series or {}).get("summaries", {}).items(), key=lambda kv: int(kv[0]))]
        bible = make_bible(text, minutes, known=known, previously="\n".join(before))
        bible_file.write_text(json.dumps(bible, ensure_ascii=False, indent=1))
    print(f"  story bible: {len(bible['characters'])} characters, {len(bible['scenes'])} scenes")
    scenes, log = director.write_directed(
        bible, story=text, on_progress=lambda n, total, what: print(f"  scene {n}/{total}: {what}…", flush=True))
    (d / "scenes.json").write_text(json.dumps(scenes, ensure_ascii=False, indent=1))
    if series is None:
        voices, notes = director.cast(bible)
    else:
        voices = series_cast(bible, series.get("cast"))
        notes = {"note": "Voices shared across chapters: earlier characters keep theirs.", "reasons": {}}
    (d / "cast.json").write_text(json.dumps(voices, ensure_ascii=False, indent=1))
    (d / "director.json").write_text(json.dumps({**notes, "scene_reviews": log}, ensure_ascii=False, indent=1))
    (d / "script.txt").write_text("\n\n".join(f"### SCENE {s['scene']}\n{to_text(s['events'])}" for s in scenes))
    print("  cast: " + ", ".join(f"{r}={v['speaker']}" for r, v in voices.items()))
    return {"bible": bible, "cast": voices, "spoken": sum(s["spoken_chars"] for s in scenes)}


def main(args: list[str]) -> None:
    d = Path(next(a for a in args if not a.startswith("--") and not a.isdigit()))
    minutes = int(args[args.index("--minutes") + 1]) if "--minutes" in args else 10
    new_bible = "--new-bible" in args
    story = from_text((d / "story.txt").read_text())
    chapters = split_chapters(story)
    (d / "chapters.json").write_text(json.dumps([{"n": c["n"], "title": c["title"], "chars": len(c["text"])}
                                                  for c in chapters], ensure_ascii=False, indent=1))
    t = time.time()
    if len(chapters) == 1:
        print(f"One chapter ({len(story):,} characters).")
        r = write_chapter(d, story, minutes, None, new_bible)
        print(f"done in {time.time() - t:.0f}s · spoken characters: {r['spoken']}\n{credits.line()}")
        return
    print(f"{len(chapters)} chapters: " + ", ".join(f"{c['n']}. {c['title']} ({len(c['text']):,})" for c in chapters))
    wanted = [c["n"] for c in chapters] if "--all" in args else \
        [int(args[args.index("--chapter") + 1])] if "--chapter" in args else [1]
    series_file = d / "series.json"
    series = json.loads(series_file.read_text()) if series_file.exists() else {"characters": [], "cast": {}, "summaries": {}}
    for c in chapters:
        if c["n"] not in wanted:
            continue
        print(f"\nChapter {c['n']}: {c['title']}")
        r = write_chapter(d / f"ch{c['n']:02d}", c["text"], minutes, series, new_bible)
        ids = {x["id"] for x in series["characters"]}
        series["characters"] += [x for x in r["bible"]["characters"] if x["id"] not in ids]
        series["cast"] = r["cast"]
        series["summaries"][str(c["n"])] = r["bible"].get("synopsis", "")
        series_file.write_text(json.dumps(series, ensure_ascii=False, indent=1))
    print(f"\ndone in {time.time() - t:.0f}s\n{credits.line()}")


if __name__ == "__main__":
    main(sys.argv[1:])
