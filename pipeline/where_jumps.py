#!/usr/bin/env python3
"""ЧТО именно прыгает на границе окна: с гейтом vs без.
Карта |кадр81 - кадр80| + разбивка по зонам маски."""
import cv2, numpy as np, glob, os
W, H = 832, 480
B = 81
MD = "/home/nikitalisin/comfyui/ComfyUI/input/masks_black_eminem_120"
OD = "/home/nikitalisin/Downloads/keyframe_mask/_where"
os.makedirs(OD, exist_ok=True)

MF = sorted(glob.glob(f"{MD}/mask_*.png"))
m = cv2.resize(cv2.imread(MF[B], 0), (W, H))
mask = cv2.dilate((m > 127).astype(np.uint8), np.ones((21, 21), np.uint8)) > 0

RUNS = [("F  ГЕЙТ ВКЛ, без шума", "seamtest_nonoise_00001-audio.mp4"),
        ("E  ГЕЙТ ВКЛ", "seamtest_maskfix_00001-audio.mp4"),
        ("D  ГЕЙТ ВЫКЛ", "seamtest_nogate_00001-audio.mp4")]
tiles = []
for label, fn in RUNS:
    cap = cv2.VideoCapture(f"/home/nikitalisin/comfyui/ComfyUI/output/{fn}")
    F = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        F.append(cv2.resize(fr, (W, H)) if (fr.shape[1], fr.shape[0]) != (W, H) else fr)
    cap.release()
    d = np.abs(F[B].astype(np.float32) - F[B-1].astype(np.float32)).mean(axis=2)
    # фон: типичная межкадровая разница вдали от границы
    base = np.mean([np.abs(F[i].astype(np.float32) - F[i-1].astype(np.float32)).mean() for i in range(60, 79)])
    print(f"\n=== {label}   фон={base:.2f}")
    print(f"    весь кадр   {d.mean():6.2f}  (x{d.mean()/base:.1f})")
    print(f"    ВНУТРИ маски{d[mask].mean():6.2f}  (x{d[mask].mean()/base:.1f})")
    print(f"    ВНЕ маски   {d[~mask].mean():6.2f}  (x{d[~mask].mean()/base:.1f})")
    # где сильнее всего: по третям кадра
    for name, sl in [("левая треть", slice(0, W//3)), ("центр", slice(W//3, 2*W//3)), ("правая треть", slice(2*W//3, W))]:
        print(f"      {name:12s} {d[:, sl].mean():6.2f}")
    vis = cv2.applyColorMap(np.clip(d * 6, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
    cv2.drawContours(vis, cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0], -1, (0, 255, 0), 2)
    cv2.putText(vis, f"{label}  |f81-f80|", (12, 34), 0, 0.9, (255, 255, 255), 2)
    tiles.append(vis)
cv2.imwrite(f"{OD}/jump_map.png", np.hstack(tiles))
print(f"\n-> {OD}/jump_map.png  (зелёный контур = маска гейта)")
