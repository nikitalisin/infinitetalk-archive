#!/usr/bin/env python3
"""Куда на самом деле легла маска гейта: SAM3 obj_id -> mouth band -> картинка."""
import json, os, sys, time, urllib.request, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wf2api import to_api, subgraph
HOST="http://127.0.0.1:8188"; COMFY=os.path.expanduser("~/comfyui/ComfyUI")
p=to_api(json.load(open(os.path.join(COMFY,"user/default/workflows/WF_pick_face.json"),encoding="utf-8")))
p["373"]["inputs"]["video"]="9080259-uhd_4096_2160_25fps.mp4"
p["270"]["inputs"]["value"]=60
p["503"]["inputs"]["obj_id"]=2
p["503"]["inputs"]["plot_all_masks"]=False
p["9201"]={"class_type":"MaskToImage","inputs":{"mask":["509",0]}}
p["9202"]={"class_type":"SaveImage","inputs":{"images":["9201",0],"filename_prefix":"maskchk"}}
p=subgraph(p,["9202"])
req=urllib.request.Request(f"{HOST}/prompt",data=json.dumps({"prompt":p,"client_id":str(uuid.uuid4())}).encode(),headers={"Content-Type":"application/json"},method="POST")
pid=json.loads(urllib.request.urlopen(req,timeout=60).read())["prompt_id"]
while True:
    h=json.loads(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=15).read())
    if pid in h:
        st=h[pid].get("status",{})
        if st.get("status_str")=="error":
            for m in st.get("messages",[]):
                if m[0]=="execution_error": sys.exit(str(m[1].get("exception_message")))
            sys.exit("ОШИБКА")
        for nid,out in h[pid].get("outputs",{}).items():
            for f in out.get("images",[]) or []:
                print(os.path.join(COMFY,"output",f.get("subfolder",""),f["filename"]))
        break
    time.sleep(5)
