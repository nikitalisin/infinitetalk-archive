---
name: infinitetalk_single_speaker_seam
description: "Single-speaker через audio_token_gate работает; нерешённая проблема — шов между окнами (motion_frame=9, colormatch=disabled)"
metadata: 
  node_type: memory
  type: project
  originSessionId: 07779ea8-899a-4c2d-b0f4-addbb494772d
---

Сессия 14-15.06: ручной single-speaker pipeline на новых видео (6278035 пара, **7894102 группа из ~9 девушек**, цель — говорит только кудрявая нижняя-правая).

**Что РАБОТАЕТ:**
- `audio_token_gate=true` + ОДНА маска на рот (`ref_target_masks_video`) + `audio_1`=голос (silence не нужен) → говорит строго таргет, утечки нет. Это решило «верхняя тоже заговорила» (та была из-за маски мимо лица — бокс стоял на волосах).
- Гейт КОНЦЕНТРИРУЕТ драйв → перегенерит/распирает лицо таргета → снизить `audio_scale` 1.5→~1.0-1.1 и маску плотно на рот (не на всё лицо), чтобы глаза/identity не перерисовывались.

**КРИТИЧЕСКИЙ факт (исправляет прежнюю ошибку про «56»):** шаг окна = `frame_num − motion_frame`. В ноде `WanVideoImageToVideoMultiTalk` #192 стоит `motion_frame=9` → шаг = 81−9 = **72**, НЕ 56. Я раньше говорил 56 (считал от motion_frame=25). Маски `frames=N` должны совпадать с реальным шагом окна.

**НЕРЕШЁННОЕ — жёсткий шов между окнами.** Причины в #192:
1. `motion_frame=9` — нахлёст крошечный → почти стык. ПЛАН: 9→**25** (плавнее + шаг станет 56, совпадёт с масками frames=56).
2. `colormatch='disabled'` → скачок цвета. ПЛАН: **включить** (mkl/reinhard).
3. если мало — motion_frame 33-40, audio_scale 0.9.

**Инструменты (в ~/):** скрипты ffmpeg-extract кадра в 832×480 + PIL grid/overlay для снятия координат лиц и визуализации маски (zoom_face.py, final_full.py, verify*.py). ffmpeg: `~/miniconda3/envs/sage310/lib/python3.10/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2`. Координаты лица снимать ЗУМОМ (на полном кадре промахивался по вертикали).

Связано: [[infinitetalk_manualmask_ab]], [[infinitetalk_window_targeting_bug]]. ComfyUI API-конвертер UI→prompt: `~/convert_and_run.py` (работает, через /object_info).
