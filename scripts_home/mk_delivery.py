import difflib, shutil, os
base = "/home/nikitalisin/comfyui/ComfyUI/custom_nodes/ComfyUI-WanVideoWrapper"
nodes = "/home/nikitalisin/comfyui/ComfyUI/custom_nodes"
out = "/mnt/c/Users/NikitaLisin/Downloads/MOVINGMASK_DELIVERY"

pairs = [
    (base + "/wanvideo/modules/model.py.bak_preperframe",
     base + "/wanvideo/modules/model.py",
     out + "/patch_model.py.diff", "model.py"),
    (base + "/multitalk/multitalk_loop.py.bak_preperframe",
     base + "/multitalk/multitalk_loop.py",
     out + "/patch_multitalk_loop.py.diff", "multitalk_loop.py"),
]
for old, new, dst, name in pairs:
    a = open(old).read().splitlines(keepends=True)
    b = open(new).read().splitlines(keepends=True)
    diff = "".join(difflib.unified_diff(a, b, fromfile=name + " (original)",
                                        tofile=name + " (per-frame patch)", n=4))
    open(dst, "w").write(diff)
    print("wrote", os.path.basename(dst), "| diff bytes:", len(diff))

shutil.copy(nodes + "/multitalk_target_selector/__init__.py",
            out + "/BONUS_node_MultiTalkSAM3TargetRouter.py")
print("copied router node")
print("contents:", sorted(os.listdir(out)))
