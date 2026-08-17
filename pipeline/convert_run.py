#!/usr/bin/env python3
"""Патчит копию GOLDEN + КОРРЕКТНЫЙ UI->API конверт через /object_info + сабмит."""
import json, shutil, os, sys, uuid, urllib.request, urllib.error, urllib.parse

GOLDEN="/mnt/c/Users/NikitaLisin/Downloads/GOLDEN_movingmask_1-2speakers_19jun.json"
OUT_WF="/home/nikitalisin/Downloads/keyframe_mask/TEST_bodybox.json"
INPUT="/home/nikitalisin/comfyui/ComfyUI/input"
MAN_SRC="/mnt/c/Users/NikitaLisin/Documents/Infinite talk/6278035-uhd_3840_2160_25fps.mp4"
SND_SRC="/mnt/c/Users/NikitaLisin/Documents/sound.mp3"
MASK_SRC="/home/nikitalisin/Downloads/keyframe_mask/mask_geom_832x480"
H="http://127.0.0.1:8188"
SEED_NAMES={"seed","noise_seed","rand_seed"}

# ---------- 1) ассеты ----------
man_name="man6278035.mp4"
shutil.copy(MAN_SRC,f"{INPUT}/{man_name}"); shutil.copy(SND_SRC,f"{INPUT}/sound.mp3")
mask_dir=f"{INPUT}/mask_geom_bodybox"; os.makedirs(mask_dir,exist_ok=True)
for fn in os.listdir(MASK_SRC):
    if fn.startswith("mask_"): shutil.copy(f"{MASK_SRC}/{fn}",f"{mask_dir}/{fn}")

# ---------- 2) патч ----------
g=json.load(open(GOLDEN)); nodes={n["id"]:n for n in g["nodes"]}
nodes[245]["widgets_values"]=[832]; nodes[246]["widgets_values"]=[480]
nodes[270]["widgets_values"]=[81]
nodes[373]["widgets_values"]["video"]=man_name
nodes[377]["widgets_values"]["audio"]="sound.mp3"
for i in (500,501,502,503,504,505):
    if i in nodes: nodes[i]["mode"]=4
maxn=max(n["id"] for n in g["nodes"]); maxl=max(l[0] for l in g["links"])
n_load,n_i2m=maxn+1,maxn+2; l_img,l_mask=maxl+1,maxl+2
g["nodes"].append({"id":n_load,"type":"VHS_LoadImagesPath","mode":0,"pos":[100,100],
    "inputs":[{"name":"directory","type":"STRING","widget":{"name":"directory"},"link":None}],
    "outputs":[{"name":"IMAGE","type":"IMAGE","links":[l_img]},{"name":"MASK","type":"MASK","links":[]},
               {"name":"frame_count","type":"INT","links":[]}],
    "widgets_values":{"directory":mask_dir,"image_load_cap":0,"skip_first_images":0,"select_every_nth":1}})
g["nodes"].append({"id":n_i2m,"type":"ImageToMask","mode":0,"pos":[400,100],
    "inputs":[{"name":"image","type":"IMAGE","link":l_img},
              {"name":"channel","type":"COMBO","widget":{"name":"channel"},"link":None}],
    "outputs":[{"name":"MASK","type":"MASK","links":[l_mask]}],"widgets_values":["red"]})
n194=nodes[194]; slot=next(i for i,inp in enumerate(n194["inputs"]) if inp["name"]=="ref_target_masks_video")
n194["inputs"][slot]["link"]=l_mask
g["links"].append([l_img,n_load,0,n_i2m,0,"IMAGE"]); g["links"].append([l_mask,n_i2m,0,194,slot,"MASK"])
json.dump(g,open(OUT_WF,"w"),ensure_ascii=False)
print(f"патч ок; ноды {n_load}/{n_i2m}; маска->194[{slot}]; масок {len(os.listdir(mask_dir))}")

# ---------- 3) object_info для всех классов ----------
types={n["type"] for n in g["nodes"] if n.get("mode",0) not in (2,4) and n["type"]!="Reroute"}
OI={}
for t in types:
    try:
        with urllib.request.urlopen(f"{H}/object_info/{urllib.parse.quote(t)}",timeout=10) as r:
            OI[t]=json.loads(r.read())[t]
    except Exception as e:
        print("no object_info:",t,e)

def is_widget(tdef):
    base=tdef[0]
    if isinstance(base,list): return True                 # COMBO (старый формат: список опций)
    if base=="COMBO": return True                         # COMBO (новый формат core-нод)
    if base in ("INT","FLOAT","STRING","BOOLEAN"):
        opts=tdef[1] if len(tdef)>1 and isinstance(tdef[1],dict) else {}
        if opts.get("forceInput"): return False
        return True
    return False

def ordered_widget_names(cls):
    spec=OI[cls]["input"]; out=[]
    for grp in ("required","optional"):
        for name,tdef in spec.get(grp,{}).items():
            if isinstance(tdef,list) and tdef and is_widget(tdef): out.append(name)
    return out

links_by_id={l[0]:l for l in g["links"]}
reroute={n["id"] for n in g["nodes"] if n["type"]=="Reroute"}
nbid={n["id"]:n for n in g["nodes"]}
def resolve(nid,sl):
    while nid in reroute:
        ins=nbid[nid].get("inputs") or []
        if not ins or ins[0].get("link") is None: return None
        ln=links_by_id[ins[0]["link"]]; nid,sl=ln[1],ln[2]
    return (nid,sl)

def build(n):
    out={}; cls=n["type"]
    connected={}
    for inp in n.get("inputs",[]) or []:
        if inp.get("link") is not None and inp["link"] in links_by_id:
            ln=links_by_id[inp["link"]]; src=resolve(ln[1],ln[2])
            if src: connected[inp["name"]]=[str(src[0]),src[1]]
    wv=n.get("widgets_values")
    if isinstance(wv,dict):
        for k,v in wv.items():
            if not str(k).endswith("preview") and isinstance(v,(str,int,float,bool)): out[k]=v
        out.update(connected); return out
    wv=wv or []
    if cls in OI:
        wnames=ordered_widget_names(cls); wi=0
        for name in wnames:
            if name in connected:
                wi+=1
                if name in SEED_NAMES: wi+=1
                continue
            if wi<len(wv):
                out[name]=wv[wi]; wi+=1
                if name in SEED_NAMES and wi<len(wv) and isinstance(wv[wi],str): wi+=1
    out.update(connected)
    return out

prompt={str(n["id"]):{"class_type":n["type"],"inputs":build(n)}
        for n in g["nodes"] if n.get("mode",0) not in (2,4) and n["type"]!="Reroute"}

# ---------- 4) сабмит ----------
payload={"prompt":prompt,"client_id":str(uuid.uuid4())}
req=urllib.request.Request(f"{H}/prompt",data=json.dumps(payload).encode(),
    headers={"Content-Type":"application/json"},method="POST")
try:
    with urllib.request.urlopen(req,timeout=60) as r: resp=json.loads(r.read())
    print("SUBMIT OK prompt_id:",resp.get("prompt_id"))
    if resp.get("node_errors"): print("node_errors:",resp["node_errors"])
except urllib.error.HTTPError as e:
    body=e.read().decode("utf-8","replace")
    print("HTTP",e.code)
    try:
        j=json.loads(body)
        for nid,err in j.get("node_errors",{}).items():
            print(f"  node {nid} {err.get('class_type')}: "+
                  "; ".join(x['details'] for x in err.get('errors',[])))
        if not j.get("node_errors"): print(json.dumps(j,ensure_ascii=False)[:1500])
    except: print(body[:1500])
