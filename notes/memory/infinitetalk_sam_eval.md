---
name: infinitetalk-sam-evaluation-sam2-vs-sam3
description: "Статус оценки SAM2/SAM3 для target-трекинга в InfiniteTalk workflow — что протестировано, что выбрано"
metadata: 
  node_type: memory
  type: project
  originSessionId: 549c6445-c221-40dd-bec9-ed9b7ca2621a
---

## Контекст
Решаем проблемы #2 (overlapping faces) и #3 (late-appearing people) из переписки с Yong (автор) через замену статичной прямоугольной маски на SAM-трекинг. Yong подтвердил: люди локализуются по token-similarity ref↔video, прямоугольник не обязателен, SAM точнее. См. [[infinitetalk_postcomposite_todo]].

## ВЫБОР: SAM3 (text-prompt) — победил
Никите нужен UX как в его Colab-ноутбуке (`Downloads/sam3_object_tracking_fixed (6).ipynb`): текст-промпт находит ВСЕ головы, нумерует, подсвечивает, выбираешь по номеру. Локальные `comfyui-sam3` ноды это умеют — проверено.

## Тестовое видео
`C:\Users\NikitaLisin\Documents\Infinite talk\268230_medium.mp4` — 2560×1440, 25fps, ~12с (302 кадра). Офис, 3 человека. Скопирован в `ComfyUI/input/`. Тесты/скрипты в `C:\Users\NikitaLisin\Documents\Infinite talk\_sam_test\`.

## Боевой workflow — параметры (V2V_multi (3)local.json)
- Разрешение **832×480**, ресайз `ImageResizeKJv2 #230`: lanczos, **keep_proportion='crop', crop_position='center', divisible_by=16** (= cover+центр-кроп)
- INTConstant: Width#245=832, Height#246=480, Max frames#270=81
- Video loader #373: VHS_LoadVideo, native (resize на #230)
- Target-маска сейчас: CreateShapeMask#401 → MaskBatchMulti#402 → ref_target_masks#194
- ВАЖНО: ref_target_masks хочет MASK (не координаты!). SAM их и производит.

## SAM3 — РАБОТАЕТ (comfyui-sam3, PozzettiAndrea, sam3.pt 3.3GB)
- Ноды: `LoadSAM3Model`(req нет, auto precision), `SAM3VideoSegmentation`(prompt_mode text/point/box, text_prompt, video_frames/video, frame_idx, score_threshold→video_state), `SAM3Propagate`(sam3_model+video_state→masks,scores,video_state), `SAM3VideoOutput`(masks,video_state,scores; obj_id, plot_all_masks→masks,frames,visualization)
- text="head" детектит ВСЕ инстансы, каждый свой obj_id (ИНДЕКС в [N,H,W])
- plot_all_masks=True,obj_id=-1 → раскраска всех с легендой/номерами (как ноутбук)
- obj_id=N → маска только N; смена obj_id БЫСТРАЯ (не пересчитывает propagate)
- Тест 268230 @960×544: ID2🟢=мужик в очках(TARGET), ID1🔴=фон.мужчина, ID0🔵=женщина. Трекинг стабилен через панораму, маски по контуру, соседи не сливаются.
- цвета палитры: 0=blue,1=red,2=green,3=yellow...
- API-скрипты: `_sam_test/run_sam3_detect.py`

## SAM2 — тоже работает, но клики (запасной)
`comfyui-segment-anything-2`, sam2.1_hiera_base_plus-fp16. Клик-точки вместо текста. UI-воркфлоу `workflows/SAM2_test_268230.json`. Менее удобно для пачек видео.

## Архитектура (развязанная, как ноутбук)
Граф A (SAM3): video→resize832×480→SAM3 text="head"→propagate→VideoOutput → (vis для выбора ID) + (obj_id=N → маска → PNG-секвенция).
Граф B (боевой): заменить CreateShapeMask#401 на `VHS_LoadImages`(папка масок)→MASK напрямую→MaskBatchMulti#402.
Плюсы: не ломаем большой граф, SAM гоняется раз, можно перевыбрать лицо.

## ГДЕ ВСТАЛИ (2026-05-26 вечер)
SAM3-детект доказан локально (показал Никите пронумерованные головы @960×544). Узнали все параметры боевого графа. СЛЕДУЮЩИЙ ШАГ — экспорт маски (ещё НЕ делали). Скрипты-заготовки и имена входов всех нод собраны.

