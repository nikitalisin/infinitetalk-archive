# InfiniteTalk Mask Workflow — Session Log (полный)

## Контекст проекта
Lip-sync целевого человека в multi-person видео через ComfyUI workflow на базе Infinite Talk / MultiTalk (kijai/ComfyUI-WanVideoWrapper). При 2+ людях в кадре авто-маска ноды накрывала всех → ломала результат. Решение от Yong Zhang (разработчик InfiniteTalk): подавать в `ref_target_masks` ноды `MultiTalkWav2VecEmbeds` ручные прямоугольные маски — по одной на спикера, статичные (per-frame не нужны, модель сама трекает identity).

Никита делает видео для клиента. RTX 3090 24GB сейчас, продакшн на A100.

## Окружение
- WSL Ubuntu 22.04 на Windows 11
- ComfyUI на `http://127.0.0.1:8188`, conda env `sage310`
- GPU: RTX 3090 24GB (планируется A100)
- Установлены: ComfyUI-WanVideoWrapper, ComfyUI-KJNodes, ComfyUI-VideoHelperSuite, ComfyUI-MelBandRoFormer, ComfyUI-SAM3, comfyui-segment-anything-2, Impact Pack, ComfyUI-Manager

## Главные файлы
```
Workflow:    \\wsl.localhost\Ubuntu-22.04\home\nikitalisin\comfyui\ComfyUI\user\default\workflows\V2V_multi (3)local.json
Бэкап:       V2V_multi (3)local.backup_pre_mask.json (рядом)
Session log: \\wsl.localhost\Ubuntu-22.04\home\nikitalisin\Downloads\infinite_talk_session_log.md (этот файл)
Auto-mask:   \\wsl.localhost\Ubuntu-22.04\home\nikitalisin\Downloads\infinitetalk_auto_masks.py
Инструкция:  \\wsl.localhost\Ubuntu-22.04\home\nikitalisin\Downloads\infinitetalk_auto_masks_INSTRUCTIONS.md
```

## Что добавлено в workflow (3 ноды)
| Node ID | Type | Назначение |
|---|---|---|
| #400 | CreateShapeMask | mask_1 (silent — audio_1) |
| #401 | CreateShapeMask | mask_2 (target — audio_2 voice) |
| #403 | CreateShapeMask | mask_3 (silent — audio_3) для 3-speaker |
| #402 | MaskBatchMulti | склейка → ref_target_masks #194 |

Все три CreateShapeMask с `shape='square'` (валидные значения: circle/square/triangle, rectangle НЕТ; square с разными W/H = прямоугольник).

