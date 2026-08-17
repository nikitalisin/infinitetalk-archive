#!/usr/bin/env python3
"""Обе схемы разом: штатные две дорожки + наш гейт по маске ГОЛОВЫ.

Контроль показал, что механизмы срезают разное: гейт валит левого до уровня
исходника, сток лучше держит цель. Плюс маска рта (0.45% кадра) в токенах
вырождается в единицы токенов и душит саму цель — поэтому гейту даём маску
головы от SAM3 (503), а не полоску рта (509).
"""
import json, os, sys, time, urllib.request, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wf2api import to_api
HOST="http://127.0.0.1:8188"; COMFY=os.path.expanduser("~/comfyui/ComfyUI")
p=to_api(json.load(open(os.path.join(COMFY,"user/default/workflows/WF_pick_face.json"),encoding="utf-8")))
p["373"]["inputs"]["video"]="9080259-uhd_4096_2160_25fps.mp4"
p["377"]["inputs"]["audio"]="drake-forever.mp3"
p["270"]["inputs"]["value"]=402
p["503"]["inputs"]["obj_id"]=2
p["503"]["inputs"]["plot_all_masks"]=False
p["131"]["inputs"]["filename_prefix"]="combo_curly"
# гейт по голове, не по полоске рта
p["508"]["inputs"]["enabled"]=True
p["508"]["inputs"]["strength"]=1.0
p["508"]["inputs"]["background"]="silence"
p["508"]["inputs"]["mask"]=["503",0]
# штатная схема: вторая дорожка тишины + маски [цель, фон]
p["9101"]={"class_type":"VHS_LoadAudioUpload","inputs":{"audio":"silence.wav","start_time":0.0,"duration":0.0}}
p["194"]["inputs"]["audio_2"]=["9101",0]
p["9102"]={"class_type":"MaskFromBatch+","inputs":{"mask":["503",0],"start":0,"length":1}}
p["9103"]={"class_type":"InvertMask","inputs":{"mask":["9102",0]}}
p["9104"]={"class_type":"MaskBatchMulti","inputs":{"inputcount":2,"mask_1":["9102",0],"mask_2":["9103",0]}}
p["194"]["inputs"]["ref_target_masks"]=["9104",0]
req=urllib.request.Request(f"{HOST}/prompt",data=json.dumps({"prompt":p,"client_id":str(uuid.uuid4())}).encode(),headers={"Content-Type":"application/json"},method="POST")
pid=json.loads(urllib.request.urlopen(req,timeout=60).read())["prompt_id"]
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
