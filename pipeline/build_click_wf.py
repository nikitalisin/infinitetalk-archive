#!/usr/bin/env python3
"""Кликовый воркфлоу: SAM3PointCollector (клик по цели в UI) -> SAM3 point-трекинг
-> маска-батч -> гейт. Папки png не нужны. База WF_7669_silence.json."""
import json

KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_7669_silence.json'))
nodes = {n['id']: n for n in d['nodes']}
links = {l[0]: l for l in d['links']}

# 1. включить SAM3-цепочку
for nid in (500, 501, 502, 503):
    nodes[nid]['mode'] = 0

# 2. 501 в point-режим
w = list(nodes[501]['widgets_values'])
w[0] = 'point'
nodes[501]['widgets_values'] = w

# 3. убрать старую подачу SAM-маски в 194 (link 82)
l82 = links[82]
nodes[194]['inputs'][l82[4]]['link'] = None
for out in nodes[503]['outputs']:
    if out.get('links') and 82 in out['links']:
        out['links'].remove(82)
d['links'] = [l for l in d['links'] if l[0] != 82]

# 4. гейт: маска теперь из 503.masks вместо 507
l132 = links[132]
d['links'] = [l for l in d['links'] if l[0] != 132]
for out in nodes[507]['outputs']:
    if out.get('links') and 132 in out['links']:
        out['links'].remove(132)
lid = d['last_link_id'] + 1
mask_slot = next(i for i, o in enumerate(nodes[503]['outputs']) if o['name'] == 'masks')
gate_in = next(i for i, inp in enumerate(nodes[508]['inputs']) if inp['name'] == 'mask')
d['links'].append([lid, 503, mask_slot, 508, gate_in, 'MASK'])
nodes[503]['outputs'][mask_slot].setdefault('links', [])
nodes[503]['outputs'][mask_slot]['links'] = (nodes[503]['outputs'][mask_slot]['links'] or []) + [lid]
nodes[508]['inputs'][gate_in]['link'] = lid
d['last_link_id'] = lid

# 5. пенсия старому пути масок
nodes[506]['mode'] = 4
nodes[507]['mode'] = 4

# 6. SAM3PointCollector: канвас с первым кадром, клик = цель
nid = d['last_node_id'] + 1
d['last_node_id'] = nid
# картинку берём с того же ресайза, что идёт в 501 (link у 501.video_frames)
vf_link = next(inp['link'] for inp in nodes[501]['inputs'] if inp['name'] == 'video_frames')
src_id, src_slot = links[vf_link][1], links[vf_link][2]
lid_img = d['last_link_id'] + 1
lid_pts = lid_img + 1
d['last_link_id'] = lid_pts

collector = {
    'id': nid, 'type': 'SAM3PointCollector', 'mode': 0,
    'pos': [nodes[501]['pos'][0] - 420, nodes[501]['pos'][1]],
    'size': [400, 400], 'order': 1, 'flags': {},
    'title': 'КЛИКНИ ПО ЦЕЛИ (ЛКМ = кто говорит)',
    'inputs': [{'name': 'image', 'type': 'IMAGE', 'link': lid_img}],
    'outputs': [{'name': 'positive_points', 'type': 'SAM3_POINTS_PROMPT', 'links': [lid_pts]},
                {'name': 'negative_points', 'type': 'SAM3_POINTS_PROMPT', 'links': []}],
    'widgets_values': ['{}', '[]', '[]'],
    'properties': {'Node name for S&R': 'SAM3PointCollector'},
}
d['nodes'].append(collector)
nodes[src_id]['outputs'][src_slot]['links'].append(lid_img)
d['links'].append([lid_img, src_id, src_slot, nid, 0, 'IMAGE'])

pp = next((i for i, inp in enumerate(nodes[501]['inputs']) if inp['name'] == 'positive_points'), None)
if pp is None:
    nodes[501]['inputs'].append({'name': 'positive_points', 'type': 'SAM3_POINTS_PROMPT', 'link': lid_pts})
else:
    nodes[501]['inputs'][pp]['link'] = lid_pts
d['links'].append([lid_pts, nid, 0, 501, pp if pp is not None else len(nodes[501]['inputs']) - 1, 'SAM3_POINTS_PROMPT'])

for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'click_target'

json.dump(d, open(f'{KF}/WF_click_target.json', 'w'))
print('SAVED WF_click_target.json')
