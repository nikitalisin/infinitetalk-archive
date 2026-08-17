"""Аудит масок + union-бокс по сегментам (для ступенчатой маски CreateShapeMask).
  python seg_boxes.py [masks_dir] [segment] [N]
Печатает:
 - какие dirs содержат _preview_*.png (ловушка: VHS_LoadImagesPath сортирует ASCII,
   "_preview" < "mask", т.е. загрузятся ПРЕВЬЮ вместо масок)
 - по каждому сегменту union-бокс и бокс ключевого кадра + дрейф центра
"""
import os, sys, glob
import numpy as np
from PIL import Image

INP = "/home/nikitalisin/comfyui/ComfyUI/input"
print(f"{'dir':28s} {'all':>5s} {'prev':>5s} {'mask':>5s}  ЛОВУШКА")
for d in sorted(os.listdir(INP)):
    if not d.startswith("masks_"):
        continue
    fs = os.listdir(os.path.join(INP, d))
    prev = [f for f in fs if f.startswith("_preview")]
    msk = [f for f in fs if f.startswith("mask_")]
    flag = "<<< ПРЕВЬЮ ЗАГРУЗЯТСЯ ПЕРВЫМИ" if prev else ""
    print(f"{d:28s} {len(fs):5d} {len(prev):5d} {len(msk):5d}  {flag}")
print("=" * 60)

mdir = sys.argv[1] if len(sys.argv) > 1 else "masks_new"
seg = int(sys.argv[2]) if len(sys.argv) > 2 else 75
N = int(sys.argv[3]) if len(sys.argv) > 3 else 200

files = sorted(glob.glob(os.path.join(INP, mdir, "mask_*.png")))[:N]
im0 = np.array(Image.open(files[0]).convert("L"))
print(f"{mdir}: взято {len(files)} масок (только mask_*.png), маска {im0.shape[1]}x{im0.shape[0]}, сегмент {seg}")

s = 0
while s < len(files):
    chunk = files[s:s + seg]
    x0 = y0 = 10**9
    x1 = y1 = -1
    for f in chunk:
        a = np.array(Image.open(f).convert("L")) > 127
        ys, xs = np.where(a)
        if len(xs) == 0:
            continue
        x0 = min(x0, xs.min()); x1 = max(x1, xs.max())
        y0 = min(y0, ys.min()); y1 = max(y1, ys.max())
    a = np.array(Image.open(chunk[0]).convert("L")) > 127
    ys, xs = np.where(a)
    kx0, kx1, ky0, ky1 = xs.min(), xs.max(), ys.min(), ys.max()
    ucx, ucy = (x0 + x1) // 2, (y0 + y1) // 2
    kcx, kcy = (kx0 + kx1) // 2, (ky0 + ky1) // 2
    cov = 100.0 * (x1 - x0 + 1) * (y1 - y0 + 1) / (im0.shape[0] * im0.shape[1])
    print(f"seg {s:4d}-{s+len(chunk)-1:<4d} union cx={ucx:4d} cy={ucy:4d} w={x1-x0+1:4d} h={y1-y0+1:4d} cov={cov:4.1f}%"
          f" | key cx={kcx:4d} cy={kcy:4d} w={kx1-kx0+1:4d} h={ky1-ky0+1:4d}"
          f" | дрейф центра {abs(ucx-kcx):3d},{abs(ucy-kcy):3d}")
    s += seg
