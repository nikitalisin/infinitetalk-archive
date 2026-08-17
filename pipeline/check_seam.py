"""Численная проверка шва: скачок между соседними кадрами на границах окон.
Границы при окне W и motion M: первое окно даёт W кадров, дальше по (W-M).
  python check_seam.py <видео> [окно] [motion]
Плюс полоса кадров вокруг самого большого скачка -> Downloads/SEAM_strip.png
"""
import sys
import cv2
import numpy as np

vid = sys.argv[1]
WIN = int(sys.argv[2]) if len(sys.argv) > 2 else 81
MOT = int(sys.argv[3]) if len(sys.argv) > 3 else 56

cap = cv2.VideoCapture(vid)
frames = []
while True:
    ok, f = cap.read()
    if not ok:
        break
    frames.append(f)
cap.release()
n = len(frames)
print(f"{vid}: {n} кадров, {frames[0].shape[1]}x{frames[0].shape[0]}")

step = WIN - MOT
bounds = [WIN + k * step for k in range(0, (n - WIN) // step + 1) if WIN + k * step < n]
print(f"окно {WIN}, motion {MOT} -> шаг {step}; границы окон в выходе: {bounds}\n")

small = [cv2.resize(f, (0, 0), fx=0.25, fy=0.25).astype(np.float32) for f in frames]
d = np.array([np.abs(small[i] - small[i - 1]).mean() for i in range(1, n)])
med, sd = float(np.median(d)), float(d.std())
print(f"межкадровая разница: медиана {med:.2f}, σ {sd:.2f}, максимум {d.max():.2f} на переходе {int(d.argmax())+1}")

print("\nграница | разница | z-score | вердикт")
worst = (0, -1)
for b in bounds:
    if b - 1 >= len(d):
        continue
    val = d[b - 1]                      # переход между кадром b-1 и b
    z = (val - med) / (sd if sd > 0 else 1)
    verdict = "ШОВ" if z > 3 else ("подозрительно" if z > 1.5 else "чисто")
    print(f"{b:7d} | {val:7.2f} | {z:7.2f} | {verdict}")
    if val > worst[1]:
        worst = (b, val)

# топ-5 скачков по всему видео — шов должен был бы попасть в них
top = np.argsort(-d)[:5] + 1
print(f"\nтоп-5 скачков по всему клипу (кадр перехода): {[int(t) for t in top]}")
print("  если границы окон в этот список НЕ попали — шва нет")

b = worst[0]
if b:
    idx = [max(0, b - 3), max(0, b - 2), max(0, b - 1), b, min(n - 1, b + 1), min(n - 1, b + 2)]
    strip = np.hstack([cv2.resize(frames[i], (0, 0), fx=0.5, fy=0.5) for i in idx])
    for k, i in enumerate(idx):
        x = k * strip.shape[1] // len(idx)
        cv2.putText(strip, str(i), (x + 8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
    out = "/mnt/c/Users/NikitaLisin/Downloads/SEAM_strip.png"
    cv2.imwrite(out, strip)
    print(f"\nполоса вокруг границы {b} -> Downloads/SEAM_strip.png (кадры {idx})")
