---
name: infinitetalk_sam3_singlewindow
description: "16.06: собран SAM3 single-window воркфлоу; диагностирован баг 'маска прыгает по лицам' (text-grounding obj_id) и переход на box-seed; НОВЫЙ затык — бокс сел на волосы, никто не говорит."
metadata: 
  node_type: memory
  type: project
  originSessionId: b329df54-af89-46a5-a95c-744e399d63f7
---

Сессия 16.06.2026. Тестируем рабочий **single-window** воркфлоу на новых видео + строим SAM3-версию.

## Контекст
- База: `Downloads/WORKFLOW_singleWINDOW_API (1) (1).json` (UI-формат, 39 нод, 832×480). Single-window цел: нода 192 `WanVideoImageToVideoMultiTalk` widgets `[832,480,245,56,False,'disabled',...]` (frame_window_size=245 > длины → один кусок, colormatch=disabled). Маска шла `424 CreateShapeMask → 194.ref_target_masks_video` (статичный овал).
- Нода **194 MultiTalkWav2VecEmbeds**: audio_1←вокал(369), ref_target_masks_video — слот для покадровой маски; num_frames←373.frame_count, fps. Один голос + одна маска = говорит один.
- Картинка для движка: `373 VHS_LoadVideo → 230 ImageResizeKJv2 (keep_proportion=crop,center,832×480) → 231 GetImageRange → 291 → 192`. Энкод 229 берёт 230 напрямую.

## Ручные маски (832×480, CreateShapeMask, location=ЦЕНТР)
Эквивалент кропа движка я считал как ffmpeg `scale=-2:480,crop=832:480` (НАДО ПЕРЕПРОВЕРИТЬ — см. затык ниже).
- Видео `3250230` (6 чел, спич-баблы): таргет брюнетка в очках 3-я слева, рот (328,177), мелкий круг 46×36 — вышло «говно» (мелкая).
- Видео `3761205` (4 чел: L-мужик, косички, **рыжая**, R-мужик): рыжая рот (542,196). Размеры пробовали: мелкий 52×34 → плохо; средний 100×92 (центр 540,203); **на всё лицо овал центр (545,176) 106×132** — этот стоит в базе (нода 424).

## SAM3 воркфлоу — `Downloads/WORKFLOW_singleWINDOW_SAM3.json` (СОБРАН)
Граблены готовые SAM3-ноды из `V2V_3class_sam_UI (2) (2).json` (id не конфликтуют). Цепочка:
`404 LoadSAM3Model → 405 SAM3VideoSegmentation → 406 SAM3Propagate(both) → 407 SAM3VideoOutput(obj_id→194.ref_target_masks_video) ; 416 SAM3VideoOutput(obj_id=-1,plot_all)→417 PreviewImage`. 405.video_frames←230.IMAGE.

## БАГ «маска прыгает с лица на лицо» — ДИАГНОЗ (код, не догадка)
`comfyui-sam3/nodes/sam3_video_nodes.py` L844-850: `output_mask = frame_mask[obj_id]` — **позиционный** индекс в стопке кадра; иначе (L850) `output_mask = combined_mask` (ВСЕ лица). L810: `num_objects = max(.., frame_mask.shape[0])` — число объектов МЕНЯЕТСЯ покадрово. При `text_prompt="person"` SAM3 детектит переменный набор → слот obj_id уезжает на соседа + combined-ветка течёт на всех. Подтверждено замером движения рта по 4 зонам (видео 00007): «говорящий» скачет L-man→redhead→braids→R-man, стабильного нет.

## ФИКС применён: box-seed (один объект)
Добавлены `418 SAM3CreateBox` + `419 SAM3CombineBoxes` → `405.positive_boxes`, `405.prompt_mode="box"`. Объект ровно один → стопка [1,H,W] → obj_id=0 всегда таргет, combined не сработает. Координаты бокса РЫЖЕЙ нормированы (доли 0-1): cx=0.655, cy=0.367, w=0.127, h=0.275 (из центра 545,176 / 832×480). Смена таргета = поменять только бокс: cx=mouth_x/832, cy=face_y/480, w≈0.13, h≈0.29.

## ⛔ НОВЫЙ ЗАТЫК (на этом остановились, видео 00011)
Box-seed сел на **ВОЛОСЫ** рыжей (синий оверлей+«0» на причёске), никто не говорит. Превью `Downloads/ComfyUI_temp_ctufr_00563_.png` = 832×480, мой `frame3761_832x480.png` = тоже 832×480. ГИПОТЕЗА: либо мои координаты по вертикали/горизонтали не совпадают с кадром движка (ImageResizeKJv2 crop ≠ мой ffmpeg crop), либо превью — другой индекс кадра, и люди сместились. **СЛЕДУЮЩИЙ ШАГ:** сравнить пиксельно ComfyUI_temp vs мой ffmpeg-кадр (наложить нормир. бокс на оба), выяснить реальный кроп движка, пересчитать бокс рыжей чтобы попал на ЛИЦО (низ бокса = рот). Только потом гонять генерацию. Если ровно — сравнить box-seed трек vs статичный овал.

## Colab (обсудили план)
Gradio 2-шага поверх ComfyUI headless + API (драйвер `mt_auto/comfy_api.py` уже есть). Грабли: 1) персистентность — модели/ноды/SAM3-чекпойнт на Google Drive + симлинки; 2) GPU — single-window упирается в VRAM, T4 16ГБ впритык (~5-6с, block swap 40), нужен Colab Pro L4/A100; 3) экспортнуть воркфлоу в **API-формат** (dev mode → Save API Format) для драйвера. `/prompt` исполняет только ноды до запрошенного выхода → детекция (выход=416) и генерация (выход=VideoCombine) = 2 вызова одного JSON.

См. [[infinitetalk_singlewindow_solution]], [[infinitetalk_sam3_automation]], [[infinitetalk_targetselector_session]], [[infinitetalk_window_targeting_bug]].
