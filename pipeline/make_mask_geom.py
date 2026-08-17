#!/usr/bin/env python3
"""
Маска body-box в ТОЧНОЙ геометрии GOLDEN (center-crop -> 832x480),
для первых N кадров. YOLO+ByteTrack, цель по точке. Keyframes每 interval.
"""
import cv2, os, sys
import numpy as np
from ultralytics import YOLO
from PIL import Image

VID="/mnt/c/Users/NikitaLisin/Documents/Infinite talk/6278035-uhd_3840_2160_25fps.mp4"
OUT="/home/nikitalisin/Downloads/keyframe_mask/mask_geom_832x480"
TW,TH=832,480
NFRAMES=81
INTERVAL=75           # keyframes: 0,75, + последний
TARGET_POINT=(620,240)  # мужчина — правая половина в кадре 832x480

def crop_resize(frame):
    h,w=frame.shape[:2]
    s=max(TW/w, TH/h)
    nw,nh=round(w*s),round(h*s)
    r=cv2.resize(frame,(nw,nh),interpolation=cv2.INTER_LANCZOS4)
    x=(nw-TW)//2; y=(nh-TH)//2
    return r[y:y+TH, x:x+TW]

def center(b): return ((b[0]+b[2])/2,(b[1]+b[3])/2)
def dist(p,q): return ((p[0]-q[0])**2+(p[1]-q[1])**2)**.5
def lerp(a,b,t): return a+(b-a)*t

os.makedirs(OUT,exist_ok=True)
cap=cv2.VideoCapture(VID)
model=YOLO("/home/nikitalisin/Downloads/keyframe_mask/yolov8n.pt")
kf_set=set(list(range(0,NFRAMES,INTERVAL))+[NFRAMES-1])

target_id=None; kfs={}
for f in range(NFRAMES):
    ok,frame=cap.read()
    if not ok: break
    proc=crop_resize(frame)
    r=model.track(proc,persist=True,classes=[0],conf=0.35,tracker="bytetrack.yaml",verbose=False)[0]
    if r.boxes is None or r.boxes.id is None: continue
    ids=r.boxes.id.int().cpu().tolist()
    xyxy=r.boxes.xyxy.cpu().numpy()
    id2box={i:tuple(map(int,b)) for i,b in zip(ids,xyxy)}
    if target_id is None:
        chosen=min(id2box.values(),key=lambda b:dist(center(b),TARGET_POINT))
        target_id=next(i for i,b in id2box.items() if b==chosen)
        print("цель id=",target_id,"на кадре 0")
    if f in kf_set and target_id in id2box:
        kfs[f]=id2box[target_id]; print("опорный",f,id2box[target_id])
        pv=proc.copy(); b=id2box[target_id]
        cv2.rectangle(pv,(b[0],b[1]),(b[2],b[3]),(0,255,0),3)
        cv2.imwrite(f"{OUT}/_preview_{f:05d}.png",pv)
cap.release()
if not kfs: sys.exit("цель не найдена")
kfs=sorted(kfs.items())

def box_at(f):
    if f<=kfs[0][0]: return kfs[0][1]
    if f>=kfs[-1][0]: return kfs[-1][1]
    for (i0,b0),(i1,b1) in zip(kfs,kfs[1:]):
        if i0<=f<=i1:
            t=(f-i0)/(i1-i0)
            return tuple(int(round(lerp(b0[j],b1[j],t))) for j in range(4))
    return kfs[-1][1]

for f in range(NFRAMES):
    x1,y1,x2,y2=box_at(f)
    img=Image.new("L",(TW,TH),0)
    from PIL import ImageDraw; ImageDraw.Draw(img).rectangle([x1,y1,x2,y2],fill=255)
    img.save(f"{OUT}/mask_{f:05d}.png")
print(f"OK {NFRAMES} масок {TW}x{TH} -> {OUT}")
