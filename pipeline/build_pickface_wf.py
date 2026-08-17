#!/usr/bin/env python3
"""Номерной воркфлоу: SAM3 text='face' находит ВСЕ лица (превью с номерами),
пользователь пишет цифру в obj_id -> MaskToMouthBand режет полосу рта -> гейт.
База: WF_7669_ss3.json (start_step 3, одно окно, silence)."""
import json

KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_7669_ss3.json'))
nodes = {n['id']: n for n in d['nodes']}
links = {l[0]: l for l in d['links']}

def new_link():
    d['last_link_id'] += 1
    return d['last_link_id']

def new_node_id():
    d['last_node_id'] += 1
    return d['last_node_id']

# 1. SAM3-цепочка вкл, режим text/'face' (все лица с номерами)
for nid in (500, 501, 502, 503):
    nodes[nid]['mode'] = 0
w = list(nodes[501]['widgets_values'])
w[0], w[1] = 'text', 'face'
nodes[501]['widgets_values'] = w

# 2. 503: obj_id наружу как виджет (юзер пишет номер), визуализация со всеми масками
#    widgets [obj_id, plot_all_masks]
nodes[503]['widgets_values'] = [0, True]

# 3. отрезать старую подачу SAM в 194, если есть (link 82 в базе уже отрезан ранее — проверка)
for inp in nodes[194]['inputs']:
    if inp['name'] == 'ref_target_masks_video' and inp.get('link') is not None:
        lid = inp['link']
        inp['link'] = None
        d['links'] = [l for l in d['links'] if l[0] != lid]

# 4. вставить MaskToMouthBand: 503.masks -> band -> 508.mask
old = next(inp['link'] for inp in nodes[508]['inputs'] if inp['name'] == 'mask')
if old is not None:
    src = links[old]
    for out in nodes[src[1]]['outputs']:
        if out.get('links') and old in out['links']:
            out['links'].remove(old)
    d['links'] = [l for l in d['links'] if l[0] != old]

band_id = new_node_id()
l_in = new_link()
l_out = new_link()
mask_slot = next(i for i, o in enumerate(nodes[503]['outputs']) if o['name'] == 'masks')
band = {
    'id': band_id, 'type': 'MaskToMouthBand', 'mode': 0,
    'pos': [nodes[508]['pos'][0] - 380, nodes[508]['pos'][1] + 220],
    'size': [320, 110], 'order': 55, 'flags': {},
    'title': 'Полоса рта из SAM-маски',
    'inputs': [{'name': 'mask', 'type': 'MASK', 'link': l_in}],
    'outputs': [{'name': 'MASK', 'type': 'MASK', 'links': [l_out]}],
    'widgets_values': [0.45, 0],
    'properties': {'Node name for S&R': 'MaskToMouthBand'},
}
d['nodes'].append(band)
nodes[503]['outputs'][mask_slot].setdefault('links', [])
nodes[503]['outputs'][mask_slot]['links'] = (nodes[503]['outputs'][mask_slot]['links'] or []) + [l_in]
d['links'].append([l_in, 503, mask_slot, band_id, 0, 'MASK'])
gate_in = next(i for i, inp in enumerate(nodes[508]['inputs']) if inp['name'] == 'mask')
nodes[508]['inputs'][gate_in]['link'] = l_out
d['links'].append([l_out, band_id, 0, 508, gate_in, 'MASK'])

# 5. превью с номерами лиц: 503.visualization -> PreviewImage
vis_slot = next((i for i, o in enumerate(nodes[503]['outputs']) if o['name'] == 'visualization'), None)
if vis_slot is not None:
    pv_id = new_node_id()
    l_v = new_link()
    pv = {
        'id': pv_id, 'type': 'PreviewImage', 'mode': 0,
        'pos': [nodes[503]['pos'][0] + 300, nodes[503]['pos'][1]],
        'size': [360, 300], 'order': 56, 'flags': {},
        'title': 'НОМЕРА ЛИЦ (выбери и впиши в obj_id ноды 503)',
        'inputs': [{'name': 'images', 'type': 'IMAGE', 'link': l_v}],
        'outputs': [], 'widgets_values': [],
        'properties': {'Node name for S&R': 'PreviewImage'},
    }
    d['nodes'].append(pv)
    nodes[503]['outputs'][vis_slot].setdefault('links', [])
    nodes[503]['outputs'][vis_slot]['links'] = (nodes[503]['outputs'][vis_slot]['links'] or []) + [l_v]
    d['links'].append([l_v, 503, vis_slot, pv_id, 0, 'IMAGE'])

# 6. старый путь png-масок в bypass
nodes[506]['mode'] = 4
nodes[507]['mode'] = 4

for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'pick_face'

json.dump(d, open(f'{KF}/WF_pick_face.json', 'w'))
print('SAVED WF_pick_face.json')
