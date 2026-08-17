"""
infinitetalk_auto_masks.py
==========================
Авто-генерация прямоугольных масок для InfiniteTalk/MultiTalk workflow.
Извлекает keyframe из видео в той же геометрии что ComfyUI ImageResizeKJv2,
детектит людей (YOLO или Florence-2 по текстовому prompt),
конвертирует bbox → CreateShapeMask widgets_values, опционально патчит
существующий workflow JSON или пушит prompt в ComfyUI API.

Использование — см. infinitetalk_auto_masks_INSTRUCTIONS.md рядом.
"""

import cv2
import json
import uuid
import urllib.request
import urllib.error
from pathlib import Path


# ===========================================================================
# 1) Извлечение keyframe в правильной геометрии
# ===========================================================================

def extract_keyframe(video_path, frame_idx, target_w, target_h):
    """
    Достаёт кадр из видео в (target_w, target_h) с center-crop, повторяя
    логику ComfyUI ImageResizeKJv2(keep_proportion='crop', crop_position='center').

    Это критично: если кадр взят без правильного кропа, координаты bbox
    не будут совпадать с тем что увидит сам Wan workflow.
    """
    cap = cv2.VideoCapture(str(video_path))
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
    ret, frame = cap.read()
    cap.release()
    if not ret:
        raise ValueError(f"Не удалось прочитать кадр {frame_idx} из {video_path}")

    h, w = frame.shape[:2]
    src_aspect = w / h
    tgt_aspect = target_w / target_h

    if src_aspect > tgt_aspect:           # source шире — режем по бокам
        new_w = int(h * tgt_aspect)
        offset = (w - new_w) // 2
        frame = frame[:, offset:offset + new_w]
    elif src_aspect < tgt_aspect:         # source выше — режем сверху/снизу
        new_h = int(w / tgt_aspect)
        offset = (h - new_h) // 2
        frame = frame[offset:offset + new_h, :]

    return cv2.resize(frame, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)


# ===========================================================================
# 2) Детекция людей
# ===========================================================================

def detect_people_yolo(frame, conf=0.4, model_name='yolov8n.pt'):
    """
    YOLO детектит всех людей (class=0). Возвращает list of (x1,y1,x2,y2),
    отсортированных слева-направо по центру bbox.

    Подходит когда: всех в кадре нужно учесть, identity не критична.
    Минусы: близко стоящих может слить в один bbox, не понимает «выбери девушку».
    """
    from ultralytics import YOLO
    model = YOLO(model_name)
    results = model(frame, classes=[0], conf=conf, verbose=False)
    boxes = []
    for r in results:
        for box in r.boxes.xyxy.cpu().numpy():
            boxes.append(tuple(int(v) for v in box))
    return sorted(boxes, key=lambda b: (b[0] + b[2]) / 2)


def detect_by_text_florence(frame, text_prompt, model_id='microsoft/Florence-2-large'):
    """
    Florence-2 caption_to_phrase_grounding — детект по тексту.
    Пример prompt: "the woman with the laptop" → вернёт bbox именно её.

    Подходит когда: знаешь кто target по описанию (одежда, поза, объект в руках).
    Возвращает list of (x1,y1,x2,y2). Может быть несколько если фраза описывает группу.
    """
    from PIL import Image
    from transformers import AutoProcessor, AutoModelForCausalLM
    import torch

    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    dtype = torch.float16 if device == 'cuda' else torch.float32
    processor = AutoProcessor.from_pretrained(model_id, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        model_id, torch_dtype=dtype, trust_remote_code=True
    ).to(device).eval()

    img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    task = '<CAPTION_TO_PHRASE_GROUNDING>'
    inputs = processor(text=task + text_prompt, images=img, return_tensors='pt').to(device, dtype)

    with torch.no_grad():
        generated_ids = model.generate(
            input_ids=inputs['input_ids'],
            pixel_values=inputs['pixel_values'],
            max_new_tokens=1024, num_beams=3, do_sample=False
        )
    text = processor.batch_decode(generated_ids, skip_special_tokens=False)[0]
    parsed = processor.post_process_generation(text, task=task, image_size=img.size)
    bboxes_xyxy = parsed[task]['bboxes']
    return [tuple(int(v) for v in b) for b in bboxes_xyxy]


