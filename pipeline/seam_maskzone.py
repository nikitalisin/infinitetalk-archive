#!/usr/bin/env python3
"""Шов строго в зоне маски рта (union реальных масок SAM3), а не авто-bbox.

seam_local.py брал bbox топ-активных пикселей — на этом клипе он раздулся до 42%
кадра и мерил всё подряд. Здесь зона = union mask_*.png (>127), отресайженный к
выходному разрешению; разница считается только по пикселям маски.

Границы окон задаются явно списком (сэмплер сам решает раскладку — берём из лога).
  usage: seam_maskzone.py OUT1.mp4 OUT2.mp4
"""
import glob
import numpy as np
import cv2

MASK_DIR = "/home/nikitalisin/Downloads/keyframe_mask/7669_mouth_masks"
VIDS = [
    "/home/nikitalisin/comfyui/ComfyUI/output/mw_gateON_00001-audio.mp4",
    "/home/nikitalisin/comfyui/ComfyUI/output/mw_gateOFF_00001-audio.mp4",
]
BOUNDS = [121, 224]   # из лога: 3 окна 0..120 / 112..232 / хвост с 224

union = None
for p in sorted(glob.glob(MASK_DIR + "/mask_*.png")):
    m = cv2.imread(p, 0)
    union = (m > 127) if union is None else (union | (m > 127))
print(f"union масок: {union.mean()*100:.2f}% исходного кадра, {union.shape[1]}x{union.shape[0]}")

for vid in VIDS:
    cap = cv2.VideoCapture(vid)
    F = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        F.append(fr)
    cap.release()
    h, w = F[0].shape[:2]
    mz = cv2.resize(union.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST).astype(bool)
    npx = int(mz.sum())
    d = np.array([np.abs(F[i][mz].astype(np.float32) - F[i-1][mz].astype(np.float32)).mean()
                  for i in range(1, len(F))])
    med = float(np.median(d))
    print(f"\n=== {vid.split('/')[-1]}  кадров {len(F)}, зона {npx} px = {100*npx/(h*w):.2f}% кадра, медиана {med:.2f}")
    for b in BOUNDS:
        i = b - 1
        if 0 <= i < len(d):
            print(f"    стык на кадре {b}: {d[i]:.2f}  = x{d[i]/med:.2f} от медианы")
    top = np.argsort(-d)[:5]
    print("    топ-5 скачков в зоне (кадр перехода): " +
          ", ".join(f"{int(t)+1}:{d[t]:.2f}(x{d[t]/med:.2f})" for t in top))
