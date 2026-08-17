import cv2, numpy as np, os
from ultralytics import YOLO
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
model=YOLO("yolov8n.pt")
tiles=[]
for idx,fn in enumerate(files):
    p=os.path.join(D,fn)
    cap=cv2.VideoCapture(p); ok,fr=cap.read(); cap.release()
    if not ok: continue
    H,W=fr.shape[:2]
    r=model(fr, classes=[0], conf=0.35, verbose=False)[0]
    boxes=[b.xyxy[0].tolist() for b in r.boxes]
    disp=cv2.resize(fr,(480,270)); sx,sy=480/W,270/H
    # выбираем самый крупный бокс как авто-цель
    tgt=None
    if boxes:
        tgt=max(boxes,key=lambda b:(b[2]-b[0])*(b[3]-b[1]))
    for i,b in enumerate(boxes):
        x1,y1,x2,y2=[int(b[0]*sx),int(b[1]*sy),int(b[2]*sx),int(b[3]*sy)]
        col=(0,0,255) if b is tgt else (0,200,0)
        cv2.rectangle(disp,(x1,y1),(x2,y2),col,2 if b is tgt else 1)
        cx=int((b[0]+b[2])/2); cy=int((b[1]+b[3])/2)
        cv2.putText(disp,f"{cx},{cy}",(x1,max(12,y1-4)),0,0.4,col,1)
    cv2.putText(disp,f"[{idx}] {fn[:22]}",(6,20),0,0.5,(0,255,255),2)
    cv2.putText(disp,f"AUTO=red ({len(boxes)} ppl)",(6,262),0,0.45,(0,0,255),1)
    tiles.append(disp)
rows=[]
for i in range(0,len(tiles),2):
    pair=tiles[i:i+2]
    if len(pair)<2: pair.append(np.zeros_like(tiles[0]))
    rows.append(np.hstack(pair))
grid=np.vstack(rows)
cv2.imwrite(f"{outd}/targets.png",grid); print("saved",grid.shape)
