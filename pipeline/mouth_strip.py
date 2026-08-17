"""Полоса «рот цели»: кроп по трек-боксу из масок, ИСХОДНИК (верх) vs РЕЗУЛЬТАТ (низ).
  python mouth_strip.py <src> <result> <masks_dir> <кадр_старт> <шаг> <сколько>
"""
import sys, os, glob
import cv2
import numpy as np

src, res, mdir = sys.argv[1], sys.argv[2], sys.argv[3]
start = int(sys.argv[4]); step = int(sys.argv[5]); cnt = int(sys.argv[6])
MW, MH = 832, 480
TILE = 190

idxs = [start + i * step for i in range(cnt)]
masks = sorted(glob.glob(os.path.join(mdir, "mask_*.png")))


def read(path, want):
    cap = cv2.VideoCapture(path)
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    s = max(MW / W, MH / H); sw, sh = round(W * s), round(H * s)
    ox, oy = int((sw - MW) / 2), int((sh - MH) / 2)
    need = (W, H) != (MW, MH)
    got, i = {}, 0
    while i <= max(want):
        ok, f = cap.read()
        if not ok:
            break
        if i in want:
            if need:
                f = cv2.resize(f, (sw, sh), interpolation=cv2.INTER_LANCZOS4)[oy:oy + MH, ox:ox + MW]
            got[i] = f
        i += 1
    cap.release()
    return got


A, B = read(src, set(idxs)), read(res, set(idxs))
rows = [[], []]
for i in idxs:
    m = np.array(cv2.imread(masks[min(i, len(masks) - 1)], cv2.IMREAD_GRAYSCALE)) > 127
    ys, xs = np.where(m)
    cx, cy = (xs.min() + xs.max()) // 2, (ys.min() + ys.max()) // 2
    r = int(max(xs.max() - xs.min(), ys.max() - ys.min()) * 0.62)
    x1, y1 = max(0, cx - r), max(0, cy - r)
    x2, y2 = min(MW, cx + r), min(MH, cy + r)
    for k, src_frames in enumerate((A, B)):
        f = src_frames.get(i)
        t = np.zeros((TILE, TILE, 3), np.uint8) if f is None else \
            cv2.resize(f[y1:y2, x1:x2], (TILE, TILE), interpolation=cv2.INTER_CUBIC)
        if k == 0:
            cv2.putText(t, str(i), (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        rows[k].append(t)

strip = np.vstack([np.hstack(rows[0]), np.hstack(rows[1])])
cv2.putText(strip, "SRC", (6, TILE - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
cv2.putText(strip, "GEN", (6, 2 * TILE - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
out = "/mnt/c/Users/NikitaLisin/Downloads/MOUTH_strip.png"
cv2.imwrite(out, strip)
print("кадры:", idxs, "->", out)
