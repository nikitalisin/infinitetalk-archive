#!/usr/bin/env python3
"""A/B по start_step: сколько исходника выжило и шевелится ли рот у цели.

Две величины, которые надо читать вместе:
  collateral - расхождение с исходником ВНЕ рта (сопутствующая перерисовка, меньше = лучше)
  рот: движение - покадровое шевеление ВНУТРИ рта (артикуляция, ниже 1.0 = губы умерли)
"""
import cv2, glob, numpy as np

SRC = "/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4"
W, H, N = 832, 480, 233
CROP_X, CROP_W = 48, 3744          # замерено: corr 0.9988 против 0.9247 у растяжения

VARIANTS = [
    ("VAE floor",    "/home/nikitalisin/comfyui/ComfyUI/output/AB_floor_00001.mp4"),
    ("start_step 3", "/home/nikitalisin/comfyui/ComfyUI/output/pickface_7669_obj2_00001.mp4"),
    ("start_step 4", "/home/nikitalisin/comfyui/ComfyUI/output/AB_ss4_00001.mp4"),
    ("start_step 5", "/home/nikitalisin/comfyui/ComfyUI/output/AB_ss5_00001.mp4"),
]

roi = None
for p in sorted(glob.glob("/home/nikitalisin/Downloads/keyframe_mask/7669_mouth_masks/mask_*.png")):
    m = cv2.imread(p, 0) > 127
    roi = m if roi is None else (roi | m)
out = ~roi


def gray_frames(path, is_src=False, n=N):
    c = cv2.VideoCapture(path)
    F = []
    for _ in range(n):
        ok, f = c.read()
        if not ok:
            break
        if is_src:
            f = f[:, CROP_X:CROP_X + CROP_W]
        if (f.shape[1], f.shape[0]) != (W, H):
            f = cv2.resize(f, (W, H))
        F.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32))
    c.release()
    return F


def motion(F, mask):
    return float(np.mean([np.abs(F[i] - F[i - 1])[mask].mean() for i in range(1, len(F))]))


S = gray_frames(SRC, True)
s_sharp = float(np.mean([cv2.Laplacian(f, cv2.CV_32F).var() for f in S]))
s_mouth = motion(S, roi)

print("ROI рта: %.2f%% кадра   исходник: резкость %.0f, шевеление рта %.2f\n"
      % (100 * roi.mean(), s_sharp, s_mouth))
print("%-14s%12s%10s%16s" % ("вариант", "collateral", "резкость", "рот: движение"))
for name, path in VARIANTS:
    G = gray_frames(path)
    if not G:
        print("%-14s%12s" % (name, "НЕТ ФАЙЛА"))
        continue
    n = min(len(G), len(S))
    d = np.mean([np.abs(G[i] - S[i]) for i in range(n)], axis=0)
    sharp = float(np.mean([cv2.Laplacian(f, cv2.CV_32F).var() for f in G]))
    print("%-14s%12.2f%10.2f%15.2fx"
          % (name, d[out].mean(), sharp / s_sharp, motion(G, roi) / s_mouth))
