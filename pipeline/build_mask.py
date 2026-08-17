#!/usr/bin/env python3
"""
Строит маску-последовательность из РУЧНЫХ опорных боксов (способ A, по Йонгу: box по всему телу).
Между опорными кадрами углы прямоугольника линейно интерполируются.

Пример (5 сек, 25 fps = 125 кадров, размер кадра 960x544):
  python build_mask.py \
     --frames 125 --size 960x544 \
     --kf 0:120,40,360,540 \
     --kf 75:150,50,400,544 \
     --kf 124:170,60,420,544 \
     --out ./mask_seq

Опорные кадры для 5с/25fps: 0, 75, 124 (нач. / 3с / конец).
Координаты боксов бери из box_picker.html (формат x1,y1,x2,y2).
"""
import argparse, os
try:
    from PIL import Image, ImageDraw
except ImportError:
    raise SystemExit("Нужен Pillow:  pip install pillow")

def parse_kf(items):
    kfs = []
    for it in items:
        idx, box = it.split(":")
        x1, y1, x2, y2 = (int(v) for v in box.split(","))
        kfs.append((int(idx), (x1, y1, x2, y2)))
    kfs.sort(key=lambda k: k[0])
    return kfs

def lerp(a, b, t):
    return a + (b - a) * t

def box_at(frame, kfs):
    # до первого / после последнего опорного — держим крайний бокс
    if frame <= kfs[0][0]:
        return kfs[0][1]
    if frame >= kfs[-1][0]:
        return kfs[-1][1]
    for (i0, b0), (i1, b1) in zip(kfs, kfs[1:]):
        if i0 <= frame <= i1:
            t = (frame - i0) / (i1 - i0)
            return tuple(int(round(lerp(b0[j], b1[j], t))) for j in range(4))
    return kfs[-1][1]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, required=True, help="всего кадров (5с*25fps=125)")
    ap.add_argument("--size", required=True, help="WxH кадра, напр. 960x544")
    ap.add_argument("--kf", action="append", required=True,
                    help="опорный кадр: index:x1,y1,x2,y2 (можно несколько --kf)")
    ap.add_argument("--out", default="./mask_seq", help="папка для PNG-последовательности")
    ap.add_argument("--feather", type=int, default=0, help="скругление/растушёвка краёв, px (0=резкий)")
    args = ap.parse_args()

    W, H = (int(v) for v in args.size.lower().split("x"))
    kfs = parse_kf(args.kf)
    os.makedirs(args.out, exist_ok=True)

    for f in range(args.frames):
        x1, y1, x2, y2 = box_at(f, kfs)
        img = Image.new("L", (W, H), 0)          # чёрный фон
        d = ImageDraw.Draw(img)
        d.rectangle([x1, y1, x2, y2], fill=255)  # белый box = говорящий
        if args.feather > 0:
            from PIL import ImageFilter
            img = img.filter(ImageFilter.GaussianBlur(args.feather))
        img.save(os.path.join(args.out, f"mask_{f:05d}.png"))

    print(f"OK: {args.frames} масок -> {args.out}  (size {W}x{H})")
    print("Опорные кадры:", ", ".join(f"{i}" for i, _ in kfs))

if __name__ == "__main__":
    main()
