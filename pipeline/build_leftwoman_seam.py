#!/usr/bin/env python3
"""Женщина слева СО ШВОМ: её маски, окно 81 при клипе 120 -> 2 окна, стык на 81.
Режим стыка стоковый (ComfyUI поднят без IT_MOTION_SOURCE), свобода 5/8."""
import json

KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_leftwoman3.json'))   # её маски + 8 шагов/start_step 3
nodes = {n['id']: n for n in d['nodes']}

w = list(nodes[192]['widgets_values'])
print('окно было:', w[2])
w[2], w[3] = 81, 9
nodes[192]['widgets_values'] = w
g = list(nodes[508]['widgets_values'])
g[4] = 9
nodes[508]['widgets_values'] = g

a = list(nodes[194]['widgets_values'])
print('audio_scale:', a[3], '| маски:', nodes[506]['widgets_values']['directory'].split('/')[-1])
s = list(nodes[128]['widgets_values'])
print('сэмплер:', s[0], 'шагов, start_step', s[11])

for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'leftwoman_SEAM81'

json.dump(d, open(f'{KF}/WF_leftwoman_seam81.json', 'w'))
print('SAVED WF_leftwoman_seam81.json: 2 окна, стык на кадре 81')
