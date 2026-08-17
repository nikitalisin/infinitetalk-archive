#!/usr/bin/env python3
"""Шов В ОБЛАСТИ ГЕЙТА, а не по всему кадру.

Прошлый замер (gate_ab2_zoom.py) считал средний модуль разницы по ВСЕМУ кадру.
Гейт трогает 0.5-1.6% площади -> его вклад падал в ~200 раз и тонул в общем движении.
Здесь та же разница считается ещё и внутри активной зоны (рот/лицо), где гейт и работает.

Активная зона ищется автоматически: топ-p% пикселей по суммарной временной активности,
затем их bounding box. Для липсинк-клипа это рот говорящего.

usage: python3 seam_local.py FILE.mp4 [FILE2.mp4 ...] --window 121 --motion 9
"""
import sys
import numpy as np
import cv2

def load(path):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    F = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        F.append(fr)
    cap.release()
    return F, fps

def active_box(F, pct=1.0):
    """bbox топ-pct% самых «шевелящихся» пикселей за весь клип."""
    acc = None
    step = max(1, len(F) // 120)          # хватит выборки, не гнать все кадры
    prev = None
    for i in range(0, len(F), step):
        g = cv2.cvtColor(F[i], cv2.COLOR_BGR2GRAY).astype(np.float32)
        if prev is not None:
            d = np.abs(g - prev)
            acc = d if acc is None else acc + d
        prev = g
    if acc is None:
        return (0, 0, F[0].shape[1], F[0].shape[0])
    thr = np.percentile(acc, 100.0 - pct)
    ys, xs = np.where(acc >= thr)
    pad = 8
    x0, x1 = max(0, xs.min() - pad), min(acc.shape[1], xs.max() + pad)
    y0, y1 = max(0, ys.min() - pad), min(acc.shape[0], ys.max() + pad)
    return (x0, y0, x1, y1)

def profile(F, box=None):
    """модуль разницы соседних кадров; при box — только внутри рамки."""
    out = []
    for i in range(1, len(F)):
        a, b = F[i], F[i - 1]
        if box:
            x0, y0, x1, y1 = box
            a, b = a[y0:y1, x0:x1], b[y0:y1, x0:x1]
        out.append(float(np.abs(a.astype(np.float32) - b.astype(np.float32)).mean()))
    return np.array(out)

def report(path, window, motion, box=None):
    F, fps = load(path)
    if len(F) < 3:
        print(f"{path}: кадров {len(F)} — нечего мерить")
        return
    if box is None:
        box = active_box(F)   # у A/B зона считается по ПЕРВОМУ файлу и передаётся второму,
                              # иначе сравниваем разные прямоугольники
    x0, y0, x1, y1 = box
    full = profile(F)
    loc = profile(F, box)
    stride = window - motion
    # число окон как в сэмплере: первое кроет window кадров, каждое следующее +stride
    n_windows = 1 + max(0, -(-(len(F) - window) // stride))
    # первое окно отдаёт кадры 0..window-1, каждое следующее начинает с window+k*stride:
    # стык = переход (window+k*stride-1) -> (window+k*stride), как в check_seam.py
    bounds = [window + k * stride for k in range(0, n_windows - 1)
              if window + k * stride < len(F)]

    print(f"\n=== {path.split('/')[-1]}  кадров {len(F)}, fps {fps:.0f}")
    print(f"    активная зона {x1-x0}x{y1-y0} px в ({x0},{y0}) = {100.0*(x1-x0)*(y1-y0)/(F[0].shape[0]*F[0].shape[1]):.1f}% кадра")
    if not bounds:
        print("    ОДНО ОКНО — границ нет, шва быть не может")
        return
    for name, d in (("весь кадр", full), ("зона гейта", loc)):
        med = float(np.median(d))
        print(f"    -- {name}: медиана {med:.2f}")
        for b in bounds:
            i = b - 1
            if 0 <= i < len(d):
                print(f"       граница окна на кадре {b}: {d[i]:.2f}  = x{d[i]/med:.2f} от медианы")
        # худший выброс вообще, чтобы видеть, есть ли что-то хуже границ
        j = int(np.argmax(d))
        print(f"       максимум по клипу: кадр {j+1} = {d[j]:.2f} (x{d[j]/med:.2f})")
    return box

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    window, motion = 121, 9
    for i, a in enumerate(sys.argv):
        if a == "--window":
            window = int(sys.argv[i + 1])
        if a == "--motion":
            motion = int(sys.argv[i + 1])
    shared = None
    for p in args:
        b = report(p, window, motion, box=shared)
        if shared is None:
            shared = b
