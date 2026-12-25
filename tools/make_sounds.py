"""Synthesize the starter sound pack: every music track, sting and SFX named in
drama/directions.py, written to assets/synth/. License-free (generated here).
The mixer prefers assets/custom/ then assets/freesound/ over these.

    .venv/bin/python tools/make_sounds.py            # make missing files
    .venv/bin/python tools/make_sounds.py --force    # remake everything
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama import directions as d  # noqa: E402
from drama.dsp import (SR, bandpass, env_exp, fade, highpass, lfo, lowpass, midi, noise,  # noqa: E402
                       normalize, pad, place, pluck, reverb, rng, save_wav, secs, smooth_random,
                       stereo, t_axis, tone)

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "synth"

# Scales as semitone offsets
BHAIRAVI = [0, 1, 3, 5, 7, 8, 10]           # dark, devotional
MINOR = [0, 2, 3, 5, 7, 8, 10]
HARM_MINOR = [0, 2, 3, 5, 7, 8, 11]
MAJOR_PENTA = [0, 2, 4, 7, 9]
MAJOR = [0, 2, 4, 5, 7, 9, 11]
D = 50  # D3


def st(gen, *a, **k):
    """Stereo from two independent renders of a noise-based generator."""
    l, r = gen(*a, **k), gen(*a, **k)
    n = min(len(l), len(r))
    return np.stack([l[:n], r[:n]], axis=1)


def bus(dur):
    return np.zeros((secs(dur), 2))


# ---------- instruments ----------
def flute(freq, dur):
    body = tone(freq, dur, (1, 0.35, 0.12, 0.05), vibrato=0.006, vib_rate=5.2)
    breath = bandpass(noise(dur), freq * 1.5, freq * 4) * 0.08
    env = np.minimum(1, t_axis(dur) / 0.08) * np.minimum(1, (dur - t_axis(dur)) / 0.2)
    return (body + breath) * env


def shehnai(freq, dur):
    saw = tone(freq, dur, tuple(1 / k for k in range(1, 12)), vibrato=0.01, vib_rate=6)
    x = bandpass(saw, 500, 4000)
    env = np.minimum(1, t_axis(dur) / 0.05) * np.minimum(1, (dur - t_axis(dur)) / 0.1)
    return x * env


def bell(freq, dur=3.0):
    partials = [(1, 1), (2.0, 0.6), (2.76, 0.4), (5.4, 0.25), (8.9, 0.1)]
    return sum(a * tone(freq * p, dur) * env_exp(dur, dur / (2 + i)) for i, (p, a) in enumerate(partials))


def thump(freq=60, dur=0.35, drop=0.5):
    t = t_axis(dur)
    f = freq * (1 + drop * np.exp(-t * 30))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(dur, dur / 4, 0.002)


def tanpura(dur, root=D - 12):
    out = bus(dur)
    pattern = [root + 7, root + 12, root + 12, root]
    t, i = 0.0, 0
    while t < dur:
        place(out, pluck(midi(pattern[i % 4]), 3.5, 0.9) * 0.5, t)
        t += 1.1
        i += 1
    return reverb(out, 2.5, 0.35)[: secs(dur)]


def melody(dur, scale, root, instrument, beat, seed, rest=0.25, span=(0, 9), gain=0.5, pan=0.0):
    r = np.random.default_rng(seed)
    out = bus(dur)
    deg, t = 4, 0.5
    notes = [root + 12 * (i // len(scale)) + scale[i % len(scale)] for i in range(span[0], span[1] + 1)]
    while t < dur - 1:
        length = beat * r.choice([1, 1, 2, 2, 3, 4])
        if r.random() > rest:
            deg = int(np.clip(deg + r.choice([-2, -1, -1, 0, 1, 1, 2]), 0, len(notes) - 1))
            place(out, stereo(instrument(midi(notes[deg]), min(length * 1.4, 4)) * gain, pan), t)
        t += length
    return out


def chords(dur, progression, root, each, bright=4, gain=1.0):
    out = bus(dur)
    t, i = 0.0, 0
    while t < dur:
        freqs = [midi(root + n) for n in progression[i % len(progression)]]
        place(out, pad(freqs, each + 2, attack=1.5, release=2, bright=bright) * gain, t)
        t += each
        i += 1
    return out


# ---------- music (about 40 s each; the mixer loops them) ----------
def m_intro_theme():
    dur = 40
    x = tanpura(dur) * 0.7
    x += melody(dur, BHAIRAVI, D + 12, lambda f, l: pluck(f, l + 0.8, 0.7), 0.42, 1, rest=0.2, gain=0.6)
    x += chords(dur, [[0, 7, 12]], D - 12, 10, bright=3, gain=0.35)
    return reverb(x, 2.2, 0.25)


def m_suspense():
    dur = 40
    x = chords(dur, [[0, 7], [1, 8]], D - 24, 8, bright=6, gain=0.6)
    for i in range(int(dur / 0.86)):
        place(x, thump(48, 0.4) * 0.7, i * 0.86)
        place(x, thump(44, 0.3) * 0.45, i * 0.86 + 0.25)
    high = stereo(tone(midi(D + 31), dur, (1, 0.3)) + tone(midi(D + 32), dur, (1, 0.3)))
    x += fade(high * 0.06 * lfo(dur, 7, 0.7)[:, None] * smooth_random(dur, 0.15)[:, None], 4, 4)
    return reverb(x, 2.5, 0.3)


def m_eerie():
    dur = 40
    x = chords(dur, [[0, 1, 7], [0, 6, 11]], D + 24, 10, bright=2, gain=0.35)
    x += chords(dur, [[0]], D - 24, 20, bright=3, gain=0.5)
    for _ in range(9):
        place(x, stereo(bell(midi(D + 36 + rng.choice([0, 1, 6, 11])), 4) * 0.12, rng.uniform(-0.8, 0.8)),
              rng.uniform(1, dur - 4))
    x += stereo(highpass(noise(dur, "pink"), 3000) * 0.015 * smooth_random(dur, 0.3))
    return reverb(x, 4, 0.5)


def m_melancholy():
    dur = 40
    x = chords(dur, [[0, 3, 7], [-2, 2, 5], [-5, 0, 3], [-7, -2, 3]], D, 5, bright=3, gain=0.6)
    x += melody(dur, MINOR, D + 12, flute, 0.75, 3, rest=0.35, gain=0.35)
    return reverb(x, 3, 0.35)


def m_romantic():
    dur = 40
    x = chords(dur, [[0, 4, 7], [-3, 0, 4], [-7, -3, 0], [-5, -1, 2]], D, 5, bright=3, gain=0.55)
    x += melody(dur, MAJOR, D + 12, flute, 0.6, 4, rest=0.3, gain=0.35)
    return reverb(x, 2.5, 0.3)


def m_pastoral():
    dur = 40
    x = tanpura(dur) * 0.5
    x += melody(dur, MAJOR_PENTA, D + 12, flute, 0.5, 5, rest=0.3, gain=0.4)
    x += melody(dur, MAJOR_PENTA, D, lambda f, l: pluck(f, 1.2, 0.5), 1.0, 6, rest=0.5, gain=0.25, pan=0.4)
    return reverb(x, 2, 0.25)


def m_tense_chase():
    dur = 40
    x = bus(dur)
    riff = [0, 0, 3, 0, 5, 0, 3, 1]
    beat = 60 / 140 / 2
    for i in range(int(dur / beat)):
        place(x, stereo(pluck(midi(D - 12 + riff[i % 8]), 0.4, 0.6) * 0.5, -0.2), i * beat)
        if i % 4 == 0:
            place(x, thump(55, 0.3) * 0.8, i * beat)
        if i % 8 == 6:
            place(x, highpass(noise(0.12), 2000) * env_exp(0.12, 0.03) * 0.3, i * beat)
    x += chords(dur, [[0, 7], [1, 8], [3, 10], [1, 8]], D - 12, 3.4, bright=5, gain=0.3)
    return reverb(x, 1.5, 0.2)


def m_mystery():
    dur = 40
    x = bus(dur)
    line = [0, 3, 7, 8, 7, 3, 2, -1]
    for i in range(int(dur / 0.66)):
        place(x, stereo(pluck(midi(D - 12 + line[i % 8]), 0.6, 0.4) * 0.5, 0.2), i * 0.66)
    x += chords(dur, [[0, 3, 7], [-1, 2, 8]], D, 5.3, bright=2, gain=0.3)
    for k in range(5):
        place(x, stereo(bell(midi(D + 31 + HARM_MINOR[k % 7]), 3) * 0.08, -0.5), 3 + k * 7.5)
    return reverb(x, 2.5, 0.3)


def m_playful():
    dur = 40
    x = melody(dur, MAJOR_PENTA, D + 12, lambda f, l: pluck(f, 0.35, 0.8), 0.25, 8, rest=0.15, gain=0.5)
    for i in range(int(dur / 0.5)):
        place(x, highpass(noise(0.05), 4000) * env_exp(0.05, 0.01) * 0.2, i * 0.5)
        if i % 2 == 0:
            place(x, thump(90, 0.2) * 0.4, i * 0.5)
    x += chords(dur, [[0, 4, 7], [5, 9, 12], [7, 11, 14], [5, 9, 12]], D, 2, bright=2, gain=0.25)
    return reverb(x, 1.2, 0.2)


def m_festive():
    dur = 40
    x = bus(dur)
    beat = 60 / 110 / 2
    dhol = [1, 0, 0.6, 1, 0, 0.6, 1, 0.5]
    for i in range(int(dur / beat)):
        g = dhol[i % 8]
        if g:
            place(x, thump(70, 0.3) * g * 0.8, i * beat)
        if i % 2 == 1:
            place(x, bandpass(noise(0.08), 1500, 5000) * env_exp(0.08, 0.02) * 0.35, i * beat)
    x += melody(dur, MAJOR, D + 12, shehnai, beat * 2, 9, rest=0.15, gain=0.3)
    x += tanpura(dur) * 0.3
    return reverb(x, 1.5, 0.2)


def m_warm_resolution():
    dur = 40
    x = chords(dur, [[0, 4, 7], [5, 9, 12], [-3, 0, 4], [-5, -1, 2]], D, 5, bright=3, gain=0.55)
    arp = [0, 4, 7, 12, 7, 4]
    for i in range(int(dur / 0.4)):
        place(x, stereo(pluck(midi(D + 12 + arp[i % 6]), 1.2, 0.5) * 0.18, 0.3), i * 0.4)
    return reverb(x, 2.5, 0.3)


# ---------- stings ----------
def boom(dur=3.0):
    return thump(45, dur, drop=1.5) + lowpass(noise(dur), 200) * env_exp(dur, 0.4) * 0.5


def s_suspense_hit():
    x = stereo(boom())
    x += pad([midi(D + 12), midi(D + 13), midi(D + 18)], 3, attack=0.02, release=2.5, bright=6) * 0.6
    return reverb(x, 3, 0.4)


def s_shock_hit():
    dur = 2.5
    x = stereo(boom(dur))
    stab = sum(tone(midi(n), dur, tuple(1 / k for k in range(1, 9))) for n in (D + 22, D + 23, D + 29))
    x += stereo(stab * env_exp(dur, 0.5, 0.003) * 0.25)
    return reverb(x, 2.5, 0.35)


def s_reveal_hit():
    swell_d, hit_d = 1.5, 3.0
    x = np.zeros((secs(swell_d + hit_d), 2))
    sw = st(lambda: bandpass(noise(swell_d), 500, 6000)) * np.linspace(0, 1, secs(swell_d))[:, None] ** 3
    place(x, sw * 0.5, 0)
    place(x, pad([midi(D), midi(D + 3), midi(D + 7), midi(D + 12)], hit_d, 0.01, 2.5, 5), swell_d)
    place(x, stereo(boom(hit_d)) * 0.8, swell_d)
    return reverb(x, 3, 0.35)


def s_sad_chord():
    x = pad([midi(D), midi(D + 3), midi(D + 7), midi(D + 10)], 4, 0.4, 2.5, 3)
    place(x, flute(midi(D + 15), 3.5) * 0.3, 0)
    return reverb(x, 3, 0.35)


def s_comic_hit():
    dur = 0.8
    t = t_axis(dur)
    f = 300 * (1 + 0.5 * np.sin(2 * np.pi * 12 * t) * np.exp(-t * 4)) * (1 - 0.4 * t)
    return stereo(np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(dur, 0.3))


# ---------- ambience loops (about 20 s) ----------
def drops(dur, rate, lo, hi, decay=0.004):
    out = np.zeros(secs(dur))
    for at in rng.uniform(0, dur - 0.05, int(dur * rate)):
        i = secs(at)
        k = secs(0.03)
        out[i:i + k] += rng.uniform(0.2, 1) * rng.standard_normal(k) * np.exp(-np.arange(k) / SR / decay)
    return bandpass(out, lo, hi)


def l_rain():
    dur = 20
    x = st(lambda: bandpass(noise(dur, "pink"), 800, 9000) * 0.5 + drops(dur, 60, 1500, 8000) * 0.5)
    return x


def l_heavy_rain():
    dur = 20
    x = st(lambda: bandpass(noise(dur, "pink"), 300, 10000) * 0.8 + drops(dur, 200, 800, 6000) * 0.4
           + lowpass(noise(dur, "brown"), 200) * 0.4)
    return x


def l_wind():
    dur = 20

    def one():
        n = noise(dur, "brown")
        bands = [(150, 500), (400, 1200), (900, 2500)]
        return sum(bandpass(n, lo, hi) * (0.3 + smooth_random(dur, 0.25)) ** 2 for lo, hi in bands)
    return st(one)


def l_night_insects():
    dur = 20
    out = np.zeros((secs(dur), 2))
    for c in range(5):
        f = rng.uniform(3800, 5200)
        period, pan, phase = rng.uniform(0.5, 0.9), rng.uniform(-0.8, 0.8), rng.uniform(0, 1)
        t = t_axis(dur)
        chirp = ((t * 30) % 1 < 0.5) & (((t + phase) % period) < 0.12)
        x = np.sin(2 * np.pi * f * t) * chirp * rng.uniform(0.2, 0.5)
        out += stereo(lowpass(x, 7000), pan)
    out += st(lambda: highpass(noise(dur, "pink"), 2000) * 0.03)
    return out


def l_river():
    dur = 20
    return st(lambda: bandpass(noise(dur, "pink"), 250, 4000) * (0.7 + 0.3 * smooth_random(dur, 3))
              + drops(dur, 30, 600, 3000, 0.01) * 0.4)


def l_sea():
    dur = 20
    swell = 0.3 + 0.7 * (0.5 + 0.5 * np.sin(2 * np.pi * t_axis(dur) / 7)) ** 2
    return st(lambda: bandpass(noise(dur, "brown"), 100, 5000) * swell)


def birds(dur, count, out):
    for _ in range(count):
        at, d0 = rng.uniform(0, dur - 1), rng.uniform(0.08, 0.2)
        t = t_axis(d0)
        f0 = rng.uniform(2500, 5000)
        f = f0 * (1 + 0.3 * np.sin(2 * np.pi * rng.uniform(15, 40) * t))
        chirp = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d0)
        for rep in range(rng.integers(1, 4)):
            place(out, stereo(chirp * 0.25, rng.uniform(-0.8, 0.8)), at + rep * d0 * 1.3)


def l_forest_day():
    dur = 20
    out = st(lambda: bandpass(noise(dur, "pink"), 200, 3000) * 0.08 * (0.5 + smooth_random(dur, 0.2)))
    birds(dur, 30, out)
    return reverb(out, 1.5, 0.25)[: secs(dur)]


def l_village_morning():
    dur = 20
    out = st(lambda: bandpass(noise(dur, "pink"), 150, 2000) * 0.05)
    birds(dur, 20, out)
    place(out, stereo(lowpass(tone(500, 1.2, (1, 0.5, 0.3), vibrato=0.08, vib_rate=3), 2500)
                      * env_exp(1.2, 0.5, 0.2) * 0.1, 0.6), 7)  # distant cow-ish low call
    return reverb(out, 2, 0.3)[: secs(dur)]


def l_crowd_market():
    dur = 20

    def one():
        voices = sum(bandpass(noise(dur), 300, 3000) * (0.2 + smooth_random(dur, rng.uniform(3, 6))) ** 3
                     for _ in range(6))
        return voices * 0.5
    return reverb(st(one), 1.2, 0.3)[: secs(dur)]


def l_train_moving():
    dur = 20
    out = st(lambda: lowpass(noise(dur, "brown"), 400) * 0.6 + bandpass(noise(dur), 1000, 4000) * 0.05)
    t = 0.0
    while t < dur - 0.5:
        for off in (0, 0.18):
            place(out, stereo(thump(90, 0.15, 0.2) * 0.5 + highpass(noise(0.15), 1500) * env_exp(0.15, 0.02) * 0.15), t + off)
        t += 1.05
    return out


def l_fireplace():
    dur = 20
    return st(lambda: lowpass(noise(dur, "brown"), 300) * 0.25 + drops(dur, 25, 1500, 9000, 0.002) * 0.6
              + drops(dur, 6, 300, 2000, 0.01) * 0.4)


def l_clock_ticking():
    dur = 20
    out = np.zeros((secs(dur), 2))
    for i in range(dur):
        tick = bandpass(noise(0.03), 2500 if i % 2 else 3500, 8000) * env_exp(0.03, 0.004)
        place(out, stereo(tick * 0.6 + tone(1800 if i % 2 else 2200, 0.03) * env_exp(0.03, 0.005) * 0.2), i)
    return reverb(out, 0.8, 0.2)[: secs(dur)]


# ---------- one-shot SFX ----------
def o_thunder():
    dur = 6
    crack = highpass(noise(dur), 1500) * env_exp(dur, 0.08, 0.01)
    rumble = lowpass(noise(dur, "brown"), 250) * env_exp(dur, 1.8, 0.15) * (0.6 + 0.4 * smooth_random(dur, 4))
    return reverb(st(lambda: crack * 0.5 + rumble), 3, 0.4)


def o_door_creak():
    dur = 1.6
    t = t_axis(dur)
    f = 180 + 220 * (t / dur) + 30 * smooth_random(dur, 20)
    saw = sum(np.sin(k * 2 * np.pi * np.cumsum(f) / SR) / k for k in range(1, 15))
    rough = 0.5 + 0.5 * (smooth_random(dur, 60) > 0.4)
    x = bandpass(saw * rough, 300, 3500) * np.sin(np.pi * t / dur) ** 0.5
    return reverb(x * 0.6, 1.2, 0.3)


def knock(dur=0.25):
    return thump(140, dur, 0.3) * 0.7 + bandpass(noise(dur), 400, 2500) * env_exp(dur, 0.02) * 0.5


def o_door_knock():
    out = np.zeros((secs(1.6), 2))
    for at in (0, 0.28, 0.56, 1.1):
        place(out, knock(), at)
    return reverb(out, 1, 0.25)


def o_door_slam():
    dur = 1.5
    return reverb(thump(70, dur, 0.8) + bandpass(noise(dur), 200, 4000) * env_exp(dur, 0.05) * 0.8, 1.5, 0.35)


def step(kind):
    dur = 0.25
    if kind == "wood":
        return thump(110, dur, 0.3) * 0.6 + bandpass(noise(dur), 800, 3000) * env_exp(dur, 0.015) * 0.3
    grains = sum(np.roll(bandpass(noise(dur), 1500, 7000) * env_exp(dur, 0.01), secs(rng.uniform(0, 0.08)))
                 for _ in range(6))
    return grains * 0.25 + thump(80, dur, 0.2) * 0.2


def footsteps(kind):
    out = np.zeros((secs(3.6), 2))
    for i in range(6):
        place(out, stereo(step(kind) * rng.uniform(0.7, 1), -0.3 + 0.12 * i), 0.15 + i * 0.55)
    return reverb(out, 0.9, 0.2)


def o_anklet_bells():
    out = np.zeros((secs(3.5), 2))
    for cluster in range(5):
        at = 0.1 + cluster * 0.6 + rng.uniform(-0.05, 0.05)
        for _ in range(10):
            f = rng.uniform(5000, 8500)
            d0 = 0.25
            ping = (tone(f, d0) + 0.5 * tone(f * 1.47, d0)) * env_exp(d0, 0.05, 0.001)
            place(out, stereo(ping * 0.15, rng.uniform(-0.4, 0.4)), at + rng.uniform(0, 0.06))
    return reverb(out, 2.5, 0.45)


def o_temple_bell():
    return reverb(stereo(bell(midi(69), 6) * 0.6), 3, 0.35)


def o_conch_shell():
    dur = 3.5
    t = t_axis(dur)
    body = tone(midi(64), dur, (1, 0.6, 0.4, 0.25, 0.15, 0.1), vibrato=0.004, vib_rate=4.5)
    breath = bandpass(noise(dur), 800, 4000) * 0.12
    env = np.minimum(1, t / 1.2) ** 2 * np.minimum(1, (dur - t) / 0.5)
    return reverb((body + breath) * env * 0.5, 2.5, 0.35)


def o_dog_bark():
    out = np.zeros(secs(1.4))
    for at in (0.0, 0.45):
        d0 = 0.18
        t = t_axis(d0)
        f = 520 - 900 * t
        x = sum(np.sin(k * 2 * np.pi * np.cumsum(f) / SR) / k for k in range(1, 10)) + noise(d0) * 0.4
        x = bandpass(x, 300, 3000) * np.sin(np.pi * t / d0) ** 0.6
        out[secs(at):secs(at) + len(x)] += x
    return reverb(out * 0.7, 1.5, 0.35)


def o_owl():
    out = np.zeros(secs(3.0))
    for at, d0 in ((0, 0.6), (0.9, 0.25), (1.25, 0.7)):
        x = tone(400, d0, (1, 0.15), vibrato=0.01) * np.sin(np.pi * t_axis(d0) / d0) ** 2
        out[secs(at):secs(at) + len(x)] += x
    return reverb(out * 0.4, 2.5, 0.45)


def o_horse_carriage():
    dur = 5
    out = st(lambda: lowpass(noise(dur, "brown"), 300) * 0.3)
    t = 0.0
    while t < dur - 0.3:
        for off in (0, 0.12, 0.3, 0.42):
            place(out, stereo(thump(300, 0.08, 0.2) * 0.4 + highpass(noise(0.08), 1500) * env_exp(0.08, 0.01) * 0.3),
                  t + off)
        t += 0.7
    return fade(out, 1, 1.5)


def o_train_whistle():
    dur = 2.5
    x = sum(tone(midi(n), dur, (1, 0.4, 0.2)) for n in (72, 76, 79))
    x = x + bandpass(noise(dur), 1000, 5000) * 0.3
    env = np.minimum(1, t_axis(dur) / 0.15) * np.minimum(1, (dur - t_axis(dur)) / 0.4)
    return reverb(x * env * 0.3, 2.5, 0.4)


def o_glass_break():
    dur = 1.5
    out = highpass(noise(dur), 2500) * env_exp(dur, 0.06, 0.001)
    for _ in range(25):
        f, at = rng.uniform(3000, 9000), rng.uniform(0.02, 1.0)
        ping = tone(f, 0.2) * env_exp(0.2, 0.03)
        out[secs(at):secs(at) + len(ping)] += ping[: len(out) - secs(at)] * 0.2
    return reverb(out * 0.7, 1.2, 0.3)


def o_scream_distant():
    dur = 1.8
    t = t_axis(dur)
    f = 900 - 300 * (t / dur) + 30 * np.sin(2 * np.pi * 6 * t)
    x = sum(np.sin(k * 2 * np.pi * np.cumsum(f) / SR) / k for k in range(1, 8))
    x = bandpass(x, 700, 3500) * np.sin(np.pi * t / dur) ** 0.7
    return reverb(lowpass(x, 3000) * 0.35, 3, 0.6)


def o_laugh_distant():
    out = np.zeros(secs(2.2))
    for i in range(6):
        d0 = 0.16
        f0 = 260 - i * 12
        x = sum(np.sin(k * 2 * np.pi * f0 * t_axis(d0)) / k for k in range(1, 8))
        x = bandpass(x, 500, 2500) * np.sin(np.pi * t_axis(d0) / d0)
        out[secs(i * 0.28):secs(i * 0.28) + len(x)] += x
    return reverb(out * 0.4, 2.5, 0.55)


def o_paper_rustle():
    dur = 1.2
    return st(lambda: bandpass(noise(dur), 2000, 9000) * (smooth_random(dur, 25) > 0.55) * 0.35
              * np.sin(np.pi * t_axis(dur) / dur))


def o_match_strike():
    dur = 1.5
    scratch = bandpass(noise(dur), 2000, 8000) * (t_axis(dur) < 0.25) * 0.7
    flare = bandpass(noise(dur), 300, 3000) * env_exp(dur, 0.5) * (t_axis(dur) >= 0.22) * 0.5
    return reverb(scratch + flare, 0.8, 0.2)


def o_water_splash():
    dur = 1.5
    x = bandpass(noise(dur), 300, 6000) * env_exp(dur, 0.25, 0.005) + drops(dur, 40, 800, 5000, 0.01) * 0.5
    return reverb(x * 0.7, 1.2, 0.3)


def o_heartbeat():
    out = np.zeros(secs(6))
    for i in range(6):
        place_mono = thump(55, 0.25, 0.3)
        for at, g in ((i * 0.95, 1.0), (i * 0.95 + 0.28, 0.7)):
            out[secs(at):secs(at) + len(place_mono)] += place_mono * g
    return lowpass(out, 200) * 0.9


def o_distant_song():
    """Ghostly female humming in Bhairavi, far away."""
    dur, out = 9.0, np.zeros(secs(9.5))
    tune = [(7, 1.2), (8, 0.6), (7, 0.6), (5, 1.2), (3, 0.9), (1, 0.6), (0, 1.8), (1, 0.8), (3, 1.2)]
    t = 0.2
    for deg, l in tune:
        f = midi(D + 24 + deg)
        x = tone(f, l + 0.3, (1, 0.5, 0.25, 0.12), vibrato=0.008, vib_rate=5.5)
        x = bandpass(x, 250, 2800) * np.sin(np.pi * t_axis(l + 0.3) / (l + 0.3)) ** 0.6
        out[secs(t):secs(t) + len(x)] += x[: len(out) - secs(t)]
        t += l
    return reverb(lowpass(out, 2200) * 0.35, 4, 0.65)[: secs(dur + 3)]


def o_ghost_whisper():
    dur = 3.0
    syll = (smooth_random(dur, 9) > 0.45) * smooth_random(dur, 2)
    x = st(lambda: bandpass(noise(dur), 1800, 6500) * syll * 0.5)
    x[:, 0] *= np.linspace(1, 0.2, len(x))
    x[:, 1] *= np.linspace(0.2, 1, len(x))
    return reverb(x, 3, 0.55)


def breath(lo, hi, dur=0.45):
    """A soft inhale through the nose/mouth: band-passed air with a swelling envelope."""
    t = t_axis(dur)
    env = np.sin(np.pi * np.minimum(1, t / (dur * 0.75)) / 2) ** 2 * np.minimum(1, (dur - t) / 0.08)
    return st(lambda: bandpass(noise(dur, "pink"), lo, hi) * env * 0.5)


def h_breath_female():
    return breath(700, 5000, 0.42)


def h_breath_male():
    return breath(400, 3500, 0.5)


GENERATORS = {
    "human/breath_female": h_breath_female, "human/breath_male": h_breath_male,
    **{f"music/{n}": globals()[f"m_{n}"] for n in d.MUSIC_TRACKS},
    **{f"stings/{n}": globals()[f"s_{n}"] for n in d.STINGS},
    **{f"sfx/{n}": globals()[f"l_{n}"] for n in d.SFX_LOOPS},
    **{f"sfx/{n}": (lambda k=k: footsteps(k)) for n, k in (("footsteps_wood", "wood"), ("footsteps_gravel", "gravel"))},
    **{f"sfx/{n}": globals()[f"o_{n}"] for n in d.SFX_ONCE if not n.startswith("footsteps")},
}


def main(force: bool = False) -> None:
    made = 0
    for rel, gen in GENERATORS.items():
        out = ASSETS / f"{rel}.wav"
        if out.exists() and not force:
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        x = stereo(np.asarray(gen(), dtype=np.float64))
        peak = 0.9 if rel.startswith(("music", "stings")) else 0.95
        save_wav(out, normalize(x, peak))
        made += 1
        print(f"  ✓ {rel}  ({len(x) / SR:.1f}s)")
    print(f"{made} sounds written to {ASSETS}")


if __name__ == "__main__":
    main("--force" in sys.argv)
