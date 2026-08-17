import json
d=json.load(open('/home/nikitalisin/comfyui/ComfyUI/user/default/workflows/V2V_AB_manualmask.json'))
nodes={n['id']:n for n in d['nodes']}
links={l[0]:l for l in d['links']}
p=json.load(open('/home/nikitalisin/ab_prompt.json'))
def feeders(nid):
    out=[]
    for inp in nodes[nid].get('inputs',[]):
        lk=inp.get('link')
        if lk in links:
            s=links[lk]; out.append((inp['name'], s[1], nodes[s[1]]['type'], nodes[s[1]].get('mode',0)))
    return out
for vc in (131,315,300):
    print(f'#{vc} {nodes[vc]["type"]} in_prompt={str(vc) in p}')
    for nm,sid,st,md in feeders(vc):
        print(f'    {nm} <- #{sid} {st} mode={md} in_prompt={str(sid) in p}')
