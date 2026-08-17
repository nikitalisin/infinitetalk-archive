---
name: infinitetalk_manualmask_ab
description: A/B ручная per-window маска (CreateShapeMask) против SAM; ключевой факт — движок берёт 1 маску на окно
metadata: 
  node_type: memory
  type: project
  originSessionId: 07779ea8-899a-4c2d-b0f4-addbb494772d
---

Собран `V2V_AB_manualmask.json` (копия `V2V_perwindow_B_UI.json`) для ручного A/B: **ручные едущие прямоугольники vs SAM**.

**Не-очевидный факт движка (главное):** цикл `multitalk_loop.py:228` берёт из видео-маски **РОВНО ОДНУ маску на окно**, по кадру `audio_start_idx`. Шаг окна = `frame_num - motion_frame = 81-25 = 56` (НЕ 81!), старты окон 0/56/112… Значит покадровый трекинг SAM **прореживается до 1 маски/окно** → по временно́му разрешению SAM ≡ ручные кейфреймы; SAM выигрывает только в ФОРМЕ контура, не в швах. Обновлять маску чаще, чем раз в окно, бесполезно (только уменьшение `frame_window_size` реально учащает).

**Почему статика слетает на 81:** окно1 анкорится на реальный кадр 0 (`cond_image`), где бокс верен; окно2 берёт референсом едущий `cond_frame` (`multitalk_loop.py:555`), а статичный бокс остаётся в пикселях кадра 0 → при движении камеры/субъекта уезжает с лица. См. [[infinitetalk_window_targeting_bug]].

**Структура A-файла:** 3 класса × 3 сегмента CreateShapeMask (frames 56/56/38) → MaskBatchMulti → `ref_target_masks_video/_2/_3` (ноды 416-427). SAM-ветка (404-412) mode=2 (mute), seed fixed=676714306247067 (#128). Боксы выставлены по реальным позициям лиц (832×480), оверлеи в `~/ab_frames/overlay_{0,56,112}.png`.

**Тест 268230_medium:** камера панорамит вправо ~170px за 150 кадров (3 окна @0/56/112) — движение подтверждено, статика обязана слетать. Target = мужик в очках (центр), audio_1=sound.mp3, audio_2/3=silence. Билд-скрипт `~/build_ab.py` (идемпотентен, читает из оригинала). Связано: [[infinitetalk_perwindow_patch]], [[infinitetalk_targetselector_session]].

**B-прогон (SAM):** `V2V_perwindow_B_UI.json` — перед сравнением выставить тот же seed fixed 676714306247067.
