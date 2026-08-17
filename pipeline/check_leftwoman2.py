#!/usr/bin/env python3
"""leftwoman2: говорит ли левая женщина, молчат ли соседи."""
import glob
import cv2
import numpy as np

W, H = 832, 480
OUT = '/home/nikitalisin/comfyui/ComfyUI/output'
SRC = '/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4'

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

# зона рта цели = union её масок
mfiles = sorted(glob.glob('/home/nikitalisin/Downloads/keyframe_mask/7669_leftwoman_masks/mask_*.png'))
u = np.zeros((H, W), np.uint8)
for f in mfiles:
    m = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
    if m.shape != (H, W):
        m = cv2.resize(m, (W, H))
    u |= (m > 127).astype(np.uint8)
ys, xs = np.nonzero(u)
TZONE = (xs.min(), ys.min(), xs.max(), ys.max())
print(f'зона рта цели: {TZONE}')

ZONES = {
    'ЦЕЛЬ рот левой женщины': TZONE,
    'сосед: рот очкастой':    (389, 120, 531, 212),
    'сосед: мужики справа':   (690, 100, 832, 230),
}

S = None
for label, fn in [('НОВЫЙ (её маски)', 'leftwoman2_00001-audio.mp4'),
                  ('старый obj_id=0 ', 'leftwoman_obj0_00001-audio.mp4')]:
    G = load(f'{OUT}/{fn}')
    if S is None:
        S = load(SRC, True, limit=len(G))
    m = min(len(G), len(S))
    row = f'{label}: '
    for k, (x1, y1, x2, y2) in ZONES.items():
        d = np.mean([np.abs(G[i][y1:y2, x1:x2] - S[i][y1:y2, x1:x2]).mean() for i in range(m)])
        row += f'{k} {d:5.2f} | '
    print(row)
