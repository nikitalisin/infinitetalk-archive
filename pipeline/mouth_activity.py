#!/usr/bin/env python3
"""Липсинк: насколько рот цели отличается от исходника (0 = не тронут)."""
import os
import cv2
import numpy as np

W, H = 832, 480
OUT = '/home/nikitalisin/comfyui/ComfyUI/output'
SRC = '/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4'
ZONE = (389, 120, 531, 212)   # union масок рта очкастой

def load(path, is_src=False):
    cap = cv2.VideoCapture(path)
    F = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if is_src:
            h, w = fr.shape[:2]
            nw = int(round(w * H / h))
            r = cv2.resize(fr, (nw, H))
            x0 = max(0, (nw - W) // 2)
            fr = r[:, x0:x0 + W]
        elif (fr.shape[1], fr.shape[0]) != (W, H):
            fr = cv2.resize(fr, (W, H))
        F.append(fr.astype(np.float32))
    cap.release()
    return F

S = load(SRC, True)
x1, y1, x2, y2 = ZONE
for label, fn in [('одно окно 121', 'test_7669_s8ss5_00001-audio.mp4'),
                  ('2 окна prev_latent', 'test_7669_seam81_00001-audio.mp4'),
                  ('2 окна source_latent', 'test_7669_seam81_src_00001-audio.mp4'),
                  ('2 окна generated (сток)', 'seam81_generated_00001-audio.mp4')]:
    p = f'{OUT}/{fn}'
    if not os.path.exists(p):
        print(f'{label:26s} — нет файла')
        continue
    G = load(p)
    m = min(len(G), len(S))
    d = [np.abs(G[i][y1:y2, x1:x2] - S[i][y1:y2, x1:x2]).mean() for i in range(m)]
    print(f'{label:26s} рот: средн {np.mean(d):5.2f}  макс {np.max(d):5.2f}')
