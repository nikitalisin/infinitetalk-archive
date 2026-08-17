"""Диагноз воркфлоу: перерисует ли он исходник (и почему).
  python wf_diag.py "<путь к UI-json>"
Смотрит: подаются ли латенты исходника в sampler.samples (v2v) или он генерит с нуля (i2v),
add_noise_to_samples, denoise_strength/start_step, режим 192, источник маски, окно/motion.
"""
import json, sys

p = sys.argv[1]
g = json.load(open(p, encoding="utf-8"))
nodes = {n["id"]: n for n in g["nodes"]}
links = {l[0]: l for l in g["links"]}
BYP = {2, 4}

print(f"файл: {p.split(chr(92))[-1]}")
print(f"нод: {len(nodes)}, из них выключено/bypass: {sum(1 for n in nodes.values() if n.get('mode') in BYP)}\n")


def wname(cls, n):
    """порядок виджетов известен только для нужных типов — задаём руками"""
    tables = {
        "WanVideoSampler": ["steps", "cfg", "shift", "seed", "control_after_generate", "force_offload",
                            "scheduler", "riflex_freq_index", "denoise_strength", "batched_cfg",
                            "rope_function", "start_step", "end_step", "add_noise_to_samples"],
        "WanVideoImageToVideoMultiTalk": ["width", "height", "frame_window_size", "motion_frame",
                                          "force_offload", "colormatch", "tiled_vae", "mode", "output_path"],
        "WanVideoEncode": ["enable_vae_tiling", "tile_x", "tile_y", "tile_stride_x", "tile_stride_y",
                           "noise_aug_strength", "latent_strength"],
    }
    wv = n.get("widgets_values")
    if isinstance(wv, dict):
        return wv
    if cls not in tables or not isinstance(wv, list):
        return wv
    return dict(zip(tables[cls], wv))


def src_of(nid, inp_name):
    n = nodes[nid]
    for inp in n.get("inputs", []) or []:
        if inp["name"] == inp_name and inp.get("link") in links:
            l = links[inp["link"]]
            return l[1], nodes[l[1]]["type"], nodes[l[1]].get("mode")
    return None


INTEREST = ("WanVideoSampler", "WanVideoImageToVideoMultiTalk", "WanVideoEncode", "VHS_LoadVideo",
            "LoadImage", "MultiTalkWav2VecEmbeds", "ImageToMask", "VHS_LoadImagesPath",
            "CreateShapeMask", "CreateShapeMaskOnPath", "CreateShapeImageOnPath", "MaskBatchMulti",
            "ImageBatchRepeatInterleaving", "WanVideoLoraSelect", "ImageResizeKJv2", "VHS_VideoCombine")
for nid, n in sorted(nodes.items()):
    if n["type"] not in INTEREST:
        continue
    tag = " [BYPASS]" if n.get("mode") in BYP else ""
    print(f"{nid:>5} {n['type']}{tag}")
    w = wname(n["type"], n)
    if isinstance(w, dict):
        skip = ("videopreview", "audiopreview", "control_after_generate")
        print("      ", {k: v for k, v in w.items() if k not in skip})
    elif w:
        print("      ", w)

print("\n--- ГЛАВНОЕ: откуда sampler берёт latents ---")
for nid, n in nodes.items():
    if n["type"] != "WanVideoSampler" or n.get("mode") in BYP:
        continue
    s = src_of(nid, "samples")
    w = wname("WanVideoSampler", n)
    print(f"sampler {nid}: samples <- {s}")
    if s is None:
        print("   >>> ЛАТЕНТОВ ИСХОДНИКА НЕТ => чистая генерация (i2v): кадр 1 как референс,")
        print("       остальное движок ДОРИСОВЫВАЕТ с нуля. Исходник сохраняться не может.")
    else:
        print(f"   denoise_strength={w.get('denoise_strength')} start_step={w.get('start_step')}"
              f" add_noise_to_samples={w.get('add_noise_to_samples')} steps={w.get('steps')}")
        ss, dn, steps = w.get("start_step"), w.get("denoise_strength"), w.get("steps") or 4
        eff = ss if (dn in (1.0, 1) and ss) else steps - int(steps * (dn or 1.0)) - 1
        print(f"   эффективный start_step = {eff} из {steps} шагов")
    st = src_of(nid, "image_embeds")
    if st:
        m = wname("WanVideoImageToVideoMultiTalk", nodes[st[0]])
        if isinstance(m, dict):
            print(f"   image_embeds <- {st[1]} mode={m.get('mode')} window={m.get('frame_window_size')}"
                  f" motion={m.get('motion_frame')} colormatch={m.get('colormatch')}")
