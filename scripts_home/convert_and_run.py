import json, sys, urllib.request, urllib.error, time, uuid, os

HOST = 'http://127.0.0.1:8188'
WF = '/home/nikitalisin/comfyui/ComfyUI/user/default/workflows/V2V_AB_manualmask.json'
DRY = '--run' not in sys.argv

def get(path):
    with urllib.request.urlopen(HOST + path, timeout=30) as r:
        return json.loads(r.read().decode('utf-8'))

d = json.load(open(WF))
nodes = {n['id']: n for n in d['nodes']}
links = {l[0]: l for l in d['links']}   # link_id -> [id, from_node, from_slot, to_node, to_slot, type]

# resolve a link through Reroute pass-throughs -> (real_src_node, slot) or None
def resolve(lk):
    seen = set()
    while lk in links and lk not in seen:
        seen.add(lk)
        s = links[lk]; snid = s[1]; sslot = s[2]
        if nodes.get(snid, {}).get('type') == 'Reroute':
            rl = nodes[snid]['inputs'][0].get('link')
            if rl is None:
                return None
            lk = rl; continue
        return (snid, sslot)
    return None

# active nodes = mode 0 (skip muted=2, bypass=4); Reroute/Note are not emitted (resolved through)
active = {nid: n for nid, n in nodes.items()
          if n.get('mode', 0) == 0 and n['type'] not in ('Note', 'Reroute', 'MarkdownNote')}
# fixpoint prune: remove nodes that (after Reroute resolution) consume output of an inactive node
changed = True
while changed:
    changed = False
    for nid in list(active):
        for inp in active[nid].get('inputs', []):
            lk = inp.get('link')
            if lk is not None:
                r = resolve(lk)
                if r is not None and r[0] not in active:
                    del active[nid]; changed = True; break

# fetch object_info for needed classes
classes = sorted({n['type'] for n in active.values()})
oi = {}
for c in classes:
    try:
        oi[c] = get('/object_info/' + urllib.parse.quote(c))[c]
    except Exception as e:
        print('WARN no object_info for', c, e)

WIDGET_PRIM = {'INT', 'FLOAT', 'STRING', 'BOOLEAN', 'COMBO'}

def ordered_inputs(cls):
    info = oi.get(cls, {}).get('input', {})
    out = []
    for sect in ('required', 'optional'):
        for name, spec in info.get(sect, {}).items():
            out.append((name, spec))
    return out

def is_widget(spec):
    t = spec[0] if isinstance(spec, list) and spec else spec
    cfg = spec[1] if isinstance(spec, list) and len(spec) > 1 and isinstance(spec[1], dict) else {}
    if cfg.get('forceInput'):
        return False, cfg
    if isinstance(t, list):       # COMBO
        return True, cfg
    if t in WIDGET_PRIM:
        return True, cfg
    return False, cfg

warnings = []
prompt = {}
for nid, n in active.items():
    cls = n['type']
    # connection inputs from this node's input list
    conn = {}
    for inp in n.get('inputs', []):
        lk = inp.get('link')
        if lk is not None:
            r = resolve(lk)
            if r is None:
                continue
            sid, sslot = r
            if sid not in active:
                warnings.append(f"#{nid} {cls}.{inp['name']} fed by inactive node #{sid} ({nodes.get(sid,{}).get('type')})")
            conn[inp['name']] = [str(sid), sslot]
    # widget values
    wv = n.get('widgets_values', [])
    api_inputs = dict(conn)
    if isinstance(wv, dict):
        for name, spec in ordered_inputs(cls):
            if name in conn:
                continue
            w, cfg = is_widget(spec)
            if w and name in wv and wv[name] is not None:
                api_inputs[name] = wv[name]
    else:
        idx = 0
        for name, spec in ordered_inputs(cls):
            w, cfg = is_widget(spec)
            if not w:
                continue
            # this widget slot consumes one wv (even if converted to a connection input)
            if idx < len(wv):
                val = wv[idx]; idx += 1
            else:
                val = None
            if name not in conn and val is not None:
                api_inputs[name] = val
            # control_after_generate adds an extra widget value right after
            if cfg.get('control_after_generate') or name in ('seed', 'noise_seed', 'rand_seed'):
                if idx < len(wv):
                    idx += 1  # discard control string
        if idx < len(wv):
            warnings.append(f"#{nid} {cls}: {len(wv)-idx} leftover widget values {wv[idx:]}")
    prompt[str(nid)] = {'class_type': cls, 'inputs': api_inputs}

print('active nodes:', len(active), '| classes:', len(classes))
if warnings:
    print('--- WARNINGS ---')
    for w in warnings: print(' ', w)

# spot-check key nodes
for k in ('128', '194', '373', '419', '416'):
    if k in prompt:
        print(f'\n#{k} {prompt[k]["class_type"]} inputs:')
        print(' ', json.dumps(prompt[k]['inputs'], ensure_ascii=False))

if DRY:
    json.dump(prompt, open('/home/nikitalisin/ab_prompt.json', 'w'), ensure_ascii=False, indent=1)
    print('\nDRY RUN -> wrote ~/ab_prompt.json (add --run to submit)')
    sys.exit(0)

# submit
cid = str(uuid.uuid4())
body = json.dumps({'prompt': prompt, 'client_id': cid}).encode('utf-8')
req = urllib.request.Request(HOST + '/prompt', data=body, headers={'Content-Type': 'application/json'})
try:
    res = json.loads(urllib.request.urlopen(req, timeout=60).read().decode('utf-8'))
except urllib.error.HTTPError as e:
    print('PROMPT REJECTED', e.code)
    print(e.read().decode('utf-8')[:4000])
    sys.exit(1)
pid = res['prompt_id']
print('SUBMITTED prompt_id', pid, 'queue', res.get('number'))
print('POLL: tail ~/ab_run.log or check ComfyUI console')
open('/home/nikitalisin/ab_pid.txt', 'w').write(pid)
