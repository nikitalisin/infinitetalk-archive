import json
d=json.load(open('/home/nikitalisin/comfyui/ComfyUI/user/default/workflows/V2V_AB_manualmask.json'))
nodes={n['id']:n for n in d['nodes']}
links={l[0]:l for l in d['links']}
def src(nid,slotname=None):
    n=nodes[nid]
    res=[]
    for inp in n.get('inputs',[]):
        lk=inp.get('link')
        if lk in links:
            s=links[lk]; sn=nodes[s[1]]
            res.append((inp['name'], s[1], sn['type']))
    return res
for pid in (318,348,319):
    print(f'#{pid} {nodes[pid]["type"]} title={nodes[pid].get("title","")}')
    for nm,sid,st in src(pid):
        print(f'    {nm} <- #{sid} {st}')
        # one more hop
        for nm2,sid2,st2 in src(sid):
            print(f'        {nm2} <- #{sid2} {st2}')
