"""Puts the advertisement together. python tools/ad/cut.py WORK_DIR out.mp4 [first_second last_second]   (WORK_DIR holds sh/, logo/, cap/, music.wav)"""
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

D, out = Path(sys.argv[1]), sys.argv[2]
W, H, FPS = 1280, 720, 24
SHOTS = [("temple", 3), ("farm", 3), ("food", 2.6), ("street", 3.6), ("room", 2.4), ("boat", 2.6), ("chase", 3), ("boom", 3), ("logo", 5.6)]
LIGHT = {"room": 1.55, "chase": 1.3, "boat": 1.08}
cap = {p.stem: Image.open(p).convert("RGBA") for p in (D / "cap").glob("*.png")}
back = Image.open(D / "sh/back/0000.jpg").convert("RGB")
ease = lambda t: 1 - (1 - max(0, min(1, t))) ** 3  # noqa: E731


def grade(im, k):
    if k in LIGHT:
        im = im.point([round(255 * (v / 255) ** (1 / LIGHT[k])) for v in range(256)] * 3)
    return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.14)).enhance(1.05)


def caption(im, k, t, n):
    q, o = ease((t - .22) / .35), ease((t - (n - .28)) / .28)
    c = cap[k]
    im.paste(c, (int(-900 * (1 - q) - 900 * o), 492), c)


def wipe(im, t):
    """Slanted bands in the colours of the logo run over the cut; t = -1 .. 1 round it."""
    d = ImageDraw.Draw(im)
    x = (t + 1) / 2 * (W + 1500) - 1250
    for a, b, c in ((0, 330, (217, 61, 31)), (300, 760, (5, 58, 37)), (740, 860, (253, 237, 203)), (840, 1100, (47, 168, 74))):
        d.polygon([(x + a + 150, 0), (x + b + 150, 0), (x + b - 150, H), (x + a - 150, H)], fill=c)


blur = [grade(back.resize((W + 2 * i, H + round(1.125 * i)), Image.BICUBIC).crop((i, round(.56 * i), i + W, round(.56 * i) + H)), "back") for i in range(0, 90, 6)]
blur = [ImageEnhance.Brightness(b.filter(ImageFilter.GaussianBlur(5))).enhance(.72) for b in blur]


def frame(i):
    t0 = 0
    for n, (k, d) in enumerate(SHOTS):
        N = round(d * FPS)
        if i < t0 + N or n == len(SHOTS) - 1:
            break
        t0 += N
    j, t = i - t0, (i - t0) / FPS
    if k == "logo":
        im = blur[min(len(blur) - 1, int(t / d * len(blur)))].copy()
        q = Image.open(D / f"logo/{j:04d}.png")
        im.paste(q, (0, 0), q)
        c, a = cap["end"], ease((t - 3.3) / .4)
        if a > 0:
            im.paste(c, (0, int(582 + 60 * (1 - a))), c.getchannel("A").point(lambda v: int(v * a)))
    else:
        im = grade(Image.open(D / f"sh/{k}/{j:04d}.jpg").convert("RGB"), k)
        caption(im, k, t, d)
    if n and j < 4:
        wipe(im, j / 4)
    if n < len(SHOTS) - 1 and N - j <= 4:
        wipe(im, -(N - j) / 4)
    if i < 10:
        im = ImageEnhance.Brightness(im).enhance(i / 10)
    return im


total = sum(round(d * FPS) for _, d in SHOTS)
a, b = (int(float(v) * FPS) for v in sys.argv[3:5]) if len(sys.argv) > 4 else (0, total)
if out.endswith(".jpg"):                                           # contact sheet
    F = [frame(i) for i in np.linspace(a, b - 1, 24).astype(int)]
    s = Image.new("RGB", (4 * 480, 6 * 270))
    for i, f in enumerate(F):
        s.paste(f.resize((480, 270)), (i % 4 * 480, i // 4 * 270))
    s.save(out, quality=88)
else:
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-ss", str(a / FPS), "-i", str(D / "music.wav"), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(frame(i).tobytes())
    p.stdin.close()
    sys.exit(p.wait())