# ===========================================================================
# 3) bbox → CreateShapeMask widgets
# ===========================================================================

def bbox_to_mask_widgets(bbox, frame_w, frame_h, pad_ratio=0.10):
    """
    Конвертит (x1,y1,x2,y2) в widgets_values для ComfyUI ноды CreateShapeMask.

    pad_ratio = 0.10 — расширение на 10% по каждой оси. Yong советовал
    rectangle, покрывающий whole body, не tight силуэт. Pad ~5-15% даёт
    модели достаточно identity-контекста.

    Возвращает list в порядке widget'ов ноды:
    [shape, frames, location_x, location_y, grow,
     frame_width, frame_height, shape_width, shape_height]
    """
    x1, y1, x2, y2 = bbox
    pad_x = int((x2 - x1) * pad_ratio)
    pad_y = int((y2 - y1) * pad_ratio)
    x1 = max(0, x1 - pad_x)
    y1 = max(0, y1 - pad_y)
    x2 = min(frame_w, x2 + pad_x)
    y2 = min(frame_h, y2 + pad_y)

    center_x = (x1 + x2) // 2
    center_y = (y1 + y2) // 2
    shape_w = x2 - x1
    shape_h = y2 - y1

    return ['square', 1, center_x, center_y, 0,
            frame_w, frame_h, shape_w, shape_h]


# ===========================================================================
# 4) End-to-end: видео → маски
# ===========================================================================

def auto_masks(video_path, target_person_idx=None, target_text_prompt=None,
               frame_idx=0, res=(832, 480), pad_ratio=0.10, detector='yolo'):
    """
    Возвращает (list[dict], keyframe_bgr).

    Каждый dict содержит:
      - role: 'TARGET' или 'SILENT'
      - bbox: (x1,y1,x2,y2)
      - widgets: список для widgets_values CreateShapeMask
      - mask_slot: 'mask_1' / 'mask_2' / 'mask_3' / ... (по порядку слева-направо)

    Один из target_person_idx или target_text_prompt обязателен.
      target_person_idx: 0-based индекс в списке детектов (отсортированы слева→направо)
      target_text_prompt: если задан, использует Florence-2 для поиска именно его,
                          остальные люди детектятся YOLO и помечаются SILENT.
    """
    W, H = res
    keyframe = extract_keyframe(video_path, frame_idx, W, H)

    if target_text_prompt:
        target_boxes = detect_by_text_florence(keyframe, target_text_prompt)
        if not target_boxes:
            raise RuntimeError(f"Florence-2 не нашёл «{target_text_prompt}»")
        target_box = target_boxes[0]
        all_boxes = detect_people_yolo(keyframe)
        # выкинуть из all_boxes тот что максимально IoU'ит с target_box
        def iou(a, b):
            xa1, ya1, xa2, ya2 = a; xb1, yb1, xb2, yb2 = b
            ix1, iy1 = max(xa1, xb1), max(ya1, yb1)
            ix2, iy2 = min(xa2, xb2), min(ya2, yb2)
            inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
            ua = (xa2 - xa1) * (ya2 - ya1)
            ub = (xb2 - xb1) * (yb2 - yb1)
            return inter / (ua + ub - inter + 1e-9)
        all_boxes = [b for b in all_boxes if iou(b, target_box) < 0.5]
        ordered = sorted([target_box] + all_boxes, key=lambda b: (b[0] + b[2]) / 2)
        target_idx = ordered.index(target_box)
    else:
        if detector == 'yolo':
            ordered = detect_people_yolo(keyframe)
        else:
            raise ValueError(f"detector={detector!r} не поддержан, юзай 'yolo' или text_prompt")
        if target_person_idx is None:
            raise ValueError("Укажи target_person_idx или target_text_prompt")
        target_idx = target_person_idx

    result = []
    for i, bbox in enumerate(ordered):
        widgets = bbox_to_mask_widgets(bbox, W, H, pad_ratio=pad_ratio)
        result.append({
            'role': 'TARGET' if i == target_idx else 'SILENT',
            'bbox': bbox,
            'widgets': widgets,
            'mask_slot': f'mask_{i + 1}',
        })
    return result, keyframe


# ===========================================================================
# 5) Визуализация (для Colab/Jupyter)
# ===========================================================================

