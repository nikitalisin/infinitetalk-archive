import json, os
WD = '/home/nikitalisin/comfyui/ComfyUI/user/default/workflows'
d = json.load(open(os.path.join(WD, 'V2V_perwindow_B_UI.json')))
nodes = {n['id']: n for n in d['nodes']}
links = {l[0]: l for l in d.get('links', [])}
n194 = nodes[194]
print("== #194", n194.get('type'), "INPUTS ==")
for i, inp in enumerate(n194.get('inputs', [])):
    lk = inp.get('link')
    src = ''
    if lk in links:
        s = links[lk]
        sn = nodes.get(s[1], {})
        src = f"<- #{s[1]} {sn.get('type','')} '{sn.get('title','')}' slot{s[2]}"
    print(f"  [{i}] {inp.get('name'):24} type={inp.get('type'):6} link={lk} {src}")
print("\n== #194 widgets ==")
print(n194.get('widgets_values'))
# also audio inputs / how many ref masks
