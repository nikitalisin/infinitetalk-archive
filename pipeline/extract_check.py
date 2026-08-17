import cv2, os
src="/home/nikitalisin/comfyui/ComfyUI/output/black_mouth_fix_00001-audio.mp4"
out="/home/nikitalisin/Downloads/keyframe_mask/_fix_check"
os.makedirs(out, exist_ok=True)
cap=cv2.VideoCapture(src)
n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); print("frames:",n)
want=[0, n//3, (2*n)//3, n-2]
i=0; grabbed={}
while True:
    ok,fr=cap.read()
    if not ok: break
    if i in want: grabbed[i]=fr.copy()
    i+=1
cap.release()
for k,fr in grabbed.items():
    p=f"{out}/fix_f{k:03d}.png"; cv2.imwrite(p,fr); print("saved",p)
