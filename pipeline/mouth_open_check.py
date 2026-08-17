#!/usr/bin/env python3
"""Артикуляция: насколько сильно рот МЕНЯЕТСЯ ВО ВРЕМЕНИ внутри маски цели.
Говорящий рот = высокая дисперсия по времени, молчащий = как в исходнике."""
import glob
import cv2
import numpy as np

W, H = 832, 480
OUT = '/home/nikitalisin/comfyui/ComfyUI/output'
SRC = '/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4'

def load(path, is_src=False, limit=None):
    cap = cv2.VideoCapture(path)
    F = []
    while True:
        ok, fr = cap.read()
        if not ok or (limit and len(F) >= limit):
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
    # нижняя половина union = сам рот
    y0 = ys.min() + (ys.max() - ys.min()) // 2
    return xs.min(), y0, xs.max(), ys.max()

ZL = band('7669_leftwoman_masks')     # рот левой женщины
ZG = band('7669_mouth_masks')         # рот очкастой
print('зона рта левой:', ZL, '| очкастой:', ZG)

runs = {
    'исходник':          load(SRC, True, limit=117),
    'НОВЫЙ её маски':    load(f'{OUT}/leftwoman2_00001-audio.mp4'),
    'старый obj_id=0':   load(f'{OUT}/leftwoman_obj0_00001-audio.mp4'),
    'цель=очкастая':     load(f'{OUT}/test_7669_s8ss5_00001-audio.mp4'),
}

def articulation(F, z):
    x1, y1, x2, y2 = z
    d = [np.abs(F[i][y1:y2, x1:x2] - F[i-1][y1:y2, x1:x2]).mean() for i in range(1, min(len(F), 117))]
    return float(np.mean(d))

print(f"\n{'прогон':20s} {'рот ЛЕВОЙ':>12s} {'рот очкастой':>14s}")
for k, F in runs.items():
    print(f'{k:20s} {articulation(F, ZL):12.2f} {articulation(F, ZG):14.2f}')
