"""Координаты лиц/тел на кадре видео — в оригинале И в системе генерации (crop_w x crop_h).

  python coords.py "<путь к видео>" [кадр] [crop_w] [crop_h]

Печатает по каждому человеку бокс тела и бокс лица (по ключевым точкам позы),
центр и размеры — сразу в формате виджетов CreateShapeMask.
Дубли детекта (один человек двумя боксами) склеиваются по IoU.
Пишет два превью в Downloads: в оригинале и в геометрии генерации.
"""
import sys, os
os.environ["YOLO_VERBOSE"] = "false"
import cv2
import numpy as np
from ultralytics import YOLO

sys.path.insert(0, "/home/nikitalisin/Downloads/keyframe_mask")
from auto_boxes import face_from_kpts

vid = sys.argv[1]
fidx = int(sys.argv[2]) if len(sys.argv) > 2 else 0
MW = int(sys.argv[3]) if len(sys.argv) > 3 else 832
MH = int(sys.argv[4]) if len(sys.argv) > 4 else 480

cap = cv2.VideoCapture(vid)
W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
fps = cap.get(cv2.CAP_PROP_FPS)
cap.set(cv2.CAP_PROP_POS_FRAMES, fidx)
ok, frame = cap.read()
cap.release()
if not ok:
    sys.exit(f"не читается кадр {fidx}")

s = max(MW / W, MH / H)
sw, sh = round(W * s), round(H * s)
ox, oy = (sw - MW) / 2, (sh - MH) / 2
print(f"видео: {W}x{H} (вертикальное)" if H > W else f"видео: {W}x{H}", end="")
print(f", {total} кадров, {fps:.2f} fps, {total/fps:.1f} с")
print(f"геометрия: {W}x{H} -> resize x{s:.4f} = {sw}x{sh} -> center-crop {MW}x{MH}"
      f" (срезается {ox:.0f} px по бокам, {oy:.0f} px сверху/снизу)")
if abs(W / H - MW / MH) < 0.005:
    print("           пропорции СОВПАДАЮТ — ничего не режется, чистый ресайз")
print(f"кадр {fidx}\n")


def to_crop(b):
    return (int(round(b[0] * s - ox)), int(round(b[1] * s - oy)),
            int(round(b[2] * s - ox)), int(round(b[3] * s - oy)))


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    ua = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter
    return inter / ua if ua > 0 else 0.0


model = YOLO("yolov8n-pose.pt")
r = model(frame, classes=[0], conf=0.30, verbose=False, device="cpu")[0]
boxes = r.boxes.xyxy.cpu().numpy()
confs = r.boxes.conf.cpu().numpy()
kpts = r.keypoints.data.cpu().numpy() if r.keypoints is not None else None

# склейка дублей: один человек, два бокса (напр. по грудь и в полный рост)
keep = []
for i in np.argsort(-confs):
    if all(iou(boxes[i], boxes[j]) < 0.55 for j in keep):
        keep.append(i)
dropped = len(boxes) - len(keep)
keep = sorted(keep, key=lambda i: boxes[i][0])          # слева направо

vis = frame.copy()
crop = cv2.resize(frame, (sw, sh), interpolation=cv2.INTER_LANCZOS4)[
    int(oy):int(oy) + MH, int(ox):int(ox) + MW].copy()

print(f"найдено людей: {len(keep)}" + (f" (склеено дублей: {dropped})" if dropped else "")
      + "  — нумерация слева направо\n")
for n, i in enumerate(keep, 1):
    b = boxes[i]
    fb = face_from_kpts(kpts[i], 0.95, W, H) if kpts is not None else None
    print(f"#{n}  conf={confs[i]:.2f}")
    cb = to_crop(b)
    print(f"    тело   оригинал {int(b[0])},{int(b[1])},{int(b[2])},{int(b[3])}"
          f"   |  {MW}x{MH}: xyxy {cb[0]},{cb[1]},{cb[2]},{cb[3]}"
          f"  центр {(cb[0]+cb[2])//2},{(cb[1]+cb[3])//2}  размер {cb[2]-cb[0]}x{cb[3]-cb[1]}")
    if fb:
        cf = to_crop(fb)
        cov = 100.0 * (cf[2]-cf[0]) * (cf[3]-cf[1]) / (MW * MH)
        print(f"    ЛИЦО   оригинал {fb[0]},{fb[1]},{fb[2]},{fb[3]}"
              f"   |  {MW}x{MH}: xyxy {cf[0]},{cf[1]},{cf[2]},{cf[3]}")
        print(f"           >>> CreateShapeMask:  location_x={(cf[0]+cf[2])//2}  location_y={(cf[1]+cf[3])//2}"
              f"  shape_width={cf[2]-cf[0]}  shape_height={cf[3]-cf[1]}   ({cov:.1f}% кадра)")
        cv2.rectangle(vis, (fb[0], fb[1]), (fb[2], fb[3]), (0, 0, 255), 4)
        cv2.rectangle(crop, (cf[0], cf[1]), (cf[2], cf[3]), (0, 0, 255), 2)
        cv2.putText(crop, f"#{n}", (cf[0] + 4, max(18, cf[1] - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    else:
        print("    ЛИЦО   не найдено (точки головы не видны)")
    cv2.rectangle(vis, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), (0, 255, 0), 3)
    cv2.rectangle(crop, (cb[0], cb[1]), (cb[2], cb[3]), (0, 255, 0), 1)
    cv2.putText(vis, f"#{n}", (int(b[0]) + 8, int(b[1]) + 60),
                cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 255, 255), 5)
    print()

D = "/mnt/c/Users/NikitaLisin/Downloads"
cv2.imwrite(f"{D}/COORDS_preview.png", vis)
cv2.imwrite(f"{D}/COORDS_preview_{MW}x{MH}.png", crop)
print(f"превью (зелёный=тело, красный=лицо):")
print(f"  оригинал  -> Downloads/COORDS_preview.png")
print(f"  {MW}x{MH}  -> Downloads/COORDS_preview_{MW}x{MH}.png   <- это и увидит движок")
