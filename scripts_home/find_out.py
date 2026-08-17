import json, urllib.request
HOST='http://127.0.0.1:8188'
pid=open('/home/nikitalisin/ab_pid.txt').read().strip()
h=json.loads(urllib.request.urlopen(HOST+'/history/'+pid,timeout=20).read())
rec=h[pid]
print('STATUS:', rec.get('status',{}).get('status_str'), 'completed', rec.get('status',{}).get('completed'))
for nid,o in rec.get('outputs',{}).items():
    for k,v in o.items():
        if k in ('gifs','video','videos') or (isinstance(v,list) and any(isinstance(i,dict) and str(i.get('filename','')).endswith('.mp4') for i in v)):
            for item in v:
                if isinstance(item,dict):
                    print(f'  NODE {nid} [{k}] -> {item.get("subfolder","")}/{item.get("filename")} ({item.get("type")})')
# error?
for m in rec.get('status',{}).get('messages',[]):
    if m and m[0] in ('execution_error','execution_interrupted'):
        print('ERROR EVENT:', json.dumps(m)[:1000])
