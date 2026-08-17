#!/usr/bin/env python3
"""Счётчик окон гейта: старая логика против новой, без GPU.

Враппер зовёт forward с current_step = i внутри окна (multitalk_loop.py:508),
при cfg>1 — дважды на шаг (cond + uncond). Гоняем последовательность вызовов
для трёх конфигураций и смотрим, какой номер окна получится.
"""

def counter(calls, use_new):
    """calls: список (current_step, is_uncond). Возвращает номер окна на каждом вызове."""
    window_idx, last_step = 0, None
    out = []
    for step, uncond in calls:
        if use_new:
            if not uncond:
                if last_step is not None and step <= last_step:
                    window_idx += 1
                last_step = step
        else:
            if last_step is not None and step < last_step:
                window_idx += 1
            last_step = step
        out.append(window_idx)
    return out

def make(n_windows, steps_per_window, cfg_passes):
    calls = []
    for _ in range(n_windows):
        for i in range(steps_per_window):
            for p in range(cfg_passes):
                calls.append((i, p == 1))   # второй проход = uncond
    return calls

CONFIGS = [
    ("боевой: steps=4 start_step=3 -> 1 шаг/окно, cfg=1.0", 1, 1),
    ("многошаговый: 4 шага/окно, cfg=1.0",                  4, 1),
    ("многошаговый с CFG: 4 шага/окно, cfg>1",              4, 2),
]
N = 3

fail = 0
for label, spw, cfgp in CONFIGS:
    calls = make(N, spw, cfgp)
    per_window = spw * cfgp
    want = [k // per_window for k in range(len(calls))]
    old = counter(calls, use_new=False)
    new = counter(calls, use_new=True)
    print(f"\n=== {label}")
    print(f"    вызовов {len(calls)}, ожидаем окна {want[0]}..{want[-1]}")
    print(f"    старое: окна на последнем вызове = {old[-1]}, уникальные {sorted(set(old))}"
          f"  {'OK' if old == want else 'НЕВЕРНО'}")
    print(f"    новое : окна на последнем вызове = {new[-1]}, уникальные {sorted(set(new))}"
          f"  {'OK' if new == want else 'НЕВЕРНО'}")
    if new != want:
        fail += 1

print("\nИТОГ:", "новая логика верна во всех конфигурациях" if not fail
      else f"новая логика ошиблась в {fail} конфигурациях")
