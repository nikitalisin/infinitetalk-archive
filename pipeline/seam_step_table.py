#!/usr/bin/env python3
"""Ступенька тона на границе окна (кадр 81 минус 80) по всем прогонам."""
import os
import cv2
import numpy as np

W, H = 832, 480
OUT = '/home/nikitalisin/comfyui/ComfyUI/output'
SRC = '/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4'

RUNS = [
    ('исходник (эталон)',            SRC, True),
    ('одно окно 121',                f'{OUT}/test_7669_s8ss5_00001-audio.mp4', False),
    ('2 окна, prev_latent',          f'{OUT}/test_7669_seam81_00001-audio.mp4', False),
    ('2 окна, source_latent',        f'{OUT}/test_7669_seam81_src_00001-audio.mp4', False),
    ('2 окна, БЕЗ старого гейта194', f'{OUT}/seam81_nogate194_00001-audio.mp4', False),
]

def frames(path, is_src, idx):
    cap = cv2.VideoCapture(path)
    got = {}
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if i in idx:
            if is_src:
                h, w = fr.shape[:2]
                nw = int(round(w * H / h))
                r = cv2.resize(fr, (nw, H))
                x0 = max(0, (nw - W) // 2)
                fr = r[:, x0:x0 + W]
            elif (fr.shape[1], fr.shape[0]) != (W, H):
                fr = cv2.resize(fr, (W, H))
            got[i] = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)
        i += 1
        if i > max(idx):
            break
    cap.release()
    return got

print('ступенька на границе окна (кадр 81 − кадр 80) и дрейф (85 − 80):')
print(f"{'прогон':32s} {'Δярк':>7s} {'Δконтр':>8s} {'Δрезк':>8s} | {'дрейф контр':>12s}")
for label, path, is_src in RUNS:
    if not os.path.exists(path):
        print(f'{label:32s}  — нет файла')
        continue
    F = frames(path, is_src, {80, 81, 85})
    if 85 not in F:
        print(f'{label:32s}  — мало кадров')
        continue
    b0, c0, s0 = F[80].mean(), F[80].std(), cv2.Laplacian(F[80], cv2.CV_32F).var()
    b1, c1, s1 = F[81].mean(), F[81].std(), cv2.Laplacian(F[81], cv2.CV_32F).var()
    c5 = F[85].std()
    print(f'{label:32s} {b1-b0:+7.2f} {c1-c0:+8.2f} {s1-s0:+8.1f} | {c5-c0:+12.2f}')
