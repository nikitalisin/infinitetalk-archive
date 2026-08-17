#!/usr/bin/env python3
"""РЕШАЮЩИЙ ТЕСТ: шов живёт ВНЕ маски (91% кадра) или ВНУТРИ?

Если вне — композит «маска из генерации + всё остальное из ОРИГИНАЛА»
убирает шов по построению, и длина видео перестаёт быть проблемой.
"""
import cv2, numpy as np, glob, os

import sys
GEN_NAME = sys.argv[1] if len(sys.argv) > 1 else "black_eminem_seamfix_00001-audio.mp4"
BOUNDS   = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [81, 106]

SRC  = "/home/nikitalisin/comfyui/ComfyUI/input/black_eminem_src.mp4"
GEN  = f"/home/nikitalisin/comfyui/ComfyUI/output/{GEN_NAME}"
MD   = "/home/nikitalisin/comfyui/ComfyUI/input/masks_black_eminem_120"
OUT  = "/home/nikitalisin/Downloads/keyframe_mask/_composite"
W, H = 832, 480
print(f"генерация: {GEN_NAME}   границы окон: {BOUNDS}")
os.makedirs(OUT, exist_ok=True)

def crop_like(fr):
    h, w = fr.shape[:2]; nw = int(round(w * H / h)); r = cv2.resize(fr, (nw, H))
    x0 = max(0, (nw - W) // 2); return r[:, x0:x0 + W]

def frames(p, is_src=False, cap=None):
    c = cv2.VideoCapture(p); o = []
    while True:
        ok, f = c.read()
        if not ok: break
        o.append(crop_like(f) if is_src else (cv2.resize(f, (W, H)) if (f.shape[1], f.shape[0]) != (W, H) else f))
        if cap and len(o) >= cap: break
    c.release(); return o

G = frames(GEN)
S = frames(SRC, True, len(G) + 5)
MF = sorted(glob.glob(f"{MD}/mask_*.png"))
n = min(len(G), len(S), len(MF))
print(f"gen={len(G)} src={len(S)} masks={len(MF)} -> {n} кадров")

def seam_stats(seq, tag, mask_sel=None):
    d = [np.abs(seq[i].astype(np.float32) - seq[i-1].astype(np.float32)).mean() if mask_sel is None
         else np.abs(seq[i].astype(np.float32) - seq[i-1].astype(np.float32)).mean(axis=2)[mask_sel[i]].mean()
         for i in range(1, n)]
    med = np.median(d)
    s = f"  {tag:32s} фон={med:5.2f}"
    for b in BOUNDS:
        if b < n: s += f" | граница {b}: {d[b-1]:5.2f} (x{d[b-1]/med:.1f})"
    print(s)
    return d

# ---- 1) где живёт шов: внутри маски или вне ----
masks, alphas = [], []
ker = np.ones((21, 21), np.uint8)
for i in range(n):
    m = cv2.resize(cv2.imread(MF[i], 0), (W, H))
    mb = (m > 127).astype(np.uint8)
    md = cv2.dilate(mb, ker)
    masks.append(md > 0)
    a = cv2.GaussianBlur(md.astype(np.float32) * 255, (41, 41), 12) / 255.0
    alphas.append(np.clip(a, 0, 1)[..., None])

print("\nмежкадровая разница в ГЕНЕРАЦИИ, раздельно по зонам:")
seam_stats(G, "весь кадр")
seam_stats(G, "ВНУТРИ маски",  [masks[i] for i in range(n)])
seam_stats(G, "ВНЕ маски",     [~masks[i] for i in range(n)])
print(f"  (маска с запасом занимает {np.mean([m.mean() for m in masks])*100:.1f}% кадра)")

# ---- 2) собственно композит ----
COMP, COMP_CM = [], []
for i in range(n):
    s = S[i].astype(np.float32); g = G[i].astype(np.float32); a = alphas[i]
    COMP.append((s * (1 - a) + g * a).astype(np.uint8))
    # + подгон статистики патча под исходник в зоне маски (убирает возможный тон)
    sel = masks[i]
    gm, gs = g[sel].mean(0), g[sel].std(0) + 1e-6
    sm, ss = s[sel].mean(0), s[sel].std(0) + 1e-6
    g2 = np.clip((g - gm) * (ss / gs) + sm, 0, 255)
    COMP_CM.append((s * (1 - a) + g2 * a).astype(np.uint8))

print("\nмежкадровая разница ПОСЛЕ композита (весь кадр):")
seam_stats(G,       "генерация как есть")
seam_stats(COMP,    "композит (feather)")
seam_stats(COMP_CM, "композит + colormatch патча")

# ---- 3) картинки на границе + видео ----
for b in BOUNDS:
    if b < n:
        row = np.hstack([np.vstack([G[b-1], G[b]]), np.vstack([COMP[b-1], COMP[b]])])
        cv2.putText(row, "GEN  b-1/b", (10, 30), 0, 0.8, (0, 255, 0), 2)
        cv2.putText(row, "COMPOSITE", (W + 10, 30), 0, 0.8, (0, 255, 0), 2)
        cv2.imwrite(f"{OUT}/boundary_{b}.png", cv2.resize(row, (row.shape[1]//2, row.shape[0]//2)))

stem = GEN_NAME.replace("-audio.mp4", "")
vw = cv2.VideoWriter(f"{OUT}/composite_{stem}.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 25, (W, H))
for f in COMP_CM: vw.write(f)
vw.release()
print(f"\n-> {OUT}/composite_{stem}.mp4 и boundary_*.png")
