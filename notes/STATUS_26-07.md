# Статус на 26.07 (ночь) — RunningHub-трек

## Где мы
Работаем на RunningHub (воркфлоу 2080976935559159810). Швов там нет.
Осталось два открытых вопроса: **таргетинг (token gate)** и **едущая маска (координаты)**.

## ❓ НЕ разобрано (на завтра)

### 1. Audio token gate на RunningHub
- Наша нода опубликована: **https://github.com/nikitalisin/ComfyUI-WanAudioTokenGate**
- Надо найти на RunningHub, как подать заявку на установку ноды с GitHub.
  Пути: (а) импортировать воркфлоу с нодой `WanVideoAudioTokenGate` — должен вылезти
  диалог «missing nodes» с кнопкой запроса; (б) их Discord, канал заявок на ноды; (в) виджет поддержки.
- Готовый текст заявки (вставить как есть):
  > Hi! Please install this custom node pack: https://github.com/nikitalisin/ComfyUI-WanAudioTokenGate
  > It's a single lightweight node (MIT, no deps beyond torch) for WanVideoWrapper
  > MultiTalk/InfiniteTalk: restricts audio-driven lip sync to a masked person,
  > leaves everyone else untouched. Runtime wrapper only, modifies no other packs.
- Запасной вариант БЕЗ ноды: **2 аудиовхода** — целевой голос + маска цели,
  ОРИГИНАЛЬНАЯ дорожка видео + инвертированная маска. Это включает маршрутизацию
  по спикерам (с одним аудио маска игнорируется вообще!), и нецелевые говорят как в исходнике.

### 2. Покадровые координаты (едущая маска)
Как это работает, по шагам:
1. Трекер (у нас, локально) ведёт лицо цели по всем кадрам и пишет строку из N точек
   `[{"x":335,"y":228}, ...]` — по одной точке на кадр (276 кадров = 276 точек).
2. Эта строка вставляется в `String Constant Multiline` → вход `coordinates`
   ноды `CreateShapeImageOnPath`.
3. Нода рисует 276 масок — по одной на кадр, шейп едет по точкам. Выход `mask` →
   вход масок аудио-эмбеддингов.
- shape = **square**, frame 1280×720. Число точек ДОЛЖНО = числу кадров клипа,
  иначе CUDA assert (после ассерта инстанс RunningHub перезапустить!).
- Готовые строки лежат в Downloads:
  - `PATH_coords_3human_prezen1.txt` — чёрный мужчина (шейп 260×300)
  - `PATH_coords_3human_prezen1_woman.txt` — женщина в очках (шейп 280×320; риск: стоит вплотную к седому, при утечке жать ширину до ~240)

## ✅ Готово (руками больше не делать)
**Автодрайвер**: `\\wsl.localhost\Ubuntu-22.04\home\nikitalisin\Downloads\keyframe_mask\runninghub_gen.py`
Одна команда = трекинг → координаты → аплоад видео+аудио → запуск воркфлоу по API → результат в Downloads:
```
wsl -d Ubuntu-22.04 ~/kf_venv/bin/python ~/Downloads/keyframe_mask/runninghub_gen.py \
    --video "/mnt/c/путь/клип.mp4" --audio "/mnt/c/путь/голос.mp3" [--click X,Y]
```
Dry-run проверен. Чтобы заработало боевое, заполнить `keyframe_mask/rh_config.json`:
1. `api_key` — RunningHub → профиль → API Key;
2. nodeId'ы своего воркфлоу (номер `#NN` на ноде в редакторе): String Constant (координаты),
   LoadVideo, LoadAudio, CreateShapeImageOnPath (shape_width/height). `nodeId: 0` = не подменять.

## Клип 3human_prezen_1 (1280×720, 276к, 11с, камера едет +340px)
- #1 чёрный мужчина (кадр0: центр 335,228) / #2 седой в очках / #3 женщина в очках (кадр0: 755,260)
- Превью с боксами: `Downloads\COORDS_preview_1280x720_f0.png` и `_f270.png`
