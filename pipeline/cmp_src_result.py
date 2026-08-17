"""Исходник vs результат в одной сетке. Исходник приводится к геометрии генерации
точно так же, как это делает ImageResizeKJv2 (scale by max + центральный кроп).
"""
import sys

import cv2
import numpy as np

src, res, out = sys.argv[1], sys.argv[2], sys.argv[3]
idxs = [int(v) for v in sys.argv[4].split(",")]

cr = cv2.VideoCapture(res)
MW, MH = int(cr.get(3)), int(cr.get(4))


def grab(path, idxs, fit):
    cap = cv2.VideoCapture(path)
    W, H = int(cap.get(3)), int(cap.get(4))
    s = max(MW / W, MH / H)
    sw, sh = round(W * s), round(H * s)
    ox, oy = int((sw - MW) / 2), int((sh - MH) / 2)
    got, i = {}, 0
    while i <= max(idxs):
        ok, f = cap.read()
        if not ok:
            break
        if i in idxs:
            if fit and (W, H) != (MW, MH):
                f = cv2.resize(f, (sw, sh), interpolation=cv2.INTER_LANCZOS4)[oy:oy + MH, ox:ox + MW]
            got[i] = f
        i += 1
    cap.release()
    return got


A, B = grab(src, idxs, True), grab(res, idxs, False)
rows = []
for i in idxs:
    if i not in A or i not in B:
        continue
    a, b = A[i].copy(), B[i].copy()
    for img, tag in ((a, f"SRC {i}"), (b, f"GEN {i}")):
        cv2.putText(img, tag, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
    rows.append(np.hstack([a, np.full((MH, 4, 3), 255, np.uint8), b]))
cv2.imwrite(out, np.vstack(rows))
print(f"{out}: {len(rows)} пар, {MW}x{MH}")
