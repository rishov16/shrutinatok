"""Step 7: perform the cue sheet. Voices, music, ambience loops and one-shot SFX are
placed on a timeline; music ducks under speech automatically; the result is
loudness-normalized and exported as MP3 with one chapter per scene."""
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from . import dsp
from .client import ROOT
from .dsp import SR, secs
from .voice import render_line

# First match wins: your own files, then Freesound downloads, then the synthesized pack.
ASSET_DIRS = [ROOT / "assets" / "custom", ROOT / "assets" / "freesound", ROOT / "assets" / "synth"]
EXTS = (".wav", ".mp3", ".ogg", ".flac")

MUSIC_LEVEL = {"bed": 0.30, "low": 0.40, "mid": 0.60, "full": 0.85}
SFX_LEVEL = {"bed": 0.25, "low": 0.35, "mid": 0.6, "full": 0.9}
LOOP_LEVEL = {"bed": 0.12, "low": 0.18, "mid": 0.30, "full": 0.42}
DUCK_MUSIC, DUCK_LOOPS = 0.30, 0.6     # gain under speech
LINE_GAP, SCENE_GAP, INTRO_HOLD = 0.35, 1.8, 4.0
EMOTION_GAIN = {"whisper": 0.55, "hushed": 0.75, "distant": 0.7, "shout": 1.15, "angry": 1.05}
GHOST_WORDS = ("ghost", "spirit", "bhoot", "voice", "shadow")
PANS = [-0.25, 0.25, -0.15, 0.15, -0.35, 0.35]

_assets: dict[tuple, np.ndarray] = {}


def find_asset(category: str, name: str) -> Path | None:
    for base in ASSET_DIRS:
        for ext in EXTS:
            p = base / category / f"{name}{ext}"
            if p.exists():
                return p
    return None


def asset(category: str, name: str) -> np.ndarray | None:
    key = (category, name)
    if key not in _assets:
        p = find_asset(category, name)
        if p is None:
            _assets[key] = None
        else:
            x = dsp.load(p)
            is_bed = category == "music" or name in LOOP_NAMES
            if is_bed:
                _assets[key] = dsp.rms_normalize(x, -20)
            else:  # one-shots: even out by average loudness (a bark and a match strike sit together)
                y = dsp.rms_normalize(x, -22)
                peak = float(np.max(np.abs(y))) or 1.0
                _assets[key] = y * min(1.0, 0.95 / peak)
    return _assets[key]


from .directions import SFX_LOOPS as LOOP_NAMES  # noqa: E402


class Timeline:
    def __init__(self):
        self.voices, self.speech, self.sfx, self.loops, self.music = [], [], [], [], []
        self.chapters, self.log = [], []

    def end(self) -> float:
        ends = [s + len(x) / SR for s, x, _ in self.voices + self.sfx]
        ends += [l["end"] + l["fade"] for l in self.loops if l["end"] is not None]
        ends += [m["end"] + m["fade_out"] for m in self.music if m["end"] is not None]
        return max(ends, default=0) + 1.0


def _voice_clip(paths: list[Path], speaker: str, emotion: str, bible_ids: list[str]) -> np.ndarray:
    x = np.concatenate([dsp.load(p) for p in paths])
    x = dsp.rms_normalize(x, -20) * EMOTION_GAIN.get(emotion, 1.0)
    ghostly = any(w in speaker for w in GHOST_WORDS)
    if emotion == "distant" or ghostly:
        x = dsp.reverb(dsp.lowpass(x, 3800), 2.8 if ghostly else 2.2, 0.5 if ghostly else 0.4)
    elif emotion == "whisper":
        x = dsp.reverb(x, 1.0, 0.2)
    elif emotion == "shout":  # a call across a courtyard: a little room around it
        x = dsp.reverb(x, 1.2, 0.22)
    pan = 0.0 if speaker == "narrator" or speaker not in bible_ids else PANS[bible_ids.index(speaker) % len(PANS)]
    if pan:
        mono = x.mean(axis=1)
        x = dsp.stereo(mono, pan) / np.sqrt(2) * np.sqrt(2)
    return x


