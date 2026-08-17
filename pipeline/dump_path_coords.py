"""Снимает покадровые боксы с mask_*.png и пишет координаты центров
в формате KJNodes CreateShapeImageOnPath (тот же JSON, что у SplineEditor)."""
import glob, json, os, sys

import cv2
import numpy as np

mask_dir = sys.argv[1]
out_txt = sys.argv[2]

files = sorted(glob.glob(os.path.join(mask_dir, "mask_*.png")))
if not files:
    sys.exit(f"нет mask_*.png в {mask_dir}")

coords, ws, hs = [], [], []
for f in files:
    m = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
    ys, xs = np.nonzero(m > 127)
    if len(xs) == 0:
        coords.append(coords[-1] if coords else {"x": 0, "y": 0})
        continue
    x1, x2, y1, y2 = xs.min(), xs.max(), ys.min(), ys.max()
    coords.append({"x": int((x1 + x2) / 2), "y": int((y1 + y2) / 2)})
    ws.append(x2 - x1 + 1)
    hs.append(y2 - y1 + 1)

with open(out_txt, "w") as fh:
    fh.write(json.dumps(coords))

print(f"кадров: {len(coords)}")
print(f"ширина бокса: min {min(ws)} / max {max(ws)} / средняя {int(np.mean(ws))}")
print(f"высота бокса: min {min(hs)} / max {max(hs)} / средняя {int(np.mean(hs))}")
print(f"старт {coords[0]}  финиш {coords[-1]}")
print(f"коорд-строка -> {out_txt}")
