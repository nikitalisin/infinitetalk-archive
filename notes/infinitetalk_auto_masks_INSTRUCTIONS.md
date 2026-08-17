# InfiniteTalk Auto-Masks — Инструкция

## Что это
Скрипт **`infinitetalk_auto_masks.py`** автоматизирует ручную работу с координатами масок:
1. Извлекает keyframe из видео в той же геометрии что ComfyUI ImageResizeKJv2 (с правильным center-crop под target aspect ratio).
2. Детектит людей через YOLO **или** Florence-2 по тексту.
3. Конвертит bbox в формат widgets для CreateShapeMask (Yong-style: rect на whole body + pad 10%).
4. Опционально патчит готовый workflow JSON и пушит prompt в ComfyUI API напрямую.

## Окружение

### Локально (Linux/WSL/Windows)
```bash
pip install opencv-python ultralytics
# Опционально для text-prompt детекции:
pip install transformers torch pillow accelerate
```

### Google Colab
```python
!pip install opencv-python ultralytics -q
# Для Florence-2:
!pip install transformers timm einops accelerate -q
```

Файл `infinitetalk_auto_masks.py` положи в одну папку с ноутбуком (или `from google.colab import files; files.upload()`).

## Минимальное использование (YOLO, target по индексу)

```python
from infinitetalk_auto_masks import auto_masks, show_masks

masks, keyframe = auto_masks(
    video_path='/content/my_video.mp4',
    target_person_idx=1,        # 0=левый, 1=средний, 2=правый (после сортировки слева-направо)
    frame_idx=0,                # какой кадр считать keyframe'ом (frame 0 если skip_first_frames=0)
    res=(832, 480),             # точно как в твоём workflow ImageResizeKJv2
    pad_ratio=0.10,             # +10% к каждой стороне bbox (по Yong: whole body, не tight)
    detector='yolo',
)

for m in masks:
    print(m['role'], m['mask_slot'], m['widgets'])

show_masks(keyframe, masks)     # визуальная проверка
```

Каждый элемент `masks` — это dict вида:
```python
{
    'role': 'TARGET' | 'SILENT',
    'bbox': (x1, y1, x2, y2),
    'widgets': ['square', 1, cx, cy, 0, frame_w, frame_h, sw, sh],
    'mask_slot': 'mask_1' | 'mask_2' | ...,
}
```
`widgets` идёт прямиком в `widgets_values` ноды CreateShapeMask в порядке, который ожидает ComfyUI.

## Расширенное: text-prompt детекция (Florence-2)

```python
masks, kf = auto_masks(
    video_path='/content/my_video.mp4',
    target_text_prompt='the woman with blonde hair',
    frame_idx=0,
    res=(832, 480),
)
```
Florence-2 найдёт указанного человека, YOLO добьёт остальных в кадре как SILENT. Полезно когда людей много или нужна конкретная идентификация по одежде/полу/объекту в руках.

Минусы: Florence-2 ~1.5GB, медленнее YOLO, нужен GPU.

## Применение масок к workflow JSON

```python
from infinitetalk_auto_masks import patch_workflow

patch_workflow(
    workflow_path='/content/V2V_multi (3)local.json',
    masks=masks,
    mask_node_ids=[400, 401, 403],     # ID нод CreateShapeMask в порядке mask_1, mask_2, mask_3
    resolution_const_ids=(245, 246),    # INTConstant'ы кормящие ImageResizeKJv2 (width, height)
    target_resolution=(832, 480),       # обновятся и эти константы
    batch_node_id=402,                  # MaskBatchMulti, inputcount поставится автоматом
)
```

После этого JSON готов — открой в ComfyUI (drag-drop на канвас) или сразу пушни через API.

## Запуск через API (без UI)

ComfyUI должен крутиться на `http://127.0.0.1:8188` (или укажи свой host, например ngrok-туннель из Colab).

```python
from infinitetalk_auto_masks import submit_prompt, wait_and_get_outputs

resp = submit_prompt('/content/V2V_multi (3)local.json')
print('prompt_id:', resp['prompt_id'])

# Ждать и получить пути к mp4
outputs = wait_and_get_outputs(resp['prompt_id'], poll_interval=5, timeout=1800)
print('Сгенерилось:', outputs)
```

