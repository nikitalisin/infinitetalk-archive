import json, os
WD = '/home/nikitalisin/comfyui/ComfyUI/user/default/workflows'
d = json.load(open(os.path.join(WD, 'V2V_perwindow_B_UI.json')))
nodes = {n['id']: n for n in d['nodes']}

def show(nid):
    n = nodes.get(nid)
    if not n: print(f'#{nid} MISSING'); return
    print(f"#{nid} {n.get('type')} '{n.get('title','')}' widgets={n.get('widgets_values')}")

print("== CreateShapeMask rectangles (default tool) ==")
for i in (400,401,403):
    show(i)
print("\n== MaskBatchMulti ==")
show(402)
print("\n== Audio loaders ==")
for n in d['nodes']:
    if n.get('type') in ('LoadAudio','VHS_LoadAudioUpload'):
        show(n['id'])
print("\n== Video loader ==")
for n in d['nodes']:
    if n.get('type') == 'VHS_LoadVideo':
        show(n['id'])
print("\n== SAM3 segmentation prompt / config ==")
for n in d['nodes']:
    if n.get('type') in ('SAM3VideoSegmentation','SAM3Propagate'):
        show(n['id'])
print("\n== Sampler ==")
show(128)
