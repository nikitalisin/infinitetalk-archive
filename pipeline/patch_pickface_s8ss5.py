#!/usr/bin/env python3
"""WF_pick_face: сэмплер на выигравший конфиг 8 шагов / start_step 5."""
import json

P = '/home/nikitalisin/Downloads/keyframe_mask/WF_pick_face.json'
d = json.load(open(P))
nodes = {n['id']: n for n in d['nodes']}
w = list(nodes[128]['widgets_values'])
print('было: steps', w[0], 'start_step', w[11])
w[0], w[11] = 8, 5
nodes[128]['widgets_values'] = w
json.dump(d, open(P, 'w'))
print('стало: steps 8, start_step 5')
