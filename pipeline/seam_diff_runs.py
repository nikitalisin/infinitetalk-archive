#!/usr/bin/env python3
"""Шов через расхождение двух прогонов с ОДНИМ seed: одно окно vs два окна.
До кадра 81 первое окно общее -> должны совпадать. Скачок расхождения = шов.
Плюс: яркость/контраст/резкость покадрово вокруг границы."""
import cv2
import numpy as np

W, H = 832, 480
OUT = '/home/nikitalisin/comfyui/ComfyUI/output'
KF = '/home/nikitalisin/Downloads/keyframe_mask'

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

A = load('test_7669_s8ss5_00001-audio.mp4')     # одно окно
B = load('test_7669_seam81_00001-audio.mp4')    # два окна, шов на 81
n = min(len(A), len(B))

print('РАСХОЖДЕНИЕ ДВУХ ПРОГОНОВ (один seed): до 81 общее окно, после — второе окно')
div = [np.abs(A[i] - B[i]).mean() for i in range(n)]
for i in range(74, 95):
    mark = '  <== ГРАНИЦА' if i == 81 else ''
    print(f'  кадр {i}: расхождение {div[i]:6.2f}{mark}')
print(f'  средн до 81: {np.mean(div[:81]):.2f} | после: {np.mean(div[81:]):.2f}')

print('\nПОКАДРОВО в двухоконном (яркость / контраст / резкость):')
for i in range(76, 90):
    g = cv2.cvtColor(B[i], cv2.COLOR_BGR2GRAY)
    mark = '  <== ГРАНИЦА' if i == 81 else ''
    print(f'  кадр {i}: ярк {g.mean():6.2f} | контраст {g.std():6.2f} | '
          f'резкость {cv2.Laplacian(g, cv2.CV_32F).var():7.1f}{mark}')

# полоса кадров 79..83 для глаз
strip = np.hstack([B[i] for i in range(79, 84)])
cv2.imwrite(f'{KF}/_seam81_strip.png', cv2.resize(strip, (strip.shape[1] // 2, strip.shape[0] // 2)))
# та же полоса из бесшовного
strip_a = np.hstack([A[i] for i in range(79, 84)])
cv2.imwrite(f'{KF}/_single_strip.png', cv2.resize(strip_a, (strip_a.shape[1] // 2, strip_a.shape[0] // 2)))
print('\nполосы кадров 79-83 -> _seam81_strip.png (со швом) и _single_strip.png (без)')