## TODO дальше
1. Собрать экспорт-граф: VHS_LoadVideo→ImageResizeKJv2(832,480,lanczos,crop,'0,0,0',center,16,cpu)→SAM3(text="head")→Propagate→SAM3VideoOutput(obj_id=2,plot_all_masks=False)→ маска. Сохранить PNG-секвенцию (MaskToImage→SaveImage или VHS_VideoCombine format=image/png). Прогнать на 268230 @832×480/81кадр.
2. Wire-in боевого: заменить CreateShapeMask#401 на VHS_LoadImages(папка масок)→MASK→MaskBatchMulti#402.
3. Тест заргетированного звука (issue #1): мужик говорит, женщина нет.
4. Post-composite поверх (issue #1 гарантия) — см. [[infinitetalk_postcomposite_todo]].

## Прочее (не критично)
- Координаты target-бокса @960×544 (если вернёмся к прямоугольнику, чего НЕ планируем): center (492,227), w=134 h=298. SAM2 working coords @854×480: pos[(462,100),(470,140),(478,185),(488,260)], neg[(600,120),(650,100),(185,95)].
- Разрешение: оставляем 832×480 (baseline). 960×544 — отдельным согласованным шагом если нужно качество.

---
# ОБНОВЛЕНИЕ 2026-05-26 НОЧЬ — генерация прогнана end-to-end (секции "ГДЕ ВСТАЛИ"/"TODO дальше" выше УСТАРЕЛИ)

Весь конвейер работает: API push боевого графа через конвертер из `Downloads/infinitetalk_auto_masks.py` (`workflow_to_api_prompt`; его cv2-импорт на Windows-python падает → функцию инлайнили в скрипты).

## Управление длиной видео (каскад от одной ноды!)
- INTConstant **#270 "Max frames"** -> `#373.frame_load_cap` -> `frame_count`(#373 slot1, link178) -> `#194.num_frames`. Меняешь ТОЛЬКО #270 -> меняется вся длина.
- `#192 WanVideoImageToVideoMultiTalk` widgets [832,480,81,9,...]: 81 = frame_window_size (скользящее окно InfiniteTalk, НЕ трогать), 9 = motion_frame (перекрытие окон).
- Аудио: voice `input/sound.mp3` (6.6с), silence `input/silence.wav`.

## Результаты генерации (видео в ComfyUI/output/)
1. `BASELINE_268230_rect_00001-audio.mp4` (81к, прямоугольники): мужик синхронит ✓, женщина ТОЖЕ шевелит ртом (утечка). Маски 268230@832×480: #400 LEFT silent(200,280,200x380), #401 MIDDLE target(470,260,220x400) — перекрывает лицо женщины!, #403 RIGHT silent(700,260,240x380).
2. `SAM_268230_man_00001-audio.mp4` (81к): target-маску #401 заменили на SAM-контур мужика frame0 (`input/sam3_man_f0.png`). Метрика движения рта: мужик 6.94->7.85 (+0.9 lipsync), женщина 6.23->6.84 (НЕ упала). Объективно SAM target-маска утечку НЕ убрала (token-similarity leak), НО Никите визуально зашло.
3. `SAM_268230_man_150_00001-audio.mp4` (149к): качество через 2 окна держится, без швов.

## 🐛 ГЛАВНЫЙ БАГ (наблюдение Никиты, чинить первым)
В 150-кадровой версии **первые 81 кадр мужик говорит, дальше МОЛЧИТ** (как оригинал). Похоже 2-е окно InfiniteTalk не получает аудио-эмбеддинги. Проверить длину audio_embedding vs num_frames и audio windowing/offset в `ComfyUI-WanVideoWrapper/multitalk/multitalk_loop.py` и `nodes_sampler.py`.

## TODO следующая сессия (приоритет)
1. Починить лип-синк во 2-м окне (молчит после 81 кадра).
2. Post-composite от утечки на женщину: ПОКАДРОВЫЕ SAM-маски (SAM3VideoOutput obj_id=2, НЕ union — union при панораме наезжает на женщину) -> ImageCompositeMasked: финал = генерёжка×маска + оригинал×(1−маска). См. [[infinitetalk_postcomposite_todo]].
3. Закрепить рецепт, прогнать на след. видео.

## Рабочие скрипты (`C:\Users\NikitaLisin\Documents\Infinite talk\_sam_test\`)
- `run_sam_version_268230.py` — ГЛАВНЫЙ: патч графа (видео+силент-маски+#270 длина) + замена target #401 на SAM (LoadImage->ImageToMask, repoint MaskBatchMulti#402.mask_2) + submit/poll.
- `run_sam3_man_mask.py` — SAM3 извлечь маску мужика obj_id=2 @832×480 -> mp4, потом union/frame0 через PIL.
- `run_sam3_detect.py` — SAM3 детект всех голов с нумерацией (визуализация).
- `run_baseline_268230.py` — baseline с прямоугольниками.
