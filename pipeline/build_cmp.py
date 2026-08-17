"""Сверка: патч в model.py против ноды ComfyUI-WanAudioTokenGate.
Два воркфлоу, всё одинаково кроме того, ГДЕ применяется гейт:
  A (cmp_patch): 194.audio_token_gate = True,  ноды нет
  B (cmp_node):  194.audio_token_gate = False, гейт делает нода между 374 и 128
Ожидание: результаты совпадают (обе точки — умножение x_audio сразу после audio_cross_attn).

Клип: вертикальный мотокросс, 720x1280. Кадров 81 (не 182): при 720x1280 это ~ та же
нагрузка на VRAM, что 200 кадров при 832x480, которые проходили. Окно 245 > 81 => одно окно.
Маска: женщина, union за клип, центр 570,387, бокс 231x249.
"""
import json, shutil, os

KF = "/home/nikitalisin/Downloads/keyframe_mask"
INP = "/home/nikitalisin/comfyui/ComfyUI/input"
SRC = "/mnt/c/Users/NikitaLisin/Documents/Infinite talk/93dd2032282a82a2c4d06e2b0557e8c3cc4c3842b7ffd959b59e16f32d9e2837.mp4"

N = 81
# 720x1280 не влезло в 24 ГБ (OOM: занято 15.12, запрошено ещё 4.26). Берём 480x832 —
# тот же бюджет пикселей, что 832x480, на котором 200 кадров проходили без OOM.
W, H = 480, 832
# маска пересчитана из системы 720x1280: s=max(480/720,832/1280)=0.6667, срез 10.5 px сверху
CX, CY, MW_, MH_ = 380, 243, 154, 166

if not os.path.exists(f"{INP}/moto_src.mp4"):
    shutil.copy(SRC, f"{INP}/moto_src.mp4")
    print("исходник скопирован -> input/moto_src.mp4")

base = json.load(open(f"{KF}/WF_black_eminem_ss2.json", encoding="utf-8"))


def build(tag, gate_in_node):
    g = json.loads(json.dumps(base))
    nodes = {n["id"]: n for n in g["nodes"]}
    links = g["links"]

    nodes[373]["widgets_values"]["video"] = "moto_src.mp4"
    nodes[270]["widgets_values"] = [N]
    nodes[245]["widgets_values"] = [W]          # ширина геометрии
    nodes[246]["widgets_values"] = [H]          # высота
    nodes[131]["widgets_values"]["filename_prefix"] = tag
    wv = nodes[192]["widgets_values"]
    wv[0], wv[1], wv[2], wv[3] = W, H, 245, 56  # одно окно
    # 194: [normalize_loudness, num_frames, fps, audio_scale, audio_cfg_scale,
    #       multi_audio_type, audio_token_gate, add_noise_floor, smooth_transients]
    nodes[194]["widgets_values"][6] = (not gate_in_node)

    for nid in (506, 507):
        nodes[nid]["mode"] = 4                  # покадровые PNG не нужны

    link_id = g["last_link_id"]
    node_id = max(nodes) + 1

    shape_id = node_id
    shape = {
        "id": shape_id, "type": "CreateShapeMask", "pos": [-700, -300], "size": [300, 200],
        "flags": {}, "order": 0, "mode": 0, "inputs": [],
        "outputs": [{"name": "mask", "type": "MASK", "links": []},
                    {"name": "mask_inverted", "type": "MASK", "links": []}],
        "properties": {"Node name for S&R": "CreateShapeMask"},
        "widgets_values": ["square", N, CX, CY, 0, W, H, MW_, MH_],
    }
    g["nodes"].append(shape)

    # маска -> 194.ref_target_masks_video (слот 6)
    link_id += 1
    g["links"] = [l for l in links if not (l[3] == 194 and l[4] == 6)]
    g["links"].append([link_id, shape_id, 0, 194, 6, "MASK"])
    shape["outputs"][0]["links"] = [link_id]
    for inp in nodes[194]["inputs"]:
        if inp["name"] == "ref_target_masks_video":
            inp["link"] = link_id
    nodes[507]["outputs"][0]["links"] = []

    if gate_in_node:
        gate_id = node_id + 1
        link_id += 1
        l_model_in = link_id                    # 374 -> gate
        link_id += 1
        l_mask = link_id                        # shape -> gate
        link_id += 1
        l_model_out = link_id                   # gate -> 128
        gate = {
            "id": gate_id, "type": "WanVideoAudioTokenGate", "pos": [-350, -300],
            "size": [320, 130], "flags": {}, "order": 0, "mode": 0,
            "inputs": [{"name": "model", "type": "WANVIDEOMODEL", "link": l_model_in},
                       {"name": "mask", "type": "MASK", "link": l_mask}],
            "outputs": [{"name": "model", "type": "WANVIDEOMODEL", "links": [l_model_out]}],
            "properties": {"Node name for S&R": "WanVideoAudioTokenGate"},
            "widgets_values": [True, 1.0, 0.5],   # enabled, strength, coverage_threshold
        }
        g["nodes"].append(gate)
        shape["outputs"][0]["links"].append(l_mask)
        # 374 -> gate -> 128.model  (вместо 374 -> 128)
        g["links"] = [l for l in g["links"] if not (l[3] == 128 and l[4] == 0)]
        g["links"] += [[l_model_in, 374, 0, gate_id, 0, "WANVIDEOMODEL"],
                       [l_mask, shape_id, 0, gate_id, 1, "MASK"],
                       [l_model_out, gate_id, 0, 128, 0, "WANVIDEOMODEL"]]
        for inp in nodes[128]["inputs"]:
            if inp["name"] == "model":
                inp["link"] = l_model_out
        for out in nodes[374]["outputs"]:
            if out["name"] == "model":
                out["links"] = [l_model_in]

    g["last_node_id"] = node_id + (1 if gate_in_node else 0)
    g["last_link_id"] = link_id
    path = f"{KF}/WF_{tag}.json"
    json.dump(g, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"{path}: гейт {'в НОДЕ' if gate_in_node else 'в ПАТЧЕ'}, "
          f"194.audio_token_gate={nodes[194]['widgets_values'][6]}, {N} кадров {W}x{H}")
    return path


build("cmp_patch", gate_in_node=False)
build("cmp_node", gate_in_node=True)
