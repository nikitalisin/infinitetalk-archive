# Восстановление на новой машине

Порядок такой: сначала ComfyUI и ноды, потом патчи форка, потом обвязка. Проверка в конце.

## 0. Что было на исходной машине

| | |
|---|---|
| GPU | RTX 3090, 24 ГБ, драйвер 591.74, CUDA 13.1 |
| ОС | Windows 11 + WSL2 Ubuntu 22.04 |
| Python обвязки | 3.12.12, venv в `~/kf_venv` |
| ComfyUI | `fe52843f` — v0.14.0 |
| Путь ComfyUI | `~/comfyui/ComfyUI` (каталог двойной, это не опечатка) |
| Путь обвязки | `~/Downloads/keyframe_mask` |

Лимит одного окна на 3090 — **245 кадров** (`WINDOW_LIMIT` в `run.py`). На H100 порядка 30 секунд.

---

## 1. ComfyUI и штатные ноды

```bash
git clone https://github.com/comfyanonymous/ComfyUI ~/comfyui/ComfyUI
cd ~/comfyui/ComfyUI && git checkout fe52843f
```

Список нод, стоявших на машине — `env/comfyui_custom_nodes_list.txt`. Ставить через ComfyUI-Manager.
Дерево весов — `env/comfyui_models_tree.txt` (сами веса в архив не входят).

## 2. Три наши ноды

```bash
cd ~/comfyui/ComfyUI/custom_nodes

# токен-гейт — живёт на GitHub, брать оттуда
git clone https://github.com/nikitalisin/ComfyUI-WanAudioTokenGate
cd ComfyUI-WanAudioTokenGate && git checkout master   # нужный коммит 8246cd6
```

Две оставшиеся существуют только в этом архиве — копировать как есть:

```bash
cp -r custom_nodes/comfyui-sam3-PATCHED        ~/comfyui/ComfyUI/custom_nodes/comfyui-sam3
cp -r custom_nodes/multitalk_target_selector   ~/comfyui/ComfyUI/custom_nodes/
```

`comfyui-sam3` здесь **пропатченный**: рисует номер `obj_id` в центроиде маски. Апстрим-версия
номера не рисует, и выбрать говорящего по номеру станет нечем. Если ставить свежий upstream —
патч придётся накатывать заново вручную, диффа против апстрима не сохранилось (гита у каталога
не было изначально).

## 3. WanVideoWrapper

Базовый коммит, поверх которого всё делалось, — `86ad93d`.

```bash
cd ~/comfyui/ComfyUI/custom_nodes
git clone https://github.com/kijai/ComfyUI-WanVideoWrapper
cd ComfyUI-WanVideoWrapper
git checkout 86ad93d
```

Дальше — **читать раздел «Важно» ниже перед тем, как накатывать патчи.**

```bash
# локальный коммит ветки prev-latent
git am < patches/wanvideowrapper/02_COMMIT_prev-latent.patch

# незакоммиченный патч drop_frames поверх
git apply patches/wanvideowrapper/01_UNCOMMITTED_drop_frames.patch
```

Если патчи не лягут (апстрим уехал) — в `patches/wanvideowrapper/live_files/` лежат
файлы целиком в том виде, в каком они работали: `multitalk/multitalk_loop.py`,
`multitalk/nodes.py`, `wanvideo/modules/model.py`, `nodes_sampler.py`.

### Важно: `prev-latent` — это причина шва, а не лечение

Ветка `prev-latent` (`IT_MOTION_SOURCE=prev_latent`) даёт ступеньку тона на стыке окон,
а `source_latent` даёт телепорт позы. Рабочая конфигурация — **сток**, это подтверждено глазами
4 августа. Патчи выше сохранены как история исследования, а не как то, что надо включать.

Продакшн-режим поднимался скриптом `pipeline/restart_comfy_stock.sh`.

Откат патча `drop_frames`:

```bash
echo 0 > ~/.it_drop_frames
```

Значение `drop` обязано быть кратно 4.

## 4. Обвязка

```bash
python3.12 -m venv ~/kf_venv
~/kf_venv/bin/pip install -r env/kf_venv_requirements.txt

mkdir -p ~/Downloads/keyframe_mask
cp pipeline/* ~/Downloads/keyframe_mask/
cp workflows/WF_pick_face.json ~/comfyui/ComfyUI/user/default/workflows/
```

`run.py` читает воркфлоу именно из `ComfyUI/user/default/workflows/WF_pick_face.json`.
Полный снимок этого каталога — `workflows/comfyui_user_workflows/`.

`ffprobe` в WSL не ставился, длина клипа меряется через `cv2` — при пересборке окружения
это либо оставить как есть, либо поставить ffmpeg и упростить.

---

## 5. Рабочий цикл

Всегда через интерпретатор venv — в системном Python нет `cv2` и `soundfile`.

```bash
# шаг 1 — увидеть лица с номерами
~/kf_venv/bin/python run.py faces --video ~/video/clip.mp4

# шаг 2 — липсинк выбранному лицу
~/kf_venv/bin/python run.py gen --video ~/video/clip.mp4 --audio ~/snd/voice.mp3 --obj-id 2
```

Комбо (две дорожки, маски `[цель, фон]`, гейт по голове) зашито в `run.py` — отдельно включать не надо.
Конфиг по умолчанию: `background=silence`, одно окно, `start_step=3`.

`run.py` сам делает клип одноoконным, если он укладывается в 245 кадров. Для оконных тестов
`--window` задавать руками, иначе шов проверять будет не на чем.

## 6. Проверка, что всё встало

1. `run.py faces` на любом клипе из `media/sources/pexels/` — на лицах должны появиться номера.
   Номеров нет — не встал патч SAM3 (шаг 2).
2. `run.py gen` на нём же — сверить с готовым результатом в `media/results/`.
3. Клип длиннее 245 кадров: границы окон считать как `window − motion_frame`.
   При 121/9 это кадры 121, 233, 345, 457 — стыки искать там, а не на кратных 121.

---

## 7. Куда двигаться дальше

Открытых вопроса два, оба описаны в `README.md` и подробно в `notes/memory/`:

- **Рывок на панорамах.** Прогон `drop=8` был прерван, результата нет. Мерить `phaseCorrelate`,
  не яркостью. Перед оценкой шва проверять синхронность генерации со звуком — первый вариант
  патча её ломал.
- **Отсутствие шва на RunningHub (81/9).** Версия про якорь опровергнута. Живая гипотеза —
  наш fp8 + block swap против bf16 на H100.

Композит соседей и смена движка закрыты решением — не поднимать.
