"""Build the voice catalogue the director casts from: assets/voice_catalog.json.

For every Bengali-capable Bulbul voice it records:
  - what Sarvam's docs say about it (recommended for Bengali, style hints, warnings)
  - measured from its audition sample: median pitch (Hz), expressiveness (pitch spread
    in semitones), speaking pace (characters/second)
  - Bengali clarity: Saaras speech-to-text transcribes the sample; clarity is 1 minus the
    character error rate against the line it read
Uses the audition samples (tools/audition.py). Cost: ~4 minutes of Saaras (~₹2), once.

    .venv/bin/python tools/profile_voices.py
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama import credits  # noqa: E402
from drama.client import get_client  # noqa: E402
from drama.dsp import SR, load  # noqa: E402
from drama.voice import BN_V4, V3  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audition import LINE, OUT as AUDITION  # noqa: E402

CATALOG = Path(__file__).resolve().parent.parent / "assets" / "voice_catalog.json"

# From docs.sarvam.ai (voices, Bulbul v4 Flash and v3 best practices), read 2026-12-25.
DOC_NOTES = {
    "bimal_bn_suspense": "Native Bengali persona, suspense style. One of only 3 Bengali v4 personas.",
    "arnab_bn_conversation": "Native Bengali persona, conversational style.",
    "roopa_bn_conversational": "Native Bengali persona, conversational style.",
    "rehan": "Sarvam's recommended male v3 voice for Bengali. v4 style: social.",
    "roopa": "Sarvam's recommended female v3 voice for Bengali. v4 style: narration.",
    "suhani": "Sarvam's recommended female v3 voice for Bengali. v4 style: social.",
    "shubh": "One of Sarvam's two top-rated v3 voices across languages, Bengali included. v4 styles: ads, customer care.",
    "ishita": "One of Sarvam's two top-rated v3 voices across languages, Bengali included. v4 styles: customer care, edtech.",
    "varun": "Deep, dramatic character voice for suspense or villains. Not a neutral voice.",
    "advait": "v4 style: character voice.",
    "ratan": "v4 styles: late-night, documentary, expressive customer care.",
    "anand": "v4 styles: news, documentary.",
    "tanya": "v4 style: narration.",
    "neha": "v4 styles: customer care, late-night, narration.",
    "mani": "v4 styles: conversational, devotional.",
    "tarun": "v4 styles: conversational, sales, narration.",
    "kavitha": "v4 styles: narration, conversation.",
    "gokul": "v4 style: narration.", "vijay": "v4 style: narration.", "soham": "v4 style: narration.",
    "dev": "v4 styles: recovery, conversational.", "sunny": "v4 styles: social, ads, reels.",
    "shruti": "v4 style: edtech.", "priya": "v4 style: recovery.", "rohan": "v4 style: recovery.",
    "aditya": "v4 styles: conversational, sales.", "shreya": "v4 styles: conversational, news.",
    "simran": "v4 styles: customer care, sales.", "ritu": "v4 styles: customer care, sales, warm.",
    "pooja": "v4 style: conversational.",
}


def pitch_track(x: np.ndarray) -> np.ndarray:
    """Autocorrelation F0 per 40 ms frame (voiced frames only), in Hz."""
    mono = x.mean(axis=1)
    frame, hop = int(0.04 * SR), int(0.01 * SR)
    lo, hi = int(SR / 400), int(SR / 70)
    f0 = []
    rms_all = np.sqrt(np.mean(mono ** 2))
    for i in range(0, len(mono) - frame, hop):
        w = mono[i:i + frame] * np.hanning(frame)
        if np.sqrt(np.mean(w ** 2)) < 0.3 * rms_all:
            continue
        ac = np.fft.irfft(np.abs(np.fft.rfft(w, 2 * frame)) ** 2)[:frame]
        if ac[0] <= 0:
            continue
        ac /= ac[0]
        lag = lo + int(np.argmax(ac[lo:hi]))
        if ac[lag] > 0.45:
            f0.append(SR / lag)
    return np.array(f0)


def cer(ref: str, hyp: str) -> float:
    norm = lambda s: re.sub(r"[\s।,!?.\-–—'\"]", "", s)
    a, b = norm(ref), norm(hyp)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1] / max(1, len(a))


def main() -> None:
    old = json.loads(CATALOG.read_text()) if CATALOG.exists() else {}
    client = get_client()
    catalog = {}
    voices = [("bulbul:v4-flash", s, g) for s, g in BN_V4.items()] + [("bulbul:v3", s, g) for s, g in V3.items()]
    for model, spk, gender_guess in voices:
        wav = AUDITION / f"{spk}.wav"
        if not wav.exists():
            print(f"  – {spk}: no audition sample, skipped")
            continue
        x = load(wav)
        dur = len(x) / SR
        f0 = pitch_track(x)
        med = float(np.median(f0)) if len(f0) else 0.0
        spread = float(12 * np.log2(np.percentile(f0, 90) / np.percentile(f0, 10))) if len(f0) > 10 else 0.0
        entry = old.get(spk, {})
        if "transcript" not in entry:
            with open(wav, "rb") as f:
                r = client.speech_to_text.transcribe(file=f, model="saaras:v4", mode="transcribe",
                                                     language_code="bn-IN")
            credits.log_stt(dur, f"voice profile {spk}")
            entry["transcript"] = r.transcript
        gender = "female" if med >= 165 else "male"
        catalog[spk] = {
            "model": model,
            "gender": gender,
            "gender_by_name": gender_guess,
            "pitch_hz": round(med),
            "expressiveness_semitones": round(spread, 1),
            "pace_chars_per_sec": round(len(LINE) / dur, 1),
            "bengali_clarity": round(max(0.0, 1 - cer(LINE, entry["transcript"])), 2),
            "transcript": entry["transcript"],
            "sarvam_notes": DOC_NOTES.get(spk, ""),
        }
        c = catalog[spk]
        print(f"  {spk:26} {gender:6} {c['pitch_hz']:4}Hz  expr {c['expressiveness_semitones']:4}st  "
              f"pace {c['pace_chars_per_sec']:4}  clarity {c['bengali_clarity']:.2f}"
              + ("   (gender differs from name guess)" if gender != gender_guess else ""))
    CATALOG.parent.mkdir(parents=True, exist_ok=True)
    CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=1))
    print(f"\n{len(catalog)} voices → {CATALOG}\n{credits.line()}")


if __name__ == "__main__":
    main()
