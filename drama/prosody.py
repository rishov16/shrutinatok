"""Measured expressiveness: the final check's acting test, in code.

Each line of a section is also performed by expressive storytellers in languages close to Bengali
(Hindi and Odia, Sarvam Bulbul v4). Every clip, reference and Bengali, is measured the same way:

  range   pitch range within the line, in semitones (10th to 90th percentile): how much the voice moves
  level   the line's median pitch, in semitones: raised or lowered
  end     pitch movement over the last 300 ms, in semitones: a question rises, a line falls away
  loud    loudness, in dB
  dyn     loudness variation within the line, in dB
  rate    syllables (aksharas) per second

Raw values cannot be compared across languages or voices, so each line is described relative to its own
speaker in the section, as z-scores ("this line is 1.6 deviations more animated than this storyteller
usually is"). The references' z-scores, averaged across languages, are the target shape; the Bengali
line's z-scores, relative to its own character, are compared with it. A line whose gap is large is given
new settings computed from the gap (pace for rate, loudness for loudness, expressiveness for range),
re-voiced and re-measured; a line that still falls short goes to the narrator.
"""
import re
from pathlib import Path

import numpy as np

from . import dsp

FEATURES = ("range", "level", "end", "loud", "dyn", "rate")
FLAT, OVER = 0.8, 1.2       # a gap (in deviations) beyond which a line is flat, or overdone
MIN_STD = {"range": 1.0, "level": 1.0, "end": 1.0, "loud": 1.5, "dyn": 1.5, "rate": 0.4}

# aksharas: Brahmic letters (Bengali, Devanagari, Odia) not followed by a virama
_LETTER = re.compile(r"[\u0985-\u09B9\u0905-\u0939\u0B05-\u0B39](?![\u09CD\u094D\u0B4D])")


def syllables(text: str) -> int:
    return max(1, len(_LETTER.findall(text)))