## Полный pipeline за один блок Colab'а

```python
from infinitetalk_auto_masks import auto_masks, show_masks, patch_workflow, submit_prompt, wait_and_get_outputs

VIDEO = '/content/my_video.mp4'
WORKFLOW = '/content/V2V_multi (3)local.json'

masks, kf = auto_masks(VIDEO, target_person_idx=1, frame_idx=0, res=(832, 480))
show_masks(kf, masks)

patch_workflow(
    WORKFLOW, masks,
    mask_node_ids=[400, 401, 403],
    resolution_const_ids=(245, 246),
    target_resolution=(832, 480),
    batch_node_id=402,
)

resp = submit_prompt(WORKFLOW)
outputs = wait_and_get_outputs(resp['prompt_id'])
print('Готово:', outputs)
```

## Калибровка под свой workflow

Если ноды у тебя имеют другие ID — поменяй `mask_node_ids`, `resolution_const_ids`, `batch_node_id` в вызове `patch_workflow`. Чтобы узнать:

```python
import json
with open('V2V_multi (3)local.json', 'rb') as f:
    wf = json.loads(f.read().decode('utf-8'))
for n in wf['nodes']:
    if n['type'] in ('CreateShapeMask', 'INTConstant', 'MaskBatchMulti'):
        print(n['id'], n['type'], n.get('title') or '', n.get('widgets_values'))
```

Маски (`CreateShapeMask`) бери в порядке как они физически подключены к MaskBatchMulti (mask_1, mask_2, mask_3...). INTConstants должны быть теми что идут на `width`/`height` ноды ImageResizeKJv2.

## Кейсы где автомат может промахнуться

1. **Близко стоящие или перекрывающиеся люди**: YOLO может слить две bbox'а в один. Решение — использовать Florence-2 с text-prompt'ом, либо SAM2 click-based segmentation.
2. **Сложный кроп**: если в твоём workflow `keep_proportion` не `'crop'` (а например `'pad'` или `'stretch'`) — `extract_keyframe` отработает неверно. Скрипт сейчас рассчитан на `crop`.
3. **Скип кадров**: если в VHS_LoadVideo выставлен `skip_first_frames=N`, передавай `frame_idx=N` в `auto_masks` (модель будет видеть именно этот кадр как нулёвку).
4. **Скейл при смене разрешения**: НЕ масштабируй координаты от старого разрешения линейно — лучше пересчитай заново через скрипт с новым `res=(...)`, потому что при разном aspect ratio crop сдвигает позиции людей.

## Параметры под капотом

| Параметр | Что значит | По умолчанию |
|---|---|---|
| `frame_idx` | Какой кадр считать keyframe'ом | 0 |
| `res` | Целевое разрешение workflow (W, H) | (832, 480) |
| `pad_ratio` | Расширение bbox по краям | 0.10 |
| `conf` (YOLO) | Confidence threshold детекта | 0.4 |
| `detector` | `'yolo'` или `text_prompt` через Florence-2 | `'yolo'` |

## Интеграция с сессионным логом

Этот скрипт — автоматизация того что я делал руками в сессии. Координаты которые я давал для конкретных видео (`5806211-uhd...`, `201013-...`, `268230_medium`, `202134-...`) — это что выдаст `auto_masks()` если правильно указать `target_person_idx` или `target_text_prompt`. Можешь использовать те координаты для regression-теста: если YOLO/Florence нашли что-то другое — значит детект сбился, проверяй.

## Что не сделано

- **Batch обработка нескольких сцен/клипов**: добавить scenedetect + цикл по сценам с разными keyframe'ами.
- **SAM2 click-based** для случаев когда YOLO/Florence не разделяют близких людей.
- **Mask preview прямо в ComfyUI**: можно добавить нод `MaskToImage`+`PreviewImage` в патч-функцию.

Если нужно — расширяй, либо прямо проси скрипт с этими фичами.
