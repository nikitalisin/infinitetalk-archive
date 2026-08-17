#!/usr/bin/env python3
"""
АВТО (способ B, по Йонгу): детектор человека -> прямоугольник по телу
только на ОПОРНЫХ кадрах (каждые --interval), между ними интерполяция.
НЕ SAM-силуэт: YOLO даёт box по всему телу — как тренировали модель.

Требует: pip install ultralytics opencv-python pillow

Пример (5 сек, 25 fps, цель — кликнутая точка на первом кадре):
  python auto_boxes.py --video clip.mp4 --target-point 250,300 --out ./mask_seq

Выбор цели (обязателен один из):
  --target-point X,Y   ближайший человек к точке на ПЕРВОМ опорном кадре
  --target right|left|top|bottom|largest   правило
Дальше цель трекается между опорными кадрами по близости центра.
"""
import argparse, os, sys
import cv2
try:
    from ultralytics import YOLO
except ImportError:
    sys.exit("Нужен ultralytics:  pip install ultralytics opencv-python pillow")
from PIL import Image, ImageDraw, ImageFilter

def lerp(a, b, t): return a + (b - a) * t
def center(b): return ((b[0]+b[2])/2, (b[1]+b[3])/2)
def dist(p, q): return ((p[0]-q[0])**2 + (p[1]-q[1])**2) ** 0.5

def face_from_kpts(kp, scale, W, H):
    """Овал лица из ключевых точек позы: 0=нос,1-2=глаза,3-4=уши.
    Haar тут не годился — он только фас, а на живом плане люди смотрят вниз и вбок
    (на demo.mp4 не нашёл лицо на 400 кадрах из 435). Поза держит любой поворот.
    kp: (17,3) xy+conf для ОДНОГО человека. Точек не видно -> None."""
    head = [(x, y) for x, y, c in kp[:5] if c > 0.3]
    if not head: return None
    xs, ys = [p[0] for p in head], [p[1] for p in head]
    cx, cy = sum(xs)/len(xs), sum(ys)/len(ys)
    # размер головы от межушного/межглазного разлёта; одна точка -> от плеч
    spread = max(max(xs)-min(xs), max(ys)-min(ys))
    if spread < 1e-3:
        sh = [(x, y) for x, y, c in kp[5:7] if c > 0.3]
        spread = abs(sh[0][0]-sh[1][0]) * 0.45 if len(sh) == 2 else 40.0
    r = max(12.0, spread * scale)          # scale растит до челюсти и рта
    return (int(max(0,cx-r)), int(max(0,cy-r*1.15)), int(min(W,cx+r)), int(min(H,cy+r*1.15)))

def pick_first(boxes, args, W, H):
    if not boxes: return None
    if args.target_point:
        px, py = (float(v) for v in args.target_point.split(","))
        return min(boxes, key=lambda b: dist(center(b), (px, py)))
    rule = args.target or "largest"
    if rule == "largest": return max(boxes, key=lambda b:(b[2]-b[0])*(b[3]-b[1]))
    if rule == "left":    return min(boxes, key=lambda b: center(b)[0])
    if rule == "right":   return max(boxes, key=lambda b: center(b)[0])
    if rule == "top":     return min(boxes, key=lambda b: center(b)[1])
    if rule == "bottom":  return max(boxes, key=lambda b: center(b)[1])
    return max(boxes, key=lambda b:(b[2]-b[0])*(b[3]-b[1]))

