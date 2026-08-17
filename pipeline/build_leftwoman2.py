#!/usr/bin/env python3
"""Левая женщина — маски ByteTrack по её рту, одно окно, стоковый режим стыка."""
import json

KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_7669_silence.json'))     # уже финальный: 8/5, silence, 194 off
nodes = {n['id']: n for n in d['nodes']}

nodes[506]['widgets_values']['directory'] = '/home/nikitalisin/comfyui/ComfyUI/input/masks_7669_leftwoman'
w = list(nodes[192]['widgets_values'])
print('окно:', w[2], 'motion:', w[3])
s = list(nodes[128]['widgets_values'])
print('сэмплер:', s[0], 'шагов, start_step', s[11], '| 194 гейт:', nodes[194]['widgets_values'][6])

for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'leftwoman2'

json.dump(d, open(f'{KF}/WF_leftwoman2.json', 'w'))
print('SAVED WF_leftwoman2.json')
