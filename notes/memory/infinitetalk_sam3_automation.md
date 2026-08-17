---
name: infinitetalk_sam3_automation
description: "Проект автоматизации таргет-липсинка InfiniteTalk в 2 этапа на SAM3 (детекция → выбор говорящего → генерация). Прототип локально, финал в Colab. В работе."
metadata: 
  node_type: memory
  type: project
  originSessionId: 33800f3e-6377-4ba1-8fda-70cfae2308f9
---

Цель: автоматизировать назначение «кто говорит» в InfiniteTalk. Юзер грузит видео → **этап 1**: показать пронумерованные лица (картинка+список) → **этап 2**: выбрать говорящего, ему sound.mp3, остальным тишина → собрать воркфлоу → генерация. Финал — Colab, но прототипируем локально на запущенном ComfyUI.

**РЕШЕНО строить на SAM3** (юзер прямо потребовал, не SAM2). Команда «давай хуярь» = строить прототип.

## Архитектура (согласована)
- Драйвер: Python-оркестратор поверх ComfyUI HTTP API (порт 8188), переносимый в Colab. Сверху Gradio (2 шага) — рекомендовано, не подтверждено финально.
- **Этап 1:** `LoadSAM3Model → SAM3Grounding(image=первый кадр 960×544, text_prompt="person", confidence_threshold, max_detections=4..6)` → `visualization`(IMAGE)=превью с обводкой, `boxes`(STRING JSON)=нумеруем 1..N, `masks`. Патч sam3 рисует obj_id на лице (см. [[infinitetalk_sam3_facelabel_patch]]).
- **Этап 2:** `SAM3VideoSegmentation(prompt_mode="box", video_frames=весь батч, positive_boxes=бокс выбранного из этапа1) → SAM3Propagate(direction="both") → SAM3VideoOutput(obj_id)` → MASK по кадрам → вход **`ref_target_masks_video`** ноды 194 (НЕ статичный `ref_target_masks`). sound.mp3→`audio_1`, остальным тишина через `MultiTalkSilentEmbeds` или просто не назначать.

## Почему так (диагноз бага, подтверждён замером)
Текущая статичная круг-маска ДРЕЙФИТ на ~3-й сек (кадр 75–81 = граница окна). Замер рот/лоб motion ratio: окно1 (0–75) говорит левый (1.45 vs остальные ~1.0); после 75 липсинк ПРОТЕКАЕТ на блондинку (её ratio 1.12→2.13). Это [[infinitetalk_window_targeting_bug]]. Трекинг-маска (ref_target_masks_video) — фикс. Тест успешности: после 3с блондинка НЕ должна подхватывать.

## Файл воркфлоу и ключевые ноды
`C:\Users\NikitaLisin\Downloads\V2V_multi (3)local1 (2).json` (UI-формат). Res 960×544 (ноды 245/246 INTConstant), max_frames 150 (нода 270). Источник видео: нода 373 VHS_LoadVideo = `3761205-uhd_3840_2160_25fps.mp4`. Ресайз: нода 230 ImageResizeKJv2 (keep_proportion=crop, center, div_by 16) → 960×544.
- 194 `MultiTalkWav2VecEmbeds`: audio_1←silence(378→304), audio_2←sound.mp3(377→369), ref_target_masks←402. multi_audio_type="para".
- 405 `CreateShapeMask` = маска левого мужика (310,126,105,120), даёт mask + mask_inverted в 402 `MaskBatchMulti`(inputcount=2). Инверсия = ВСЕ остальные → поэтому при sound на инверсии говорят трое. Для «1 говорящий»: 1 маска + sound на audio_1, audio_2 отключить.

## Координаты 4 лиц (960×544, CreateShapeMask circle) — проверены наложением
| # | кто | location_x | location_y | shape_w | shape_h |
|---|---|---|---|---|---|
| 1 | левый мужик (борода, крем свитер) | 310 | 126 | 105 | 120 |
| 2 | блондинка | 434 | 189 | 110 | 124 |
| 3 | рыжая | 589 | 181 | 110 | 124 |
| 4 | правый мужик | 758 | 100 | 116 | 128 |
Источник 3840×2160: умножай на 4 (x) и ~4 (y). Haar НЕ видит левого (борода/профиль) — детектор брать YOLO-face или SAM3-grounding.

## Сделано / СЛЕДУЮЩИЙ ШАГ
- Готов `C:\Users\NikitaLisin\mt_auto\comfy_api.py` (клиент: upload_file, queue_prompt, wait, get_image, run). `requests` 2.32.5 есть.
- **TODO дальше:** написать `stage1_detect.py` (граф LoadImage→LoadSAM3Model→SAM3Grounding→SaveImage+ShowText|pysssss для boxes), прогнать, показать превью. Потом stage2 (SAM3 video трекинг → ref_target_masks_video → генерация). SAM3 ещё не гоняли через API — на первом LoadSAM3Model может качать модель.

## Окружение (важные грабли)
- Bash-tool = ВИНДОВЫЙ python (win32), `~`=/c/Users/NikitaLisin, доступа к WSL `/home` НЕТ. `/mnt/c` не работает — использовать `/c/`. ComfyUI крутится в WSL, но доступен по `127.0.0.1:8188` с винды. Файлы в ComfyUI/input грузить через HTTP `/upload/image` (кросс-ФС).
- ffmpeg/ffprobe: `/c/Users/NikitaLisin/AppData/Local/.../Gyan.FFmpeg/.../bin`. opencv (cv2 4.13, win) + haarcascades есть.
- Кадр 960×544 из источника: `ffmpeg -i src -vf scale=-2:544,crop=960:544`.
