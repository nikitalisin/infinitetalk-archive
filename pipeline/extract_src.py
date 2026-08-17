import cv2, os
src="/home/nikitalisin/comfyui/ComfyUI/input/black_mouth_src.mp4"
out="/home/nikitalisin/Downloads/keyframe_mask/_fix_check"
os.makedirs(out, exist_ok=True)
cap=cv2.VideoCapture(src)
n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); print("src frames:",n)
want=[0,32,64,95]
i=0
while True:
    ok,fr=cap.read()
    if not ok: break
    if i in want:
        # resize to 832x480 center-crop-ish just save raw
        cv2.imwrite(f"{out}/src_f{i:03d}.png", fr)
    i+=1
cap.release()
print("done")
