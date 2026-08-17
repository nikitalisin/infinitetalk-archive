#!/usr/bin/env python3
"""Три окна: обе границы (тон + поток) против исходника."""
import cv2
import numpy as np

W, H = 832, 480
OUT = '/home/nikitalisin/comfyui/ComfyUI/output'
SRC = '/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4'
FN = f'{OUT}/win3_stock_00001-audio.mp4'
BOUND = [81, 153]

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
        F.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
    cap.release()
    return F

G = load(FN)
S = load(SRC, True, limit=len(G))
print(f'кадров: {len(G)} (ожидались 3 окна, границы {BOUND})')

print('\nТОН — ступенька на границе (кадр B минус B−1) и дрейф (B+4 минус B−1):')
for b in BOUND:
    g0, g1, g5 = G[b-1].astype(np.float32), G[b].astype(np.float32), G[b+4].astype(np.float32)
    s0, s1 = S[b-1].astype(np.float32), S[b].astype(np.float32)
    print(f'  граница {b}: Δярк {g1.mean()-g0.mean():+.2f}  Δконтр {g1.std()-g0.std():+.2f}  '
          f'дрейф {g5.std()-g0.std():+.2f}   | исходник Δярк {s1.mean()-s0.mean():+.2f} Δконтр {s1.std()-s0.std():+.2f}')

def flow(A, i):
    fl = cv2.calcOpticalFlowFarneback(A[i-1], A[i], None, 0.5, 3, 21, 3, 5, 1.2, 0)
    return float(np.linalg.norm(fl, axis=2).mean())

print('\nПОТОК — избыток над исходником (фон = медиана вне границ):')
idx = range(60, min(len(G), 175))
exc = {i: flow(G, i) - flow(S, i) for i in idx}
base = np.median([v for k, v in exc.items() if all(abs(k - b) > 3 for b in BOUND)])
print(f'  фон {base:.3f}')
for b in BOUND:
    for i in (b-1, b, b+1):
        mark = '  <== ГРАНИЦА' if i == b else ''
        print(f'  кадр {i}: избыток {exc[i]:+.3f} (x{exc[i]/base:.2f}){mark}')
top = sorted(exc.items(), key=lambda kv: -kv[1])[:5]
print('  топ-5 скачков всего клипа:', [(k, round(v/base, 2)) for k, v in top])
