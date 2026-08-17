"""Превью едущей маски: рисует тот же шейп, что нарисует CreateShapeImageOnPath
(центр = точка пути, square shape_width x shape_height), поверх исходного видео.

  ~/kf_venv/bin/python preview_path_mask.py --video ... --coords ... --w 260 --h 300
"""
import argparse
import json
import os

import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--video", required=True)
ap.add_argument("--coords", required=True)
ap.add_argument("--w", type=int, default=260)
ap.add_argument("--h", type=int, default=300)
ap.add_argument("--out", required=True)
a = ap.parse_args()

coords = json.loads(open(a.coords, encoding="utf-8").read().strip())
cap = cv2.VideoCapture(a.video)
W, H = int(cap.get(3)), int(cap.get(4))
N, fps = int(cap.get(7)), cap.get(5)
print(f"видео {W}x{H} {N}к {fps:.1f}fps, точек {len(coords)}")
if len(coords) != N:
    print(f"⚠ точек {len(coords)} != кадров {N}")

vw = cv2.VideoWriter(a.out, cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
still = []
for i in range(N):
    ok, fr = cap.read()
    if not ok:
        break
    c = coords[min(i, len(coords) - 1)]
    x1, y1 = c["x"] - a.w // 2, c["y"] - a.h // 2
    x2, y2 = c["x"] + a.w // 2, c["y"] + a.h // 2
    ov = fr.copy()
    cv2.rectangle(ov, (x1, y1), (x2, y2), (0, 255, 0), -1)
    fr = cv2.addWeighted(ov, 0.35, fr, 0.65, 0)
    cv2.rectangle(fr, (x1, y1), (x2, y2), (0, 255, 0), 2)
    cv2.putText(fr, f"{i}", (12, 34), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)
    if x1 < 0 or y1 < 0 or x2 > W or y2 > H:
        cv2.putText(fr, "OUT OF FRAME", (12, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
    vw.write(fr)
    if i in (0, N // 3, 2 * N // 3, N - 1):
        still.append((i, fr))
cap.release()
vw.release()

base = os.path.splitext(a.out)[0]
for i, fr in still:
    cv2.imwrite(f"{base}_f{i}.png", fr)

# доля кадра под маской = сколько токенов уйдёт под гейт
area = (a.w * a.h) / (W * H) * 100
print(f"готово: {a.out}  (+{len(still)} кадров png)")
print(f"площадь маски {a.w}x{a.h} = {area:.1f}% кадра")
