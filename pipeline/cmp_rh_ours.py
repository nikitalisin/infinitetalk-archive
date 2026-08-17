#!/usr/bin/env python3
"""Именованное сравнение ключевых нод: RunningHub vs наш WF."""
import json
import urllib.request
import urllib.parse

H = 'http://127.0.0.1:8188'
KF = '/home/nikitalisin/Downloads/keyframe_mask'

def widget_names(cls):
    try:
        with urllib.request.urlopen(f'{H}/object_info/{urllib.parse.quote(cls)}', timeout=10) as r:
            spec = json.loads(r.read())[cls]['input']
    except Exception as e:
        return None
    out = []
    for grp in ('required', 'optional'):
        for name, tdef in spec.get(grp, {}).items():
            if isinstance(tdef, list) and tdef:
                base = tdef[0]
                opts = tdef[1] if len(tdef) > 1 and isinstance(tdef[1], dict) else {}
                if isinstance(base, list) or base == 'COMBO' or (
                        base in ('INT', 'FLOAT', 'STRING', 'BOOLEAN') and not opts.get('forceInput')):
                    out.append(name)
    return out

def by_type(path, t):
    d = json.load(open(path, encoding='utf-8'))
    return [n for n in d['nodes'] if n['type'] == t]

RH = f'{KF}/RH_wf.json'
OUR = f'{KF}/WF_7669_seam81.json'

for cls in ('WanVideoImageToVideoMultiTalk', 'WanVideoSampler', 'WanVideoModelLoader',
            'WanVideoVAELoader', 'MultiTalkWav2VecEmbeds', 'WanVideoBlockSwap'):
    names = widget_names(cls)
    a = by_type(RH, cls)
    b = by_type(OUR, cls)
    if not a or not b:
        print(f'\n=== {cls}: RH {len(a)} шт, наш {len(b)} шт — пропуск')
        continue
    wa, wb = a[0].get('widgets_values') or [], b[0].get('widgets_values') or []
    print(f'\n=== {cls}')
    n = max(len(wa), len(wb))
    for i in range(n):
        va = wa[i] if i < len(wa) else '-'
        vb = wb[i] if i < len(wb) else '-'
        nm = names[i] if names and i < len(names) else f'w{i}'
        flag = '   <<< РАЗНИЦА' if va != vb else ''
        print(f'  {nm:24s} RH={str(va):22s} наш={str(vb):22s}{flag}')
