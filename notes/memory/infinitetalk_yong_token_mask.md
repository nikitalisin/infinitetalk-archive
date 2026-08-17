---
name: infinitetalk-yong-token-mask-approach
description: Письмо Yong (автор InfiniteTalk) — нативной покадровой маски нет; предложенный хак через token-mask после cross-attention. Альтернатива N-class per-window.
metadata: 
  node_type: memory
  type: project
  originSessionId: ab30fe13-9e7b-48db-b91c-f1416915e05a
---

## Письмо Yong (получено 2026-05-28, в ответ на наш вопрос про per-frame/per-window маски)
Дословно (EN):
1. tracking the talking person frame-by-frame in the source video
2. figure out the tokens of the talking persons according to the mask in the cross-attention layer
3. use the token mask to select the target tokens AFTER the cross-attention operation
"The model does not support the per-frame mask" — нативно покадровых масок НЕТ.

## Суть подхода (разбор)
Yong предлагает заменить «угадывание токенов по внешности» на ЖЁСТКИЙ пространственный гейт:
- Наш текущий per-window патч таргетит через `ref_target_masks` → `calculate_x_ref_attn_map` (multitalk.py): токены приписываются человеку по СХОЖЕСТИ с референс-кадром (appearance argmax). Отсюда утечка на похожих соседей (женщина рядом, в очках).
- Yong: взять SAM-маску (покадрово, у нас уже есть) → спроецировать на сетку токенов (÷patch, ÷temporal VAE) → ПОСЛЕ audio cross-attention занулить аудио-вклад во всех токенах вне маски таргета, перед residual add. Соседи физически не получают голос, независимо от внешности.

## Why
Это «правильный» фикс утечки от автора. Глубже нашего per-window патча (лезть в forward attention в `multitalk/multitalk.py`, а не только в loop/embeds).

## ✅ ИМПЛЕМЕНТИРОВАНО 2026-05-28 (token-gate), синтаксис OK, НЕ протестировано (нужен рестарт)
Почему пришли к нему: per-window 2-class (A) тёк на женщину; 3-class (B) на 150к дал «все говорят слегка»; подъём audio_scale усиливал и таргета, И утечку (она масштабируется вместе — appearance-bleed). Параметрами не развести → нужен жёсткий гейт.
КЛЮЧЕВОЙ ВЫВОД (Никита сам предложил, верно): с гейтом нужна ТОЛЬКО маска таргета. Маски/silence соседей не нужны — гейт обнуляет всё вне класса 0.
Изменённые файлы (бэкапы рядом):
1. `wanvideo/modules/model.py` (`.bak_pretokengate`) — в блоке forward ПОСЛЕ `x_audio = self.audio_cross_attn(...)` и ДО `x.add_(x_audio,...)`: если `getattr(self,'audio_token_gate',False)` и `ref_target_masks` есть → `x_audio *= ref_target_masks[0]` (токен-маска класса0), тайлится по кадрам (`repeat(seq//S)`). Обнуляет аудио вне таргета.
2. `multitalk/multitalk_loop.py` (`.bak_preBnclass`) — ставит `blk.audio_token_gate` на все `transformer.blocks` из `multitalk_embeds["audio_token_gate"]`.
3. `multitalk/nodes.py` (`.bak_preBnclass`) — булев вход `audio_token_gate` у MultiTalkWav2VecEmbeds → dict.
Рецепт: `ref_target_masks_video`=маска мужика (ТОЛЬКО), `audio_1`=голос, `audio_2`=silence (для human_num=2/masked-пути; гейт делает её неважной), `audio_token_gate=True`, audio_scale можно крутить (1.5+). Тест: `_sam_test/run_yong_gate.py` (150к, `YONG_gate_150`).
- Правка стороннего нода → бэкапы есть. Обновление WanVideoWrapper затрёт — восстановить из `.bak_*` и переприменить.

## РЕЗУЛЬТАТ ТЕСТА (2026-05-28, 150 кадров, `YONG_gate_150`)
- ✅ Гейт РАБОТАЕТ: женщина/чёрный замолчали (рот статичен между кадрами окна 2), мужик говорит. Утечки нет даже при audio_scale=1.5. Нужна ТОЛЬКО маска таргета — подтвердилось.
- ⛔ НО вылез ШОВ на стыке окон (~3 сек / кадр 81): женщина резко меняет ракурс. Причина: гейт честно заморозил соседей, и смена референс-кадра окна (панорама) перестала маскироваться их прежним (утёкшим) движением — оголился оконный артефакт InfiniteTalk.
- ⛔ motion_frame=9→25 (`YONG_gate_mf25_150`) шов НЕ сгладил, а сделал ХУЖЕ: 2-е окно поплыло — чёрный мутирует в «очкарика», мыло, дрейф. Откат на motion_frame=9.
- ВЫВОД: гейт корректен, но whole-frame регенерация InfiniteTalk дрейфует на сложном/едущем видео. Это не лечится параметрами. → пивот, см. [[infinitetalk_pivot_latentsync]].
