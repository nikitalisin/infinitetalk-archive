import json, sys
p = sys.argv[1] if len(sys.argv) > 1 else "/home/nikitalisin/Downloads/keyframe_mask/WF_black_eminem_ss2.json"
g = json.load(open(p, encoding="utf-8"))
print("keys:", list(g.keys()))
print("last_node_id", g.get("last_node_id"), "last_link_id", g.get("last_link_id"))
ids = {n["id"]: n for n in g["nodes"]}
for nid in (507, 506, 194, 192, 373, 270, 131, 377):
    n = ids.get(nid)
    if not n:
        print(nid, "нет")
        continue
    print("---", nid, n["type"], "mode=", n.get("mode"))
    print("   inputs :", json.dumps(n.get("inputs"), ensure_ascii=False))
    print("   outputs:", json.dumps(n.get("outputs"), ensure_ascii=False))
    print("   widgets:", json.dumps(n.get("widgets_values"), ensure_ascii=False)[:300])
print("--- links (первые 3):")
for l in g["links"][:3]:
    print("   ", l)
print("--- link на вход 194.ref_target_masks_video:")
for l in g["links"]:
    if l[3] == 194:
        print("   ", l)
