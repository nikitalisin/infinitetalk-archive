"""Покадровое расхождение результата с исходником: где генерация перестаёт следовать видео."""
import sys

import cv2
import numpy as np

src, res = sys.argv[1], sys.argv[2]
cr = cv2.VideoCapture(res)
MW, MH = int(cr.get(3)), int(cr.get(4))


def frames(path, fit, n):
    cap = cv2.VideoCapture(path)
    W, H = int(cap.get(3)), int(cap.get(4))
    s = max(MW / W, MH / H)
    sw, sh = round(W * s), round(H * s)
    ox, oy = int((sw - MW) / 2), int((sh - MH) / 2)
    out = []
    while len(out) < n:
        ok, f = cap.read()
        if not ok:
            break
        if fit and (W, H) != (MW, MH):
            f = cv2.resize(f, (sw, sh), interpolation=cv2.INTER_LANCZOS4)[oy:oy + MH, ox:ox + MW]
        out.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32))
    cap.release()
    return out


A, B = frames(src, True, 300), frames(res, False, 300)
n = min(len(A), len(B))
d = [float(np.abs(A[i] - B[i]).mean()) for i in range(n)]
print(f"кадров сравнено: {n}\n")
print("кадры      среднее расхождение (0-255)")
for lo in range(0, n, 20):
    hi = min(lo + 20, n)
    bar = "#" * int(np.mean(d[lo:hi]))
    print(f"{lo:>3}-{hi - 1:<3}  {np.mean(d[lo:hi]):6.2f}  {bar}")
base = np.mean(d[:60])
for i, v in enumerate(d):
    if i > 20 and v > base * 2:
        print(f"\nрезкий отрыв начинается с кадра {i} "
              f"(расхождение {v:.2f} против {base:.2f} на первых 60 кадрах)")
        break
