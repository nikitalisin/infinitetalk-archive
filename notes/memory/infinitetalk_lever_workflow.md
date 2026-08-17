---
name: infinitetalk_lever_workflow
description: "ОДИН воркфлоу InfiniteTalk с рычажком (выбор говорящего) на audio_token_gate. Дизайн, точные слоты/ноды, статус трансформера. На чём остановились 2026-06-10."
metadata: 
  node_type: memory
  type: project
  originSessionId: 05804045-2357-40eb-a0ed-199525451c7a
---

## РЕШЕНИЕ (2026-06-10)
Никита отказался от 2 отдельных воркфлоу → хочет **ОДИН воркфлоу с рычажком** (переключать, кто говорит). Чинит баг «ломается после 81 кадра» (см. [[infinitetalk_window_targeting_bug]], [[infinitetalk_perwindow_patch]]).

## ДИЗАЙН (согласован)
- База: `C:\Users\NikitaLisin\Downloads\V2V_3class_sam_UI (2) (1).json` — рабочий на 81 кадре (SAM3-цепочка + 3 класса), маски шли в СТАТИЧНЫЙ `ref_target_masks` → потому >81 и ломается.
- Рычажок = нода **`easy anythingIndexSwitch`** (`index` 0/1/2, value0..9 тип `*`). Входы — 3 SAM-маски, выход → `194.ref_target_masks_video` (slot 6).
- **`audio_token_gate=True`** (хак Yong, уже в коде, см. [[infinitetalk_yong_token_mask]]) глушит аудио вне выбранной маски → silence-якоря НЕ нужны, human_num=1 (только audio_1=голос).
- `num_frames=150` (>81, чтобы реально проверить оконный фикс).
- Всего +1 нода. Поменял index → говорит другой, SAM не перекручивается.

## ТОЧНЫЕ КООРДИНАТЫ (из рабочего файла)
- Нода **194 MultiTalkWav2VecEmbeds** входы-слоты: [1]audio_1 [2]audio_2 [3]audio_3 [5]ref_target_masks(статич) [6]ref_target_masks_video [7..9]_video_2/3/4. widgets_values=9 шт: [norm,num_frames,fps,audio_scale,audio_cfg,multi_type,noise,smooth,**GATE(idx8)**]. Текущ: [True,81,25,1.5,1.5,'para',F,F,F].
- SAM3VideoOutput: **408=obj0, 409=obj1, 407=obj2** (widgets [obj_id,plot_all]); 416 obj_id=-1 plot_all=True = превью. Маски: 407→out0, 408→out0, 409→out0.
- VHS_LoadVideo **373**: widgets_values это DICT, ключ `frame_load_cap` (было 81→ставим 150), skip_first_frames=60, video='10329201-uhd_3840_2160_25fps (1).mp4'.
- SAM3VideoSegmentation 405 widgets=['text','head',0,0.3]; Propagate 406=[0,-1,'forward'].

## ТРАНСФОРМЕР
`C:\Users\NikitaLisin\mt_auto\build_lever_workflow.py` — НАПИСАН, делает минимальный диф базы: +свитч, +4 линка (408/409/407→свитч→194.slot6), отключает audio_2/audio_3/ref_target_masks(статич), gate=True, frame_load_cap=150. Сохраняет в `V2V_lever_tokengate_UI.json`.
**СТАТУС: НЕ ЗАПУЩЕН** — Никита прервал команду `python build_lever_workflow.py` (rejected). Дальше: с его разрешения запустить, потом он грузит JSON в UI и тыкает рычажок; либо прогнать на сервере.

## ОКРУЖЕНИЕ (важно)
- ComfyUI крутится в WSL, **UP на http://127.0.0.1:8188**. Реальный install: `//wsl.localhost/Ubuntu-22.04/home/nikitalisin/comfyui/ComfyUI` (доступен из Bash-tool по UNC-пути).
- Bash-tool `~` = ВИНДОВЫЙ профиль `/c/Users/NikitaLisin` (не WSL home!). Файлы воркфлоу/скрипты — в `/c/Users/NikitaLisin/Downloads` и `/mt_auto`.
- Патч per-window + audio_token_gate УЖЕ в `custom_nodes/ComfyUI-WanVideoWrapper` (28 мая), бэкапы целы.
- object_info сохранён: `C:\Users\NikitaLisin\oi.json`. comfy_api.py клиент готов.
- Switch-ноды на сервере: easy anythingIndexSwitch (выбран), ImpactSwitch, Big Image Switch [Dream], 1hew_AnySwitchInt.

## FALLBACK
Если token_gate потечёт на панораме → N-class per-window (Вариант B): target→ref_target_masks_video, остальные→_2/_3 + их silence, рычажок тогда переключает ГОЛОС между audio_1/2/3 (сложнее). Вариант B-проводка уже есть в `V2V_perwindow_B_UI.json`.
