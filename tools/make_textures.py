"""All PBR surfaces of the game, made with the pbr-material-generator skill (im3d.pbr) -> layers of one texture array.
{layer}_c.webp = base colour (+ alpha for leaves), {layer}_n.webp = normal x, normal y, roughness.
python tools/make_textures.py [layer ...]          512 px, folder tex
python tools/make_textures.py --ultra [layer ...]  1024 px + {layer}_h.webp height, folder texu"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
import paths  # noqa: F401
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from im3d import pbr

ULTRA = "--ultra" in sys.argv           # 1024 px set with height maps, loaded only by the ultra quality level
N = 1024 if ULTRA else 512
K = N // 512
LAST = {}
FONT = "/usr/share/fonts/opentype/tlwg/Loma-Bold.otf"
SIGNS = [("สะดวกซื้อ 24 ชม.", "#0b7a4b", "#ffffff"), ("ก๋วยเตี๋ยวเรืออยุธยา", "#a8231c", "#ffe9a8"), ("ร้านทอง", "#b3151b", "#ffd24a"),
         ("โรตีสายไหม", "#e84f8a", "#ffffff"), ("สถานีตำรวจ", "#5b1a1a", "#ffffff"), ("สถานีรถไฟอยุธยา", "#23314f", "#ffffff"),
         ("ปั๊มน้ำมัน", "#1257a5", "#ffffff"), ("ตลาดเจ้าพรหม", "#1c5e3a", "#ffe066"), ("โรงเรียนกรุงเก่า", "#204a8a", "#ffffff"),
         ("ร้านปืนลุงชาติ", "#1f2b25", "#ffd24a"), ("ซ่อมรถ", "#f2b705", "#1b1b1b"), ("ร้านยา", "#ffffff", "#148a3c"),
         ("โรงสีข้าวเฮงเจริญ", "#7a2f16", "#ffe066"), ("กาแฟโบราณ", "#4b2e1a", "#f6d9a6"), ("ตุ๊กตุ๊ก", "#0c7f86", "#fff2a0"), ("ข้าว ผลไม้ จากนาเรา", "#f3e7c4", "#2f6b2f")]
# name: spec for pbr.generate, or a function below. tile_m = real size of one repeat
P = {
    "Plaster": dict(preset="plaster", color=[.93, .92, .89], tile_m=3), "Concrete": dict(preset="concrete", color=[.66, .64, .61], tile_m=3),
    "RoofTile": "rooftile", "BrickNew": dict(preset="brick", color=[.62, .30, .20], tile_m=1),
    "Wood": dict(preset="wood", color=[.50, .33, .20], tile_m=1.5), "PaintedWood": dict(preset="painted_wood", color=[.90, .88, .84], tile_m=1.5),
    "PaintedMetal": dict(preset="painted_metal", color=[.93, .93, .93], tile_m=2), "Steel": dict(preset="brushed_metal", color=[.70, .70, .71], tile_m=1),
    "Rubber": dict(preset="rubber", tile_m=.5), "Plastic": dict(preset="plastic", color=[.9, .9, .9], tile_m=.6),
    "Fabric": dict(preset="fabric", color=[.92, .92, .92], tile_m=.35), "Leather": dict(preset="leather", color=[.55, .50, .46], tile_m=.6),
    "Glass": "glass", "RuinBrick": "ruin", "OldStucco": "stucco", "Corrugated": "corrugated", "Gold": "gold", "Bark": "bark",
    "Leaf": "leaf", "Palm": "palm", "Grass": "grassblade", "Sign": "sign", "Shutter": "shutter", "Window": "window",
    "GGrass": "ggrass", "GDirt": "gdirt", "GPaddy": "gpaddy", "Asphalt": "asphalt", "Paving": "paving", "Flower": "flower",
    "Clay": "clay", "Soil": "soil", "Straw": "straw", "Blade": "blade", "Skin": "skin", "Feather": "feather",
}
METAL = {"Steel": .9, "Gold": .95, "Corrugated": .35, "PaintedMetal": .15}


def noise(rng, beta=2.0, lo=1, hi=None, st=(1, 1)):
    a = pbr.spectral(N, rng, beta, lo, hi, st)
    a = a - a.min()
    return a / a.max()


def mix(a, b, t):
    return np.asarray(a) * (1 - t[..., None]) + np.asarray(b) * t[..., None]


def pack(base, h, rough, tile, alpha=None, k=1.0):
    LAST["h"] = np.asarray(h, np.float32)
    n = pbr.normal_from_height(np.asarray(h, np.float32), tile, k)
    ao = pbr.ao_from_height(np.asarray(h, np.float32))
    return np.clip(base, 0, 1) * (.55 + .45 * ao[..., None]), n, np.clip(rough, .03, 1), alpha


def ruin(r):
    """Weathered Ayutthaya brick: thin old bricks, eroded joints, soot, lichen."""
    rows, cols = 16, 6
    y, x = np.mgrid[0:N, 0:N] / N
    wob = (noise(r, 2, 2, 12) - .5) * .012
    v = (y + wob) * rows
    row = np.floor(v).astype(int) % rows
    u = (x + (noise(r, 2, 2, 12) - .5) * .01) * cols + (row % 2) * .5
    col = np.floor(u).astype(int) % cols
    fy, fx = v % 1, u % 1
    e = np.minimum(np.minimum(fy, 1 - fy) / rows, np.minimum(fx, 1 - fx) / cols)
    inside = np.clip((e - .0035 - .004 * noise(r, 1, 6)) / .006, 0, 1)
    tone = r.uniform(.65, 1.15, (rows, cols))[row, col][..., None]
    base = mix([.36, .29, .24], np.array([.60, .32, .21]) * tone, inside)
    base = mix(base, [.17, .15, .13], .6 * np.clip(noise(r, 2.4) * 2.2 - 1.15, 0, 1))
    base = mix(base, [.48, .47, .36], .5 * np.clip(noise(r, 1.8, 3) * 2.6 - 1.6, 0, 1))
    return pack(base * (.85 + .3 * noise(r, 1, 8)[..., None]), inside * .016 * r.uniform(.6, 1, (rows, cols))[row, col] + noise(r, 1.2, 8) * .004, .92 - .1 * inside, 1.0)


def stucco(r):
    crack = np.abs(noise(r, 2.2, 2) - .5) < .006
    dirt = np.clip(noise(r, 2.3, 1, None, (1, 4)) * 1.9 - .7, 0, 1)
    base = mix(mix([.66, .62, .54], [.25, .23, .20], dirt * .75), [.2, .17, .14], crack * .8)
    peel = np.clip((noise(r, 2.1, 2) - .66) * 14, 0, 1)
    return pack(mix(base, [.50, .28, .19], peel), noise(r, 1.5, 4) * .008 - peel * .01 - crack * .004, .93 + 0 * dirt, 2.0)


def corrugated(r):
    x = np.arange(N)[None] / N
    w = np.sin(x * 2 * np.pi * 39)                                           # 13 waves a metre
    rust = np.clip(noise(r, 2.2, 1, None, (1, 3)) * 2.4 - 1.62, 0, .45)
    return pack(mix(np.full((N, N, 3), .86) * (.93 + .07 * noise(r, 1)[..., None]), [.42, .22, .12], rust), np.repeat(w * .009, N, 0), .42 + .4 * rust, 1.0)


def gold(r):
    d = noise(r, 1.8)
    return pack(mix([1, .74, .27], [.72, .44, .12], np.clip(d * 1.7 - .8, 0, 1)), noise(r, 1.2, 8) * .002, .24 + .2 * d, 1.0)


def bark(r):
    a = noise(r, 1.6, 3, None, (1, 5))
    return pack(mix([.20, .15, .11], [.47, .39, .31], a), a * .03, .95 + 0 * a, 1.2)


def rooftile(r):
    """Overlapping flat-curved clay tiles, near white so that the model tint gives the colour."""
    y, x = np.mgrid[0:N, 0:N] / N
    ro, co = 6, 8
    v = y * ro
    row = np.floor(v).astype(int)
    u = x * co + (row % 2) * .5
    f, g = v % 1, u % 1
    t = r.uniform(.72, 1.05, (ro, co))[row % ro, np.floor(u).astype(int) % co]
    dome = np.sqrt(np.clip(1 - (2 * g - 1) ** 2, 0, 1))
    h = f * .02 + dome * .016
    sh = np.clip(f * 6, .35, 1) * np.clip(dome * 2.2, .45, 1)
    a = noise(r, 2)
    return pack(np.full((N, N, 3), .9) * (t * sh * (.8 + .25 * a))[..., None], h, .72 - .2 * a, 1.6)


def glass(r):
    a = noise(r, 2)
    return pack(mix([.16, .21, .24], [.25, .31, .34], a), a * 0, .08 + .08 * a, 2.0)


def window(r):
    """Pane with dim curtains behind: seen from outside by day, lit at night by the game."""
    y, x = np.mgrid[0:N, 0:N] / N
    c = .5 + .5 * np.sin(x * 2 * np.pi * 14 + 2 * noise(r, 2))
    side = np.clip((np.abs(x - .5) - .24) * 9, 0, 1)
    base = mix([.13, .17, .20], np.array([.55, .53, .47]) * (.6 + .4 * c[..., None]), side * .8)
    return pack(base, c * 0, .1 + .12 * side, 1.5)


def shutter(r):
    y = np.arange(N)[:, None] / N
    s = (y * 14) % 1
    a = noise(r, 2)
    return pack(np.full((N, N, 3), .88) * (.88 + .12 * a[..., None]), np.repeat(np.sqrt(np.clip(s * (1 - s) * 4, 0, 1)) * .012, N, 1), .5 + .1 * a, 1.0)


def sprites(paint, r, spread=10):
    """Paint leaves at 2x, then grow their colour under the transparent area so mip-maps have no dark edge."""
    im = Image.new("RGBA", (2 * N, 2 * N), (0, 0, 0, 0))
    paint(ImageDraw.Draw(im), r, 2 * N)
    im = im.resize((N, N), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255
    A, C = a[..., 3], a[..., :3] * a[..., 3:]
    w = A.copy()
    acc = C.copy()
    for k in (2, 6, 18, 60, 160):
        b = np.stack([pbr.gblur(acc[..., i], k) for i in range(3)], -1)
        bw = pbr.gblur(w, k) + 1e-7
        C += (b / bw[..., None]) * (1 - np.clip(w * 4, 0, 1))[..., None] * (C.sum(-1, keepdims=True) == 0)
    col = np.where(A[..., None] > .5, a[..., :3], np.clip(b / bw[..., None], 0, 1))
    h = pbr.gblur(A, 2) * .01
    return col, pbr.normal_from_height(h.astype(np.float32), 1.0), .75 - .1 * A, A


def poly(d, x, y, ang, L, W, col, n=8):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for s in (1, -1):
        for i in range(n + 1):
            t = i / n if s > 0 else 1 - i / n
            w = W * math.sin(math.pi * min(1, t * .92 + .04)) ** .8 * s
            pts.append((x + ca * L * t - sa * w, y + sa * L * t + ca * w))
    d.polygon(pts, col)
    d.line([(x, y), (x + ca * L * .9, y + sa * L * .9)], tuple(int(c * .86) for c in col[:3]) + (255,), 2 * K)


def leaf(r):
    def p(d, r, M):
        for i in range(520):
            q = i / 520
            a, rad = r.uniform(0, 2 * math.pi), M * .40 * math.sqrt(r.uniform(0, 1))
            x, y = M / 2 + rad * math.cos(a), M / 2 + rad * math.sin(a)
            g = .45 + .55 * q + r.uniform(-.1, .1)
            poly(d, x, y, a + r.uniform(-1.2, 1.2), M * r.uniform(.05, .085), M * .014, (int(96 * g), int(138 * g), int(46 * g), 255))
    return sprites(p, r)


def flower(r):
    def p(d, r, M):
        for i in range(260):
            a, rad = r.uniform(0, 6.28), M * .4 * math.sqrt(r.uniform(0, 1))
            x, y = M / 2 + rad * math.cos(a), M / 2 + rad * math.sin(a)
            if i % 3 == 0:
                for k in range(5):
                    poly(d, x, y, k * 1.257 + a, M * .035, M * .012, (238, 60 + int(60 * r.random()), 130, 255), 5)
            else:
                g = r.uniform(.5, 1)
                poly(d, x, y, r.uniform(0, 6.28), M * .06, M * .014, (int(80 * g), int(130 * g), int(50 * g), 255))
    return sprites(p, r)


def palm(r):
    def p(d, r, M):                                    # frond along +x (u), rib in the middle of v
        for i in range(74):
            t = i / 74
            x = M * (.02 + .95 * t)
            L = M * .47 * math.sin(math.pi * (t * .80 + .16)) ** .7
            for s in (1, -1):
                g = r.uniform(.7, 1.05)
                poly(d, x, M / 2, s * (1.28 - .75 * t + r.uniform(-.06, .06)), L, M * .0105, (int(92 * g), int(132 * g), int(48 * g), 255))
        d.line([(0, M / 2), (M * .97, M / 2)], (150, 150, 80, 255), 12 * K)
    return sprites(p, r)


def grassblade(r):
    def p(d, r, M):
        for i in range(170):
            x, g = r.uniform(.04, .96) * M, r.uniform(.6, 1.1)
            h, b = M * r.uniform(.35, .95), M * r.uniform(-.09, .09)
            c = (int(118 * g), int(142 * g), int(58 * g), 255)
            d.polygon([(x - 6 * K, M), (x + 6 * K, M), (x + b * .5 + 4 * K, M - h * .6), (x + b, M - h), (x + b * .5 - 4 * K, M - h * .6)], c)
    return sprites(p, r)


def sign(r):
    """Atlas: 2 columns x 8 rows of shop signs."""
    im = Image.new("RGB", (4 * N, 4 * N))
    d = ImageDraw.Draw(im)
    w, h = 2 * N, N // 2
    for i, (t, bg, fg) in enumerate(SIGNS):
        x, y = (i % 2) * w, (i // 2) * h
        d.rectangle([x, y, x + w, y + h], bg)
        d.rectangle([x + 14 * K, y + 14 * K, x + w - 14 * K, y + h - 14 * K], outline=fg, width=5 * K)
        s = 150 * K
        while True:
            f = ImageFont.truetype(FONT, s, layout_engine=ImageFont.Layout.RAQM)
            b = d.textbbox((0, 0), t, font=f, language="th")
            if b[2] - b[0] < w - 100 * K and b[3] - b[1] < h - 60 * K:
                break
            s -= 6 * K
        d.text((x + (w - b[2] - b[0]) / 2, y + (h - b[3] - b[1]) / 2), t, fg, font=f, language="th")
    a = np.asarray(im.resize((2 * N, 2 * N), Image.LANCZOS).resize((N, N), Image.LANCZOS), np.float32) / 255
    return a, np.dstack([np.zeros((N, N, 2)), np.ones((N, N))]), np.full((N, N), .45), None


def scatter(r, base, h, n, draw):
    """Draw n small things from above on a repeating ground, at 2x; draw(d, e, x, y, t): d = colours, e = heights, t = 0 (deepest) .. 1 (topmost)."""
    M = 2 * N
    im = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).resize((M, M), Image.BICUBIC)
    hm = Image.fromarray((np.clip(h, 0, 1) * 255).astype(np.uint8)).resize((M, M), Image.BICUBIC)
    d, e, pad = ImageDraw.Draw(im), ImageDraw.Draw(hm), M // 16
    for i in range(n):
        x, y, st = r.uniform(0, M), r.uniform(0, M), r.bit_generator.state
        for ox in (0, M, -M):
            for oy in (0, M, -M):
                if -pad < x + ox < M + pad and -pad < y + oy < M + pad:
                    r.bit_generator.state = st                                # the same thing again over the edge: no seam
                    draw(d, e, x + ox, y + oy, i / n)
    return [np.asarray(q.resize((N, N), Image.LANCZOS), np.float32) / 255 for q in (im, hm)]


def straw_line(d, e, x, y, L, w, a, bend, c, z):
    p = [(x + math.cos(a + bend * t) * L * t, y + math.sin(a + bend * t) * L * t) for t in (0, .35, .7, 1)]
    d.line(p[:3], c, w, "curve")
    d.line(p[2:], c, max(1, w - 1))
    e.line(p, z, w)


def ggrass(r):
    """Turf from above: blades lying over each other on dark soil, dry ones between, some bare patches (skill threejs-procedural-vegetation)."""
    a, b, c = noise(r, 2.2), noise(r, 1.6, 4), noise(r, .6, 30)
    dens = np.clip(b * 1.7 - .25, 0, 1)
    k = 2 * N / 1024
    def blade(d, e, x, y, t):
        q = dens[int(y / 2) % N, int(x / 2) % N]
        L, w, an, bend = r.uniform(18, 42) * k, max(1, round(r.uniform(1.6, 3.2) * k)), r.uniform(0, 6.28), r.uniform(-1, 1)
        g, dry, skip = (.70 + .36 * t) * r.uniform(.85, 1.12), r.uniform() < .16, r.uniform()
        if skip > .35 + .75 * q:
            return
        col = (168, 152, 92) if dry else [(108, 134, 54), (122, 142, 64), (92, 122, 48), (138, 148, 76)][int(r.integers(4))]
        straw_line(d, e, x, y, L, w, an, bend, tuple(int(min(255, v * g)) for v in col), int(60 + 180 * t))
    base = mix([.25, .27, .12], [.33, .33, .16], a) * (.7 + .5 * c[..., None])
    im, h = scatter(r, base, c * .2, 26000, blade)
    return pack(im, h * .035, .93 + 0 * a, 5.0)


def gdirt(r):
    """Dry ground: crumbs, pebbles and bits of straw."""
    a, c, f = noise(r, 2), noise(r, 1.1, 10), noise(r, .4, 60)
    k = 2 * N / 1024
    def bit(d, e, x, y, t):
        if r.uniform() < .22:
            g = r.uniform(.75, 1.1)
            straw_line(d, e, x, y, r.uniform(10, 34) * k, max(1, round(1.6 * k)), r.uniform(0, 6.28), r.uniform(-.6, .6), tuple(int(v * g) for v in (176, 152, 104)), 170)
            return
        q, g, s = r.exponential(1.6) * k + 1, r.uniform(.72, 1.18), r.uniform(.6, 1)
        col = tuple(int(min(255, v * g)) for v in [(138, 116, 90), (150, 134, 112), (122, 98, 74)][int(r.integers(3))])
        d.ellipse([x - q, y - q * s + 1, x + q, y + q * s + 1.5 * k], tuple(int(v * .5) for v in col))
        d.ellipse([x - q, y - q * s, x + q, y + q * s], col)
        e.ellipse([x - q, y - q * s, x + q, y + q * s], int(min(255, 150 + 16 * q / k)))
    im, h = scatter(r, mix([.40, .31, .215], [.56, .455, .33], a) * (.70 + .35 * c[..., None] + .22 * f[..., None]), .25 + .3 * c, 9000, bit)
    return pack(im, h * .03, .95 + 0 * a, 5.0)


def gpaddy(r):
    x = np.arange(N)[None] / N
    row = (.5 + .5 * np.sin(x * 2 * np.pi * 16)) * np.ones((N, 1))
    c, a = noise(r, .6, 25), noise(r, 2)
    base = mix([.22, .25, .10], mix([.36, .50, .13], [.52, .56, .20], a), np.clip(row * .8 + c * .5 - .2, 0, 1))
    return pack(base * (.8 + .3 * c[..., None]), row * .06 + c * .03, .9 + 0 * a, 4.0)


def asphalt(r):
    a, c = noise(r, 2.1), noise(r, .2, 60)
    crack = np.abs(noise(r, 2.3, 2) - .5) < .0025
    return pack(mix([.20, .20, .21], [.29, .285, .28], a) * (.78 + .44 * c[..., None]) * (1 - .4 * crack[..., None]), c * .006 - crack * .004, .88 - .1 * a, 3.0)


def paving(r):
    y, x = np.mgrid[0:N, 0:N] / N * 6
    e = np.minimum(np.minimum(x % 1, 1 - x % 1), np.minimum(y % 1, 1 - y % 1))
    t = r.uniform(.86, 1.06, (6, 6))[y.astype(int), x.astype(int)]
    s = np.clip(e / .03, 0, 1)
    return pack((mix([.36, .34, .31], [.66, .62, .56], s) * t[..., None]) * (.85 + .25 * noise(r, 1.4, 3)[..., None]), s * .006 + noise(r, 1, 10) * .002, .85 + 0 * s, 2.4)


def clay(r):
    """Fired clay of single roof tiles and pots, near white: the model tint gives the colour."""
    a, b = noise(r, 2), noise(r, 1, 12)
    stain = np.clip(noise(r, 2.3, 1, None, (1, 3)) * 2 - 1, 0, 1)
    return pack(mix(np.full((N, N, 3), .92) * (.74 + .26 * a + .12 * (b - .5))[..., None], [.42, .40, .36], stain * .55), b * .003 + noise(r, .6, 40) * .001, .78 - .15 * a, 1.0)


def soil(r):
    """Freshly turned field soil: clods and straw bits."""
    a, c = noise(r, 1.5, 5), noise(r, .8, 24)
    h = np.clip(a * 1.5 - .3, 0, 1) * .05 + c * .02
    return pack(mix([.17, .115, .075], [.40, .285, .19], np.clip(h / .06, 0, 1)) * (.8 + .4 * c[..., None]), h, .93 + 0 * a, 1.5)


def straw(r):
    a, b = noise(r, .9, 6, None, (1, 14)), noise(r, 1.4, 4, None, (1, 9))
    return pack(mix([.45, .33, .15], [.92, .78, .45], np.clip(a * 1.3 - .15, 0, 1)) * (.8 + .3 * b[..., None]), a * .012, .85 + 0 * a, .6)


def blade(r):
    """One leaf blade, near white-green: veins along v, midrib at u = .5. For modelled leaves (rice, banana, palm leaflets)."""
    y, x = np.mgrid[0:N, 0:N] / N
    v = .5 + .5 * np.cos(x * 2 * np.pi * 14)
    mid = np.exp(-((x - .5) / .035) ** 2)
    a = noise(r, 2)
    base = mix([.50, .66, .30], [.72, .82, .44], np.clip(.35 * v + .5 * a, 0, 1)) * (.85 + .2 * noise(r, 1, 10)[..., None])
    return pack(mix(base, [.85, .88, .60], mid * .7), v * .002 + mid * .01, .55 + .2 * a, .3)


def skin(r):
    a, b = noise(r, 1.8, 2), noise(r, .7, 60)
    return pack(np.stack([.93 + .05 * a, .90 + .07 * a, .88 + .08 * a], -1) * (.95 + .07 * b[..., None]), b * .0006, .52 + .12 * a, .25)


def feather(r):
    """One vane of a feather, near white: the shaft at u = .5, barbs that run up and outwards, a few splits. For modelled feathers."""
    y, x = np.mgrid[0:N, 0:N] / N
    d = np.abs(x - .5) * 2
    a, b = noise(r, 1.6), noise(r, 1, 8, None, (1, 5))
    barb = .5 + .5 * np.cos(2 * np.pi * (y * 34 + d * 9 + .7 * (a - .5)))
    shaft = np.exp(-((x - .5) / .016) ** 2)
    split = np.clip((b - .74) * 6, 0, 1) * np.clip(d * 1.6 - .3, 0, 1)
    c = .80 + .10 * barb + .10 * a - .20 * split - .10 * d ** 2
    return pack(mix(np.repeat(c[..., None], 3, 2), [.97, .95, .92], shaft * .75), barb * .0016 + shaft * .004 - split * .002, .58 + .16 * a + .1 * split, .05)


def one(a):
    i, name, spec = a
    r = np.random.default_rng(1000 + i)
    if isinstance(spec, str):
        base, n, rough, alpha = globals()[spec](r)
        if np.asarray(n).min() >= 0:
            n = np.asarray(n) * 1.0
    else:
        m, _, _, _ = pbr.generate({**spec, "name": name, "seed": 1000 + i}, N)
        base, n, rough, alpha = m["BaseColor"] * (.6 + .4 * m["AO"][..., None]), m["Normal"] * 2 - 1, m["Roughness"], None
    b = (np.clip(base, 0, 1) * 255 + .5).astype(np.uint8)
    if alpha is not None:
        b = np.dstack([b, (np.clip(alpha, 0, 1) * 255).astype(np.uint8)])
    d = paths.OUT / ("texu" if ULTRA else "tex")
    d.mkdir(parents=True, exist_ok=True)
    Image.fromarray(b).save(d / f"{name}_c.webp", quality=84, method=6, exact=True)
    nn = np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, rough])
    Image.fromarray((np.clip(nn, 0, 1) * 255 + .5).astype(np.uint8)).save(d / f"{name}_n.webp", quality=82, method=6)
    if ULTRA:                                              # height for relief mapping; flat for leaves, signs and glass
        h = np.asarray(m["Height"] if isinstance(spec, dict) else LAST.get("h", np.zeros((N, N))), np.float32)
        h = h if h.ndim == 2 and h.shape == (N, N) and alpha is None and name not in ("Sign", "Window", "Glass", "Blade") else np.ones((N, N), np.float32)
        lo, hi = np.percentile(h, [.5, 99.5])
        Image.fromarray((np.clip((h - lo) / (hi - lo), 0, 1) * 255 if hi - lo > 1e-6 else np.full((N, N), 255.)).astype(np.uint8)).save(d / f"{name}_h.webp", quality=80, method=6)
    return name


if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if a != "--ultra"]
    jobs = [(i, n, s) for i, (n, s) in enumerate(P.items()) if not want or n in want]
    with ProcessPoolExecutor(4) as ex:
        print(len(list(ex.map(one, jobs))), "layers")
    tiles = {"Fabric": .09, "RoofTile": 1.6, "Glass": 2, "RuinBrick": 1.6, "OldStucco": 3, "Corrugated": 3, "Gold": 1, "Bark": 1.2, "Leaf": 1, "Palm": 1, "Grass": 1, "Sign": 1, "Shutter": 1.4, "Window": 1,
             "GGrass": 5, "GDirt": 5, "GPaddy": 5, "Asphalt": 4, "Paving": 2.4, "Flower": 1, "Clay": 1, "Soil": 1.5, "Straw": .6, "Blade": 1, "Skin": .25, "Feather": .05}
    (paths.OUT / "layers.json").write_text(json.dumps([{"name": n, "tile": s["tile_m"] if isinstance(s, dict) and n != "Fabric" else tiles[n], "metal": METAL.get(n, 0)} for n, s in P.items()], indent=0))
