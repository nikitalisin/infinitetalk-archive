---
name: infinitetalk-sam3-facelabel-patch
description: "Патч comfyui-sam3: SAM3VideoOutput рисует номер obj_id прямо в центроиде каждой маски (на лице), а не только угловой легендой. Файл, бэкап, нужен рестарт."
metadata: 
  node_type: memory
  type: project
  originSessionId: ab30fe13-9e7b-48db-b91c-f1416915e05a
---

## ЧТО ЭТО
Никита хотел, чтобы в визуализации SAM3 (plot_all_masks=True) номер obj_id был **прямо на лице** (как в его Colab-ноутбуке), а не только в угловой легенде. Нужно «для пользователей»: глянул номера на лицах → вписал obj_id → генеришь нужного.

## ИЗМЕНЁННЫЙ ФАЙЛ
`comfyui/ComfyUI/custom_nodes/comfyui-sam3/nodes/sam3_video_nodes.py` (класс `SAM3VideoOutput`).
Бэкап оригинала: тот же путь + `.bak_prefacelabel`.
Правки:
1. `_draw_text(...)` — добавлен параметр `color=(1,1,1)` (вместо хардкода белого).
2. Новый метод `_draw_centroid_label(vis_frame, oid, obj_mask)` — центроид маски (torch.where>0.5, mean ys/xs), рисует цифру `str(oid)` пиксель-шрифтом, size=max(28,h//9), белым с чёрной обводкой (halo ±scale).
3. В ветке `plot_all_masks` — собирает (oid,obj_mask) и вторым проходом рисует метки поверх раскраски.
Затрагивает ТОЛЬКО выход `visualization`, маски/генерацию не меняет.

## ВАЖНО
- Требует **РЕСТАРТ ComfyUI** (python-модуль кэшируется).
- Обновление нода затрёт правку → восстановить из `.bak_prefacelabel` и переприменить.
- ✅ ПРОТЕСТИРОВАНО ВИЗУАЛЬНО (2026-05-28, после рестарта): цифры на лицах легли верно — 1=красный/чёрный, 2=зелёный/мужик-очки, 0=синий/женщина. Скрипт `_sam_test/run_sam3_facelabel.py` (детект @832×480 через ImageResizeKJv2, plot_all_masks=True). Вывод: `output/sam3_facelabel_vis_00001.mp4` + `sam3_facelabel_f0_00001_.png`.
- В загружаемом воркфлоу [[infinitetalk_perwindow_patch]] визуализатор уже есть: `SAM3VideoOutput`(plot_all_masks=True, obj_id=-1) → `PreviewImage` в файле `V2V_3class_sam_UI.json`. После рестарта он сразу начнёт рисовать номера на лицах.
- Нумерация 268230 @832×480: 1=чёрный(красный), 2=мужик-очки(зелёный, TARGET), 0=женщина(синий). См. [[infinitetalk_sam_eval]].
