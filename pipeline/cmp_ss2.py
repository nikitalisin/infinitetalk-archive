import cv2, numpy as np, os
outd="/home/nikitalisin/Downloads/keyframe_mask/_ss2_check"; os.makedirs(outd,exist_ok=True)
src="/home/nikitalisin/comfyui/ComfyUI/input/black_eminem_src.mp4"
old="/home/nikitalisin/comfyui/ComfyUI/output/black_eminem_00001-audio.mp4"   # start_step 0
new="/home/nikitalisin/comfyui/ComfyUI/output/black_eminem_ss2_00001-audio.mp4" # start_step 2
W,H=832,480
def crop_like(fr):
    h,w=fr.shape[:2]; nw=int(round(w*H/h)); r=cv2.resize(fr,(nw,H)); x0=max(0,(nw-W)//2); return r[:,x0:x0+W]
def grab(vp,idxs,is_src=False):
    cap=cv2.VideoCapture(vp); got={}; i=0
    while True:
        ok,fr=cap.read()
        if not ok: break
        if i in idxs:
            f=crop_like(fr) if is_src else (cv2.resize(fr,(W,H)) if fr.shape[1]!=W else fr)
            got[i]=f.copy()
        i+=1
    cap.release(); return got
capn=cv2.VideoCapture(new); nn=int(capn.get(cv2.CAP_PROP_FRAME_COUNT)); capn.release()
fs=[0, nn//3, (2*nn)//3, nn-2]
S=grab(src,set(fs),True); O=grab(old,set(fs)); N=grab(new,set(fs))
rows=[]
for f in fs:
    parts=[]
    for lbl,dic in [("SRC",S),("OLD ss0",O),("NEW ss2",N)]:
        im=dic.get(f)
        if im is None: im=np.zeros((H,W,3),np.uint8)
        im=im.copy(); cv2.putText(im,f"{lbl} f{f}",(8,26),0,0.7,(0,255,0),2)
        parts.append(im)
    rows.append(np.hstack(parts))
grid=np.vstack(rows); p=f"{outd}/cmp_ss2.png"
# ужмём по ширине чтобы влезло
grid=cv2.resize(grid,(grid.shape[1]//2,grid.shape[0]//2))
cv2.imwrite(p,grid); print("saved",p,grid.shape,"result frames",nn)
