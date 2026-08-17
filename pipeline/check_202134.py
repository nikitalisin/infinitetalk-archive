#!/usr/bin/env python3
"""202134: шов на границе окна + кто перерисован относительно исходника."""
import cv2, numpy as np
W, H = 832, 480

def load(fn, is_src=False):
    cap = cv2.VideoCapture(fn); F = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        if is_src:
            h, w = fr.shape[:2]; nw = int(round(w * H / h)); r = cv2.resize(fr, (nw, H))
            x0 = max(0, (nw - W) // 2); fr = r[:, x0:x0 + W]
        elif (fr.shape[1], fr.shape[0]) != (W, H):
            fr = cv2.resize(fr, (W, H))
        F.append(fr.astype(np.float32))
    cap.release(); return F

G = load('/home/nikitalisin/comfyui/ComfyUI/output/test_202134_silence_00001-audio.mp4')
S = load('/home/nikitalisin/Downloads/keyframe_mask/202134_src.mp4', True)
n = len(G)

d = [np.abs(G[i] - G[i-1]).mean() for i in range(1, n)]
med = float(np.median(d))
print(f'кадров={n}  фон межкадровой разницы={med:.2f}')
print(f'шов: пик на границе (79-84) = {max(d[78:84]):.2f} = x{max(d[78:84])/med:.1f} от фона')

# зоны лиц (832x480 после кропа из 1280x720: scale .666, сдвиг -10 по x)
FACES = {
    'ЦЕЛЬ красный (центр)': (365, 85, 470, 235),
    'сосед: девушка слева': (200, 110, 300, 215),
    'сосед: кудрявый справа': (555, 130, 660, 230),
}
m = min(n, len(S))
for k, (x1, y1, x2, y2) in FACES.items():
    delta = np.mean([np.abs(G[i][y1:y2, x1:x2] - S[i][y1:y2, x1:x2]).mean() for i in range(m)])
    print(f'{k:26s} перерисовка от исходника: {delta:.2f}')
