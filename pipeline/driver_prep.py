import cv2, os, json, shutil, subprocess
from ultralytics import YOLO
D="/mnt/c/Users/NikitaLisin/Documents/Infinite talk"
KF="/home/nikitalisin/Downloads/keyframe_mask"
INP="/home/nikitalisin/comfyui/ComfyUI/input"
PY="/home/nikitalisin/kf_venv/bin/python"
files=[
 "3CLASS_sam_81_UI_00017-audio.mp4",
 "202134-917314709_medium.mp4",
 "268230_medium.mp4",
 "7266362-uhd_2560_1080_25fps (1).mp4",
 "7325659-uhd_2880_2160_25fps.mp4",
 "9034424-uhd_3840_2160_24fps.mp4",
 "10329201-uhd_3840_2160_25fps (1).mp4",
]
model=YOLO("yolov8n.pt")
base=json.load(open(f"{KF}/WF_black_eminem_ss2.json",encoding='utf-8'))  # start_step=2, окно 245, аудио eminem
summary=[]
for i,fn in enumerate(files):
    src=os.path.join(D,fn)
    cap=cv2.VideoCapture(src); n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); ok,fr=cap.read(); cap.release()
    N=min(200,n)
    H,W=fr.shape[:2]
    r=model(fr,classes=[0],conf=0.35,verbose=False)[0]
    boxes=[b.xyxy[0].tolist() for b in r.boxes]
    if not boxes:
        print(f"[{i}] НЕТ людей, пропуск"); continue
    tgt=max(boxes,key=lambda b:(b[2]-b[0])*(b[3]-b[1]))
    cx,cy=int((tgt[0]+tgt[2])/2),int((tgt[1]+tgt[3])/2)
    # ассеты
    vname=f"batch{i}_src.mp4"; shutil.copy(src,f"{INP}/{vname}")
    mdir=f"{INP}/masks_batch{i}"
    # маски
    cmd=[PY,f"{KF}/auto_boxes.py","--video",f"{INP}/{vname}","--target-point",f"{cx},{cy}",
         "--region","face","--shape","rect","--crop-w","832","--crop-h","480","--frames",str(N),"--out",mdir]
    p=subprocess.run(cmd,capture_output=True,text=True)
    okm=("OK:" in p.stdout)
    # воркфлоу
    d=json.loads(json.dumps(base)); nodes={nn['id']:nn for nn in d['nodes']}
    nodes[373]['widgets_values']['video']=vname
    nodes[373]['widgets_values']['skip_first_frames']=0
    nodes[270]['widgets_values']=[N]
    nodes[506]['widgets_values']['directory']=mdir
    nodes[506]['widgets_values']['image_load_cap']=N
    nodes[131]['widgets_values']['filename_prefix']=f"batch{i}"
    # sampler уже denoise1.0/start_step2 из base; окно 245 из base
    wfp=f"{KF}/WF_batch{i}.json"; json.dump(d,open(wfp,'w',encoding='utf-8'),ensure_ascii=False)
    summary.append((i,fn,f"{W}x{H}",n,N,f"{cx},{cy}",okm,wfp))
    print(f"[{i}] {fn[:30]} -> цель {cx},{cy}  N={N}  маски={'OK' if okm else 'FAIL'}  {wfp}")
print("=== ИТОГО подготовлено:",len(summary),"===")
