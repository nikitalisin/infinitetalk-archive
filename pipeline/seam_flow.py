#!/usr/bin/env python3
"""Рывок СОДЕРЖИМОГО на стыке: оптический поток между соседними кадрами.
Сравнивается с потоком в исходнике на тех же кадрах — избыток и есть шов."""
import os
import cv2
import numpy as np

W, H = 832, 480
OUT = '/home/nikitalisin/comfyui/ComfyUI/output'
SRC = '/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4'
RANGE = range(70, 95)

def load_gray(path, is_src=False):
    cap = cv2.VideoCapture(path)
    F = []
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if i > max(RANGE) + 1:
            break
        if is_src:
            h, w = fr.shape[:2]
            nw = int(round(w * H / h))
            r = cv2.resize(fr, (nw, H))
            x0 = max(0, (nw - W) // 2)
            fr = r[:, x0:x0 + W]
        elif (fr.shape[1], fr.shape[0]) != (W, H):
            fr = cv2.resize(fr, (W, H))
        F.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
        i += 1
    cap.release()
    return F

def flows(F):
    out = {}
    for i in RANGE:
        if i >= len(F):
            break
        fl = cv2.calcOpticalFlowFarneback(F[i-1], F[i], None, 0.5, 3, 21, 3, 5, 1.2, 0)
        out[i] = float(np.linalg.norm(fl, axis=2).mean())
    return out

S = flows(load_gray(SRC, True))
RUNS = [('одно окно 121', 'test_7669_s8ss5_00001-audio.mp4'),
        ('2 окна prev_latent', 'test_7669_seam81_00001-audio.mp4'),
        ('2 окна source_latent', 'test_7669_seam81_src_00001-audio.mp4'),
        ('2 окна generated (сток)', 'seam81_generated_00001-audio.mp4')]

for label, fn in RUNS:
    p = f'{OUT}/{fn}'
    if not os.path.exists(p):
        print(f'\n=== {label}: нет файла')
        continue
    G = flows(load_gray(p))
    base = np.median([G[i] - S.get(i, 0) for i in G if abs(i - 81) > 3])
    print(f'\n=== {label}   (избыток потока над исходником, фон {base:.3f})')
    for i in range(78, 86):
        if i not in G:
            continue
        exc = G[i] - S.get(i, 0)
        mark = '  <== ГРАНИЦА' if i == 81 else ''
        print(f'   кадр {i}: поток {G[i]:.3f} исх {S.get(i,0):.3f} избыток {exc:+.3f} (x{exc/base if base else 0:.2f}){mark}')
