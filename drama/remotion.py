"""Remotion as the default editor.

After the voices exist, the drama is exported as an edit decision list (drama/edl.py) and
Remotion assembles and mixes it (video/src/Edit.tsx): every clip on the timeline, music ducking
under speech, fades, swells and loops as code. The result is mastered to -16 LUFS and gets one
chapter marker per scene. drama/mix.py falls back to the Python mixer when Remotion isn't installed.
"""
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from .client import ROOT
from .edl import export

VIDEO = ROOT / "video"
PUBLIC = VIDEO / "public"


def available() -> bool:
    return shutil.which("npx") is not None and (VIDEO / "node_modules" / "remotion").exists()


def render(bible: dict, scenes: list, voices: dict, out: Path, on_progress=None) -> dict:
    """Voices (cached ones are free), edit list, Remotion mix, mastering, chapters → out (MP3)."""
    out = Path(out)
    job = hashlib.sha256(str(out.resolve()).encode()).hexdigest()[:10]
    sub = f"jobs/{job}"
    edl_path = PUBLIC / sub / "edl.json"
    edl = export(bible, scenes, voices, PUBLIC, on_progress=on_progress, sub=sub, json_path=False)
    edl_path.write_text(json.dumps(edl, ensure_ascii=False), encoding="utf-8")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            props, raw, meta = Path(tmp) / "props.json", Path(tmp) / "raw.mp3", Path(tmp) / "meta.txt"
            props.write_text(json.dumps({"edlPath": f"{sub}/edl.json"}))
            r = subprocess.run(["npx", "remotion", "render", "src/index.ts", "Edit", str(raw), "--codec=mp3",
                                f"--props={props}", "--log=error"], cwd=VIDEO, capture_output=True, text=True)
            if r.returncode != 0 or not raw.exists():
                raise RuntimeError(f"Remotion render failed: {(r.stderr or r.stdout)[-500:]}")
            dur = edl["duration"]
            lines = [";FFMETADATA1", f"title={bible.get('title', 'Shruti Natok')}"]
            starts = [c["t"] for c in edl["chapters"]] + [dur]
            for c, end in zip(edl["chapters"], starts[1:]):
                lines += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(c['t'] * 1000)}", f"END={int(end * 1000)}",
                          f"title={c['title']}"]
            meta.write_text("\n".join(lines) + "\n", encoding="utf-8")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-i", str(meta), "-map_metadata", "1",
                            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-b:a", "192k",
                            "-id3v2_version", "3", str(out)], check=True)
    finally:
        shutil.rmtree(PUBLIC / sub, ignore_errors=True)   # the clips are only needed while Remotion renders
    chapters = [(c["t"], c["title"]) for c in edl["chapters"]]
    events = [{"t": v["start"], "line": v["speaker"], "dur": v["dur"], "text": v.get("text"), "pos": v.get("pos")}
              for v in edl["voices"] if v.get("text")]
    out.with_suffix(".timeline.json").write_text(
        json.dumps({"duration": round(edl["duration"], 1), "chapters": chapters, "events": events, "editor": "remotion"},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    return {"duration": edl["duration"], "chapters": chapters, "editor": "remotion"}