def detect(model, frame, conf):
    r = model(frame, classes=[0], conf=conf, verbose=False)[0]  # class 0 = person
    return [tuple(map(int, b)) for b in r.boxes.xyxy.cpu().numpy()]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--interval", type=int, default=1,
                    help="кадров между опорными. 1 = бокс с каждого кадра, дрейфа нет и это "
                         "бесплатно (ByteTrack и так трекает всё). Тесная маска по лицу "
                         "интерполяции не прощает — на 75 овал сползает с рта на движении")
    ap.add_argument("--model", help="по умолчанию yolov8n.pt, а для --region face — yolov8n-pose.pt")
    ap.add_argument("--conf", type=float, default=0.35)
    ap.add_argument("--target-point", help="X,Y на первом опорном кадре")
    ap.add_argument("--target", help="right|left|top|bottom|largest")
    ap.add_argument("--pad", type=int, default=0, help="расширить box на N px со всех сторон")
    ap.add_argument("--feather", type=int, default=0, help="растушёвка краёв, px")
    ap.add_argument("--region", choices=["body","face","mouth"], default="face",
                    help="face = квадрат по голове; mouth = нижняя полоса головы (рот) — лицо НЕ "
                         "перерисовывается, но маска едет за головой; body = по всему телу")
    ap.add_argument("--mouth-frac", type=float, default=0.5,
                    help="region=mouth: доля высоты бокса головы снизу (0.5 = нос->подбородок)")
    ap.add_argument("--mouth-inset", type=float, default=0.12,
                    help="region=mouth: горизонтальный поджим с каждой стороны (доля ширины)")
    ap.add_argument("--shape", choices=["rect","ellipse"], default="rect",
                    help="форма маски: rect (проверено) или ellipse/овал")
    ap.add_argument("--face-scale", type=float, default=0.95,
                    help="во сколько раз растить голову от точек глаз/ушей (нужны челюсть и рот)")
    ap.add_argument("--out", default="./mask_seq")
    ap.add_argument("--preview", action="store_true", help="сохранить kf-превью с боксами")
    ap.add_argument("--crop-w", type=int, help="ширина геометрии воркфлоу (832) — маска в center-crop")
    ap.add_argument("--crop-h", type=int, help="высота геометрии воркфлоу (480)")
    ap.add_argument("--frames", type=int, help="обработать только первые N кадров")
    args = ap.parse_args()
    if not args.target_point and not args.target:
        sys.exit("Укажи цель: --target-point X,Y  или  --target right/left/...")

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened(): sys.exit(f"не открыл видео: {args.video}")
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    if args.frames: total = min(total, args.frames)
    print(f"видео: {W}x{H}, {total} кадров, {fps:.1f} fps")

    # Геометрия воркфлоу: он ресайзит по большей стороне и режет центр. Детектим на
    # ОРИГИНАЛЕ (больше контекста — точнее), а бокс пересчитываем в координаты crop.
    if args.crop_w and args.crop_h:
        MW, MH = args.crop_w, args.crop_h
        s = max(MW/W, MH/H)
        ox, oy = (round(W*s)-MW)/2, (round(H*s)-MH)/2
        print(f"геометрия: {W}x{H} -> resize x{s:.4f} -> center-crop {MW}x{MH} (срез {ox:.0f},{oy:.0f})")
    else:
        MW, MH, s, ox, oy = W, H, 1.0, 0, 0

    def to_crop(b):
        return (int(round(b[0]*s-ox)), int(round(b[1]*s-oy)),
                int(round(b[2]*s-ox)), int(round(b[3]*s-oy)))

    # опорные индексы: 0, interval, 2*interval, ... + последний
    kf_set = list(range(0, total, args.interval))
    if kf_set[-1] != total - 1: kf_set.append(total - 1)
    kf_set = set(kf_set)

    # для лица нужна поза (ключевые точки головы), для тела хватает детекта
    weights = args.model or ("yolov8n-pose.pt" if args.region in ("face","mouth") else "yolov8n.pt")
    model = YOLO(weights)
    os.makedirs(args.out, exist_ok=True)

    # ТРЕКИНГ по ID (ByteTrack): ведём личность каждый кадр, box берём на опорных.
    # Цель фиксируем один раз на первом кадре с детекцией, дальше держим её ID.
    target_id = None
    kfs = {}            # frame_idx -> box цели
    preview_frames = {} # frame_idx -> кадр для превью
    stream = model.track(source=args.video, stream=True, persist=True,
                         classes=[0], conf=args.conf, tracker="bytetrack.yaml", verbose=False)
    for fi, r in enumerate(stream):
        if fi >= total: break
        if r.boxes is None or r.boxes.id is None:
            continue
        ids = r.boxes.id.int().cpu().tolist()
        xyxy = r.boxes.xyxy.cpu().numpy()
        id2box = {i: tuple(map(int, b)) for i, b in zip(ids, xyxy)}
        id2kp = ({i: k for i, k in zip(ids, r.keypoints.data.cpu().numpy())}
                 if r.keypoints is not None else {})
        if target_id is None:                              # выбор цели на 1-м кадре
            chosen = pick_first(list(id2box.values()), args, W, H)
            target_id = next(i for i, b in id2box.items() if b == chosen)
            print(f"  цель зафиксирована на кадре {fi}, track id={target_id}")
        if fi in kf_set and target_id in id2box:
            b = id2box[target_id]
            if args.region in ("face","mouth"):
                fb = face_from_kpts(id2kp[target_id], args.face_scale, W, H) if target_id in id2kp else None
                if fb is None:
                    print(f"  ! кадр {fi}: голова не видна, беру верх тела")
                    fb = (b[0], b[1], b[2], b[1] + int((b[3]-b[1]) * 0.28))
                if args.region == "mouth":
                    # нижняя полоса бокса головы = зона рта; лицо/глаза/лоб вне маски -> не перерисовываются.
                    fx1, fy1, fx2, fy2 = fb
                    fw, fh = fx2 - fx1, fy2 - fy1
                    inx = int(round(fw * args.mouth_inset))
                    fb = (fx1 + inx, int(round(fy1 + fh * (1.0 - args.mouth_frac))), fx2 - inx, fy2)
                b = fb
            if args.pad:
                b = (max(0,b[0]-args.pad), max(0,b[1]-args.pad),
                     min(W,b[2]+args.pad), min(H,b[3]+args.pad))
            kfs[fi] = b
            print(f"  опорный кадр {fi}: box {b}")
            if args.preview:
                fr = r.orig_img.copy()
                if args.shape == "ellipse":
                    cv2.ellipse(fr, (((b[0]+b[2])//2, (b[1]+b[3])//2),
                                     (b[2]-b[0], b[3]-b[1]), 0), (0,255,0), 3)
                else:
                    cv2.rectangle(fr, (b[0],b[1]), (b[2],b[3]), (0,255,0), 3)
                cv2.imwrite(os.path.join(args.out, f"_preview_{fi:05d}.png"), fr)
    if not kfs: sys.exit("не набрал ни одного бокса (цель не найдена/потеряна)")
    kfs = sorted(kfs.items())

    def box_at(f):
        if f <= kfs[0][0]: return kfs[0][1]
        if f >= kfs[-1][0]: return kfs[-1][1]
        for (i0,b0),(i1,b1) in zip(kfs, kfs[1:]):
            if i0 <= f <= i1:
                t=(f-i0)/(i1-i0)
                return tuple(int(round(lerp(b0[j],b1[j],t))) for j in range(4))
        return kfs[-1][1]

    for f in range(total):
        x1,y1,x2,y2 = to_crop(box_at(f))
        img = Image.new("L",(MW,MH),0); d = ImageDraw.Draw(img)
        (d.ellipse if args.shape == "ellipse" else d.rectangle)([x1,y1,x2,y2], fill=255)
        if args.feather>0: img = img.filter(ImageFilter.GaussianBlur(args.feather))
        img.save(os.path.join(args.out, f"mask_{f:05d}.png"))

    print(f"OK: {total} масок ({args.region}/{args.shape}) -> {args.out}. Опорные: {[i for i,_ in kfs]}")

if __name__ == "__main__":
    main()
