import json
d=json.load(open('/home/nikitalisin/comfyui/ComfyUI/user/default/workflows/V2V_AB_manualmask.json'))
nodes={n['id']:n for n in d['nodes']}
linkids={l[0] for l in d['links']}
linkmap={l[0]:l for l in d['links']}

# 1. every input.link must exist
dangling=[]
for n in d['nodes']:
    if n.get('mode')==2:   # muted nodes can keep stale refs, skip
        continue
    for inp in n.get('inputs',[]):
        lk=inp.get('link')
        if lk is not None and lk not in linkids:
            dangling.append((n['id'],n.get('type'),inp.get('name'),lk))
print("DANGLING input links (non-muted):", dangling if dangling else "none")

# 2. #194 mask-video inputs trace back to MaskBatchMulti -> 3 CreateShapeMask
n194=nodes[194]
for nm in ('ref_target_masks_video','ref_target_masks_video_2','ref_target_masks_video_3'):
    inp=next(i for i in n194['inputs'] if i['name']==nm)
    lk=inp['link']; src=linkmap[lk]; bid=src[1]; b=nodes[bid]
    feeders=[linkmap[i['link']][1] for i in b['inputs'] if i.get('link') is not None and i['name'].startswith('mask_')]
    ftypes=[nodes[f]['type'] for f in feeders]
    print(f"  {nm}: link{lk} <- #{bid}{b['type']} <- {feeders} {set(ftypes)}")

# 3. static ref_target_masks must be empty (so static path doesn't fight)
rt=next(i for i in n194['inputs'] if i['name']=='ref_target_masks')
print("static ref_target_masks link:", rt['link'])

# 4. SAM nodes muted & not feeding 194
sam=[(i,nodes[i]['mode']) for i in (404,405,406,407,408,410,411,412) if i in nodes]
print("SAM modes (2=mute):", sam)
sam_to_194=[l for l in d['links'] if l[3]==194 and nodes[l[1]]['type'].startswith('SAM3')]
print("SAM links into #194:", sam_to_194 if sam_to_194 else "none")

# 5. seed
print("seed ctrl #128:", nodes[128]['widgets_values'][4], "seed", nodes[128]['widgets_values'][3])
print("OK")
