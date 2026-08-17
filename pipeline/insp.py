import json, re, os
oi = json.load(open("/tmp/oi.json"))
print("=== ноды, отдающие STRING (для входа coordinates) ===")
for k in sorted(oi):
    if oi[k]["output"] == ["STRING"] and len(oi[k]["input"].get("required", {})) <= 2:
        print("  ", k, "| module:", oi[k].get("python_module"), "| in:", list(oi[k]["input"].get("required", {})))
print("\n=== MaskToImage / ImageToMask ===")
for k in ("MaskToImage", "ImageToMask", "InvertMask"):
    if k in oi:
        print("  ", k, "->", oi[k]["output"], list(oi[k]["input"].get("required", {})))
print("\n=== DEPRECATED / EXPERIMENTAL флаги ===")
for k in ("CreateShapeMask", "CreateShapeMaskOnPath", "CreateShapeImageOnPath",
          "ImageBatchRepeatInterleaving", "MaskBatchMulti"):
    if k in oi:
        d = oi[k]
        print(f"   {k:30s} deprecated={d.get('deprecated')} experimental={d.get('experimental')}")
        desc = (d.get("description") or "").strip().replace("\n", " ")[:150]
        if desc:
            print(f"      {desc}")
