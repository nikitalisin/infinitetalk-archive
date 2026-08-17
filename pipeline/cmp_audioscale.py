#!/usr/bin/env python3
"""audio_scale 1.21 vs 3.0: артикуляция цели и не поехали ли соседи."""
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
    return xs.min(), ys.min() + (ys.max() - ys.min()) // 2, xs.max(), ys.max()

ZL = band('7669_leftwoman_masks')          # рот цели
ZG = (389, 166, 531, 212)                  # рот очкастой (сосед)

def art(F, z):
    x1, y1, x2, y2 = z
    return float(np.mean([np.abs(F[i][y1:y2, x1:x2] - F[i-1][y1:y2, x1:x2]).mean()
                          for i in range(1, len(F))]))

runs = [('исходник', SRC, True),
        ('audio_scale 1.21', f'{OUT}/leftwoman3_ss3_00001-audio.mp4', False),
        ('audio_scale 3.0 ', f'{OUT}/leftwoman4_as3p0_00001-audio.mp4', False)]

print(f"{'прогон':20s} {'рот ЦЕЛИ':>10s} {'прирост':>9s} {'рот соседа':>12s}")
b_t = b_n = None
for label, p, is_src in runs:
    F = load(p, is_src)
    t, n = art(F, ZL), art(F, ZG)
    if b_t is None:
        b_t, b_n = t, n
    print(f'{label:20s} {t:10.2f} {100*(t/b_t-1):8.0f}% {n:12.2f}')
