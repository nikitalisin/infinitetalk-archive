import cv2, numpy as np, os
D="/mnt/c/Users/NikitaLisin/Documents/Infinite talk"
files=[
 "3CLASS_sam_81_UI_00017-audio.mp4",
 "202134-917314709_medium.mp4",
 "268230_medium.mp4",
 "7266362-uhd_2560_1080_25fps (1).mp4",
 "7325659-uhd_2880_2160_25fps.mp4",
 "9034424-uhd_3840_2160_24fps.mp4",
 "10329201-uhd_3840_2160_25fps (1).mp4",
]
outd="/home/nikitalisin/Downloads/keyframe_mask/_batch"; os.makedirs(outd,exist_ok=True)
tiles=[]
for idx,fn in enumerate(files):
    p=os.path.join(D,fn)
    if not os.path.exists(p):
        print(idx, fn, "NOT FOUND"); continue
    cap=cv2.VideoCapture(p)
    n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)); fps=cap.get(cv2.CAP_PROP_FPS) or 25
    ok,fr=cap.read(); cap.release()
    print(f"[{idx}] {fn} :: {w}x{h}, {n}к, {fps:.0f}fps, ~{n/fps:.1f}с")
    if ok:
        th=cv2.resize(fr,(420,236))
        cv2.putText(th,f"[{idx}] {w}x{h} {n}k {n/fps:.0f}s",(6,26),0,0.6,(0,255,0),2)
        tiles.append(th)
if tiles:
    # 2 колонки
    rows=[]
    for i in range(0,len(tiles),2):
        pair=tiles[i:i+2]
        if len(pair)<2: pair.append(np.zeros_like(tiles[0]))
        rows.append(np.hstack(pair))
    grid=np.vstack(rows)
    cv2.imwrite(f"{outd}/contact.png",grid); print("saved contact",grid.shape)
