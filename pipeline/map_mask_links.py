#!/usr/bin/env python3
import json
d = json.load(open('/home/nikitalisin/Downloads/keyframe_mask/WF_gate_silence.json'))
nodes = {n['id']: n for n in d['nodes']}
links = {l[0]: l for l in d['links']}
for n in d['nodes']:
    for inp in n.get('inputs', []):
        if 'mask' in inp.get('name', '').lower() and inp.get('link') is not None:
            src = links[inp['link']][1]
            print('node', n['id'], n['type'], '| input', inp['name'], '| from node', src, nodes[src]['type'])
