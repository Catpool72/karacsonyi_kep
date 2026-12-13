#!/usr/bin/env python3
"""render_lin.npy -> TVC 16 színű kép (128x240) -> photo_data.inc (LZ) + docs/tvc_preview.png
Hibaszórásos (Floyd–Steinberg, kígyózó) dithering lineáris fényben, meleg színekre szűkített
palettával és hibakorlátozással (tiszta feketék, kevés színes szemcse)."""
import numpy as np, cv2
from tvclib import pbyte
from lz import lz_encode, lz_decode
GAIN, BLACK, STRENGTH, CLAMP = 1.8, 0.003, 0.85, 0.2
BLK, BLU, RED, MAG, GRN, CYN, BRN, GRY = range(8)
LBLU, LRED, LMAG, LGRN, LCYN, YEL, WHT = range(9, 16)
PAL = [BLK, RED, GRN, BRN, GRY, LRED, LGRN, YEL, WHT]
def palrgb(c):
    i, g, r, b = (c >> 3) & 1, (c >> 2) & 1, (c >> 1) & 1, c & 1
    v = 1.0 if i else 146 / 255
    return np.array([r * v, g * v, b * v])
def s2l(v): return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
lin = np.load("render_lin.npy")
img = cv2.resize(lin, (128, 240), interpolation=cv2.INTER_AREA)       # 8x4-es blokkok átlaga
src = np.clip(img * GAIN - BLACK, 0, None) / (1 - BLACK)
P = s2l(np.array([palrgb(c) for c in PAL]))
err = src.astype(np.float64).copy()
idx = np.zeros((240, 128), np.int32)
wgt = np.array([0.35, 0.50, 0.15]) * 3
for y in range(240):
    d = 1 if y % 2 == 0 else -1
    for x in (range(128) if d == 1 else range(127, -1, -1)):
        c = err[y, x]
        k = int(np.argmin((((P - c) ** 2) * wgt).sum(1)))
        idx[y, x] = PAL[k]
        e = np.clip((c - P[k]) * STRENGTH, -CLAMP, CLAMP)
        for dx, dy, f in ((d, 0, 7 / 16), (-d, 1, 3 / 16), (0, 1, 5 / 16), (d, 1, 1 / 16)):
            xx, yy = x + dx, y + dy
            if 0 <= xx < 128 and yy < 240:
                err[yy, xx] += e * f
raw = bytearray(pbyte(int(idx[y, 2 * xb]), int(idx[y, 2 * xb + 1])) for y in range(240) for xb in range(64))
c = lz_encode(raw)
assert lz_decode(c, len(raw)) == raw
open("photo_data.inc", "w").write("IMG_PHOTO:\n" + "\n".join("        db " + ",".join(str(v) for v in c[i:i + 24]) for i in range(0, len(c), 24)) + "\n")
rgb = np.array([palrgb(k) for k in range(16)])[idx]
cv2.imwrite("tvc_preview.png", cv2.cvtColor(cv2.resize((rgb * 255).astype(np.uint8), (512, 480), interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
print(f"kép: {len(c)} bájt")
