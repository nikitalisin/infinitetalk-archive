#!/usr/bin/env python3
"""Яркость/контраст/резкость по кадрам: одно окно vs два окна vs ИСХОДНИК.
Шов = ступенька у двухоконного там, где у одного окна и исходника её нет."""
import cv2
import numpy as np

W, H = 832, 480
OUT = '/home/nikitalisin/comfyui/ComfyUI/output'
SRC = '/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4'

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
        F.append(fr)
    cap.release()
    return F

runs = {
    'одно окно': load(f'{OUT}/test_7669_s8ss5_00001-audio.mp4'),
    'два окна ': load(f'{OUT}/test_7669_seam81_00001-audio.mp4'),
    'исходник ': load(SRC, True),
}

def stats(F, i):
    g = cv2.cvtColor(F[i], cv2.COLOR_BGR2GRAY).astype(np.float32)
    return g.mean(), g.std(), cv2.Laplacian(g, cv2.CV_32F).var()

print('кадр |      одно окно      |      два окна       |     исходник')
print('     |  ярк  контр  резк   |  ярк  контр  резк   |  ярк  контр  резк')
for i in range(77, 87):
    row = f'{i:4d} |'
    for k in ('одно окно', 'два окна ', 'исходник '):
        F = runs[k]
        if i < len(F):
            b, c, s = stats(F, i)
            row += f' {b:5.1f} {c:5.1f} {s:6.1f} |'
        else:
            row += '        -       |'
    print(row + ('  <== ГРАНИЦА' if i == 81 else ''))

print('\nступенька на границе (кадр 81 минус кадр 80):')
for k, F in runs.items():
    b0, c0, s0 = stats(F, 80)
    b1, c1, s1 = stats(F, 81)
    print(f'  {k}: ярк {b1-b0:+.2f}  контраст {c1-c0:+.2f}  резкость {s1-s0:+.1f}')