def build_timeline(bible: dict, scenes: list[dict], voices: dict, on_progress=None) -> Timeline:
    tl, t = Timeline(), 0.0
    ids = [c["id"] for c in bible["characters"]]
    total = sum(1 for sc in scenes for e in sc["events"] if e["type"] == "line")
    done = 0
    for sc in scenes:
        tl.chapters.append((t, f"দৃশ্য {sc['scene']}: " + next(
            (s["title"] for s in bible["scenes"] if s["n"] == sc["scene"]), "")))
        current = None
        running: dict[str, dict] = {}
        spoken_yet = False
        for e in sc["events"]:
            typ, action = e["type"], e.get("action")
            if typ == "line":
                v = voices.get(e["speaker"], voices["narrator"])
                t += e.get("pause_before", 0) / 1000
                clip = _voice_clip(render_line(e["text"], v, e["emotion"], e.get("perf")),
                                   e["speaker"], e["emotion"], ids)
                tl.voices.append((t, clip, e["speaker"]))
                dur = len(clip) / SR
                tl.speech.append((t, t + dur))
                tl.log.append({"t": round(t, 2), "line": e["speaker"], "dur": round(dur, 2)})
                t += dur + LINE_GAP
                spoken_yet = True
                done += 1
                if on_progress:
                    on_progress(done, total)
            elif typ == "pause":
                t += e.get("ms", 1000) / 1000
            elif typ == "sfx" and action == "once":
                x = asset("sfx", e["name"])
                if x is not None:
                    tl.sfx.append((t, x * SFX_LEVEL.get(e.get("level", "mid"), 0.6), e["name"]))
                    tl.log.append({"t": round(t, 2), "sfx": e["name"]})
                    t += min(0.6 * len(x) / SR, 1.0)
            elif typ == "sfx" and action == "loop":
                if asset("sfx", e["name"]) is not None:
                    running[e["name"]] = {"name": e["name"], "start": t, "end": None, "fade": 0,
                                          "gain": LOOP_LEVEL.get(e.get("level", "low"), 0.18)}
                    tl.loops.append(running[e["name"]])
                    if not spoken_yet:
                        t += 1.2
            elif typ == "sfx" and action == "stop":
                if e["name"] in running:
                    running.pop(e["name"]).update(end=t, fade=e.get("ms", 2000) / 1000)
            elif typ == "music":
                ms = e.get("ms", 0) / 1000
                if action in ("start", "crossfade"):
                    if current:
                        current.update(end=t, fade_out=ms or 2.0)
                    lvl = MUSIC_LEVEL.get(e.get("level", "bed"), 0.3)
                    current = {"track": e["name"], "start": t, "end": None, "fade_in": ms or 1.5,
                               "fade_out": 0, "level": lvl, "changes": [(t, lvl, 0.01)]}
                    tl.music.append(current)
                    tl.log.append({"t": round(t, 2), "music": f"{action} {e['name']}"})
                    if e["name"] == "intro_theme" and t < 0.5:
                        t += INTRO_HOLD
                    elif not spoken_yet:
                        t += min(ms or 1.5, 2.5)
                    elif action == "crossfade":
                        t += (ms or 2.0) * 0.4
                elif action == "sting":
                    x = asset("stings", e["name"])
                    if x is not None:
                        tl.sfx.append((t, x * 0.8, e["name"]))
                        tl.log.append({"t": round(t, 2), "sting": e["name"]})
                        t += 0.7
                elif current and action == "swell":
                    ms = ms or 2.0
                    full = MUSIC_LEVEL.get(e.get("level", "full"), 0.85)
                    current["changes"] += [(t, full, 0.6), (t + ms, current["level"], 1.0)]
                    t += ms
                elif current and action == "duck":
                    current["changes"].append((t, MUSIC_LEVEL["bed"] * 0.6, 0.5))
                elif current and action == "unduck":
                    current["changes"].append((t, current["level"], 0.5))
                elif current and action == "fade_out":
                    current.update(end=t, fade_out=ms or 3.0)
                    current = None
                    t += (ms or 3.0) * 0.5
                elif current and action == "stop":
                    current.update(end=t, fade_out=0.05)
                    current = None
        # close anything the scene left open
        for loop in running.values():
            loop.update(end=t, fade=1.5)
        if current:
            current.update(end=t, fade_out=2.5)
        t += SCENE_GAP
    return tl


