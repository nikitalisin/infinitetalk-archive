#!/usr/bin/env python3
"""Насколько результат ВНЕ маски совпадает с оригиналом?

Если вне маски расхождение ~шум VAE (единицы из 255), то композит поверх
ОРИГИНАЛА возможен => шов склейки окон вообще не попадает в кадр.
"""
import cv2, numpy as np, glob, os

SRC = "/home/nikitalisin/comfyui/ComfyUI/input/black_eminem_src.mp4"
GEN = "/home/nikitalisin/comfyui/ComfyUI/output/black_eminem_ss2_00001-audio.mp4"
MD  = "/home/nikitalisin/comfyui/ComfyUI/input/masks_black_eminem"
W, H = 832, 480

def crop_like(fr):
    h, w = fr.shape[:2]
    nw = int(round(w * H / h))
    r = cv2.resize(fr, (nw, H))
    x0 = max(0, (nw - W) // 2)
    return r[:, x0:x0 + W]

def frames(path, is_src=False):
    cap = cv2.VideoCapture(path)
    out = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        out.append(crop_like(fr) if is_src else (cv2.resize(fr, (W, H)) if (fr.shape[1], fr.shape[0]) != (W, H) else fr))
    cap.release()
    return out

S = frames(SRC, True)
G = frames(GEN)
MF = sorted(glob.glob(f"{MD}/mask_*.png"))
n = min(len(S), len(G), len(MF))
print(f"src={len(S)} gen={len(G)} masks={len(MF)} -> сравниваем {n} кадров")

ker = np.ones((25, 25), np.uint8)  # запас на растекание за границу маски
ins, outs, outs_p99, cov = [], [], [], []
worst = (0, -1)
for i in range(n):
    s = S[i].astype(np.float32)
    g = G[i].astype(np.float32)
    m = cv2.resize(cv2.imread(MF[i], 0), (W, H))
    m = cv2.dilate((m > 127).astype(np.uint8), ker) > 0
    d = np.abs(s - g).mean(axis=2)
    ins.append(d[m].mean())
    o = d[~m]
    outs.append(o.mean())
    outs_p99.append(np.percentile(o, 99))
    cov.append(m.mean() * 100)
    if o.mean() > worst[0]:
        worst = (o.mean(), i)

print(f"\nсредняя |разница| (0..255):")
print(f"  ВНУТРИ маски : {np.mean(ins):6.2f}")
print(f"  ВНЕ маски    : {np.mean(outs):6.2f}   (p99 по пикселям: {np.mean(outs_p99):5.2f})")
print(f"  худший кадр вне маски: {worst[0]:.2f} на кадре {worst[1]}")
print(f"  площадь расширенной маски: {np.mean(cov):.1f}% кадра")
print(f"\nдинамика вне маски по кадрам (каждый 10-й):")
print("  " + "  ".join(f"{i}:{outs[i]:.2f}" for i in range(0, n, 10)))

# карта: где именно вне маски есть расхождение
acc = np.zeros((H, W), np.float32)
for i in range(n):
    acc += np.abs(S[i].astype(np.float32) - G[i].astype(np.float32)).mean(axis=2)
acc /= n
vis = np.clip(acc * 8, 0, 255).astype(np.uint8)
vis = cv2.applyColorMap(vis, cv2.COLORMAP_INFERNO)
od = "/home/nikitalisin/Downloads/keyframe_mask/_fidelity"
os.makedirs(od, exist_ok=True)
cv2.imwrite(f"{od}/diffmap.png", vis)
print(f"\nкарта расхождений -> {od}/diffmap.png (ярко = движок трогал)")
