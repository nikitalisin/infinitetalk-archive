import json, copy

SRC = '/home/nikitalisin/comfyui/ComfyUI/user/default/workflows/V2V_perwindow_B_UI.json'
DST = '/home/nikitalisin/comfyui/ComfyUI/user/default/workflows/V2V_AB_manualmask.json'

d = json.load(open(SRC))
nodes = {n['id']: n for n in d['nodes']}

t_shape = nodes[400]   # CreateShapeMask template
t_batch = nodes[402]   # MaskBatchMulti template (3 mask inputs)

FW, FH = 832, 480
GROW = 0
SEG_FRAMES = [56, 56, 38]   # window starts 0,56,112 ; total 150

# class -> (title, box_w, box_h, [(x,y) per window])  ; TIGHT non-overlapping MOUTH boxes (832x480)
CLASSES = {
    'target': dict(title='TARGET glasses (audio_1)', w=90, h=100,
                   pos=[(390,180),(485,180),(575,200)], inp='ref_target_masks_video'),
    'left':   dict(title='SILENT left blackman (audio_2)', w=84, h=96,
                   pos=[(230,160),(300,160),(370,180)], inp='ref_target_masks_video_2'),
    'right':  dict(title='SILENT right woman (audio_3)', w=84, h=100,
                   pos=[(490,185),(580,185),(660,210)], inp='ref_target_masks_video_3'),
}

nid = d['last_node_id']
lid = d['last_link_id']
def new_nid():
    global nid; nid += 1; return nid
def new_lid():
    global lid; lid += 1; return lid

n194 = nodes[194]
def input_idx(name):
    return next(i for i,inp in enumerate(n194['inputs']) if inp.get('name')==name)

new_nodes = []
new_links = []
py = 1700
order = 60

for key, c in CLASSES.items():
    seg_links = []
    for s in range(3):
        x, y = c['pos'][s]
        cs = copy.deepcopy(t_shape)
        cs['id'] = new_nid()
        cs['mode'] = 0
        cs['title'] = f"{c['title']} win{s}@{[0,56,112][s]}"
        cs['pos'] = [1700 + s*330, py]
        cs['order'] = order; order += 1
        cs['widgets_values'] = ['square', SEG_FRAMES[s], x, y, GROW, FW, FH, c['w'], c['h']]
        l = new_lid()
        cs['outputs'][0]['links'] = [l]       # mask -> batch
        cs['outputs'][1]['links'] = []        # mask_inverted
        seg_links.append((cs['id'], l))
        new_nodes.append(cs)
    # MaskBatchMulti combining the 3 segments along time
    mb = copy.deepcopy(t_batch)
    mb['id'] = new_nid()
    mb['mode'] = 0
    mb['title'] = f"{c['title']} : per-window seq"
    mb['pos'] = [1700 + 3*330, py]
    mb['order'] = order; order += 1
    mb['widgets_values'] = [3]
    for mi in range(3):
        mb['inputs'][mi]['link'] = seg_links[mi][1]
    out_l = new_lid()
    mb['outputs'][0]['links'] = [out_l]
    new_nodes.append(mb)
    # links: each CreateShapeMask -> MaskBatchMulti.mask_i
    for mi,(snid,l) in enumerate(seg_links):
        new_links.append([l, snid, 0, mb['id'], mi, 'MASK'])
    # link MaskBatchMulti -> #194 input
    ii = input_idx(c['inp'])
    new_links.append([out_l, mb['id'], 0, 194, ii, 'MASK'])
    n194['inputs'][ii]['link'] = out_l
    py += 270

# ---- detach old SAM links 219/220/221 from #194 and from SAM output nodes ----
DETACH = {219:410, 220:411, 221:412}
d['links'] = [lk for lk in d['links'] if lk[0] not in DETACH]
for ln, snid in DETACH.items():
    for o in nodes[snid].get('outputs', []):
        if o.get('links'):
            o['links'] = [x for x in o['links'] if x != ln]

# ---- mute SAM branch so the A-run doesn't waste time computing SAM ----
for sid in (404,405,406,407,408,410,411,412):
    if sid in nodes:
        nodes[sid]['mode'] = 2   # never/mute

# ---- fix seed on WanVideoSampler #128 ----
s128 = nodes[128]
wv = s128['widgets_values']
# widgets: [steps, cfg, shift, seed, control_after_generate, ...]
if len(wv) > 4:
    wv[4] = 'fixed'

# ---- commit ----
d['nodes'].extend(new_nodes)
d['links'].extend(new_links)
d['last_node_id'] = nid
d['last_link_id'] = lid

with open(DST, 'w', encoding='utf-8') as f:
    json.dump(d, f, ensure_ascii=False, indent=2)

print('WROTE', DST)
print('new nodes:', [n['id'] for n in new_nodes])
print('node id range:', new_nodes[0]['id'], '..', nid, '  last_link_id', lid)
print('#194 mask-video inputs now:')
for nm in ('ref_target_masks_video','ref_target_masks_video_2','ref_target_masks_video_3'):
    ii = input_idx(nm); print('  ', nm, 'link', n194['inputs'][ii]['link'])
print('seed control #128 ->', wv[4], ' seed', wv[3])
print('SAM nodes muted:', [(sid,nodes[sid]['mode']) for sid in (404,405,406,407,408,410,411,412) if sid in nodes])
