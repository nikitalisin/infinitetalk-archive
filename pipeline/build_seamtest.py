#!/usr/bin/env python3
"""Собирает два воркфлоу для теста шва (120 кадров, окно 81 -> 2 окна, граница на 81).

База: WF_black_eminem_ss2.json (denoise 1.0 / start_step 2 / audio_token_gate ON).
Меняем на конфиг RunningHub, где шва нет: InfiniteTalk Single + окно 81 / motion 9.
Seed фиксируется — прогоны должны отличаться ТОЛЬКО проверяемым фактором.

  A: WF_seamtest_single.json      -> запускать как есть
  B: WF_seamtest_srclatent.json   -> запускать с IT_MOTION_SOURCE=source_latent

  python submit_wf.py WF_seamtest_single.json
"""
import json, os

KF = os.path.dirname(os.path.abspath(__file__))
BASE = f"{KF}/WF_black_eminem_ss2.json"
FRAMES = 120
SEED = 465484085186226

def build(out_name, prefix, notes):
    g = json.load(open(BASE, encoding="utf-8"))
    N = {n["id"]: n for n in g["nodes"]}

    # 120 кадров исходника
    N[270]["widgets_values"] = [FRAMES]
    # маски на 120 кадров
    N[506]["widgets_values"]["directory"] = "/home/nikitalisin/comfyui/ComfyUI/input/masks_black_eminem_120"
    # окно 81 / motion 9 -> шаг 72, граница окна на кадре 81 (как в RunningHub-воркфлоу)
    w = list(N[192]["widgets_values"])
    w[2], w[3] = 81, 9
    N[192]["widgets_values"] = w
    # InfiniteTalk Single вместо Multi
    N[120]["widgets_values"] = ["infinitetalk_single.safetensors"]
    # фиксированный seed: A/B должны отличаться только одним фактором
    s = list(N[128]["widgets_values"])
    s[3], s[4] = SEED, "fixed"
    N[128]["widgets_values"] = s
    # имя результата
    N[131]["widgets_values"]["filename_prefix"] = prefix

    json.dump(g, open(f"{KF}/{out_name}", "w", encoding="utf-8"), ensure_ascii=False)
    print(f"{out_name}")
    print(f"    max_frames        {N[270]['widgets_values'][0]}")
    print(f"    маски             {N[506]['widgets_values']['directory'].split('/')[-1]} ")
    print(f"    окно/motion       {N[192]['widgets_values'][2]} / {N[192]['widgets_values'][3]}  -> шаг {N[192]['widgets_values'][2]-N[192]['widgets_values'][3]}, граница окна на кадре 81")
    print(f"    InfiniteTalk      {N[120]['widgets_values'][0]}")
    print(f"    база / квант      {N[374]['widgets_values'][0]} / {N[374]['widgets_values'][2]}")
    print(f"    sampler           steps={s[0]} denoise={s[8]} start_step={s[11]} seed={s[3]} ({s[4]})")
    print(f"    audio_token_gate  {N[194]['widgets_values'][6]}")
    print(f"    результат         {prefix}_00001.mp4")
    print(f"    {notes}\n")

build("WF_seamtest_single.json",     "seamtest_single",     "запуск: python submit_wf.py WF_seamtest_single.json")
build("WF_seamtest_srclatent.json",  "seamtest_srclatent",  "запуск: только при IT_MOTION_SOURCE=source_latent")
build("WF_seamtest_prevlatent.json", "seamtest_prevlatent", "запуск: только при IT_MOTION_SOURCE=prev_latent")

print("после прогонов: добавь имена в degrade_probe.py и сравни кривую резкости")
print("эталон одного окна (падения нет): 93 -> 151;  сломанный случай: 82 -> 40 -> 29")
