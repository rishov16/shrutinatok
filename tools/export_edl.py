"""Export a drama folder as an edit decision list for Remotion (video/public/edl.json + clips).
Uses cached voices only; stops if any line would need new (paid) speech.

    .venv/bin/python tools/export_edl.py out/gemini_scene1
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama.edl import export  # noqa: E402
from drama.voice import uncached_chars  # noqa: E402

VIDEO_PUBLIC = Path(__file__).resolve().parent.parent / "video" / "public"


def main(folder: str) -> None:
    d = Path(folder)
    bible, scenes, voices = (json.loads((d / f).read_text()) for f in ("bible.json", "scenes.json", "cast.json"))
    missing = sum(uncached_chars(e["text"], voices.get(e["speaker"], voices["narrator"]), e["emotion"], e.get("perf"))
                  for sc in scenes for e in sc["events"] if e["type"] == "line")
    if missing:
        raise SystemExit(f"{missing} characters are not voiced yet; render the drama first (that step costs credits).")
    edl = export(bible, scenes, voices, VIDEO_PUBLIC)
    print(f"EDL: {len(edl['voices'])} voice clips, {len(edl['sfx'])} sounds, {len(edl['loops'])} loops, "
          f"{len(edl['music'])} music cues, {edl['duration']:.1f}s → {VIDEO_PUBLIC / 'edl.json'}")


if __name__ == "__main__":
    main(sys.argv[1])
