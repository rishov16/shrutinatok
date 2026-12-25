"""Join finished chapter dramas into one audio drama with a chapter marker per chapter.

    .venv/bin/python tools/assemble.py out/mystory     # ch01/drama.mp3, ch02/drama.mp3, … → full_drama.mp3
Free: only joins audio that is already rendered.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def duration(p: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout)


def main(folder: str) -> None:
    d = Path(folder)
    parts = sorted(d.glob("ch[0-9][0-9]/drama.mp3"))
    if not parts:
        raise SystemExit("No chapter dramas yet (render each chapter with tools/render.py first).")
    titles = {c["n"]: c["title"] for c in json.loads((d / "chapters.json").read_text())} if (d / "chapters.json").exists() else {}
    with tempfile.TemporaryDirectory() as tmp:
        lst, meta, t = Path(tmp) / "list.txt", Path(tmp) / "meta.txt", 0.0
        lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
        lines = [";FFMETADATA1"]
        for p in parts:
            n = int(p.parent.name[2:])
            dur = duration(p)
            lines += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(t * 1000)}", f"END={int((t + dur) * 1000)}",
                      f"title=অধ্যায় {n}: {titles.get(n, '')}"]
            t += dur
        meta.write_text("\n".join(lines) + "\n", encoding="utf-8")
        out = d / "full_drama.mp3"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-i", str(meta), "-map_metadata", "1", "-c", "copy", "-id3v2_version", "3", str(out)], check=True)
    print(f"{out}: {len(parts)} chapters, {int(t // 60)}:{int(t % 60):02d}")


if __name__ == "__main__":
    main(sys.argv[1])
