---
name: infinitetalk_target_router
description: "РЕШЕНИЕ 'без silent' (17.06): новая нода MultiTalkSAM3TargetRouter — один руль target_id, голос один, тишина всем остальным авто, любое N. Заменяет 3-class+TargetSelector."
metadata: 
  node_type: memory
  type: project
  originSessionId: 3ea5e30c-8ba3-4b54-8323-d631334217aa
---

Сессия 17.06.2026. Никита: «3-class работал, но мне нужна функция БЕЗ silent» (без ручной разводки тишины на каждого). Команда «сделай красиво брат» = строй под ключ, не спрашивай.

## Что выяснили про мои прошлые правки кастомных нод
Никита переживал, что я «нахуевертил» с кастомными нодами. Аудит по .bak:
- **comfyui-sam3/sam3_video_nodes.py** — мои правки ТОЛЬКО визуализация (номера obj_id на лицах = facelabel + убрал легенду `if False and num_objects`). Детекцию/трекинг НЕ трогал. Это рабочее, facelabel нужен для выбора target_id. НЕ откатывать.
- WanVideoWrapper: `model.py.bak_pretokengate` (token-gate, отвергнут), `multitalk/nodes.py` + `multitalk_loop.py` `.bak_preBnclass` (per-window N-class `ref_target_masks_video_multi`). Этот N-class путь рабочий (тест 149к).
- Вывод: SAM3 «не ловит маску» — НЕ из-за моих правок (они косметические).

## РЕШЕНИЕ: нода MultiTalkSAM3TargetRouter
Файл `comfyui/ComfyUI/custom_nodes/multitalk_target_selector/__init__.py` (рядом со старым TargetSelector, тот оставлен но помечен legacy/провал на N=2). py_compile OK в WSL. **ТРЕБУЕТ РЕСТАРТ ComfyUI** чтобы зарегистрировалась.
- Категория MultiTalk, имя "MultiTalk SAM3 Target Router (one knob, auto-silence)".
- Аддитивная: SAM3 и WanVideoWrapper НЕ трогает (использует уже существующий loop-патч `ref_target_masks_video_multi`).
- **Входы:** `masks`+`video_state` (от SAM3 Propagate, сырой стек всех N — тот что SAM3VideoOutput схлопывает), `voice_embeds` (MULTITALK_EMBEDS от Wav2Vec, только audio_1=голос), `target_id` (руль). Опц: `silence_embeds`.
- **Выходы:** `multitalk_embeds`, `num_people`(INT).
- **Внутри:** строит `[N,T,H,W]` из dict masks {frame:[N,H,W]}; голос→класс target_id; тишина (encoded_silence из WanVideoWrapper/multitalk, авто-поиск пути) размножается на остальных; human_num=N авто; кладёт `ref_target_masks_video_multi`. target_id клампится в [0,N-1]. Фиксит баг N=2 (реальный стек, нет фантомных obj_id).

## Граф (как подключать)
SAM3 Segmentation(person) → Propagate → (masks,video_state) в Router. Wav2Vec(audio_1=голос) → voice_embeds в Router. target_id читать с номеров на лицах в SAM3 Video Output(plot_all_masks=true)+Preview. Router → multitalk_embeds → в сэмплер. БОЛЬШЕ НЕ НУЖНЫ: Mask Batch Multi, несколько SAM3VideoOutput, Load Audio silence.wav.

## ПРОГОН 17.06 (успех на N=10)
Воркфлоу `Downloads/V2V_ROUTER_AUTOSILENCE_UI.json` (патч из V2V_TARGET_SELECTOR_UI: добавлен router node 425, sampler.multitalk_embeds←425, masks/state←406, voice←194, target_id=2). Видео `7894102` (832×480, frame_load_cap 250, skip 60), frame_window_size=81 → ~3-4 ОКНА (склейка возможна, роутер её НЕ лечит — это отдельно single-window). Прогон status=success, 149 кадров. SAM3 поймал N=10 лиц чисто, роутer не упал (баг N=2 у старого TargetSelector тут НЕ воспроизвёлся — реальный стек). target_id=2 = рыжая с зелёной маской справа-сверху.
- Результат: `Downloads/RESULT_router_target2_25fps.mp4` (25fps, из temp ноды 315). Нода 131 даёт 8fps (старый баг, не брать). Превью номеров: `Downloads/router_faces_numbered.png`.
- ⚠️ Липсинк-таргетинг (только №2 шевелит ртом) ГЛАЗАМИ ещё не подтверждён Никитой — стопкадры не показывают движение. Ждём вердикт.
- Чистки TODO если ок: убрать мусорный silence.wav (415, роутер игнорит), fps ноды 131 8→25.
- Риски в ноде, что держал в уме: формат `masks[frame]` (обработал dim 2/3/4), разрешение маски vs ген (interpolate nearest) — на этом прогоне не стрельнули.
- См. [[infinitetalk_targetselector_session]] (откуда план), [[infinitetalk_sam3_automation]], [[infinitetalk_perwindow_patch]], [[infinitetalk_singlewindow_solution]] (шов).
