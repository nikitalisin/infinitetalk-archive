import json
d=json.load(open('/home/nikitalisin/comfyui/ComfyUI/user/default/workflows/V2V_perwindow_B_UI.json'))
nodes={n['id']:n for n in d['nodes']}
for i in (400,402):
    print(f"===== NODE {i} =====")
    print(json.dumps(nodes[i], ensure_ascii=False, indent=1))
print("last_node_id", d.get('last_node_id'), "last_link_id", d.get('last_link_id'))
# show #410/411/412 outputs (links to detach) and #194 input links
for i in (410,411,412):
    n=nodes[i]
    print(f"#{i} outputs:", [(o.get('name'),o.get('links')) for o in n.get('outputs',[])])
