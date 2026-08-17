---
name: infinitetalk_targetselector_session
description: "Сессия 12-13.06.2026: что эмпирически выяснили про режимы таргетинга, нода TargetSelector (1 руль), её провал на N=2, и СОГЛАСОВАННЫЙ план авто-патча + Colab. На чём уснули."
metadata: 
  node_type: memory
  type: project
  originSessionId: b38f977e-400f-4110-9fbd-28f397d22413
---

## ЭМПИРИКА (проверено глазами Никиты, 12-13.06)
- **token-gate (audio_token_gate=True)** — качество «залупа» на панораме. ОТВЕРГНУТ.
- **2-class (таргет + авто-инверсия «все скопом»=silence)** — ТЕЧЁТ, говорят несколько. ОТВЕРГНУТ для толпы.
- **3-class (персональный silence каждому нецелевому)** — НЕ течёт, рабочий режим. ✅ Но требует 3+ реальных людей.
- Прогон 149 кадров (3 окна) с per-window N-class — таргет держится во всех окнах. Краш `IndexError index N out of bounds` = рассинхрон «классов масок ≠ число аудио» (правило: должны быть РАВНЫ).

## ИСПРАВЛЕНО за сессию
- **fps выхода:** нода VideoCombine **131** стояла frame_rate=8 → каша. Должно **25**. (Нода 315=temp уже 25.) `194.fps` и так 25.
- **детекция:** `SAM3VideoSegmentation` (нода **405**) text_prompt **head → person**. «head» дробил человека на волосы/лицо = два obj_id на одного. «person» = 1 чел = 1 маска = 1 стабильный номер. Wan и так обучен на прямоугольнике по телу — person роднее.
- **легенда убрана:** `comfyui-sam3/nodes/sam3_video_nodes.py` ~строка 869: `if False and num_objects > 0:` (бэкап `.bak_prelegend`). Цифры на лицах (centroid label) остались. ТРЕБУЕТ рестарт.

## НОДА TargetSelector (СДЕЛАНА, но НЕ финал)
- Файл: `comfyui/ComfyUI/custom_nodes/multitalk_target_selector/__init__.py`. Класс `TargetSelector`, CATEGORY MultiTalk. Зарегистрирована на сервере (object_info видит). Если в браузере "node type not found" → жёсткий рефреш вкладки (Ctrl+Shift+R).
- Вход: `target_id` (один руль). Выходы: target_id, silence_id_0, silence_id_1 = два наименьших id ≠ target.
- Воркфлоу: `C:\Users\NikitaLisin\Downloads\V2V_TARGET_SELECTOR_UI.json` — TargetSelector заведён в obj_id нод 407(target→голос)/408/409(silence), их obj_id-виджеты сконвертированы во входы. Решал проблему коллизии чисел (нельзя было target=0/1 без ручной перестановки).
- **БАГ — провал на N=2:** при 2 людях (id 0,1) и target=1 нода выдаёт silence_id_1=**2**, которого НЕТ. `SAM3VideoOutput(obj_id=2)` при 2 объектах возвращает **combined-маску всех** (код line 845: obj_id<shape else combined). Третий silence-класс накрывает обоих вкл. таргета → маршрутизация ломается → **говорят оба**. Корень: статичный 3-class годен только для **3+ человек**; TargetSelector не знает N.

## СОГЛАСОВАННЫЙ ПЛАН (Никита сказал «делаю?» → завтра)
**Авто-патч (снимает зависимость от N) — то, что строим первым делом:**
- Нода MultiTalk берёт: ПОЛНЫЙ стек масок всех N людей (напрямую от `SAM3 Propagate` нода 406 — там сырой [N,...], SAM3VideoOutput его схлопывает!) + `target_id` + 1 голос + 1 silence.
- Код сам: маска target_id → класс0 → голос; КАЖДЫЙ остальной реально найденный → свой класс → silence (эмбеддинг silence **размножается внутри**, лишние аудио-входы НЕ нужны, лимита 4 слота нет); `human_num=N` авто.
- Итог: 2/5/10 людей без разницы, нет фантомных obj_id, персональная тишина (не течёт), руль один = target_id.
- Трогаю: `WanVideoWrapper/multitalk/nodes.py` + `multitalk/multitalk_loop.py` (бэкапы!), + вероятно крошечная нода «достать полный стек масок [N,T,H,W] от SAM». ~30-40 мин + тест на 2-человечном кадре (НЕ должны заговорить оба).
- Эта же логика → переносится в **Colab** (план завтра: 2-этапный пайплайн загрузка→детекция+нумерация→выбор id→генерация).

## ОКРУЖЕНИЕ (грабли, подтв. в этой сессии)
- ComfyUI в WSL, UP `127.0.0.1:8188`. Bash-tool python = ВИНДОВЫЙ: НЕ видит `\\wsl.localhost` UNC (FileNotFound), НО видит `C:\` и ходит по HTTP API. Для файлов в WSL — инструменты Read/Edit/Grep/Write (по UNC) или PowerShell (Copy-Item и т.д.).
- Воркфлоу/правки графа делал через API: GET `/history?max_items=N` → `prompt[2]` = граф, патчил, POST `/prompt` {"prompt":g,"client_id":..}. UI-файлы в Downloads правил python-скриптом (links[]=[lid,src,sslot,dst,dslot,type], last_link_id/last_node_id).
- База `V2V_3class_sam_UI (2) (2).json` ЦЕЛА (в неё не писал). Карта: 194=MultiTalk; audio_1←414 sound.mp3, audio_2/3←415 silence.wav; 413 MaskBatchMulti(inputcount=3)→ref_target_masks(статич); 407/408/409 SAM3VideoOutput; 416 plot_all_masks→превью 420; 405 seg; 406 propagate; 373/270 num_frames.

См. [[infinitetalk_perwindow_patch]] (режимы масок), [[infinitetalk_lever_workflow]] (старый дизайн рычажка, token-gate теперь отвергнут), [[infinitetalk_sam3_facelabel_patch]], [[feedback_dont_abandon_infinitetalk]].
