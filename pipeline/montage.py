import cv2, numpy as np, os
OUTd="/home/nikitalisin/Downloads/keyframe_mask/_fix_check"
res_v="/home/nikitalisin/comfyui/ComfyUI/output/black_mouth_fix_00001-audio.mp4"
src_v="/home/nikitalisin/comfyui/ComfyUI/input/black_mouth_src.mp4"
mask_dir="/home/nikitalisin/comfyui/ComfyUI/input/masks_black_mouth"
W,H=832,480
def crop_like(fr):
    h,w=fr.shape[:2]
    nw=int(round(w*H/h)); r=cv2.resize(fr,(nw,H))
    x0=max(0,(nw-W)//2); return r[:,x0:x0+W]
def grab(vp, idxs):
    cap=cv2.VideoCapture(vp); got={}; i=0
    while True:
        ok,fr=cap.read()
        if not ok: break
        if i in idxs: got[i]=fr.copy()
        i+=1
    cap.release(); return got
frames=[0,64,95]
res=grab(res_v,set(frames)); src=grab(src_v,set(frames))
rows=[]
for f in frames:
    r=res.get(f); s=src.get(f)
    if r is None or s is None: continue
    if r.shape[1]!=W: r=cv2.resize(r,(W,H))
    sc=crop_like(s)
    # маска
    mp=f"{mask_dir}/mask_{f:05d}.png"
    if os.path.exists(mp):
        m=cv2.imread(mp,0); m=cv2.resize(m,(W,H))
        ov=sc.copy(); ov[m>127]=(0,0,255)
        sc=cv2.addWeighted(sc,0.6,ov,0.4,0)
    cv2.putText(sc,f"SRC+mask f{f}",(10,30),0,0.8,(0,255,0),2)
    cv2.putText(r,f"RESULT f{f}",(10,30),0,0.8,(0,255,0),2)
    rows.append(np.hstack([sc,r]))
grid=np.vstack(rows)
p=f"{OUTd}/montage_src_vs_result.png"; cv2.imwrite(p,grid); print("saved",p,grid.shape)
