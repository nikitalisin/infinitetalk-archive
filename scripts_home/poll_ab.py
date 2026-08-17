import json, urllib.request, time, sys
HOST='http://127.0.0.1:8188'
pid=open('/home/nikitalisin/ab_pid.txt').read().strip()
def g(p):
    return json.loads(urllib.request.urlopen(HOST+p,timeout=20).read())
t0=time.time()
while True:
    h=g('/history/'+pid)
    if pid in h:
        rec=h[pid]
        st=rec.get('status',{})
        print('STATUS', st.get('status_str'), 'completed', st.get('completed'), 'elapsed %ds'%(time.time()-t0))
        outs=rec.get('outputs',{})
        files=[]
        for nid,o in outs.items():
            for k,v in o.items():
                if isinstance(v,list):
                    for item in v:
                        if isinstance(item,dict) and ('filename' in item):
                            files.append((nid,k,item.get('filename'),item.get('subfolder',''),item.get('type','')))
                        if isinstance(item,str) and (item.endswith('.mp4') or item.endswith('.png')):
                            files.append((nid,k,item,'',''))
        for f in files: print('  OUT', f)
        # also dump any messages/errors
        msgs=st.get('messages',[])
        for m in msgs:
            if m and m[0] in ('execution_error','execution_interrupted'):
                print('  EVENT', json.dumps(m)[:500])
        sys.exit(0)
    q=g('/queue')
    run=q.get('queue_running',[]); pend=q.get('queue_pending',[])
    print('waiting... running=%d pending=%d elapsed=%ds'%(len(run),len(pend),time.time()-t0))
    if time.time()-t0>1200:
        print('TIMEOUT'); sys.exit(1)
    time.sleep(15)
