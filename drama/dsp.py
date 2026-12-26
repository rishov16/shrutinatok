"""Small audio toolkit on numpy + ffmpeg. Audio is float32, shape (n, 2), 44.1 kHz."""
import subprocess
from pathlib import Path

import numpy as np

SR = 44100
rng = np.random.default_rng(7)


# ---------- I/O ----------
def load(path: str | Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "f32le",
                          "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def save_wav(path: str | Path, x: np.ndarray) -> None:
    x = np.clip(stereo(x), -1, 1)
    pcm = (x * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2",
                    "-i", "-", str(path)], input=pcm, check=True)


# ---------- basics ----------
def secs(n: float) -> int:
    return int(round(n * SR))


def t_axis(dur: float) -> np.ndarray:
    return np.arange(secs(dur)) / SR


def stereo(x: np.ndarray, pan: float = 0.0) -> np.ndarray:
    """Mono -> stereo with constant-power pan (-1 left .. 1 right); stereo passes through."""
    if x.ndim == 2:
        return x
    a = (pan + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], axis=1) * np.sqrt(2)


def normalize(x: np.ndarray, peak: float = 0.9) -> np.ndarray:
    m = np.max(np.abs(x)) or 1.0
    return x * (peak / m)


def rms_normalize(x: np.ndarray, target_db: float = -20.0) -> np.ndarray:
    rms = np.sqrt(np.mean(x ** 2)) or 1e-9
    return x * (10 ** (target_db / 20) / rms)


def fade(x: np.ndarray, fin: float = 0.0, fout: float = 0.0) -> np.ndarray:
    x = x.copy()
    n = len(x)
    if fin > 0:
        k = min(n, secs(fin))
        ramp = np.linspace(0, 1, k) ** 2
        x[:k] *= ramp[:, None] if x.ndim == 2 else ramp
    if fout > 0:
        k = min(n, secs(fout))
        ramp = np.linspace(1, 0, k) ** 2
        x[n - k:] *= ramp[:, None] if x.ndim == 2 else ramp
    return x


def env_exp(dur: float, decay: float, attack: float = 0.005) -> np.ndarray:
    t = t_axis(dur)
    e = np.exp(-t / decay)
    a = secs(attack)
    if a:
        e[:a] *= np.linspace(0, 1, a)
    return e


# ---------- noise and filters ----------
def noise(dur: float, color: str = "white") -> np.ndarray:
    n = secs(dur)
    w = rng.standard_normal(n)
    if color == "white":
        return w / np.max(np.abs(w))
    spec = np.fft.rfft(w)
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = f[1]
    spec /= f ** (0.5 if color == "pink" else 1.0)
    out = np.fft.irfft(spec, n)
    return out / np.max(np.abs(out))


def bandpass(x: np.ndarray, lo: float = 0, hi: float = SR / 2, soft: float = 0.25) -> np.ndarray:
    """Smooth FFT band filter (works on mono or stereo)."""
    if x.ndim == 2:
        return np.stack([bandpass(x[:, i], lo, hi, soft) for i in range(2)], axis=1)
    n = len(x)
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    if lo > 0:
        g *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** (4 / soft / 4))
    if hi < SR / 2:
        g *= 1 / (1 + (f / hi) ** (4 / soft / 4))
    return np.fft.irfft(spec * g, n)


def lowpass(x, hi):
    return bandpass(x, 0, hi)


def highpass(x, lo):
    return bandpass(x, lo, SR / 2)


def lfo(dur: float, rate: float, depth: float = 1.0, phase: float = 0.0) -> np.ndarray:
    return 1 - depth * (0.5 + 0.5 * np.sin(2 * np.pi * rate * t_axis(dur) + phase))


def smooth_random(dur: float, rate: float) -> np.ndarray:
    """Slow random wobble in 0..1."""
    k = max(2, int(dur * rate) + 2)
    pts = rng.random(k)
    return np.interp(np.linspace(0, k - 1, secs(dur)), np.arange(k), pts)


# ---------- reverb ----------
def _fftconv(x: np.ndarray, h: np.ndarray) -> np.ndarray:
    n = len(x) + len(h) - 1
    size = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(h, size), size)[:n]


