#!/usr/bin/env python3
"""Финал: женщина слева со швом на 81, нода после фикса счётчика окон.
Проверяем: (1) говорит ли цель, (2) молчат ли соседи, (3) виден ли стык."""
import glob
import cv2
import numpy as np

W, H = 832, 480
OUT = '/home/nikitalisin/comfyui/ComfyUI/output'
SRC = '/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4'
FN = f'{OUT}/leftwoman_SEAM81_00001-audio.mp4'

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
    return xs.min(), ys.min() + (ys.max() - ys.min()) // 2, xs.max(), ys.max()

ZT = band('7669_leftwoman_masks')      # рот цели
ZN = (389, 166, 531, 212)              # рот очкастой (сосед)

def art(F, z):
    x1, y1, x2, y2 = z
    return float(np.mean([np.abs(F[i][y1:y2, x1:x2] - F[i-1][y1:y2, x1:x2]).mean()
                          for i in range(1, len(F))]))

G = load(FN)
S = load(SRC, True, limit=len(G))
print(f'кадров {len(G)}')
print(f"\n{'':26s} {'рот ЦЕЛИ':>10s} {'рот СОСЕДА':>12s}")
print(f"{'исходник (все молчат)':26s} {art(S, ZT):10.2f} {art(S, ZN):12.2f}")
print(f"{'НОВЫЙ (фикс, 2 окна)':26s} {art(G, ZT):10.2f} {art(G, ZN):12.2f}")
old = load(f'{OUT}/leftwoman3_ss3_00001-audio.mp4')
print(f"{'старый (баг, 1 окно)':26s} {art(old, ZT):10.2f} {art(old, ZN):12.2f}")

print('\nстык на кадре 81:')
g0, g1, g5 = G[80], G[81], G[85]
print(f'  Δярк {g1.mean()-g0.mean():+.2f}  Δконтр {g1.std()-g0.std():+.2f}  дрейф {g5.std()-g0.std():+.2f}')

def flow(A, i):
    a = A[i-1].astype(np.uint8); b = A[i].astype(np.uint8)
    fl = cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 3, 21, 3, 5, 1.2, 0)
    return float(np.linalg.norm(fl, axis=2).mean())
exc = {i: flow(G, i) - flow(S, i) for i in range(70, 95)}
base = np.median([v for k, v in exc.items() if abs(k - 81) > 3])
print(f'  поток: избыток на 81 = {exc[81]:+.3f} (x{exc[81]/base:.2f} от фона {base:.3f})')
