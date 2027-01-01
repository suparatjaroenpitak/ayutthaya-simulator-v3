"""Puts the advertisement together. python tools/ad/cut.py WORK_DIR out.mp4 [first_second last_second]   (WORK_DIR holds sh/, logo/, cap/, music.wav)"""
import json
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

D, out = Path(sys.argv[1]), sys.argv[2]
W, H, K = 1920, 1080, 1.5
PLAN = json.loads(Path(__file__).with_name("plan.json").read_text())
FPS = PLAN["fps"]
CUT, _t = [0], 0                                                   # first frame of every scene: on the beat
for _n in PLAN["shots"].values():
    _t += _n * PLAN["beat"]
    CUT.append(round(_t * FPS))
SHOTS = [(k, CUT[i + 1] - CUT[i]) for i, k in enumerate(PLAN["shots"])] + [("logo", round(PLAN["logo"] * FPS))]
LIGHT = {"home": 1.12, "chase": 1.5, "boat": 1.12, "guns": 1.08, "gang": 1.15}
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
    im.paste(c, (int(K * (-900 * (1 - q) - 900 * o)), int(K * 492)), c)


def wipe(im, t):
    """Slanted bands in the colours of the logo run over the cut; t = -1 .. 1 round it."""
    d = ImageDraw.Draw(im)
    x = (t + 1) / 2 * (W + 1500 * K) - 1250 * K
    for a, b, c in ((0, 330, (217, 61, 31)), (300, 760, (5, 58, 37)), (740, 860, (253, 237, 203)), (840, 1100, (47, 168, 74))):
        d.polygon([(x + v * K, y) for v, y in ((a + 150, 0), (b + 150, 0), (b - 150, H), (a - 150, H))], fill=c)


blur = [grade(back.resize((W + 2 * i, H + round(1.125 * i)), Image.BICUBIC).crop((i, round(.56 * i), i + W, round(.56 * i) + H)), "back") for i in range(0, 90, 6)]
blur = [ImageEnhance.Brightness(b.filter(ImageFilter.GaussianBlur(7))).enhance(.72) for b in blur]


def frame(i):
    t0 = 0
    for n, (k, N) in enumerate(SHOTS):
        if i < t0 + N or n == len(SHOTS) - 1:
            break
        t0 += N
    j, t, d = i - t0, (i - t0) / FPS, N / FPS
    if k == "logo":
        im = blur[min(len(blur) - 1, int(t / d * len(blur)))].copy()
        q = Image.open(D / f"logo/{j:04d}.png")
        im.paste(q, (0, 0), q)
        c, a = cap["end"], ease((t - 3.3) / .4)
        if a > 0:
            im.paste(c, (0, int(K * (582 + 60 * (1 - a)))), c.getchannel("A").point(lambda v: int(v * a)))
    else:
        im = grade(Image.open(D / f"sh/{k}/{j:04d}.jpg").convert("RGB"), k)
        caption(im, k, t, d)
    if n and j < 4:
        wipe(im, j / 4)
    if n < len(SHOTS) - 1 and N - j <= 4:
        wipe(im, -(N - j) / 4)
    return im


def raw(i):
    return frame(i).tobytes()


total = sum(n for _, n in SHOTS)
a, b = (int(float(v) * FPS) for v in sys.argv[3:5]) if len(sys.argv) > 4 else (0, total)
if out.endswith(".jpg"):                                           # contact sheet
    F = [frame(i) for i in np.linspace(a, b - 1, 24).astype(int)]
    s = Image.new("RGB", (4 * 480, 6 * 270))
    for i, f in enumerate(F):
        s.paste(f.resize((480, 270)), (i % 4 * 480, i // 4 * 270))
    s.save(out, quality=88)
else:
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-ss", str(a / FPS), "-i", str(D / "music.wav"), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    with Pool(3) as w:
        for q in w.imap(raw, range(a, b), 4):
            p.stdin.write(q)
    p.stdin.close()
    sys.exit(p.wait())
