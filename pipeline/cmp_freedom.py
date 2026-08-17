#!/usr/bin/env python3
"""Артикуляция рта левой женщины при разной свободе модели."""
import glob
import cv2
import numpy as np

W, H = 832, 480
OUT = '/home/nikitalisin/comfyui/ComfyUI/output'
SRC = '/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4'

def load(path, is_src=False, limit=117):
    cap = cv2.VideoCapture(path)
    F = []
    while True:
        ok, fr = cap.read()
        if not ok or len(F) >= limit:
            break
        if is_src:
            h, w = fr.shape[:2]
            nw = int(round(w * H / h))
            r = cv2.resize(fr, (nw, H))
            x0 = max(0, (nw - W) // 2)
            fr = r[:, x0:x0 + W]
        elif (fr.shape[1], fr.shape[0]) != (W, H):
            fr = cv2.resize(fr, (W, H))
        F.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32))
    cap.release()
    return F

def band(dirname):
    u = np.zeros((H, W), np.uint8)
    for f in sorted(glob.glob(f'/home/nikitalisin/Downloads/keyframe_mask/{dirname}/mask_*.png')):
        m = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
        if m.shape != (H, W):
            m = cv2.resize(m, (W, H))
        u |= (m > 127).astype(np.uint8)
    ys, xs = np.nonzero(u)
    y0 = ys.min() + (ys.max() - ys.min()) // 2
    return xs.min(), y0, xs.max(), ys.max()

ZL = band('7669_leftwoman_masks')

def art(F, z):
    x1, y1, x2, y2 = z
    return float(np.mean([np.abs(F[i][y1:y2, x1:x2] - F[i-1][y1:y2, x1:x2]).mean()
                          for i in range(1, len(F))]))

runs = [('исходник (молчит)', SRC, True),
        ('свобода 3/8 (8/ss5)', f'{OUT}/leftwoman2_00001-audio.mp4', False),
        ('свобода 5/8 (8/ss3)', f'{OUT}/leftwoman3_ss3_00001-audio.mp4', False)]

print(f"{'прогон':22s} {'артикуляция рта':>16s}  {'прирост к исходнику':>20s}")
base = None
for label, p, is_src in runs:
    F = load(p, is_src)
    a = art(F, ZL)
    if base is None:
        base = a
    print(f'{label:22s} {a:16.2f}  {100*(a/base-1):19.0f}%')
