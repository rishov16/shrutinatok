"""Export an edit decision list (EDL) so Remotion can be the editor and mixer.

Python prepares the material: every voiced line already placed in its space (room echo,
offstage muffling), breaths, one-shot sounds and stings with their levels, and the normalised
music and ambience files. Remotion assembles it: each clip on the timeline at its start time,
and all volume automation (music ducking under speech, fades, swells, loops) as code.
"""
import json
import shutil
from pathlib import Path

import numpy as np

from . import dsp
from .mix import DUCK_LOOPS, DUCK_MUSIC, asset, build_timeline

FPS = 30


def _wav(path: Path, x: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        dsp.save_wav(path, x)


def export(bible: dict, scenes: list, voices: dict, public: Path, on_progress=None, sub: str = "edl",
           json_path: Path | None = None) -> dict:
    """Write clips into <public>/<sub>/ and return the EDL (saved to json_path, default <public>/edl.json)."""
    tl = build_timeline(bible, scenes, voices, on_progress)
    edl_dir = public / sub
    if edl_dir.exists():
        shutil.rmtree(edl_dir)
    names = {"narrator": "কথক"} | {c["id"]: c["name"] for c in bible["characters"]}
    lines = [e for e in tl.log if "line" in e]
    out = {"fps": FPS, "duration": round(tl.end(), 3), "title": bible.get("title", ""),
           "author": bible.get("author", ""), "duck": {"music": DUCK_MUSIC, "loops": DUCK_LOOPS},
           "chapters": [{"t": round(t, 3), "title": name} for t, name in tl.chapters],
           "speech": [[round(a, 3), round(b, 3)] for a, b in tl.speech],
           "voices": [], "sfx": [], "loops": [], "music": [], "roomtone": []}
    li = 0
    for i, (start, x, label) in enumerate(tl.voices):
        src = f"{sub}/voice_{i:03d}.wav"
        _wav(public / src, x)
        item = {"src": src, "start": round(start, 3), "dur": round(len(x) / dsp.SR, 3), "label": label}
        if label in names and li < len(lines) and abs(lines[li]["t"] - start) < 0.01:
            item |= {"speaker": label, "name": names[label], "text": lines[li]["text"],
                     "emotion": lines[li]["emotion"], "pos": lines[li]["pos"], "phrase": lines[li].get("phrase", 0)}
            li += 1
        out["voices"].append(item)
    for i, (start, x, name) in enumerate(tl.sfx):
        src = f"{sub}/sfx_{i:03d}_{name}.wav"
        _wav(public / src, x)           # level already applied
        out["sfx"].append({"src": src, "start": round(start, 3), "dur": round(len(x) / dsp.SR, 3), "label": name})
    # music and ambience are pre-looped (with crossfades) to their exact length; Remotion does all volume
    for i, l in enumerate(tl.loops):
        dur = l["end"] + l["fade"] - l["start"]
        src = f"{sub}/loop_{i:02d}_{l['name']}.wav"
        _wav(public / src, dsp.loop_to(asset("sfx", l["name"]), dur))
        out["loops"].append({"src": src, "label": l["name"], "start": round(l["start"], 3),
                             "end": round(l["end"], 3), "fade": l["fade"], "gain": l["gain"], "dur": round(dur, 3)})
    for i, m in enumerate(tl.music):
        a = asset("music", m["track"])
        if a is None:
            continue
        dur = m["end"] + m["fade_out"] - m["start"]
        src = f"{sub}/music_{i:02d}_{m['track']}.wav"
        _wav(public / src, dsp.loop_to(a, dur))
        out["music"].append({"src": src, "label": m["track"], "start": round(m["start"], 3),
                             "end": round(m["end"], 3), "fadeIn": m["fade_in"], "fadeOut": m["fade_out"],
                             "dur": round(dur, 3),
                             "changes": [[round(t, 3), lvl, ramp] for t, lvl, ramp in m["changes"]]})
    for i, (a, b) in enumerate(tl.roomtone):
        dur = b - a
        tone = np.stack([dsp.lowpass(dsp.noise(dur, "brown"), 350) for _ in range(2)], axis=1)
        src = f"{sub}/roomtone_{i}.wav"
        _wav(public / src, dsp.fade(dsp.rms_normalize(tone, -52), 1.0, 1.0))
        out["roomtone"].append({"src": src, "start": round(a, 3), "dur": round(dur, 3)})
    if json_path is not False:
        (json_path or public / "edl.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out
