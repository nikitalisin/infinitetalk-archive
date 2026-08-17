import cv2, numpy as np, os
W, H = 832, 480
OD = "/home/nikitalisin/Downloads/keyframe_mask/_composite"
os.makedirs(OD, exist_ok=True)
IDX = [79, 80, 81, 82, 84, 86, 90]
rows = []
for label, fn in [("A upstream", "seamtest_single_00001-audio.mp4"),
                  ("B src_latent", "seamtest_srclatent_00001-audio.mp4")]:
    cap = cv2.VideoCapture(f"/home/nikitalisin/comfyui/ComfyUI/output/{fn}")
    F = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        F.append(cv2.resize(fr, (W, H)) if (fr.shape[1], fr.shape[0]) != (W, H) else fr)
    cap.release()
    tiles = []
    for i in IDX:
        t = F[i].copy()
        cv2.putText(t, f"{label} f{i}", (10, 34), 0, 0.9, (0, 255, 0), 2)
        if i == 81:
            cv2.rectangle(t, (2, 2), (W - 3, H - 3), (0, 0, 255), 6)
        tiles.append(cv2.resize(t, (W // 2, H // 2)))
    rows.append(np.hstack(tiles))
cv2.imwrite(f"{OD}/AB_boundary_strip.png", np.vstack(rows))
print("saved", f"{OD}/AB_boundary_strip.png")
