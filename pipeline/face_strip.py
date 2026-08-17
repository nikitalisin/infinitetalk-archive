"""Лента крупных планов лица цели по всей длине: видно качество, рот и артефакты."""
import json
import sys

import cv2
import numpy as np

res, coords_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
idxs = [int(v) for v in sys.argv[4].split(",")]
CROP = int(sys.argv[5]) if len(sys.argv) > 5 else 260
ZOOM = 2

coords = json.loads(open(coords_path, encoding="utf-8").read().strip())
cap = cv2.VideoCapture(res)
MW, MH = int(cap.get(3)), int(cap.get(4))
s = max(MW / 1280, MH / 720)
ox, oy = (round(1280 * s) - MW) / 2, (round(720 * s) - MH) / 2

got, i = {}, 0
while i <= max(idxs):
    ok, f = cap.read()
    if not ok:
        break
    if i in idxs:
        got[i] = f
    i += 1
cap.release()

cw = round(CROP * s)
tiles = []
for i in idxs:
    if i not in got:
        continue
    p = coords[min(i, len(coords) - 1)]
    cx, cy = round(p["x"] * s - ox), round(p["y"] * s - oy)
    x1, y1 = max(0, cx - cw // 2), max(0, cy - cw // 2)
    x2, y2 = min(MW, x1 + cw), min(MH, y1 + cw)
    t = got[i][y1:y2, x1:x2]
    t = cv2.resize(t, (cw * ZOOM, cw * ZOOM), interpolation=cv2.INTER_NEAREST)
    cv2.putText(t, str(i), (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
    tiles.append(t)

per = 5
rows = []
for r in range(0, len(tiles), per):
    chunk = tiles[r:r + per]
    h = max(t.shape[0] for t in chunk)
    chunk = [cv2.copyMakeBorder(t, 0, h - t.shape[0], 0, 0, cv2.BORDER_CONSTANT) for t in chunk]
    while len(chunk) < per:
        chunk.append(np.zeros_like(chunk[0]))
    rows.append(np.hstack(chunk))
cv2.imwrite(out, np.vstack(rows))
print(f"{out}: {len(tiles)} планов, кроп {cw}px -> x{ZOOM}")
