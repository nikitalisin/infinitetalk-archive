#!/usr/bin/env python3
"""WF под 202134_medium (средний мужик в красном): база WF_gate2_silence.json,
меняются только видео/маски/длина/префикс."""
import json, sys

KF = '/home/nikitalisin/Downloads/keyframe_mask'
d = json.load(open(f'{KF}/WF_gate2_silence.json'))
nodes = {n['id']: n for n in d['nodes']}

# показать текущие пути — какие ноды за что отвечают
for n in d['nodes']:
    wv = n.get('widgets_values')
    if not wv:
        continue
    s = json.dumps(wv, ensure_ascii=False)
    if any(k in s for k in ('.mp4', '.mp3', '.wav', 'masks', 'black', 'eminem')) or n['id'] in (270, 506):
        print(n['id'], n['type'], s[:200])

if '--apply' not in sys.argv:
    sys.exit(0)

FRAMES = 120  # как в базе: 2 окна по 81/motion 9, сэмплер выдаст 117

for n in d['nodes']:
    wv = n.get('widgets_values')
    if isinstance(wv, dict):
        if 'video' in wv and isinstance(wv.get('video'), str) and '.mp4' in wv['video']:
            wv['video'] = '202134_medium.mp4'
        if 'directory' in wv and 'masks' in str(wv.get('directory', '')):
            wv['directory'] = '/home/nikitalisin/comfyui/ComfyUI/input/masks_202134_130'
        if 'filename_prefix' in wv:
            wv['filename_prefix'] = 'test_202134_silence'
    elif isinstance(wv, list):
        wv[:] = [('202134_medium.mp4' if isinstance(x, str) and x.endswith('.mp4') and 'black' in x else x) for x in wv]

if 270 in nodes:
    nodes[270]['widgets_values'] = [FRAMES]

json.dump(d, open(f'{KF}/WF_202134_silence.json', 'w'))
print('SAVED WF_202134_silence.json, frames', FRAMES)
