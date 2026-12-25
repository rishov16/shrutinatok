"""Voice-only preview of a written drama: casts the characters, voices every line,
and joins them with the script's pauses (music and SFX cues become short gaps).

    .venv/bin/python tools/preview.py out/test
reads <dir>/bible.json and <dir>/scenes.json, writes <dir>/preview.mp3 and <dir>/cast.json
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama.voice import SAMPLE_RATE, cast, render_line  # noqa: E402

LINE_GAP_MS = 350      # breath between lines
CUE_GAP_MS = {"sfx": 400, "music": 600}
SCENE_GAP_MS = 1800


def silence(ms: int, tmp: Path, cache: dict) -> Path:
    if ms not in cache:
        p = tmp / f"sil_{ms}.wav"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                        f"anullsrc=r={SAMPLE_RATE}:cl=mono", "-t", f"{ms / 1000:.3f}", str(p)],
                       check=True)
        cache[ms] = p
    return cache[ms]


def main(folder: str) -> None:
    d = Path(folder)
    bible = json.loads((d / "bible.json").read_text())
    scenes = json.loads((d / "scenes.json").read_text())
    voices = cast(bible)
    (d / "cast.json").write_text(json.dumps(voices, ensure_ascii=False, indent=1))
    for who, v in voices.items():
        print(f"  {who:14} → {v['speaker']:24} ({v['model']}, pace×{v['pace']}, pitch+{v['pitch']})")

    with tempfile.TemporaryDirectory() as t:
        tmp, sil, parts = Path(t), {}, []
        for sc in scenes:
            lines = [e for e in sc["events"] if e["type"] == "line"]
            print(f"scene {sc['scene']}: voicing {len(lines)} lines…")
            for e in sc["events"]:
                if e["type"] == "line":
                    parts += render_line(e["text"], voices[e["speaker"]], e["emotion"])
                    parts.append(silence(LINE_GAP_MS, tmp, sil))
                elif e["type"] == "pause":
                    parts.append(silence(e["ms"], tmp, sil))
                elif e["type"] == "music" and e.get("action") == "swell":
                    parts.append(silence(min(e.get("ms", 1500), 2500), tmp, sil))
                elif e["type"] in CUE_GAP_MS and e.get("action") in ("once", "sting"):
                    parts.append(silence(CUE_GAP_MS[e["type"]], tmp, sil))
            parts.append(silence(SCENE_GAP_MS, tmp, sil))
        lst = tmp / "list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts))
        out = d / "preview.mp3"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
                        "-i", str(lst), "-ar", str(SAMPLE_RATE), "-ac", "1", "-b:a", "128k",
                        str(out)], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout)
    print(f"\nPreview: {out}  ({dur // 60:.0f}:{dur % 60:02.0f})")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out/test")
