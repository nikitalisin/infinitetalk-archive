#!/usr/bin/env python3
"""Кафе-клип 7669000, цель = женщина в очках. База: single-window (шва нет)."""
import json

KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_202134_single.json'))
nodes = {n['id']: n for n in d['nodes']}

nodes[373]['widgets_values']['video'] = '7669000-uhd_3840_2160_25fps.mp4'
nodes[506]['widgets_values']['directory'] = '/home/nikitalisin/comfyui/ComfyUI/input/masks_7669_130'
for n in d['nodes']:
    if n['type'] == 'VHS_VideoCombine':
        n['widgets_values']['filename_prefix'] = 'test_7669_silence'

json.dump(d, open(f'{KF}/WF_7669_silence.json', 'w'))
print('SAVED WF_7669_silence.json (single window 121, silence)')
