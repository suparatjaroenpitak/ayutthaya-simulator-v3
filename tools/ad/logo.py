"""Cuts the logo picture into moving parts (backing, prang, tuk-tuk, speed lines, letters, SIMULATOR plate) and animates them.
python tools/ad/logo.py OUT_DIR [--sheet]   -> frames 0000.png ... with alpha, 24 per second, 1920 x 1080"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

W, H, FPS, SECONDS = 1920, 1080, 24, 5.6
GREEN = np.array((5, 58, 37), float)


def parts():
    im = np.asarray(Image.open(Path(__file__).with_name("logo.jpg")).convert("RGB")).astype(float)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    dark = im.max(-1) < 34                                          # black outside
    lab, n = nd.label(dark)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    out = np.isin(lab, edge[edge > 0])
    body = nd.binary_opening(~out, iterations=2)
    body = nd.binary_fill_holes(body)
    paint = body & ((r > 120) | (g > 110))                          # everything that is not the dark green
    lab, n = nd.label(paint)
    box = nd.find_objects(lab)
    size = nd.sum(paint, lab, range(1, n + 1))
    groups = {k: np.zeros(paint.shape, bool) for k in ("prang", "tuk", "speed", "word", "plate")}
    for i, (y, x) in enumerate(box):
        if size[i] < 12:
            continue
        m, cx, cy = lab == i + 1, (x.start + x.stop) / 2, (y.start + y.stop) / 2
        red = np.median(r[m]) - np.median(g[m]) > 90
        if cy > 640 and 520 < cx < 1330 and (red or (y.start > 660 and y.stop < 815)):
            k = "plate"
        elif red and cx < 900 and cy < 380:
            k = "prang"
        elif cx < 915 and cx > 780 and y.stop < 260 and not red:
            k = "speed"
        elif cx > 905 and cx < 1330 and y.stop < 362 and x.start > 900:
            k = "tuk"
        else:
            k = "word"
        groups[k] |= m
    soft = nd.gaussian_filter(body.astype(float), .8)
    layers = {"back": np.dstack([np.broadcast_to(GREEN, im.shape), soft * 255])}
    for k, m in groups.items():
        grow = nd.binary_dilation(m, iterations=2)
        rim = nd.binary_dilation(m, structure=nd.generate_binary_structure(2, 1), iterations=17) if k in ("tuk", "prang", "plate") else grow
        if k in ("tuk", "prang", "plate"):
            rim = nd.binary_fill_holes(rim)
        a = nd.gaussian_filter((rim & body).astype(float), .8)
        c = np.where(grow[..., None], im, GREEN)
        layers[k] = np.dstack([c, a * 255])
    hole = nd.binary_dilation(body & (im.max(-1) < 40), iterations=2)[..., None]      # black that shows through under the tuk-tuk
    layers["full"] = np.dstack([np.where(hole, GREEN, im), soft * 255])
    return {k: Image.fromarray(v.clip(0, 255).astype(np.uint8), "RGBA") for k, v in layers.items()}


clamp = lambda v: max(0., min(1., v))  # noqa: E731


def back(t, s=1.9):
    """Ease out that overshoots a little."""
    t = clamp(t) - 1
    return 1 + (s + 1) * t ** 3 + s * t * t


def paste(dst, layer, dx=0., dy=0., sx=1., sy=1., rot=0., at=(0, 0), alpha=1.):
    """Layer scaled and turned round the logo point `at`, then moved. Logo pixels -> screen pixels."""
    k, ox, oy = VIEW
    if alpha <= 0 or min(sx, sy) < .01:
        return
    c, s = math.cos(rot), math.sin(rot)
    # screen -> logo
    px, py = ox + (at[0] + dx) * k, oy + (at[1] + dy) * k
    ia, ib, ic, id_ = c / (k * sx), s / (k * sx), -s / (k * sy), c / (k * sy)
    m = (ia, ib, at[0] - ia * px - ib * py, ic, id_, at[1] - ic * px - id_ * py)
    q = layer.transform((W, H), Image.AFFINE, m, Image.BICUBIC)
    if alpha < 1:
        q.putalpha(q.getchannel("A").point(lambda v: int(v * alpha)))
    dst.alpha_composite(q)


def frame(L, t):
    im = Image.new("RGBA", (W, H))
    g = back((t - .05) / .5)
    if t > .05:
        paste(im, L["back"], sx=g, sy=g, at=(876, 520))
    p = back((t - .4) / .55, 2.4)
    if t > .4:
        paste(im, L["prang"], sx=2 - p if p > 1 else 1, sy=max(p, .02), at=(660, 330))
    # the word is written from left to right, each piece hops up
    n, w = 9, L["word"].width / 9
    for i in range(n):
        q = (t - .8 - i * .075) / .4
        if q > 0:
            a = np.asarray(L["word"]).copy()
            x0, x1 = int(i * w), int((i + 1) * w)
            a[:, :x0, 3] = 0
            a[:, x1:, 3] = 0
            paste(im, Image.fromarray(a, "RGBA"), dy=(1 - back(q, 2.6)) * 90, alpha=clamp(q * 3))
    q = (t - 1.55) / .4
    if q > 0:
        s = 1 + (1 - clamp(q)) ** 2 * 1.6
        paste(im, L["plate"], sx=s, sy=s, at=(925, 742), alpha=clamp(q * 3))
    q = clamp((t - 1.9) / .95)
    if t > 1.9:                                                    # the tuk-tuk drives in, brakes and nods
        e = 1 - (1 - q) ** 3
        nod = math.exp(-max(0, t - 2.6) * 5) * math.sin(max(0, t - 2.6) * 17) * .05
        hop = 0 if q >= 1 else abs(math.sin(t * 19)) * 7 * (1 - q)
        paste(im, L["tuk"], dx=(e - 1) * 1700, dy=-hop - (1 - e) * 60, rot=nod - (1 - q) * .05, at=(1262, 315))
        for i in range(3):
            v = clamp((t - 2.45 - i * .07) / .25)
            if v > 0 and i == 0:
                paste(im, L["speed"], sx=back(v), at=(912, 220), alpha=v)
    if t > 3.15:                                                   # the picture itself, untouched
        f = Image.new("RGBA", (W, H))
        b = 1 + .018 * math.exp(-(t - 3.15) * 6)
        paste(f, L["full"], sx=b, sy=b, at=(876, 450))
        im = Image.blend(im, f, clamp((t - 3.15) / .2)) if t < 3.35 else f
        x = (t - 3.5) / .8                                         # light runs over it
        if 0 < x < 1:
            a = np.asarray(im).astype(float)
            X, Y = np.meshgrid(np.arange(W), np.arange(H))
            d = np.exp(-(((X + Y * .5) - (x * 1.6 - .2) * (W + H * .5)) / 69) ** 2)[..., None]
            a[..., :3] += (255 - a[..., :3]) * d * .55
            im = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
    return im


VIEW = (W / 1280 * .565, W / 2 - 876 * W / 1280 * .565, 74. * W / 1280)                             # scale and place of the logo on the screen

if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    L = parts()
    if "--sheet" in sys.argv:
        im = Image.new("RGB", (1752, 1800), (200, 90, 200))
        for i, k in enumerate(("back", "prang", "tuk", "speed", "word", "plate")):
            q = L[k].resize((876, 448))
            im.paste(q, (i % 2 * 876, i // 2 * 448), q)
        for i, t in enumerate((.3, .8, 1.2, 1.7, 2.2, 2.6, 3.3, 3.9)):
            q = frame(L, t).resize((438, 246))
            im.paste(q, (i % 4 * 438, 1344 + i // 4 * 228), q)
        im.save(out / "sheet.png")
    else:
        for i in range(int(SECONDS * FPS)):
            if i / FPS < 4.4 or not (out / f"{i - 1:04d}.png").exists():
                q = frame(L, i / FPS)
            q.save(out / f"{i:04d}.png", compress_level=1)
