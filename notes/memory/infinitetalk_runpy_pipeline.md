---
name: infinitetalk-runpy-pipeline
description: "run.py — весь InfiniteTalk-процесс в две команды (faces/gen), проверен боевым прогоном 05.08"
metadata: 
  node_type: memory
  type: project
  originSessionId: 000e62a7-4244-48fc-acc0-cf0c5c2bbc69
  modified: 2026-08-05T08:52:27.216Z
---

Рабочий процесс собран в CLI 05.08.2026, руками в UI больше кликать не надо.
`~/Downloads/keyframe_mask/run.py` + `wf2api.py` (конвертер UI→API, вынут из `submit_wf.py`;
сам `submit_wf.py` не тронут). Обёртка над `WF_pick_face.json`, см. [[infinitetalk-tokengate-node]].

```bash
cd ~/Downloads/keyframe_mask
~/kf_venv/bin/python run.py faces --video ~/clip.mp4                      # 1 картинка, лица с номерами
~/kf_venv/bin/python run.py gen --video ~/clip.mp4 --audio ~/v.mp3 --obj-id 2
```

**Звать ТОЛЬКО `~/kf_venv/bin/python`** — cv2/soundfile есть лишь там; в системном python и
в comfyui/venv их нет, а **ffprobe/ffmpeg в WSL отсутствует вообще** (замер длины идёт через cv2).

Грабли воркфлоу, найденные при сборке (не переоткрывать):
- у ноды **194 MultiTalkWav2VecEmbeds `num_frames`/`fps` приходят ПО СВЯЗИ** от 373 VHS_LoadVideo /
  307 VideoInfo, у 131 `frame_rate` тоже. Записать туда число = порвать связь. Длина ставится
  в ОДНОМ месте — INTConstant **270** (`frame_load_cap`), остальное граф согласует сам.
- id нод: 373 видео, 377 аудио, 270 длина, 192 frame_window_size, 128 сэмплер (start_step),
  503 SAM3VideoOutput (obj_id), 509 MaskToMouthBand, 508 гейт, 131 VideoCombine, 510 превью лиц.
- гейт `background` принимает только `silence|zero`; `motion_frame` гейта обязан совпадать с 192 (=9).
- faces-режим = подграф до 510 (PreviewImage→SaveImage + GetImageRangeFromBatch 0,1), Wan не грузится.
- окно auto = ближайшее сверху 4k+1 ≥ кадров; >245 кадров в 3090 одно окно не влезает — скрипт
  предупреждает и остаётся на многооконном 121.
- VideoCombine `trim_to_audio=True` — результат короче запрошенного, если аудио короче (60→56 кадров).

Проверено боевым прогоном 05.08: faces дал `output/faces_00001_.png` (лица 0/1/2 подписаны),
gen дал `output/smoke_00001-audio.mp4`, 56 кадров 832×480 @25.
