import json
d=json.load(open('/home/nikitalisin/comfyui/ComfyUI/user/default/workflows/V2V_AB_manualmask.json'))
nodes={n['id']:n for n in d['nodes']}
links={l[0]:l for l in d['links']}
# consumers map
def consumers(nid):
    res=[]
    for n in d['nodes']:
        for inp in n.get('inputs',[]):
            lk=inp.get('link')
            if lk in links and links[lk][1]==nid:
                res.append((n['id'], n['type'], inp['name'], n.get('mode',0)))
    return res
print('consumers of #128 WanVideoSampler:')
for c in consumers(128): print('  ',c)
# find decode nodes
for n in d['nodes']:
    if 'Decode' in n['type']:
        print(f"decode #{n['id']} {n['type']} mode={n.get('mode',0)} -> consumers {consumers(n['id'])}")
# find SaveImage / VideoCombine / SaveVideo
for n in d['nodes']:
    if any(k in n['type'] for k in ('Save','Combine','VideoOutput')):
        print(f"sink #{n['id']} {n['type']} mode={n.get('mode',0)}")
