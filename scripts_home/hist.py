import json, urllib.request, datetime, subprocess
HOST='http://127.0.0.1:8188'
print('now:', datetime.datetime.now().strftime('%H:%M:%S'))
h=json.loads(urllib.request.urlopen(HOST+'/history?max_items=8',timeout=15).read())
for pid,rec in list(h.items())[-8:]:
    st=rec.get('status',{})
    pr=rec.get('prompt',[None,None])
    # find videocombine outputs
    vids=[]
    for nid,o in rec.get('outputs',{}).items():
        for k,v in o.items():
            if isinstance(v,list):
                for it in v:
                    if isinstance(it,dict) and str(it.get('filename','')).endswith('.mp4'):
                        vids.append(it['filename'])
    err=[m for m in st.get('messages',[]) if m and m[0]=='execution_error']
    print(pid[:8], st.get('status_str'), 'vids:', vids, 'ERR' if err else '')
    if err:
        print('   ', json.dumps(err[0])[:400])
