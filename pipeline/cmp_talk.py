"""Кто заговорил: сравнивает временную дисперсию области лица в РЕЗУЛЬТАТЕ и ИСХОДНИКЕ.
Движок добавляет движение только там, куда пустил аудио => прирост std по лицу цели
должен быть заметно выше, чем у соседей.
  python cmp_talk.py <src.mp4> <result.mp4> <кадров> "x1,y1,x2,y2" "x1,y1,x2,y2" ...
Кадры берём внутри ПЕРВОГО окна, чтобы скачки на швах не портили замер.
"""
import sys
import cv2
import numpy as np

src, res, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
boxes = [tuple(int(v) for v in a.split(",")) for a in sys.argv[4:]]


MW, MH = 832, 480          # геометрия генерации; исходник приводим к ней ТОЧНО как воркфлоу


def stack(path, n):
    cap = cv2.VideoCapture(path)
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    s = max(MW / W, MH / H)
    sw, sh = round(W * s), round(H * s)
    ox, oy = int((sw - MW) / 2), int((sh - MH) / 2)
    need = (W, H) != (MW, MH)
    if need:
        print(f"  {path.split('/')[-1]}: {W}x{H} -> x{s:.4f} -> crop {MW}x{MH}")
    out = []
    while len(out) < n:
        ok, f = cap.read()
        if not ok:
            break
        if need:
            f = cv2.resize(f, (sw, sh), interpolation=cv2.INTER_LANCZOS4)[oy:oy + MH, ox:ox + MW]
        out.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32))
    cap.release()
    return np.stack(out)


A, B = stack(src, n), stack(res, n)
n = min(len(A), len(B))
A, B = A[:n], B[:n]
print(f"кадров в замере: {n}, размер {A.shape[2]}x{A.shape[1]}")

# карта временной дисперсии
sa, sb = A.std(axis=0), B.std(axis=0)
print(f"std по всему кадру: исходник {sa.mean():.2f} -> результат {sb.mean():.2f}\n")
print("область (лицо)            | std исходник | std результат | прирост")
for i, (x1, y1, x2, y2) in enumerate(boxes, 1):
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(A.shape[2], x2), min(A.shape[1], y2)
    va, vb = sa[y1:y2, x1:x2].mean(), sb[y1:y2, x1:x2].mean()
    d = vb - va
    mark = "  <<< ЗАГОВОРИЛ" if d > 1.5 else ("  (немного)" if d > 0.6 else "")
    print(f"#{i} {x1},{y1},{x2},{y2}".ljust(26) + f"| {va:12.2f} | {vb:13.2f} | {d:+7.2f}{mark}")

D = "/mnt/c/Users/NikitaLisin/Downloads"
norm = lambda m: cv2.applyColorMap(np.clip(m / max(sa.max(), sb.max()) * 255, 0, 255).astype(np.uint8),
                                   cv2.COLORMAP_INFERNO)
cv2.imwrite(f"{D}/TALK_stdmaps.png", np.hstack([norm(sa), norm(sb)]))
print(f"\nкарты дисперсии (слева исходник, справа результат) -> Downloads/TALK_stdmaps.png")