def _f0(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Pitch track (Hz) and frame loudness (dB), 10 ms hop; unvoiced frames are NaN."""
    sr = dsp.SR
    frame, hop, lo, hi = int(0.04 * sr), int(0.01 * sr), int(sr / 400), int(sr / 70)
    n = max(0, (len(x) - frame) // hop)
    f0, db = np.full(n, np.nan), np.full(n, -90.0)
    rms_all = float(np.sqrt(np.mean(x ** 2))) or 1e-9
    win = np.hanning(frame)
    for i in range(n):
        w = x[i * hop:i * hop + frame]
        r = float(np.sqrt(np.mean(w ** 2)))
        db[i] = 20 * np.log10(r + 1e-9)
        if r < 0.3 * rms_all:
            continue
        w = w * win
        ac = np.fft.irfft(np.abs(np.fft.rfft(w, 2 * frame)) ** 2)[:frame]
        if ac[0] <= 0:
            continue
        ac = ac / ac[0]
        lag = lo + int(np.argmax(ac[lo:hi]))
        if ac[lag] > 0.45:
            f0[i] = sr / lag
    return f0, db


def features(clips: list[Path], text: str) -> dict:
    """The six measures of one line (its clips joined)."""
    x = np.concatenate([dsp.load(p).mean(axis=1) for p in clips])
    f0, db = _f0(x)
    voiced = ~np.isnan(f0)
    st = 12 * np.log2(f0[voiced] / 100.0) if voiced.any() else np.array([0.0])
    loud_frames = db[db > db.max() - 40] if len(db) else np.array([-90.0])
    tail = st[-30:] if len(st) > 40 else st
    head = st[-60:-30] if len(st) > 60 else st[: max(1, len(st) // 2)]
    speech_s = max(0.3, float((db > db.max() - 35).sum()) * 0.01) if len(db) else 0.3
    return {"range": float(np.percentile(st, 90) - np.percentile(st, 10)) if len(st) > 5 else 0.0,
            "level": float(np.median(st)),
            "end": float(np.median(tail) - np.median(head)) if len(st) > 10 else 0.0,
            "loud": float(np.mean(loud_frames)),
            "dyn": float(np.percentile(loud_frames, 90) - np.percentile(loud_frames, 10)) if len(loud_frames) > 5 else 0.0,
            "rate": syllables(text) / speech_s}


def zscores(rows: list[dict], key: str = "speaker") -> list[dict]:
    """Each line's features relative to its own speaker's lines in the section."""
    out = []
    by = {}
    for r in rows:
        by.setdefault(r[key], []).append(r["f"])
    stats = {s: {f: (float(np.mean([v[f] for v in fs])), max(MIN_STD[f], float(np.std([v[f] for v in fs]))))
                 for f in FEATURES} for s, fs in by.items()}
    for r in rows:
        m = stats[r[key]]
        out.append({f: (r["f"][f] - m[f][0]) / m[f][1] for f in FEATURES})
    return out


def compare(bengali: list[dict], references: dict[str, list[dict]]) -> list[dict]:
    """bengali: [{"line", "speaker", "f"}]; references: language → [{"line", "f"}] (one storyteller each).
    Returns, per line: the target shape (references averaged), the Bengali shape, the gaps and a verdict."""
    bz = zscores(bengali)
    rz = {lang: dict(zip([r["line"] for r in rows], zscores([dict(r, speaker="ref") for r in rows])))
          for lang, rows in references.items()}
    report = []
    for b, z in zip(bengali, bz):
        targets = [rz[lang][b["line"]] for lang in rz if b["line"] in rz[lang]]
        if not targets:
            continue
        target = {f: float(np.mean([t[f] for t in targets])) for f in FEATURES}
        gap = {f: target[f] - z[f] for f in FEATURES}
        energy = (gap["range"] + gap["loud"] + gap["dyn"]) / 3      # how much livelier the reference is
        verdict = "flat" if energy > FLAT else "overdone" if energy < -OVER else "fits"
        report.append({"line": b["line"], "speaker": b["speaker"], "target": target, "bengali": z, "gap": gap,
                       "energy_gap": round(energy, 2), "verdict": verdict, "f": b["f"]})
    return report


def settings_for(row: dict, perf: dict, stats: dict) -> dict:
    """New Bulbul settings that move a line towards its target shape.
    stats: the Bengali speaker's {feature: (mean, std)}."""
    g = row["gap"]
    new = dict(perf)
    rate_now = row["f"]["rate"]
    rate_want = rate_now + g["rate"] * stats["rate"][1]
    new["pace"] = round(min(1.25, max(0.75, perf.get("pace", 1.0) * rate_want / max(0.5, rate_now))), 2)
    db_change = g["loud"] * stats["loud"][1]
    new["loudness"] = round(min(1.8, max(0.5, perf.get("loudness", 1.0) * 10 ** (db_change / 20))), 2)
    new["temperature"] = round(min(1.0, max(0.3, perf.get("temperature", 0.7) + 0.08 * (g["range"] + g["dyn"]) / 2)), 2)
    return new


def speaker_stats(rows: list[dict]) -> dict:
    by = {}
    for r in rows:
        by.setdefault(r["speaker"], []).append(r["f"])
    return {s: {f: (float(np.mean([v[f] for v in fs])), max(MIN_STD[f], float(np.std([v[f] for v in fs]))))
                for f in FEATURES} for s, fs in by.items()}


def speaker_ratios(bengali: list[dict], references: dict[str, list[dict]]) -> dict:
    """How animated each Bengali voice is overall, compared with how the references perform that
    character: (voice's range / section's range) ÷ (reference's range for those lines / reference's
    range). Below about 0.8 the whole voice is flatter than the part needs."""
    spk = {b["line"]: b["speaker"] for b in bengali}
    out = {}
    for f in ("range", "dyn"):
        b_all = np.mean([b["f"][f] for b in bengali]) or 1e-9
        for s in {b["speaker"] for b in bengali}:
            b_s = np.mean([b["f"][f] for b in bengali if b["speaker"] == s])
            ratios = []
            for rows in references.values():
                r_all = np.mean([r["f"][f] for r in rows]) or 1e-9
                r_s = [r["f"][f] for r in rows if spk.get(r["line"]) == s]
                if r_s:
                    ratios.append((b_s / b_all) / (np.mean(r_s) / r_all))
            if ratios:
                out.setdefault(s, {})[f] = round(float(np.mean(ratios)), 2)
    return out


def line_z(f: dict, stats: dict) -> dict:
    return {k: (f[k] - stats[k][0]) / stats[k][1] for k in FEATURES}
