#!/usr/bin/env python3
"""Зум-сетки 2x2 для выбора start_step глазами.

Полнокадровая CMP_startstep_grid мелковата: в четверти 832x480 ни артикуляцию,
ни сопутствующую перерисовку не разглядеть. Здесь тот же набор вариантов, но
вырезкой по боксам масок и с увеличением:

  ZOOM_target   - лицо цели: смотреть АРТИКУЛЯЦИЮ (рот попадает в звук?)
  ZOOM_neighbor - соседка слева: смотреть COLLATERAL (её не должно шевелить)

Исходник режется той же геометрией, что внутри воркфлоу (см. make_grid.py).
"""
import subprocess

FF = ("/home/nikitalisin/.cache/uv/archive-v0/Buz51dcwr96C4wTxXXegn/"
      "imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2")
OUTDIR = "/home/nikitalisin/comfyui/ComfyUI/output"
SRC = "/home/nikitalisin/comfyui/ComfyUI/input/7669000-uhd_3840_2160_25fps.mp4"
AUDIO = f"{OUTDIR}/pickface_7669_obj2_00001-audio.mp4"
N = 233
ZOOM = 3

CELLS = [
    ("ORIGINAL",     None),
    ("start_step 3", f"{OUTDIR}/pickface_7669_obj2_00001.mp4"),
    ("start_step 4", f"{OUTDIR}/AB_ss4_00001.mp4"),
    ("start_step 5", f"{OUTDIR}/AB_ss5_00001.mp4"),
]

# боксы замерены по объединению масок (mask_*.png), с запасом вокруг
VIEWS = {
    "target":   dict(x=352, y=96,  w=224, h=144,
                     dst="/home/nikitalisin/Downloads/ZOOM_target.mp4"),
    "neighbor": dict(x=160, y=112, w=240, h=144,
                     dst="/home/nikitalisin/Downloads/ZOOM_neighbor.mp4"),
}


def build(view):
    x, y, w, h = view["x"], view["y"], view["w"], view["h"]
    sub = f"crop={w}:{h}:{x}:{y},scale={w * ZOOM}:{h * ZOOM}:flags=neighbor"

    inputs = ["-i", AUDIO, "-i", SRC]
    fc = [f"[1:v]crop=3744:2160:48:0,scale=832:480,{sub},"
          f"select=lt(n\\,{N}),setpts=PTS-STARTPTS[c0]"]
    idx = 2
    for i, (_, path) in enumerate(CELLS[1:], start=1):
        inputs += ["-i", path]
        fc.append(f"[{idx}:v]{sub},setpts=PTS-STARTPTS[c{i}]")
        idx += 1

    fc += ["[c0][c1]hstack=inputs=2[top]",
           "[c2][c3]hstack=inputs=2[bot]",
           "[top][bot]vstack=inputs=2[v]"]

    subprocess.run([FF, "-y", "-v", "error", *inputs,
                    "-filter_complex", ";".join(fc),
                    "-map", "[v]", "-map", "0:a",
                    "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                    view["dst"]], check=True)
    print("written", view["dst"])


for name, v in VIEWS.items():
    build(v)
print("порядок ячеек: " + ", ".join(n for n, _ in CELLS)
      + " (слева-сверху, затем нижний ряд)")
