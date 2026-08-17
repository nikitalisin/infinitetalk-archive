"""Трек цели по всему клипу: бокс лица покадрово + union за клип и по сегментам.
  python track_target.py <видео> <x,y цели в системе crop> <crop_w> <crop_h> [сегмент]
Печатает бокс лица на ключевых кадрах, union за весь клип (для ОДНОЙ статичной маски)
и union по сегментам. Рисует превью с union-боксом.
"""
import sys, os
os.environ["YOLO_VERBOSE"] = "false"
import cv2
import numpy as np
from ultralytics import YOLO

sys.path.insert(0, "/home/nikitalisin/Downloads/keyframe_mask")
from auto_boxes import face_from_kpts

vid = sys.argv[1]
tx, ty = (float(v) for v in sys.argv[2].split(","))
MW = int(sys.argv[3]); MH = int(sys.argv[4])
SEG = int(sys.argv[5]) if len(sys.argv) > 5 else 75

cap = cv2.VideoCapture(vid)
W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fps = cap.get(cv2.CAP_PROP_FPS)
s = max(MW / W, MH / H)
ox, oy = (round(W * s) - MW) / 2, (round(H * s) - MH) / 2
print(f"{W}x{H}, {total} кадров, {fps:.2f} fps -> система {MW}x{MH} (x{s:.4f}, срез {ox:.0f},{oy:.0f})")


def to_crop(b):
    return (b[0] * s - ox, b[1] * s - oy, b[2] * s - ox, b[3] * s - oy)


def from_crop(p):
    return ((p[0] + ox) / s, (p[1] + oy) / s)


model = YOLO("yolov8n-pose.pt")
target_id, faces, first = None, {}, None
i = 0
while True:
    ok, fr = cap.read()
    if not ok:
        break
    if first is None:
        first = fr.copy()
    r = model.track(fr, classes=[0], conf=0.25, persist=True, tracker="bytetrack.yaml",
                    verbose=False, device="cpu")[0]
    if r.boxes.id is not None and r.keypoints is not None:
        ids = r.boxes.id.cpu().numpy().astype(int)
        kps = r.keypoints.data.cpu().numpy()
        fbs = {}
        for k, tid in enumerate(ids):
            fb = face_from_kpts(kps[k], 0.95, W, H)
            if fb:
                fbs[tid] = fb
        if target_id is None and fbs:
            px, py = from_crop((tx, ty))
            target_id = min(fbs, key=lambda t: (((fbs[t][0]+fbs[t][2])/2 - px) ** 2
                                                + ((fbs[t][1]+fbs[t][3])/2 - py) ** 2) ** 0.5)
            print(f"цель: track id={target_id} (ближайший к точке {tx:.0f},{ty:.0f})")
        if target_id in fbs:
            faces[i] = to_crop(fbs[target_id])
    i += 1
cap.release()

n = i
print(f"лицо найдено на {len(faces)} кадрах из {n}" +
      ("" if len(faces) == n else f"  (пропуски: {sorted(set(range(n)) - set(faces))[:12]}...)"))


def union(idxs):
    bs = [faces[j] for j in idxs if j in faces]
    if not bs:
        return None
    return (min(b[0] for b in bs), min(b[1] for b in bs),
            max(b[2] for b in bs), max(b[3] for b in bs))


def show(tag, b):
    if b is None:
        print(f"{tag}: лицо не найдено")
        return
    x1, y1, x2, y2 = (int(round(v)) for v in b)
    cov = 100.0 * (x2-x1) * (y2-y1) / (MW * MH)
    print(f"{tag}: xyxy {x1},{y1},{x2},{y2}   центр {(x1+x2)//2},{(y1+y2)//2}"
          f"   размер {x2-x1}x{y2-y1}   ({cov:.1f}% кадра)")


print("\n--- на ключевых кадрах ---")
for j in range(0, n, 25):
    if j in faces:
        show(f"кадр {j:4d}", faces[j])

print(f"\n--- union по сегментам {SEG} кадров ---")
for s0 in range(0, n, SEG):
    show(f"сегмент {s0}-{min(s0+SEG, n)-1}", union(range(s0, min(s0 + SEG, n))))

print("\n--- UNION ЗА ВЕСЬ КЛИП (одна статичная маска на single-window) ---")
U = union(range(n))
show("ВЕСЬ КЛИП", U)
if U:
    x1, y1, x2, y2 = (int(round(v)) for v in U)
    print(f"\n>>> CreateShapeMask:  location_x={(x1+x2)//2}  location_y={(y1+y2)//2}"
          f"  shape_width={x2-x1}  shape_height={y2-y1}"
          f"  frame_width={MW}  frame_height={MH}  shape=square")
    k0 = faces[min(faces)]
    print(f"    (бокс кадра 0 был {int(k0[2]-k0[0])}x{int(k0[3]-k0[1])} — "
          f"union шире на {x2-x1-int(k0[2]-k0[0])} px, выше на {y2-y1-int(k0[3]-k0[1])} px)")
    crop = cv2.resize(first, (round(W*s), round(H*s)), interpolation=cv2.INTER_LANCZOS4)[
        int(oy):int(oy)+MH, int(ox):int(ox)+MW].copy()
    cv2.rectangle(crop, (x1, y1), (x2, y2), (0, 0, 255), 2)
    b0 = [int(round(v)) for v in faces[min(faces)]]
    cv2.rectangle(crop, (b0[0], b0[1]), (b0[2], b0[3]), (0, 255, 255), 1)
    cv2.putText(crop, "union", (x1+4, max(16, y1-6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
    out = f"/mnt/c/Users/NikitaLisin/Downloads/TARGET_union_{MW}x{MH}.png"
    cv2.imwrite(out, crop)
    print(f"\nпревью (красный=union за клип, жёлтый=кадр 0) -> {out}")
