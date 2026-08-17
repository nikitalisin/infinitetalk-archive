---
name: infinitetalk-perwindow-mask-patch
description: "Патч WanVideoWrapper для per-window target-масок (фикс «после 81 кадра говорит не тот»). Что/где изменено, как пользоваться, бэкап."
metadata: 
  node_type: memory
  type: project
  originSessionId: f777a270-9b87-40f0-9464-eba838410d6c
---

## ЧТО ЭТО
Фикс оконного бага (см. [[infinitetalk_window_targeting_bug]]): target-маска теперь подаётся ПОКАДРОВО и нарезается по окнам, так что на длинных (>81) панорамных видео нужный человек говорит всю длину, а не «переключается» на соседа после 81-го кадра.

## ИЗМЕНЁННЫЕ ФАЙЛЫ (custom_nodes/ComfyUI-WanVideoWrapper)
Бэкап оригиналов: `ComfyUI-WanVideoWrapper/_perwindow_mask_backup/*.orig` (multitalk_loop, multitalk.py, nodes_sampler, model.py).
1. `multitalk/nodes.py` — `MultiTalkWav2VecEmbeds`: добавлен опц. вход `ref_target_masks_video` (MASK [T,H,W]); кладётся в dict `multitalk_embeds["ref_target_masks_video"]`.
2. `nodes_sampler.py` — `predict_with_cfg(... , ref_target_masks_window=None)`; base_params: `ref_target_masks` = window-override если задан, иначе статичный. (predict_func в цикле = predict_with_cfg через **locals(), маппинг multitalk_loop.py:45.)
3. `multitalk/multitalk_loop.py` — читает `ref_target_masks_video`, бинаризует; на каждом окне `midx=min(audio_start_idx, T-1)`, `window_ref_masks=stack([mask[midx], 1-mask[midx]])` → [2,H,W]; передаёт `ref_target_masks_window=window_ref_masks` в predict_func. (audio_start_idx — в ВИДЕО-кадрах, растёт ~+56/окно = первый кадр окна = ref_k.)

## КАК ПОЛЬЗОВАТЬСЯ (после ПЕРЕЗАПУСКА ComfyUI)
- Блок A SAM3 (`BLOCK_A_sam3_tracking.json`): SAM3VideoOutput(TARGET, obj_id=N, plot_all_masks=False).masks [T,H,W] → новый вход `ref_target_masks_video` у MultiTalkWav2VecEmbeds.
- audio_1=голос, audio_2=silence (2 класса → human_num=2, иначе маска игнорится: model.py:319 human_num<=1).
- Инверсию строит цикл сам — отдельный InvertMask не нужен.
- Маска должна быть 832×480 (как генерация), T>=num_frames; короче — клампится последним кадром.
- Статичный `ref_target_masks` можно не подавать (video-вход перекрывает per window).

## ВАЖНО
- Требует РЕСТАРТ ComfyUI (python-модули кэшируются).
- Обновление нода затрёт правки → восстановить из `_perwindow_mask_backup/` + переприменить (или из git diff).
- Письмо Yong отправлено/готово — просили встроенную поддержку или подтверждение подхода.
- Чистая генерация (без композита): audio_cfg_scale=1.0, audio_scale=1.0 — утечка на соседей минимальна (проверено на 81-кадре, Никите ок). См. [[infinitetalk_postcomposite_todo]] (композит отменён).
- СТАТУС (2026-05-28): ПРОТЕСТИРОВАНО на 150 кадрах (`PERWINDOW_test_150_00001`) — оконный баг ПОЧИНЕН: чёрный молчит во 2-м окне. SAM был (text="head", obj_id=2). Тест-скрипт `_sam_test/run_perwindow_test.py`.
- ОСТАЁТСЯ: утечка голоса на ЖЕНЩИНУ (она вплотную к мужику, оба в очках). Маска obj_id=2 ЧИСТАЯ (только мужик, проверено diag_sam/). Причина — женщина в общей «инверсии» без своего якоря → притягивается к соседнему мужику. НЕ из-за SAM (Никита прав: SAM работает, прямоугольники НЕ нужны).
- НУМЕРАЦИЯ SAM @832×480 (268230): obj_id 1=чёрный(слева), 2=мужик-очки(TARGET), 0=женщина(справа).
- ✅ 3-class SAM РАБОТАЕТ (подтверждено Никитой 2026-05-28): mask_1=мужик→голос, mask_2=женщина→silence, mask_3=чёрный→silence — дать женщине СВОЙ silence-якорь убрало утечку. Тест 81 кадр статик `3CLASS_sam_81_00001` (полные 81 кадр, 832×480): женщина НЕ говорит. Скрипт `_sam_test/run_3class_sam_test.py`. Вывод: утечка лечится отдельным silence-классом на каждого нецелевого человека, НЕ token-mask.
- ВАРИАНТ A (per-window 2-class) ПРОВЕРЕН на 150 кадрах (2026-05-28, `PERWINDOW_test_150_00002-audio.mp4`, скрипт `run_perwindow_test.py`): оконный баг починен (мужик говорит и во 2-м окне), НО **женщина ТЕЧЁТ** (Никита подтвердил глазами). 2 класса недостаточно. → нужен B.
- ✅ ВАРИАНТ B (per-window N-class) — ПАТЧ ПРИМЕНЁН 2026-05-28 (бэкап `multitalk/nodes.py.bak_preBnclass`, `multitalk/multitalk_loop.py.bak_preBnclass`), синтаксис OK, **НЕ протестирован (нужен рестарт)**:
  - `nodes.py` MultiTalkWav2VecEmbeds: новые опц. входы `ref_target_masks_video_2/_3/_4`. Если задано ≥2 mask-видео → стек в `[N,T,H,W]` под ключ `ref_target_masks_video_multi` (класс k ↔ audio_(k+1), БЕЗ авто-инверсии). Клампит по min T.
  - `multitalk_loop.py`: читает `ref_target_masks_video_multi`; в окне `window_ref_masks = multi[:, midx]` = `[N,H,W]` (приоритет над single+инверсия). Single-вариант (A) сохранён.
  - Использование B: man→`ref_target_masks_video`(class0)+audio_1=голос; woman→`_2`(class1)+audio_2=silence; black→`_3`(class2)+audio_3=silence. human_num=3.
  - Тест-скрипт: `_sam_test/run_perwindow_B_3class.py`. UI-файл B соберём ПОСЛЕ подтверждения.
  - Fallback если и B потечёт на панораме — token-mask Yong [[infinitetalk_yong_token_mask]].
