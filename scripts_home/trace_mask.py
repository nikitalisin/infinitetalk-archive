import json, os

WD = '/home/nikitalisin/comfyui/ComfyUI/user/default/workflows'
f = 'V2V_perwindow_B_UI.json'
d = json.load(open(os.path.join(WD, f)))
nodes = {n['id']: n for n in d['nodes']}

# Build link map: link_id -> (from_node, from_slot)
# links format: [link_id, from_node, from_slot, to_node, to_slot, type]
links = {l[0]: l for l in d.get('links', [])}

def node_label(nid):
    n = nodes.get(nid, {})
    return f"#{nid} {n.get('type','?')} '{n.get('title','')}'"

# Find the ref_target_masks consumer (MultiTalkWav2VecEmbeds)
for n in d['nodes']:
    for inp in n.get('inputs', []):
        if inp.get('name') == 'ref_target_masks':
            lk = inp.get('link')
            print('CONSUMER:', node_label(n['id']), '<- ref_target_masks link', lk)
            if lk is not None and lk in links:
                src = links[lk]
                print('   FED BY:', node_label(src[1]), 'slot', src[2])

print('\n--- All SAM3 / CreateShapeMask / MaskBatchMulti nodes ---')
for n in d['nodes']:
    t = n.get('type','')
    if any(k in t for k in ('SAM3','CreateShapeMask','MaskBatchMulti','InvertMask')):
        outs = []
        for oi, o in enumerate(n.get('outputs', [])):
            ls = o.get('links') or []
            tgts = []
            for l in ls:
                if l in links:
                    tgts.append(node_label(links[l][3]))
            outs.append(f"{o.get('name')}->[{', '.join(tgts)}]")
        print(node_label(n['id']), '|', ' ; '.join(outs))

print('\n--- Sampler / seed ---')
for n in d['nodes']:
    t = n.get('type','')
    if 'Sampler' in t and 'Wan' in t:
        print(node_label(n['id']), 'widgets=', n.get('widgets_values'))