def show_masks(keyframe_bgr, masks):
    """Накладывает прямоугольники масок на keyframe и показывает через matplotlib."""
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.imshow(cv2.cvtColor(keyframe_bgr, cv2.COLOR_BGR2RGB))
    for m in masks:
        cx, cy, sw, sh = m['widgets'][2], m['widgets'][3], m['widgets'][7], m['widgets'][8]
        x1, y1 = cx - sw // 2, cy - sh // 2
        color = 'lime' if m['role'] == 'TARGET' else 'red'
        ax.add_patch(plt.Rectangle((x1, y1), sw, sh, fill=False, edgecolor=color, linewidth=2.5))
        ax.text(x1, max(15, y1 - 8), f"{m['mask_slot']} {m['role']}",
                color=color, fontsize=11, fontweight='bold',
                bbox=dict(facecolor='black', alpha=0.6, pad=2, edgecolor='none'))
    ax.axis('off')
    plt.tight_layout()
    plt.show()


# ===========================================================================
# 6) Патч workflow JSON под полученные маски
# ===========================================================================

def patch_workflow(workflow_path, masks, mask_node_ids,
                   resolution_const_ids=None, target_resolution=None,
                   batch_node_id=402):
    """
    Обновляет CreateShapeMask виджеты в workflow JSON под полученные маски.

    mask_node_ids: список ID нод CreateShapeMask в порядке mask_1, mask_2, mask_3...
                   Должен быть >= len(masks). Лишние ноды игнорятся (но они физически
                   должны быть в воркфлоу и подключены к MaskBatchMulti).

    resolution_const_ids: tuple (width_const_id, height_const_id) — INTConstant ноды
                          которые кормят ImageResizeKJv2. Если задано — обновляются
                          под target_resolution.

    batch_node_id: ID MaskBatchMulti — туда выставится inputcount=len(masks).
    """
    workflow_path = Path(workflow_path)
    with open(workflow_path, 'rb') as f:
        wf = json.loads(f.read().decode('utf-8'))

    if resolution_const_ids and target_resolution:
        w_id, h_id = resolution_const_ids
        for n in wf['nodes']:
            if n['id'] == w_id: n['widgets_values'] = [target_resolution[0]]
            if n['id'] == h_id: n['widgets_values'] = [target_resolution[1]]

    for slot_idx, m in enumerate(masks):
        if slot_idx >= len(mask_node_ids):
            print(f"WARN: больше масок ({len(masks)}) чем mask_node_ids ({len(mask_node_ids)}), хвост игнорится")
            break
        nid = mask_node_ids[slot_idx]
        for n in wf['nodes']:
            if n['id'] == nid:
                n['widgets_values'] = m['widgets']
                n['title'] = f"ref mask: {m['role']} ({m['mask_slot']})"
                break
        else:
            print(f"WARN: нода id={nid} не найдена в воркфлоу")

    # Обновить inputcount в MaskBatchMulti
    for n in wf['nodes']:
        if n['id'] == batch_node_id:
            n['widgets_values'] = [len(masks)]
            break

    with open(workflow_path, 'wb') as f:
        f.write(json.dumps(wf, ensure_ascii=False, indent=2).encode('utf-8'))
    print(f"Patched: {workflow_path}")


# ===========================================================================
# 7) Push в ComfyUI API напрямую (без UI)
# ===========================================================================

