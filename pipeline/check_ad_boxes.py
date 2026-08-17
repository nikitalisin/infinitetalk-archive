import cv2, numpy as np, os
SRC = "/mnt/c/Users/NikitaLisin/Documents/Infinite talk/A_cinematic_advertising_202510291856.mp4"
OD = "/home/nikitalisin/Downloads/keyframe_mask/_ad"

# кадр: (лицо), (голова целиком), (зона рта)
KF = {
    0:   ((630, 250, 790, 465), (490, 128, 790, 470), (690, 380, 790, 465)),
    48:  ((620, 245, 775, 455), (470, 125, 775, 460), (680, 375, 775, 455)),
    96:  ((595, 230, 740, 435), (430, 125, 740, 455), (650, 355, 740, 435)),
    190: ((560, 210, 700, 400), (405, 128, 700, 425), (615, 330, 700, 405)),
}
cap = cv2.VideoCapture(SRC)
tiles = []
for idx, (face, head, mouth) in KF.items():
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, fr = cap.read()
    if not ok: continue
    cv2.rectangle(fr, head[:2], head[2:], (255, 160, 0), 2)
    cv2.rectangle(fr, face[:2], face[2:], (0, 255, 0), 3)
    cv2.rectangle(fr, mouth[:2], mouth[2:], (0, 0, 255), 2)
    cx, cy = (face[0] + face[2]) // 2, (face[1] + face[3]) // 2
    cv2.circle(fr, (cx, cy), 8, (0, 255, 255), -1)
    cv2.putText(fr, f"f{idx}  face {face}  centre ({cx},{cy})", (20, 60), 0, 1.0, (0, 255, 0), 2)
    tiles.append(cv2.resize(fr, (600, 544)))
grid = np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:4])])
cv2.imwrite(f"{OD}/boxes_check.png", grid)
print("saved", f"{OD}/boxes_check.png")