- Yong (письмо): модель обучена на ПРЯМОУГОЛЬНИКЕ на всё тело, к тугому SAM скептичен — но эмпирически SAM разделяет (чёрного отделил). Держим SAM.
- TODO: отдать Никите загружаемый UI-воркфлоу «потыкать» (V2V + SAM3 chain → ref_target_masks_video + 2 аудио + 150 кадров). Заготовка логики в run_perwindow_test.py.

## СЕССИЯ 2026-06-13 (на чём уснули)
- TargetSelector-нода: баг N=2 «оба говорят» = ВСЕГДА выдавала target+2 silence → фантомная 3-я маска, а движок (`comfy/ldm/wan/model_multitalk.py`, ветка human_num>1) ЖЁСТКО зашит под 2 спикера (rope_h1/h2, аудио-контекст режется ПОПОЛАМ). Фикс «на сейчас»: `Mask Batch Multi inputcount=2`, `silence_id_1` не подключать → ровно 2 класса. РАБОТАЕТ. На N≥3 этот movie-путь сам по себе НЕ тянет (надо обобщать forward — но это ОТДЕЛЬНЫЙ путь от per-window WanVideoWrapper выше; не путать два кодовых пути!).
- Диагностика провалов (ffprobe/ffmpeg, файлы в Downloads): «начинает говорить не с начала» = в самой sound.mp3 первые 0.25с тишины (silencedetect) + разогрев 1-го окна. Фикс: обрезать переднюю тишину `silenceremove`.
- `3CLASS_sam_81_UI_00052`: пропавшая фраза «is good decision again» = кадры 64–97, лежит РОВНО поперёк границы окна 81 → классический оконный баг. Причина: воркфлоу `V2V_3class_sam_UI.json` кормит СТАТИЧНУЮ `ref_target_masks` (SAM→GetMaskRange num_frames=1→MaskBatchMulti), а НЕ по-кадровый трек.
- ГЛАВНОЕ: per-window N-class пайплайн УЖЕ реализован насквозь и активен (nodes.py входы `ref_target_masks_video`+`_2/_3/_4`+`audio_token_gate`; loop slices per okno; sampler override). ФИКС = чисто перекоммутация графа: SAM3VideoOutput(target).masks ПОЛНЫЙ трек → `ref_target_masks_video`; SAM(other).masks → `ref_target_masks_video_2`; убрать GetMaskRange+MaskBatchMulti→ref_target_masks; audio_1=голос, audio_2=silence. В логе должно быть `Per-window N-class target masks enabled`.
- ЗАВТРА: пропатчить `V2V_3class_sam_UI.json` (перекинуть линки SAM→video-маски, удалить Mask Batch Multi static-путь) ЛИБО проверить готовые `V2V_perwindow_A_UI.json`/`V2V_perwindow_B_UI.json` (28.05) — возможно B уже = нужная схема. Никита прервал ДО патча (ушёл спать), граф не тронут.
