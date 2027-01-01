"""Music and sounds of the advertisement, made from sine waves and noise. No recordings. python tools/ad/music.py out.wav   (the scenes stand in plan.json)"""
import json
import sys
import wave
from pathlib import Path

import numpy as np

SR = 44100
rng = np.random.default_rng(7)
out, PLAN = sys.argv[1], json.loads(Path(__file__).with_name("plan.json").read_text())
BEAT = PLAN["beat"]
cuts = [float(v) for v in np.cumsum([0, *PLAN["shots"].values()]) * BEAT]
LOGO, END = cuts[-1], cuts[-1] + PLAN["logo"]
mix = np.zeros((int(END * SR) + SR, 2))


def put(x, t, v=1., pan=0.):
    i = int(max(t, 0) * SR)
    x = x[:len(mix) - i]
    mix[i:i + len(x)] += np.outer(x * v, (1 - max(0, pan), 1 + min(0, pan)))


T = lambda d: np.arange(int(d * SR)) / SR  # noqa: E731
hz = lambda n: 440 * 2 ** ((n - 69) / 12)  # noqa: E731


def low(x, f):
    a, n = np.fft.rfft(x), len(x)
    q = np.fft.rfftfreq(n, 1 / SR)
    return np.fft.irfft(a / (1 + (q / f) ** 4), n)


def ranat(n, d=.7):                                                # wooden bars
    t, f = T(d), hz(n)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 6) + .45 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 16) + .2 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 40)) * np.minimum(1, t * 900)


def gong(n, d=3.):
    t, f = T(d), hz(n)
    return sum(a * np.sin(2 * np.pi * f * k * t + a) * np.exp(-t * (1 + k * .7)) for k, a in ((1, 1), (1.51, .5), (2.02, .45), (2.74, .3), (3.8, .2)))


def ching(d=.5, shut=False):
    t = T(d)
    return sum(np.sin(2 * np.pi * f * t) for f in (3150, 4730, 6210)) / 3 * np.exp(-t * (38 if shut else 9))


def pluck(n, d=.5):
    t, f = T(d), hz(n)
    return np.tanh(2.2 * sum(np.sin(2 * np.pi * f * k * t) / k for k in (1, 2, 3, 4))) * np.exp(-t * 5) * np.minimum(1, t * 300)


def khlui(n, d):                                                   # flute
    t, f = T(d), hz(n)
    vib = 5.4 * np.minimum(1, t * 2) * np.sin(2 * np.pi * 5.6 * t) * f / 900
    p = 2 * np.pi * np.cumsum(f + vib) / SR
    return (np.sin(p) + .25 * np.sin(2 * p) + .08 * np.sin(3 * p) + .05 * low(rng.normal(size=len(t)), 5000)) * np.minimum(1, t * 14) * np.minimum(1, (d - t) * 12)


kick = lambda: np.sin(2 * np.pi * (48 * T(.32) + 9 * (1 - np.exp(-T(.32) * 26)))) * np.exp(-T(.32) * 10)  # noqa: E731
drum = lambda f, d=.3: np.sin(2 * np.pi * f * T(d) * (1 + .25 * np.exp(-T(d) * 40))) * np.exp(-T(d) * 15)  # noqa: E731
noise = lambda d, f: low(rng.normal(size=int(d * SR)), f)  # noqa: E731
clap = lambda: (noise(.2, 7000) - noise(.2, 900)) * np.exp(-T(.2) * 26)  # noqa: E731


def boom(d=2.2):
    t = T(d)
    return np.tanh(3 * noise(d, 320) * 6 * np.exp(-t * 2.6)) + np.sin(2 * np.pi * 42 * t) * np.exp(-t * 3)


def whoosh(d=.6):
    t = T(d)
    return (noise(d, 3500) - noise(d, 500)) * np.sin(np.pi * t / d) ** 2