## Сопоставление mask ↔ audio (КРИТИЧНО)
- `mask_1` ↔ `audio_1` (silence.wav через Mel #304)
- `mask_2` ↔ `audio_2` (sound.mp3 — голос — через Mel #369) **← TARGET**
- `mask_3` ↔ `audio_3` (silence через Mel #314 или переиспользовать выход #304)

## Канонический рабочий конфиг (lightx2v)
- **Resolution**: 832×480 для горизонтальных, 480×832 или 544×960 для вертикальных
  - INTConstant #245 = width, #246 = height — кормят ImageResizeKJv2 #230
- **WanVideoSampler #128**: `steps=4, cfg=1.0, start_step=2, end_step=-1, scheduler=dpm++_sde, shift=11.0`
- **WanVideoLoraSelect #375**: `Wan21_I2V_14B_lightx2v_cfg_step_distill_lora_rank64.safetensors`, strength=1.0
- **VHS_LoadVideo #373**: `frame_load_cap` через INTConstant #270 (default 81 = 1 окно)
- **WanVideoImageToVideoMultiTalk #192**: `frame_window_size=81, motion_frame=9, mode='infinitetalk'`

## Качественные рычаги (без отключения LoRA)
| LoRA strength | cfg | steps | start_step | Эффект.шагов | Время × 1× | Качество |
|---:|---:|---:|---:|---:|---:|---|
| 1.0 | 1.0 | 4 | 2 | 2 | **1×** | базовое |
| 1.0 | 1.0 | 8 | 4 | 4 | ~2× | +полировка |
| 1.0 | 1.0 | 12 | 6 | 6 | ~3× | потолок при LoRA=1 |
| 0.7 | 2.5 | 10 | 2 | 8 | ~4× | заметно лучше |
| 0.5 | 3.5 | 14 | 2 | 12 | ~6× | хорошо |
| 0.3 | 4.5 | 20 | 0 | 20 | ~10× | почти max |

**LoRA strength = 0 с InfiniteTalk pipeline ЛОМАЕТСЯ** (проверено: cfg=6, steps=30 → артефактная картинка). Без lightx2v нужен совсем другой workflow без InfiniteTalk-патча.

## VRAM на 3090 24GB
| Резолюция | LoRA | Steps | Peak allocated | Peak reserved |
|---|---|---|---|---|
| 500×320 | on | 2-4 | 11.6 GB | 13.1 GB |
| 832×480 | on | 2-6 | 14.4 GB | 17.0 GB |
| 480×832 (vert) | on | 4 | ~14 GB | ~17 GB |
| 544×960 (vert) | on | 4 | ~17 GB | ~19 GB |

block_swap (40 blocks) делает магию. На A100 80GB можно отключать swap, грузить fp16 без квантизации, делать большие batch.

## Тайминги на 3090 (81 кадр / 1 окно)
- 500×320 / 2 step: ~25с sampling
- 500×320 / 4 step: ~48с
- 832×480 / 2 step: ~85с
- 832×480 / 4 step: ~170с
- 832×480 / 6 step: ~260с
- 544×960 / 4 step: ~210с (примерно)
- Холодный старт первого прогона: +5 мин (load CPU→GPU + LoRA apply)

## Координаты масок для конкретных видео

### Горизонтальные (832×480)

#### `5806211-uhd_3840_2160_25fps.mp4` (3 байкера)
**Wide shot keyframe (frame 0):**
- LEFT silent: `(143, 255, 216×420)`
- MIDDLE target — девушка блонд: `(383, 210, 166×390)`
- RIGHT silent: `(657, 255, 300×450)`

**Close-up keyframe (frame ~150):**
- LEFT silent: `(110, 280, 150×320)`
- MIDDLE target — девушка: `(415, 240, 320×480)`
- RIGHT silent: `(720, 280, 200×360)`

#### `268230_medium.mp4` (офис, 3 человека)
- LEFT silent: `(200, 280, 200×380)`
- MIDDLE target — мужчина в очках: `(470, 260, 220×400)`
- RIGHT silent: `(700, 260, 240×380)`

#### `202134-917314709_medium.mp4` (3 в парке на траве)
- LEFT silent — девушка: `(170, 240, 200×380)`
- MIDDLE target — парень с ноутбуком: `(410, 260, 260×380)`
- RIGHT silent — парень в синем: `(650, 270, 240×400)`

#### `19706-304086900_medium.mp4` (пара крупным планом)
2-speaker сцена, не 3:
- LEFT silent — мужик: `(230, 220, 420×480)`
- TARGET — девушка: `(560, 240, 460×480)`
- mask_3 заглушка: `(30, 30, 40×40)`

#### `168352-841391725_medium.mp4` (йога на пляже)
- TARGET — мужик с бородой по центру: `(470, 200, 180×350)`
- LEFT silent — 3 женщины слева: `(175, 220, 320×380)`
- RIGHT silent — блонда справа: `(720, 220, 220×380)`

⚠️ Этот кейс идеален для **post-composite** — другие могут говорить, нельзя замораживать.

#### `198887-909564506_medium.mp4` (корпоративный портрет)
- TARGET — мужик в костюме центр: `(400, 240, 400×480)`
- LEFT silent — фон слева: `(70, 200, 150×300)`
- RIGHT silent — блонда+седой на фоне: `(720, 220, 200×350)`

#### `212511_medium.mp4` (парк, single guy)
**Frame 0 keyframe (только мужик):**
- TARGET: `(410, 250, 180×400)`
- mask_1 silent corner: `(30, 30, 40×40)`
- mask_3 silent background: `(600, 200, 200×200)`

⚠️ Жена+ребёнок появляются ~frame 60-80. Если хочешь всю сцену — `skip_first_frames=100`, frame_load_cap=150, и:
- TARGET — мужик слева: `(200, 240, 220×380)`
- mask_1 silent corner: `(30, 30, 40×40)`
- mask_3 silent — жена с ребёнком: `(520, 280, 320×380)`

#### `org_office1 - Copy.mp4` (офисное совещание, 5 чел)
- TARGET — девушка с планшетом по центру: `(360, 220, 180×350)`
- LEFT silent — 2 мужика слева: `(100, 220, 250×350)`
- RIGHT silent — женщина в очках + бородач справа: `(600, 220, 300×350)`

### Вертикальные (для 9:16 видео)

#### `5803519-uhd_2160_3840_25fps.mp4` (2 на байках)
TARGET = женщина справа за байком, мужик слева на переднем плане.

**На 480×832 (стандарт vert 480p):**
- TARGET — женщина: `(380, 350, 200×500)`
- LEFT silent — мужик: `(140, 500, 280×700)`
- mask_3 заглушка: `(20, 20, 40×40)`

**На 544×960 (повышенное вертикальное):**
- TARGET — женщина: `(430, 400, 230×580)`
- LEFT silent — мужик: `(160, 580, 320×810)`
- mask_3 заглушка: `(25, 25, 45×45)`

⚠️ Для вертикали в INTConstants нужно: #245=width, #246=height (всё равно width/height в этих смыслах, но численно перевернуто относительно horizontal).

### Старые координаты на 500×320 (если кто-то ещё на этом разрешении)

#### `201013-914542893_medium.mp4` (толпа парад, парень в "SUPER")
- TARGET центр: `(250, 160, 250×320)`
- SILENT угол: `(50, 50, 50×50)`

#### `765764761.mp4` (плотная водная толпа, парень в чёрной кепке)
- TARGET узкая колонка: `(240, 180, 70×300)`
- SILENT правая половина: `(380, 160, 200×320)`

## Audio routing
Цепочка: `Load Audio (Upload)` → `MelBandRoFormerSampler` → `MultiTalkWav2VecEmbeds.audio_N`
- audio_1 ← Mel #304 ← #378 silence.wav
- audio_2 ← Mel #369 ← #377 sound.mp3 (голос)
- audio_3 (3-speaker) ← Mel #314 ← #410 silence.wav (или переиспользовать выход Mel #304 — один output можно конектить к нескольким input)

Mel separator выкидывает не-вокальные компоненты, оставляя «вокал». Для silence.wav выходит чистый ноль.

## Push workflow через API (минуя UI)
Шаблон конвертера workflow JSON → /prompt API формат (полный код см. `infinitetalk_auto_masks.py` функции `workflow_to_api_prompt` и `submit_prompt`):

Нюансы:
1. Reroute ноды НУЖНО инлайнить (заменять link через них на link от их source)
2. INT-виджеты с именами `seed`/`noise_seed`/`rand_seed` имеют **лишний слот** в widgets_values (control_after_generate), пропускать
3. VHS ноды используют **dict-style** widgets_values вместо list — лукапить по ключу `audio`/`video`
4. Виджеты-конвертированные-в-input всё равно занимают слот в widgets_values

## Гочи и ошибки
1. **`shape='rectangle'`** — невалидно, надо `'square'`
2. **Browser stale state** — UI не перечитывает файл после API/file правок; нужен drag-drop JSON на канвас
3. **Дубликаты CreateShapeMask** (#403/#404/#405) при неудачных Queue из UI — UI копирует с ошибкой; удалять
4. **Масштабирование при смене резолюции** — менять не только location/shape, но и `frame_width/frame_height` в каждой ноде CreateShapeMask. При разном aspect ratio (500×320 vs 832×480) crop разный — линейный скейл координат не идеален, лучше переснимать keyframe заново
5. **`start_step=0` с LoRA strength=1.0** ломает V2V (генерит с нуля, теряет source motion). LightX2V обучен на `start_step >= 2`
6. **Orphan LoadAudio** `fe1585c3...mp3` — n313→n314 без consumers, только warning, не блокирует

## ⚠️ ВАЖНОЕ: post-composite план (TODO)

**Проблема**: модель регенерит ВЕСЬ кадр. Боковые люди с silent-маской становятся «замороженными» (рты закрыты). Если убрать silent-маски — модель leak'ит target audio (видели на водной толпе → всё равно дёргает).

**Решение** (согласовано, делаем позже): post-composite после WanVideoDecode.

3 ноды добавить:
1. **`GrowMaskWithBlur`** (KJNodes) — берёт target-маску (#401), расширяет 10-20px + блюр 15-25px → soft oval
2. **`ImageCompositeMasked`** (core ComfyUI) — `dest = source video после ImageResizeKJv2 #230`, `src = generated после WanVideoDecode`, `mask = feathered target-маска`. Формула: `result = source*(1-mask) + generated*mask`
3. **Новый `VHS_VideoCombine`** — финальный composite mp4 с оригинальным звуком. Старые VHS_VideoCombine (#131, #315) оставить для сравнения

**После этого:** можно убрать silent-маски (mask_1, mask_3) — на боковых модель ещё может leak'ить, но в финал не попадёт. **Боковые люди сохранят оригинальную мимику**.

**Кейсы где это критично:**
- йога на пляже (`168352-841391725_medium.mp4`) — другие могут говорить/смеяться
- парк с семьёй (`212511_medium.mp4`) — жена+ребёнок появляются позже, статичная маска их не покрывает
- любые сцены где не-target люди живые

**Подводный камень**: если target активно двигается (встаёт, поворачивается на 90°) — статичная маска не покрывает его на части кадров → стык видимый. Решение: SAM2 tracker (per-frame следящая маска), но это требует модификации архитектуры. Для большинства кейсов статичная норм.

## Скрипт автоматизации (Colab)
Файл: `\\wsl.localhost\Ubuntu-22.04\home\nikitalisin\Downloads\infinitetalk_auto_masks.py`

Функции:
- `extract_keyframe()` — кадр с правильным center-crop под target aspect
- `detect_people_yolo()` — YOLO v8n детект, сорт слева-направо
- `detect_by_text_florence()` — Florence-2 grounding по текстовому prompt (`"the woman with laptop"`)
- `bbox_to_mask_widgets()` — конвертер bbox → widgets_values
- `auto_masks()` — end-to-end (video → list масок)
- `show_masks()` — визуализация наложением на keyframe
- `patch_workflow()` — впихнуть маски в JSON
- `submit_prompt()`, `wait_and_get_outputs()` — push в ComfyUI API и ждать mp4

Полный инструкция: `infinitetalk_auto_masks_INSTRUCTIONS.md`

## Что осталось сделать
1. **Post-composite ноды** (главный TODO) — см. секцию выше
2. **SAM2 tracking masks** для динамичных сцен (опционально, после post-composite)
3. **Multi-scene split** для длинных видео (scenedetect → отдельный keyframe+маски на каждую сцену → склейка)
4. **Florence-2 интеграция в основной flow** для автоматического выбора target по тексту

## Final TL;DR
3 ноды (CreateShapeMask × N + MaskBatchMulti) + правильная разводка mask↔audio. На 832×480 (горизонталь) или 480×832/544×960 (вертикаль) с lightx2v LoRA / 4 step / start_step=2 — sweet spot 3090. На A100 можно бамп до 1280×720 + больше эффективных шагов. Координаты считаются под конкретный keyframe (frame 0 после skip_first_frames), извлекать через ffmpeg с тем же crop что в ImageResizeKJv2 и мерить по нему. Для сцен с живыми не-target людьми — план реализовать post-composite.
