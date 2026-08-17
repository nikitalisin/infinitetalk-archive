import cv2, numpy as np, os
outd="/home/nikitalisin/Downloads/keyframe_mask/_new_check"; os.makedirs(outd,exist_ok=True)
res="/home/nikitalisin/comfyui/ComfyUI/output/new_woman_00001-audio.mp4"
src="/home/nikitalisin/comfyui/ComfyUI/input/new_src.mp4"
W,H=832,480
def crop_like(fr):
    h,w=fr.shape[:2]; nw=int(round(w*H/h)); r=cv2.resize(fr,(nw,H)); x0=max(0,(nw-W)//2); return r[:,x0:x0+W]
def grab(vp,idxs):
    cap=cv2.VideoCapture(vp); n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); got={}; i=0
    while True:
        ok,fr=cap.read()
        if not ok: break
        if i in idxs: got[i]=fr.copy()
        i+=1
    cap.release(); return got,n
capr=cv2.VideoCapture(res); nr=int(capr.get(cv2.CAP_PROP_FRAME_COUNT)); capr.release()
print("result frames:",nr)
fs=[0, nr//3, (2*nr)//3, nr-2]
R,_=grab(res,set(fs)); S,_=grab(src,set(fs))
rows=[]
for f in fs:
    r=R.get(f); s=S.get(f)
    if r is None: continue
    if r.shape[1]!=W: r=cv2.resize(r,(W,H))
    sc=crop_like(s) if s is not None else np.zeros((H,W,3),np.uint8)
    cv2.putText(sc,f"SRC f{f}",(10,28),0,0.8,(0,255,0),2)
    cv2.putText(r,f"RESULT f{f}",(10,28),0,0.8,(0,255,0),2)
    rows.append(np.hstack([sc,r]))
grid=np.vstack(rows); p=f"{outd}/new_montage.png"; cv2.imwrite(p,grid); print("saved",p,grid.shape)
EOF_MARK=1
