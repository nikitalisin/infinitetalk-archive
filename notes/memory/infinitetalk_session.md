---
name: InfiniteTalk session — workflow и координаты
description: Контекст по InfiniteTalk/MultiTalk lip-sync workflow в ComfyUI у Никиты — какой файл, какие ноды, какой режим работы
type: project
originSessionId: aaaec1e0-0cea-4ac6-854e-da80a982370a
---
## Контекст
Никита делает lip-sync target-человека в multi-person видео через ComfyUI workflow на базе InfiniteTalk / MultiTalk (kijai/ComfyUI-WanVideoWrapper). Сейчас на RTX 3090 24GB, продакшен будет на A100. Делает видео для клиента.

## Главные файлы
- Workflow: `\\wsl.localhost\Ubuntu-22.04\home\nikitalisin\comfyui\ComfyUI\user\default\workflows\V2V_multi (3)local.json`
- Бэкап: `V2V_multi (3)local.backup_pre_mask.json` рядом
- Session log полный: `\\wsl.localhost\Ubuntu-22.04\home\nikitalisin\Downloads\infinite_talk_session_log.md`
- Auto-mask script: `\\wsl.localhost\Ubuntu-22.04\home\nikitalisin\Downloads\infinitetalk_auto_masks.py` (+ INSTRUCTIONS.md)

## Что в workflow добавлено
- 3 ноды `CreateShapeMask` (#400=mask_1 silent, #401=mask_2 target, #403=mask_3 silent)
- `MaskBatchMulti` #402 → `ref_target_masks` на #194 (MultiTalkWav2VecEmbeds)
- `audio_1`=silence через Mel #304, `audio_2`=sound.mp3 voice через Mel #369, `audio_3`=silence (re-use #304 или отдельная цепочка через #314)
- Порядок строго: mask_N ↔ audio_N

## Канонический рабочий конфиг (lightx2v)
- Resolution 832×480 (INTConstant #245=832, #246=480 кормят ImageResizeKJv2 #230)
- WanVideoSampler #128: steps=4, cfg=1.0, start_step=2, end_step=-1, scheduler='dpm++_sde', shift=11.0
- LoRA #375: lightx2v rank64, strength=1.0
- 2 эффективных шага (start_step=2 из 4) — baseline. Для качества: steps=8 start_step=4 → 4 эффективных, ~2x время.

## Гочи поймали
- shape='rectangle' НЕВАЛИДНО, только `circle/square/triangle`. Используем `square` с разными W/H = прямоугольник
- Browser stale state — после API/file правок UI не перечитывает, нужен drag-drop JSON на канвас
- При смене разрешения 500↔832 НЕ масштабировать координаты линейно — разный crop, переснимать keyframe заново
- Без LoRA (strength=0) cfg=1.0 ломает картинку. С InfiniteTalk pipeline LoRA НЕ опциональна

## Способ работы
Пушу prompts напрямую через ComfyUI API на http://127.0.0.1:8188, минуя UI. Конвертер workflow→API в session log файле.

## Координаты под видео (832×480)
Записывал в session log файле. При повторе запроса лучше переснимать keyframe ffmpeg'ом с center-crop под 832×480 и смотреть глазами/Read tool.

## How to apply
- Когда Никита присылает видео — извлеки кадр через ffmpeg в 832×480 с center-crop, посмотри композицию через Read tool, дай координаты в формате [shape='square', frames=1, location_x, location_y, grow=0, frame_width=832, frame_height=480, shape_width, shape_height]
- Для multi-speaker: mask_1=silent (audio_1=silence), mask_2=TARGET (audio_2=voice), mask_3=silent (audio_3=silence)
- Если 2 человека — добавь корнер-заглушку для mask_3 (типа 30,30,40,40)