def workflow_to_api_prompt(workflow_dict, comfyui_host='http://127.0.0.1:8188'):
    """
    Конвертит workflow JSON в формат /prompt API.
    Учитывает:
      - Reroute ноды инлайнятся (заменяются прямой связью source→target)
      - seed/noise_seed widgets имеют extra control_after_generate в widgets_values
      - VHS-ноды используют dict-style widgets_values
      - Виджеты-конвертированные-в-input всё равно занимают слот в widgets_values
    """
    SEED_NAMES = {'seed', 'noise_seed', 'rand_seed'}
    d = workflow_dict
    nodes_by_id = {n['id']: n for n in d['nodes']}
    links_by_id = {l[0]: l for l in d['links']}
    reroute_ids = {n['id'] for n in d['nodes'] if n['type'] == 'Reroute'}

    def resolve(nid, sl):
        while nid in reroute_ids:
            n = nodes_by_id[nid]
            ins = n.get('inputs') or []
            if not ins or ins[0].get('link') is None:
                return None
            ln = links_by_id[ins[0]['link']]
            nid = ln[1]; sl = ln[2]
        return (nid, sl)

    def build(n):
        out = {}
        wv = n.get('widgets_values') or []
        wd = isinstance(wv, dict)
        wi = 0
        for inp in n.get('inputs', []) or []:
            nm = inp.get('name')
            lk = inp.get('link')
            iw = 'widget' in inp
            if lk is not None and lk in links_by_id:
                ln = links_by_id[lk]
                src = resolve(ln[1], ln[2])
                if src:
                    out[nm] = [str(src[0]), src[1]]
                if iw and not wd:
                    wi += 1
                    if nm in SEED_NAMES: wi += 1
            elif iw:
                if wd:
                    if nm in wv: out[nm] = wv[nm]
                else:
                    if wi < len(wv): out[nm] = wv[wi]
                    wi += 1
                    if nm in SEED_NAMES: wi += 1
        if wd:
            for k, v in wv.items():
                if k.endswith('preview'): continue
                if k not in out and isinstance(v, (str, int, float, bool)):
                    out[k] = v
        return out

    return {
        str(n['id']): {'class_type': n['type'], 'inputs': build(n)}
        for n in d['nodes']
        if n.get('mode', 0) not in (2, 4) and n['type'] != 'Reroute'
    }


def submit_prompt(workflow_path, comfyui_host='http://127.0.0.1:8188'):
    """Загружает воркфлоу, конвертит в API формат, пушит на /prompt."""
    with open(workflow_path, 'rb') as f:
        wf = json.loads(f.read().decode('utf-8'))
    prompt = workflow_to_api_prompt(wf)
    payload = {'prompt': prompt, 'client_id': str(uuid.uuid4())}
    req = urllib.request.Request(
        f'{comfyui_host}/prompt',
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', 'replace')
        raise RuntimeError(f"HTTP {e.code}: {body[:2000]}")


def wait_and_get_outputs(prompt_id, comfyui_host='http://127.0.0.1:8188', poll_interval=5, timeout=1800):
    """Ждёт пока prompt закончится, возвращает list путей к mp4-выходам."""
    import time
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(f'{comfyui_host}/history/{prompt_id}', timeout=10) as r:
                hist = json.loads(r.read())
            if hist:
                entry = list(hist.values())[0]
                status = entry.get('status', {})
                if status.get('completed') or status.get('status_str') == 'success':
                    outputs = []
                    for nid, out in entry.get('outputs', {}).items():
                        for g in out.get('gifs', []):
                            outputs.append(g.get('fullpath'))
                    return outputs
        except Exception as e:
            pass
        time.sleep(poll_interval)
    raise TimeoutError(f"Prompt {prompt_id} не завершился за {timeout}s")


# ===========================================================================
# Пример использования
# ===========================================================================

if __name__ == '__main__':
    VIDEO = '/path/to/your/video.mp4'
    WORKFLOW = '/path/to/V2V_multi (3)local.json'
    RES = (832, 480)

    # А. Авто-маски по индексу (0=левый, 1=средний, 2=правый)
    masks, kf = auto_masks(VIDEO, target_person_idx=1, frame_idx=0, res=RES)

    # Б. Авто-маски по text-prompt (Florence-2):
    # masks, kf = auto_masks(VIDEO, target_text_prompt='the woman with blonde hair', frame_idx=0, res=RES)

    for m in masks:
        print(m)

    # Визуализировать (Colab/Jupyter):
    # show_masks(kf, masks)

    # Применить к workflow JSON
    patch_workflow(
        WORKFLOW,
        masks,
        mask_node_ids=[400, 401, 403],          # порядок mask_1, mask_2, mask_3
        resolution_const_ids=(245, 246),         # INTConstants под ImageResizeKJv2
        target_resolution=RES,
        batch_node_id=402,
    )

    # И запушить
    resp = submit_prompt(WORKFLOW)
    print('Submitted:', resp)

    # Дождаться результата
    outputs = wait_and_get_outputs(resp['prompt_id'])
    print('Outputs:', outputs)
