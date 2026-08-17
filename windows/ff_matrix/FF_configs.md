# FaceFusion конфиги — все что прогонял

## Общая команда

```bash
python facefusion.py headless-run \
    --source-paths <audio.mp3> \
    --target-path <video.mp4> \
    --output-path <out.mp4> \
    --execution-providers cuda \
    [настройки специфические для прогона]
```

## Общие параметры во всех тестах

- `--face-selector-mode one`
- `--execution-providers cuda`

Иногда добавлял `--face-selector-gender male` (когда работал с 6278035 видео).

---

## Серия 1 — матрица v01-v10 на 4K видео `6278035-uhd_3840_2160_25fps.mp4`

| Variant | model | mask types | weight | enhancer | blend | примечание |
|---|---|---|---|---|---|---|
| **v01** edtalk_base | edtalk_256 | (default) | 0.5 | — | — | baseline |
| **v02** edtalk_occ | edtalk_256 | box, occlusion | 0.5 | — | — | + occlusion mask |
| **v03** edtalk_w03 | edtalk_256 | box, occlusion | **0.3** | — | — | мягкий weight |
| **v04** edtalk_w07 | edtalk_256 | box, occlusion | **0.7** | — | — | жёсткий weight |
| **v05** edtalk_gfpgan100 | edtalk_256 | box, occlusion | 0.5 | gfpgan_1.4 | 100 | max enhancer |
| **v06** edtalk_gfpgan50 | edtalk_256 | box, occlusion | 0.5 | gfpgan_1.4 | **50** | мягкий enhancer |
| **v07** edtalk_codeformer80 | edtalk_256 | box, occlusion | 0.5 | codeformer | 80 | другой enhancer |
| **v08** wav2lipgan | wav2lip_gan_96 | box, occlusion | 0.5 | — | — | GAN модель |
| **v09** wav2lipgan_gfpgan | wav2lip_gan_96 | box, occlusion | 0.5 | gfpgan_1.4 | 100 | GAN + enhancer |
| **v10** wav2lip_base ⭐ | wav2lip_96 | box, occlusion | 0.5 | — | — | твой фаворит |

---

## Серия 2 — на 1080p downscale + 720p (тоже из 6278035)

| Файл | resolution | model | mask | weight | enhancer | blend |
|---|---|---|---|---|---|---|
| `v_1080p_wav2lip` | 1080p | wav2lip_96 | box, occlusion | 0.5 | — | — |
| `v_1080p_edtalk` | 1080p | edtalk_256 | box, occlusion | 0.5 | — | — |
| `v_1080p_edtalk_w03` | 1080p | edtalk_256 | box, occlusion | 0.3 | — | — |
| `v_1080p_wav2lipgan` | 1080p | wav2lip_gan_96 | box, occlusion | 0.5 | — | — |
| `v_1080p_wav2lip_gfpgan50` ⭐ | 1080p | wav2lip_96 | box, occlusion | 0.5 | gfpgan_1.4 | 50 |

---

## Серия 3 — тюнинг вокруг твоего фаворита (5 вариантов на 1080p/720p)

| Файл | resolution | model | mask | weight | enhancer | blend |
|---|---|---|---|---|---|---|
| `v_1080p_wav2lip_gfpgan30` | 1080p | wav2lip_96 | box, occlusion | 0.5 | gfpgan_1.4 | 30 |
| `v_1080p_wav2lip_gfpgan70` ⭐ | 1080p | wav2lip_96 | box, occlusion | 0.5 | gfpgan_1.4 | **70** |
| `v_1080p_wav2lipgan_gfpgan50` | 1080p | wav2lip_gan_96 | box, occlusion | 0.5 | gfpgan_1.4 | 50 |
| `v_1080p_wav2lip_gfpgan50_mouth` | 1080p | wav2lip_96 | box, occlusion, **region** (mouth, lips) | 0.5 | gfpgan_1.4 | 50 |
| `v_720p_wav2lip_gfpgan50` | 720p | wav2lip_96 | box, occlusion | 0.5 | gfpgan_1.4 | 50 |
| `v_720p_wav2lipgan_gfpgan50` | 720p | wav2lip_gan_96 | box, occlusion | 0.5 | gfpgan_1.4 | 50 |