def reverb(x: np.ndarray, seconds: float = 2.0, wet: float = 0.3, damp: float = 6000) -> np.ndarray:
    x = stereo(x)
    out = np.zeros((len(x) + secs(seconds), 2))
    for ch in range(2):
        ir = noise(seconds) * np.exp(-t_axis(seconds) * (6.9 / seconds))
        ir = lowpass(ir, damp)
        ir /= np.sqrt(np.sum(ir ** 2))
        conv = _fftconv(x[:, ch], ir)[: len(out)]
        out[: len(conv), ch] = conv * wet
    out[: len(x)] += x * (1 - wet * 0.5)
    return out


# ---------- tones ----------
def midi(n: float) -> float:
    return 440.0 * 2 ** ((n - 69) / 12)


def tone(freq: float, dur: float, harmonics=(1.0,), vibrato: float = 0.0, vib_rate: float = 5.0,
         detune: float = 0.0) -> np.ndarray:
    t = t_axis(dur)
    f = freq * (1 + detune) * (1 + vibrato * np.sin(2 * np.pi * vib_rate * t))
    phase = 2 * np.pi * np.cumsum(f) / SR
    return sum(a * np.sin(k * phase) for k, a in enumerate(harmonics, start=1))


def pad(freqs, dur: float, attack: float = 2.0, release: float = 2.0, bright: int = 4) -> np.ndarray:
    """Warm detuned pad (stereo)."""
    harm = tuple(1 / k for k in range(1, bright + 1))
    out = np.zeros((secs(dur), 2))
    for i, f in enumerate(freqs):
        for d, pan in ((-0.004, -0.6), (0.004, 0.6)):
            out += stereo(tone(f, dur, harm, vibrato=0.002, vib_rate=0.3 + 0.1 * i, detune=d), pan)
    return fade(normalize(out, 0.5), attack, release)


def pluck(freq: float, dur: float = 1.5, bright: float = 0.5) -> np.ndarray:
    """Karplus-Strong plucked string (sitar/sarod-ish)."""
    n, p = secs(dur), max(2, int(SR / freq))
    buf = rng.uniform(-1, 1, p)
    buf = lowpass(buf, 2000 + 8000 * bright) if p > 64 else buf
    out = np.empty(n)
    decay = 0.996
    for i in range(0, n, p):  # vectorized per period
        k = min(p, n - i)
        out[i:i + k] = buf[:k]
        buf = decay * 0.5 * (buf + np.roll(buf, -1))
    return out * env_exp(dur, dur / 2.5, 0.002)


def place(bus: np.ndarray, x: np.ndarray, at: float, gain: float = 1.0) -> None:
    """Add x into bus at time `at` (seconds), growing nothing: clips at the end."""
    i = secs(at)
    if i >= len(bus):
        return
    x = stereo(x)
    k = min(len(x), len(bus) - i)
    bus[i:i + k] += x[:k] * gain


def loop_to(x: np.ndarray, dur: float, xfade: float = 1.5) -> np.ndarray:
    """Repeat x with crossfades until it lasts `dur` seconds."""
    x = stereo(x)
    n, xf = secs(dur), secs(xfade)
    if len(x) >= n:
        return x[:n].copy()
    xf = min(xf, len(x) // 3)
    out = np.zeros((n + len(x), 2))
    pos, ramp_in = 0, np.linspace(0, 1, xf)[:, None]
    seg = x.copy()
    seg[:xf] *= ramp_in
    seg[-xf:] *= ramp_in[::-1]
    while pos < n:
        out[pos:pos + len(seg)] += seg
        pos += len(seg) - xf
    return out[:n]


def trim_edges(x: np.ndarray, start: bool = True, end: bool = True, floor_db: float = -42, keep: float = 0.03) -> np.ndarray:
    """Cut the silence a TTS clip carries at its start and/or end (keeping a few ms), so phrases of one
    line join like one breath."""
    mono = np.abs(x).max(axis=1) if x.ndim == 2 else np.abs(x)
    peak = float(mono.max()) or 1.0
    loud = np.nonzero(mono > peak * 10 ** (floor_db / 20))[0]
    if not len(loud):
        return x
    pad = int(keep * SR)
    a = max(0, loud[0] - pad) if start else 0
    b = min(len(x), loud[-1] + pad) if end else len(x)
    return x[a:b]