SCALE = [0, 2, 4, 7, 9]                                            # five notes, as in Thai music
note = lambda i, base=62: base + 12 * (i // 5) + SCALE[i % 5]  # noqa: E731
TUNE = [5, 7, 8, 7, 5, 4, 5, 3, 4, 5, 7, 5, 4, 3, 2, 0, 5, 7, 8, 10, 9, 8, 7, 5, 7, 8, 7, 5, 4, 2, 3, 5]
CHORD = [0, 3, 1, 4]
s8 = BEAT / 2
start = cuts[1]                                                    # the rhythm enters with the second scene
put(gong(38), 0, .34)
for i, (n, d) in enumerate(((5, .9), (7, .45), (8, 1.1), (10, .5))):
    put(khlui(note(n), d + .1), .35 + sum((.9, .45, 1.1, .5)[:i]), .17)
put(whoosh(.8), start - .7, .5)
k, t = 0, start
while t < LOGO - .05:
    b, bar = k % 8, k // 8
    if b in (0, 3, 6):
        put(kick(), t, .85)
    if b in (2, 6):
        put(clap(), t, .5)
    put(drum((210, 150, 260, 150, 210, 300, 150, 260)[b]), t, .17, (-.4, .4)[k % 2])
    put(ching(shut=b % 4 != 0), t, .05 if b % 4 else .08, .3)
    n = TUNE[k % 32]
    put(ranat(note(n)), t, .3, -.25)
    put(ranat(note(n) + 12, .4), t + s8 / 2, .13, .35)
    root = note(CHORD[bar % 4], 38)
    put(pluck(root + (12 if b in (3, 7) else 0), .4), t, .2)
    if bar >= 4 and b % 4 == 0:
        put(khlui(note(TUNE[(k + 2) % 32]) + 12, BEAT * 1.9), t, .07, .2)
    if b == 0 and bar % 4 == 0:
        put(gong(38), t, .2)
    k, t = k + 1, t + s8
for c in cuts[1:]:
    put(whoosh(.35), c - .2, .35)


def engine(d, f):
    t = T(d)
    p = 2 * np.pi * np.cumsum(f * (1 + .05 * np.sin(2 * np.pi * 1.3 * t) + .12 * t / d)) / SR
    return np.tanh(2 * (np.sin(p) + .6 * np.sin(2 * p + 1) + .4 * np.sin(3.02 * p))) * np.minimum(1, t * 6) * np.minimum(1, (d - t) * 6)


names = list(PLAN["shots"])
at = dict(zip(names, cuts))
end = dict(zip(names, cuts[1:]))
put(engine(end["street"] - at["street"], 46), at["street"], .09)
d = end["chase"] - at["chase"]
q = T(d)
put(engine(d, 82), at["chase"], .1)
put(np.sin(2 * np.pi * np.cumsum(820 + 330 * np.sin(2 * np.pi * 2.4 * q)) / SR) * np.minimum(1, q * 5) * np.minimum(1, (d - q) * 5), at["chase"], .07, .3)


def shot(f=900):
    t = T(.5)
    return np.tanh(5 * noise(.5, 5200) * np.exp(-t * 30)) * .8 + np.tanh(4 * noise(.5, f)) * np.exp(-t * 13) * .7 + np.sin(2 * np.pi * 75 * t) * np.exp(-t * 20)


click = lambda: (noise(.05, 9000) - noise(.05, 2500)) * np.exp(-T(.05) * 90)  # noqa: E731
put(click(), at["guns"] + .5, .5), put(click(), at["guns"] + .62, .6)
for k, a, gap in (("guns", .98, .1), ("gang", 1.53, .085)):
    while a < end[k] - at[k] - .12:
        put(shot(), at[k] + a, .2, .1)
        a += gap
put(noise(.3, 1400) * np.exp(-T(.3) * 9) * np.sin(2 * np.pi * 7 * T(.3)), at["home"] + 1.5, .5)      # the door
for i, a in enumerate((.45, .75, 1.0, 1.3, 1.55, 1.9)):
    put(boom(), at["boom"] + a, .5 if i in (0, 2) else .3, (-.3, .3)[i % 2])
# logo: every part lands on a note
put(boom(1.2), LOGO + .1, .28)
put(gong(38, 4), LOGO + .1, .4)
for i in range(9):
    put(ranat(note(i + 2)), LOGO + .82 + i * .075, .33, -.4 + i * .1)
put(kick(), LOGO + 1.62, .9)
put(clap(), LOGO + 1.62, .6)
put(engine(1., 52), LOGO + 1.8, .13)
for f in (392, 494):                                              # horn
    put(np.sign(np.sin(2 * np.pi * f * T(.13))) * .5, LOGO + 2.72, .09)
    put(np.sign(np.sin(2 * np.pi * f * T(.2))) * .5, LOGO + 2.92, .09)
for n in (50, 57, 62, 66, 69, 74):
    put(pluck(n, 2.4) * np.exp(-T(2.4) * .3), LOGO + 3.3, .1)
    put(ranat(n + 12, 1.6), LOGO + 3.3, .14)
put(gong(38, 2.3), LOGO + 3.3, .3)
put(ching(.9), LOGO + 3.5, .1)
echo = int(.19 * SR)
wet = np.zeros_like(mix)
for i in range(1, 6):
    wet[echo * i:] += mix[:-echo * i, ::-1 if i % 2 else 1] * .34 ** i
mix = (mix + wet * .7)[:int(END * SR)]
mix = np.tanh(mix * 1.15 / np.quantile(np.abs(mix), .999)) * .89
fade = int(.5 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)  # noqa: E702
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print(f"{END:.2f} s, peak {np.abs(mix).max():.2f}, rms {np.sqrt((mix ** 2).mean()):.3f}")
