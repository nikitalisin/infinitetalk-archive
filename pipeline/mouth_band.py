#!/usr/bin/env python3
"""
Поджимает готовую маску головы до зоны РТА — покадрово, движение сохраняется.

Зачем: маска ref_target_masks задаёт, ГДЕ аудио перерисовывает пиксели под липсинк.
Бокс всей головы (~7-8% кадра) => движок перерисовывает всё лицо (глаза/лоб «плывут»).
Golden держал лицо маленьким кружком у рта. Здесь берём НИЖНЮЮ полосу бокса головы
(нос->подбородок) с горизонтальным поджатием => маска рта, но она по-прежнему едет
за головой каждый кадр (works на движущемся видео).

  ~/kf_venv/bin/python mouth_band.py --in masks_curly_d07 --out masks_curly_d07_mouth
"""
import argparse, os, glob, sys
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--in", dest="src", required=True, help="папка с mask_*.png (бокс головы)")
ap.add_argument("--out", required=True, help="папка для масок рта")
ap.add_argument("--frac", type=float, default=0.5,
                help="какую долю ВЫСОТЫ бокса оставить снизу (0.5 = нижняя половина: нос->подбородок)")
ap.add_argument("--inset", type=float, default=0.12,
                help="горизонтальный поджим с каждой стороны (доля ширины) — убрать щёки/уши, не цеплять соседа")
ap.add_argument("--drop-bottom", type=float, default=0.0,
                help="ещё отрезать снизу (доля высоты бокса) — если бокс уходит на шею")
args = ap.parse_args()

fs = sorted(glob.glob(os.path.join(args.src, "mask_*.png")))
if not fs:
    sys.exit(f"нет mask_*.png в {args.src}")
os.makedirs(args.out, exist_ok=True)

cov_before, cov_after, n_empty = [], [], 0
for f in fs:
    a = np.array(Image.open(f).convert("L"))
    H, W = a.shape
    out = np.zeros_like(a)
    ys, xs = np.where(a > 127)
    if len(xs) == 0:
        n_empty += 1
        Image.fromarray(out).save(os.path.join(args.out, os.path.basename(f)))
        continue
    x1, x2, y1, y2 = xs.min(), xs.max(), ys.min(), ys.max()
    bw, bh = x2 - x1, y2 - y1
    # нижняя полоса высотой frac от бокса головы = зона рта/челюсти
    ny1 = int(round(y1 + bh * (1.0 - args.frac)))
    ny2 = int(round(y2 - bh * args.drop_bottom))
    inx = int(round(bw * args.inset))
    nx1, nx2 = x1 + inx, x2 - inx
    if nx2 <= nx1 or ny2 <= ny1:  # вырожденный бокс — оставим как есть
        out = a.copy()
    else:
        out[ny1:ny2 + 1, nx1:nx2 + 1] = 255
    Image.fromarray(out).save(os.path.join(args.out, os.path.basename(f)))
    cov_before.append(len(xs) / (H * W) * 100)
    cov_after.append(int((out > 127).sum()) / (H * W) * 100)

print(f"OK: {len(fs)} масок -> {args.out}  (пустых {n_empty})")
if cov_before:
    print(f"покрытие: было ~{np.mean(cov_before):.1f}%  стало ~{np.mean(cov_after):.1f}%  "
          f"(frac={args.frac}, inset={args.inset})")
