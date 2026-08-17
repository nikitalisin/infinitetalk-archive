#!/usr/bin/env python3
"""Левая женщина как цель: кто говорит + шов на 81 (тон и поток)."""
import cv2
import numpy as np

W, H = 832, 480
OUT = '/home/nikitalisin/comfyui/ComfyUI/output'
SRC = '/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4'
FN = f'{OUT}/leftwoman_obj0_00001-audio.mp4'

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
        F.append(fr.astype(np.float32))
    cap.release()
    return F

G = load(FN)
S = load(SRC, True, limit=len(G))
m = min(len(G), len(S))

ZONES = {
    'ЦЕЛЬ левая женщина': (150, 130, 300, 260),
    'сосед: очкастая':    (389, 120, 531, 212),
    'сосед: мужики спр.': (690, 100, 832, 230),
}
print('перерисовка относительно исходника (0 = не тронут):')
for k, (x1, y1, x2, y2) in ZONES.items():
    d = np.mean([np.abs(G[i][y1:y2, x1:x2] - S[i][y1:y2, x1:x2]).mean() for i in range(m)])
    print(f'  {k:22s} {d:6.2f}')

def st(i):
    g = cv2.cvtColor(G[i], cv2.COLOR_BGR2GRAY).astype(np.float32)
    return g.mean(), g.std()
b0, c0 = st(80); b1, c1 = st(81); _, c5 = st(85)
print(f'\nшов, тон: Δярк {b1-b0:+.2f}  Δконтр {c1-c0:+.2f}  дрейф {c5-c0:+.2f}')

gr = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.uint8) for f in G[70:95]]
gs = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.uint8) for f in S[70:95]]
def flow(A, i):
    fl = cv2.calcOpticalFlowFarneback(A[i-1], A[i], None, 0.5, 3, 21, 3, 5, 1.2, 0)
    return float(np.linalg.norm(fl, axis=2).mean())
exc = {70+i: flow(gr, i) - flow(gs, i) for i in range(1, len(gr))}
base = np.median([v for k, v in exc.items() if abs(k - 81) > 3])
print(f'шов, поток: избыток на 81 = {exc[81]:+.3f} (x{exc[81]/base:.2f} от фона {base:.3f})')
