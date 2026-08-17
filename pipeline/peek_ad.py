import cv2, os
SRC = "/mnt/c/Users/NikitaLisin/Documents/Infinite talk/A_cinematic_advertising_202510291856.mp4"
OD = "/home/nikitalisin/Downloads/keyframe_mask/_ad"
os.makedirs(OD, exist_ok=True)
cap = cv2.VideoCapture(SRC)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fps = cap.get(cv2.CAP_PROP_FPS)
w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
print(f"{w}x{h}, {n} кадров, {fps:.2f} fps, ~{n/fps:.1f}с")
for idx in (0, n//4, n//2, (3*n)//4, n-2):
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, fr = cap.read()
    if ok:
        g = fr.copy()
        # сетка через каждые 10% для снятия координат на глаз
        for k in range(1, 10):
            x = int(w*k/10); y = int(h*k/10)
            cv2.line(g, (x,0),(x,h), (0,255,0), 1)
            cv2.line(g, (0,y),(w,y), (0,255,0), 1)
            cv2.putText(g, str(x), (x+3, 22), 0, 0.5, (0,255,255), 1)
            cv2.putText(g, str(y), (5, y-4), 0, 0.5, (0,255,255), 1)
        cv2.imwrite(f"{OD}/f{idx:05d}_grid.png", g)
        cv2.imwrite(f"{OD}/f{idx:05d}.png", fr)
        print("saved", idx)
cap.release()
