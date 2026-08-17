#!/usr/bin/env python3
"""Шов на кадре 81: полнокадрово И в зоне рта (union масок), одно окно vs два."""
import glob
import cv2
import numpy as np

W, H = 832, 480
OUT = '/home/nikitalisin/comfyui/ComfyUI/output'

mfiles = sorted(glob.glob('/home/nikitalisin/Downloads/keyframe_mask/7669_mouth_masks/mask_*.png'))
union = np.zeros((H, W), np.uint8)
for f in mfiles:
    m = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
    if m.shape != (H, W):
        m = cv2.resize(m, (W, H))
    union |= (m > 127).astype(np.uint8)
ys, xs = np.nonzero(union)
y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
print(f'зона рта (union масок): x {x0}-{x1}, y {y0}-{y1} = {100*union.mean():.2f}% кадра')

def load(fn):
    cap = cv2.VideoCapture(f'{OUT}/{fn}')
    F = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if (fr.shape[1], fr.shape[0]) != (W, H):
            fr = cv2.resize(fr, (W, H))
        F.append(fr.astype(np.float32))
    cap.release()
    return F

for tag, fn in [('одно окно 121', 'test_7669_s8ss5_00001-audio.mp4'),
                ('ДВА окна 81  ', 'test_7669_seam81_00001-audio.mp4')]:
    G = load(fn)
    n = len(G)
    dz = [np.abs(G[i][y0:y1+1, x0:x1+1] - G[i-1][y0:y1+1, x0:x1+1]).mean() for i in range(1, n)]
    mz = float(np.median(dz))
    print(f'\n{tag}  зона рта: фон {mz:.2f}')
    for i in range(78, 86):
        mark = '  <== ГРАНИЦА ОКНА' if i == 81 else ''
        print(f'   кадр {i}: {dz[i-1]:6.2f} (x{dz[i-1]/mz:.2f}){mark}')