def _level_curve(changes: list, start: float, n: int) -> np.ndarray:
    """Piecewise-linear gain from (time, level, ramp_seconds) points."""
    times, levels = [0.0], [changes[0][1]]
    for at, lvl, ramp in changes[1:]:
        rel = max(at - start, times[-1])
        times += [rel, rel + ramp]
        levels += [levels[-1], lvl]
    return np.interp(np.arange(n) / SR, times, levels)


def _speech_mask(tl: Timeline, n: int, duck: float) -> np.ndarray:
    rate = 100
    m = np.zeros(n // (SR // rate) + 2)
    for s, e in tl.speech:
        m[int((s - 0.15) * rate):int((e + 0.25) * rate)] = 1
    k = int(0.3 * rate)
    m = np.convolve(m, np.ones(k) / k, mode="same")
    g = 1 - (1 - duck) * np.clip(m, 0, 1)
    return np.interp(np.arange(n) / SR, np.arange(len(g)) / rate, g)


def mixdown(tl: Timeline) -> np.ndarray:
    n = secs(tl.end())
    voices, music, loops, sfx = (np.zeros((n, 2)) for _ in range(4))
    for s, x, _ in tl.voices:
        dsp.place(voices, x, s)
    for s, x, _ in tl.sfx:
        dsp.place(sfx, x, s)
    for l in tl.loops:
        dur = l["end"] + l["fade"] - l["start"]
        x = dsp.fade(dsp.loop_to(asset("sfx", l["name"]), dur), 1.0, l["fade"])
        dsp.place(loops, x * l["gain"], l["start"])
    for m in tl.music:
        src = asset("music", m["track"])
        if src is None:
            continue
        dur = m["end"] + m["fade_out"] - m["start"]
        x = dsp.fade(dsp.loop_to(src, dur), m["fade_in"], m["fade_out"])
        x = x * _level_curve(m["changes"], m["start"], len(x))[:, None]
        dsp.place(music, x, m["start"])
    music *= _speech_mask(tl, n, DUCK_MUSIC)[:, None]
    loops *= _speech_mask(tl, n, DUCK_LOOPS)[:, None]
    return voices + music + loops + sfx


def export_mp3(x: np.ndarray, out: Path, chapters: list, title: str) -> float:
    dur = len(x) / SR
    with tempfile.TemporaryDirectory() as tmp:
        meta = Path(tmp) / "meta.txt"
        lines = [";FFMETADATA1", f"title={title}"]
        starts = [c[0] for c in chapters] + [dur]
        for (s, name), e in zip(chapters, starts[1:]):
            lines += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(s * 1000)}",
                      f"END={int(e * 1000)}", f"title={name}"]
        meta.write_text("\n".join(lines) + "\n", encoding="utf-8")
        peak = np.max(np.abs(x)) or 1
        pcm = (x / max(1.0, peak)).astype("<f4").tobytes()
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2",
                        "-i", "-", "-i", str(meta), "-map_metadata", "1",
                        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(SR),
                        "-b:a", "192k", "-id3v2_version", "3", str(out)], input=pcm, check=True)
    return dur


def render(bible: dict, scenes: list[dict], voices: dict, out: Path, on_progress=None) -> dict:
    tl = build_timeline(bible, scenes, voices, on_progress)
    x = mixdown(tl)
    dur = export_mp3(x, out, tl.chapters, bible.get("title", "Golpo Natok"))
    (out.with_suffix(".timeline.json")).write_text(
        json.dumps({"duration": round(dur, 1), "chapters": tl.chapters, "events": tl.log},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    return {"duration": dur, "chapters": tl.chapters}
