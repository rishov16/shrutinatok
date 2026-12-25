"""Voice audition: one Bengali line per Bulbul voice, plus an HTML page to listen
and confirm genders. Also measures Bengali characters per second.
Cost: about 40 lines x ~90 characters (~₹13). Cached, so re-running is free.

    .venv/bin/python tools/audition.py
"""
import html
import shutil
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama.voice import BN_V4, V3, render_line, voice  # noqa: E402

LINE = "আজ রাতে বড্ড ঝড় উঠেছে। দরজাটা ভালো করে বন্ধ করে দাও, কেউ যেন ভেতরে না আসে।"
OUT = Path(__file__).resolve().parent.parent / "out" / "audition"


def duration(p: Path) -> float:
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    voices = [("bulbul:v4-flash", s, g) for s, g in BN_V4.items()] + \
             [("bulbul:v3", s, g) for s, g in V3.items()]
    rows, secs = [], []
    for model, spk, gender in voices:
        try:
            [clip] = render_line(LINE, voice(model, spk))
        except Exception as e:  # keep going; report failures
            print(f"  ✗ {spk}: {e}")
            continue
        dst = OUT / f"{spk}.wav"
        shutil.copy(clip, dst)
        d = duration(dst)
        secs.append(d)
        rows.append(f"<tr><td>{html.escape(spk)}</td><td>{model}</td><td>{gender}?</td>"
                    f"<td>{d:.1f}s</td><td><audio controls preload=none src='{dst.name}'></audio></td></tr>")
        print(f"  ✓ {spk:26} {model:16} {d:4.1f}s")
    if secs:
        cps = len(LINE) * len(secs) / sum(secs)
        print(f"\nBengali speech rate: {cps:.1f} characters/second "
              f"(set CHARS_PER_SECOND in drama/directions.py)")
    (OUT / "index.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Voice audition</title>"
        "<style>body{font:15px system-ui;margin:2rem}td{padding:4px 12px}</style>"
        f"<h2>Voice audition</h2><p>{html.escape(LINE)}</p>"
        "<table><tr><th>voice</th><th>model</th><th>guessed gender</th><th>length</th><th></th></tr>"
        + "".join(rows) + "</table>", encoding="utf-8")
    print(f"Listen: open {OUT / 'index.html'}")


if __name__ == "__main__":
    main()