---

## Серия 4 — батч на 13 разных видео (`b01_out` … `b13_out`)

**Конфиг для всех 13 (GFPGAN 50%):**

```
--processors lip_syncer face_enhancer
--lip-syncer-model wav2lip_96
--face-enhancer-model gfpgan_1.4
--face-enhancer-blend 50
--face-mask-types box occlusion
--face-selector-mode one
```

Видео-источники: см. `run_batch.ps1`.

---

## Серия 5 — тот же батч, **blend 70** (`b01_out_g70` … `b13_out_g70`)

**Изменение vs серии 4:** только `--face-enhancer-blend 70`.

Это твой текущий «эталон» — `v_1080p_wav2lip_gfpgan70`-стиль на всех 13 видео.

---

## Серия 6 (текущая, в работе) — финальный 3×3 квалити-тест

3 видео × 3 агрессивных стратегии:

### Видео:
- `b01` — 8683473-uhd 4K
- `b08` — 168352-841391725
- `b10` — 15533009 (вертикалка)

### Стратегии:

**`final_mouth`** — самый деликатный, меняет только губы:
```
--face-mask-types box occlusion region
--face-mask-regions mouth upper-lip lower-lip
--face-mask-blur 0.6
--face-mask-padding 0 5 10 5
--lip-syncer-weight 0.35
--face-enhancer-blend 70
```

**`final_smooth`** — мягкий blend по границе:
```
--face-mask-types box occlusion
--face-mask-blur 0.7
--face-mask-padding 0 8 10 8
--lip-syncer-weight 0.5
--face-enhancer-blend 50
```

**`final_detect`** — более точный детектор:
```
--face-mask-types box occlusion
--face-detector-model retinaface_10g
--face-detector-size 1024x1024
--lip-syncer-weight 0.5
--face-enhancer-blend 70
```

Выходы: `b01_final_mouth.mp4`, `b01_final_smooth.mp4`, `b01_final_detect.mp4` и т.д.

---

## Что НИКОГДА не настраивал

| Параметр | Дефолт | Заметка |
|---|---|---|
| `--face-detector-model` | yoloface_8n (везде кроме final_detect) | Использовал дефолт |
| `--face-detector-size` | 640 | Использовал дефолт (final_detect — 1024) |
| `--face-detector-score` | 0.5 | Дефолт |
| `--face-landmarker-model` | 2dfan4 | Дефолт |
| `--face-landmarker-score` | 0.5 | Дефолт |
| `--output-video-quality` | ~80 | В серии 6 поднял до 100 |
| `--face-occluder-model` | xseg_1 | Использовался при occlusion mask, дефолтный |
| `--face-parser-model` | bisenet_resnet_34 | Дефолт |
| `--reference-face-position` | 0 | Не использовал reference mode |
| `--reference-face-distance` | 0.3 | Не использовал |
| `--temp-frame-format` | png | Дефолт |
| `--temp-frame-quality` | 100 | Дефолт |

---

## Резюме что работает лучше всего на данный момент

⭐ **Лучший конфиг до серии 6:**

```bash
python facefusion.py headless-run \
    --source-paths AUDIO.mp3 \
    --target-path VIDEO_1080p.mp4 \
    --output-path OUT.mp4 \
    --processors lip_syncer face_enhancer \
    --lip-syncer-model wav2lip_96 \
    --face-enhancer-model gfpgan_1.4 \
    --face-enhancer-blend 70 \
    --face-mask-types box occlusion \
    --face-selector-mode one \
    --execution-providers cuda
```

**Важно:**
- Видео downscale в 1080p **до** прогона (через ffmpeg). 4K → 1080p сильно улучшает качество губ.
- Аудио в 5-сек тестах обрезано до 5 сек.
- Face selector `one` без gender фильтра берёт самое крупное лицо (large-small order по дефолту).
