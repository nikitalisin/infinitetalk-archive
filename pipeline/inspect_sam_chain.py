#!/usr/bin/env python3
import json
d = json.load(open('/home/nikitalisin/Downloads/keyframe_mask/WF_7669_silence.json'))
nodes = {n['id']: n for n in d['nodes']}
links = {l[0]: l for l in d['links']}

def src(nid, name):
    for inp in nodes[nid].get('inputs', []):
        if inp['name'] == name and inp.get('link') is not None:
            l = links[inp['link']]
            return f"{l[1]}:{nodes[l[1]]['type']}"
    return '-'

for n in sorted(d['nodes'], key=lambda x: x['id']):
    t = n['type']
    if 'SAM' in t.upper() or 'Mask' in t or t in ('VHS_LoadVideo',):
        mode = {0: '', 2: ' [MUTED]', 4: ' [BYPASS]'}.get(n.get('mode', 0), f" mode={n['mode']}")
        ins = {i['name']: src(n['id'], i['name']) for i in n.get('inputs', []) if i.get('link') is not None}
        outs = {o['name']: (o.get('links') or []) for o in n.get('outputs', []) or []}
        print(n['id'], t + mode, '| in:', ins, '| out:', outs, '| w:', str(n.get('widgets_values'))[:90])
