import json, urllib.request
HOST='http://127.0.0.1:8188'
pid=open('/home/nikitalisin/ab_pid.txt').read().strip()
h=json.loads(urllib.request.urlopen(HOST+'/history/'+pid,timeout=20).read())
rec=h[pid]
wf=json.load(open('/home/nikitalisin/comfyui/ComfyUI/user/default/workflows/V2V_AB_manualmask.json'))
types={str(n['id']):n['type'] for n in wf['nodes']}
for nid,o in rec.get('outputs',{}).items():
    keys={k:(len(v) if isinstance(v,list) else v) for k,v in o.items()}
    print(f'node {nid} ({types.get(nid,"?")}): {keys}')
    for k,v in o.items():
        if isinstance(v,list) and v and isinstance(v[0],dict):
            f=v[0]
            print(f'    e.g. {k}: {f.get("subfolder","")}/{f.get("filename")} type={f.get("type")} (n={len(v)})')
