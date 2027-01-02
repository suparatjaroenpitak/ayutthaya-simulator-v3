"""The picture that is shown where a link to the game is posted: a scene of the game with the logo.
node tools/ad/shots.cjs OUT cover && python tools/cover.py OUT/cover/0000.jpg -> public/cover.jpg (1200 x 630)"""
import sys
import cv2
import numpy as np

W, H = 1200, 630
p = cv2.imread(sys.argv[1]).astype(np.float32)
h = round(p.shape[1] * H / W)
y = round((p.shape[0] - h) * .35)
p = cv2.resize(p[y:y + h], (W, H), interpolation=cv2.INTER_AREA)
p = np.clip((p / 255 - .5) * 1.08 + .53, 0, 1)                      # a little clearer: it is mostly seen small
g = p.mean(2, keepdims=True)
p = np.clip(g + (p - g) * 1.15, 0, 1)
l = cv2.imread("public/logo.webp", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
w = 640
l = cv2.resize(l, (w, round(w * l.shape[0] / l.shape[1])), interpolation=cv2.INTER_AREA)
x, y = (W - w) // 2, H - l.shape[0] - 18
a = np.zeros((H, W), np.float32)
a[y:y + l.shape[0], x:x + w] = l[..., 3]
s = cv2.GaussianBlur(np.roll(a, 8, 0), (0, 0), 12)[..., None]
p *= 1 - .55 * s
c = np.zeros_like(p)
c[y:y + l.shape[0], x:x + w] = l[..., :3]
p = p * (1 - a[..., None]) + c * a[..., None]
cv2.imwrite("public/cover.jpg", (p * 255).round().astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])
