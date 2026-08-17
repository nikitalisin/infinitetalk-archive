#!/usr/bin/env python3
"""Трёхклассовая изоляция: каждому человеку своя маска и своя дорожка.

Двухклассовая валит левого до исходника, но правый упирается (1.44 -> 1.27):
он свален в общий фон вместе со стеной, пятно на пол-экрана, принадлежность
размыта. Здесь у каждого свой класс: кудрявый + голос, левый + тишина,
правый + тишина. Маски берём с той же пропагации SAM3 (502), три разных
obj_id, по одному кадру на класс.
"""
import json, os, sys, time, urllib.request, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wf2api import to_api
HOST="http://127.0.0.1:8188"; COMFY=os.path.expanduser("~/comfyui/ComfyUI")
p=to_api(json.load(open(os.path.join(COMFY,"user/default/workflows/WF_pick_face.json"),encoding="utf-8")))
p["373"]["inputs"]["video"]="9080259-uhd_4096_2160_25fps.mp4"
p["377"]["inputs"]["audio"]="drake-forever.mp3"
p["270"]["inputs"]["value"]=402
p["131"]["inputs"]["filename_prefix"]="cls3_curly"

# класс 0 - цель (кудрявый), уже есть в 503
p["503"]["inputs"]["obj_id"]=2
p["503"]["inputs"]["plot_all_masks"]=False
src=p["503"]["inputs"]
# классы 1 и 2 - соседи, та же пропагация 502, другие obj_id
for nid,obj in (("9301",1),("9302",0)):
    p[nid]={"class_type":"SAM3VideoOutput","inputs":dict(src,obj_id=obj)}

# по одному кадру на класс, затем стопка [3,H,W]
for i,(nid,srcid) in enumerate((("9310","503"),("9311","9301"),("9312","9302"))):
    p[nid]={"class_type":"MaskFromBatch+","inputs":{"mask":[srcid,0],"start":0,"length":1}}
p["9320"]={"class_type":"MaskBatchMulti","inputs":{"inputcount":3,"mask_1":["9310",0],"mask_2":["9311",0],"mask_3":["9312",0]}}
p["194"]["inputs"]["ref_target_masks"]=["9320",0]

# голос цели уже в audio_1; соседям по своей тишине
p["9330"]={"class_type":"VHS_LoadAudioUpload","inputs":{"audio":"silence.wav","start_time":0.0,"duration":0.0}}
p["9331"]={"class_type":"VHS_LoadAudioUpload","inputs":{"audio":"silence.wav","start_time":0.0,"duration":0.0}}
p["194"]["inputs"]["audio_2"]=["9330",0]
p["194"]["inputs"]["audio_3"]=["9331",0]

# гейт как в КОМБО: включён, маска ГОЛОВЫ цели
p["508"]["inputs"]["enabled"]=True
p["508"]["inputs"]["strength"]=1.0
p["508"]["inputs"]["background"]="silence"
p["508"]["inputs"]["mask"]=["503",0]

req=urllib.request.Request(f"{HOST}/prompt",data=json.dumps({"prompt":p,"client_id":str(uuid.uuid4())}).encode(),headers={"Content-Type":"application/json"},method="POST")
try:
    pid=json.loads(urllib.request.urlopen(req,timeout=60).read())["prompt_id"]
except urllib.error.HTTPError as e:
    b=e.read().decode("utf-8","replace")
    try:
        j=json.loads(b)
        for nid,err in j.get("node_errors",{}).items():
            print(nid,err.get("class_type"),"; ".join(x["details"] for x in err.get("errors",[])))
        if not j.get("node_errors"): print(b[:1000])
    except Exception: print(b[:1000])
    sys.exit(1)
print("prompt_id",pid,flush=True)
t0=time.time()
while True:
    try: h=json.loads(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=15).read())
    except Exception: h={}
    if pid in h:
        st=h[pid].get("status",{})
        if st.get("status_str")=="error":
            for m in st.get("messages",[]):
                if m[0]=="execution_error": sys.exit(str(m[1].get("exception_message"))[:400])
            sys.exit("ОШИБКА")
        for nid,out in h[pid].get("outputs",{}).items():
            for key in ("gifs","videos"):
                for f in out.get(key,[]) or []:
                    if f.get("type","output")=="output": print("готово:",os.path.join(COMFY,"output",f.get("subfolder",""),f["filename"]))
        break
    print(f"  {int(time.time()-t0)}с",flush=True); time.sleep(20)
