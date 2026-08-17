import json,os,sys,time,urllib.request,uuid
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from wf2api import to_api
COMFY=os.path.expanduser("~/comfyui/ComfyUI")
p=to_api(json.load(open('/mnt/c/Users/NikitaLisin/Desktop/WF_COMBO.json',encoding='utf-8')))
p["373"]["inputs"]["video"]="9080259-uhd_4096_2160_25fps.mp4"
p["377"]["inputs"]["audio"]="drake-forever.mp3"
p["270"]["inputs"]["value"]=33
p["503"]["inputs"]["obj_id"]=2
p["503"]["inputs"]["plot_all_masks"]=False
p["131"]["inputs"]["filename_prefix"]="uitest"
r=urllib.request.Request("http://127.0.0.1:8188/prompt",data=json.dumps({"prompt":p,"client_id":str(uuid.uuid4())}).encode(),headers={"Content-Type":"application/json"},method="POST")
try: pid=json.loads(urllib.request.urlopen(r,timeout=60).read())["prompt_id"]
except urllib.error.HTTPError as e:
    b=e.read().decode('utf-8','replace')
    try:
        j=json.loads(b)
        for nid,err in j.get('node_errors',{}).items(): print('НОДА',nid,err.get('class_type'),'; '.join(x['details'] for x in err.get('errors',[])))
        if not j.get('node_errors'): print(b[:800])
    except Exception: print(b[:800])
    sys.exit(1)
t0=time.time()
while True:
    try: h=json.loads(urllib.request.urlopen(f"http://127.0.0.1:8188/history/{pid}",timeout=15).read())
    except Exception: h={}
    if pid in h:
        st=h[pid].get('status',{})
        if st.get('status_str')=='error':
            for m in st.get('messages',[]):
                if m[0]=='execution_error': print('ОШИБКА',m[1].get('node_id'),m[1].get('node_type'),str(m[1].get('exception_message'))[:300]); sys.exit(1)
            sys.exit('ОШИБКА')
        print('ПРОГОН ПРОШЁЛ, %dс'%(time.time()-t0))
        for nid,out in h[pid].get('outputs',{}).items():
            for k in ('gifs','videos'):
                for f in out.get(k,[]) or []:
                    if f.get('type','output')=='output': print(' ',f['filename'])
        break
    time.sleep(10)
