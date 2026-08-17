import json
J='/mnt/c/Users/NikitaLisin/Downloads/SAM_perframe_composite_268230.json'
d=json.load(open(J))
nodes={n['id']:n for n in d['nodes']}
links={l[0]:l for l in d['links']}
# #194 inputs
n194=next(n for n in d['nodes'] if n['type']=='MultiTalkWav2VecEmbeds')
print('MultiTalkWav2VecEmbeds id', n194['id'])
for i,inp in enumerate(n194['inputs']):
    lk=inp.get('link'); src=''
    if lk in links:
        s=links[lk]; src=f"<- #{s[1]} {nodes[s[1]]['type']}"
    if 'mask' in inp['name'] or 'audio' in inp['name']:
        print(f"  [{i}] {inp['name']:24} link={lk} {src}")
print('--- CreateShapeMask nodes ---')
for n in d['nodes']:
    if n['type']=='CreateShapeMask':
        outl=n['outputs'][0].get('links')
        tgt=[nodes[links[l][3]]['type'] for l in (outl or []) if l in links]
        print(f"#{n['id']} '{n.get('title','')}' wv={n['widgets_values']} mask->{tgt}")
print('--- MaskBatchMulti ---')
for n in d['nodes']:
    if n['type']=='MaskBatchMulti':
        ins=[(inp['name'],inp.get('link')) for inp in n['inputs']]
        outl=n['outputs'][0].get('links')
        tgt=[(links[l][3], nodes[links[l][3]]['type'], links[l][4]) for l in (outl or []) if l in links]
        print(f"#{n['id']} inputs={ins} wv={n['widgets_values']} masks->{tgt}")
print('--- VHS_LoadVideo ---')
for n in d['nodes']:
    if n['type']=='VHS_LoadVideo':
        wv=n['widgets_values']
        print(f"#{n['id']} video={wv.get('video')} frame_load_cap={wv.get('frame_load_cap')} custom_w/h={wv.get('custom_width')}/{wv.get('custom_height')}")
        for inp in n['inputs']:
            lk=inp.get('link')
            if lk in links: print(f"    in {inp['name']} <- #{links[lk][1]} {nodes[links[lk][1]]['type']}")
print('--- INTConstant ---')
for n in d['nodes']:
    if n['type']=='INTConstant':
        print(f"#{n['id']} = {n['widgets_values']}")
print('last_node_id',d.get('last_node_id'),'last_link_id',d.get('last_link_id'))
