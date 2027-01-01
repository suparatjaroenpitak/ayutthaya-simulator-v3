"""The logo without its black ground. python tools/logo.py picture.jpg -> public/logo.webp"""
import sys
import cv2
import numpy as np

im = cv2.imread(sys.argv[1]).astype(np.float32)
top = im.max(2)
n, lab, st, _ = cv2.connectedComponentsWithStats((top < 24).astype(np.uint8))
ground = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 400])              # the ground and what it shows through between the letters
near = cv2.dilate(ground.astype(np.uint8), np.ones((9, 9))) > 0
a = np.where(near, np.clip((top - 10) / 42, 0, 1), 1)
rgb = np.clip(im / np.maximum(a, .05)[..., None], 0, 255)
rgb[near] = np.minimum(rgb[near], 255)
edge = near & (a < 1)
rgb[edge] = (38, 56, 4)                                                         # the dark green rim right to the edge: no black fringe
o = np.dstack([rgb, a * 255]).astype(np.uint8)
ys, xs = np.nonzero(a > .02)
o = o[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
w = 1200
o = cv2.resize(o, (w, round(o.shape[0] * w / o.shape[1])), interpolation=cv2.INTER_AREA)
cv2.imwrite("public/logo.webp", o, [cv2.IMWRITE_WEBP_QUALITY, 90])
print(o.shape)
