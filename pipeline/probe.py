import cv2, numpy as np, os
outd="/home/nikitalisin/Downloads/keyframe_mask/_fix_check"; os.makedirs(outd,exist_ok=True)

# 1) тип маски black_eminem
src="/home/nikitalisin/comfyui/ComfyUI/input/black_eminem_src.mp4"
md="/home/nikitalisin/comfyui/ComfyUI/input/masks_black_eminem"
cap=cv2.VideoCapture(src); i=0; fr40=None
while True:
    ok,fr=cap.read()
    if not ok: break
    if i==40: fr40=fr.copy(); break
    i+=1
cap.release()
if fr40 is not None:
    h,w=fr40.shape[:2]; nw=int(round(w*480/h)); r=cv2.resize(fr40,(nw,480))
    x0=max(0,(nw-832)//2); r=r[:,x0:x0+832]
    m=cv2.imread(f"{md}/mask_00040.png",0)
    cov=None
    if m is not None:
        m=cv2.resize(m,(832,480)); ov=r.copy(); ov[m>127]=(0,0,255)
        r=cv2.addWeighted(r,0.55,ov,0.45,0)
        cov=(m>127).sum()/(832*480)*100
        cv2.putText(r,f"black_eminem mask cov={cov:.1f}%",(10,30),0,0.7,(0,255,0),2)
    cv2.imwrite(f"{outd}/eminem_mask_check.png",r); print("eminem mask cov%=",cov)

# 2) новое видео
nv="/home/nikitalisin/comfyui/ComfyUI/input/new_src.mp4"
cap=cv2.VideoCapture(nv)
n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fps=cap.get(cv2.CAP_PROP_FPS)
w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
print(f"NEW VIDEO: {w}x{h}, {n} frames, {fps:.2f} fps, ~{n/fps:.1f}s")
ok,fr=cap.read()
if ok: cv2.imwrite(f"{outd}/new_f000.png",fr)
# и кадр из середины
cap.set(cv2.CAP_PROP_POS_FRAMES, n//2); ok,fr=cap.read()
if ok: cv2.imwrite(f"{outd}/new_fmid.png",fr)
cap.release(); print("saved new_f000, new_fmid")
