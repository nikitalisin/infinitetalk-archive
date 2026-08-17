#!/usr/bin/env python3
"""
Пикер цели в один клик: находит всех людей на кадре и печёт их прямо в HTML.

  ~/kf_venv/bin/python pick_target.py --video clip.mp4

Открой получившийся picker_<имя>.html в браузере, кликни на нужного человека —
страница отдаст готовую команду с --target-point.

Точку, а не ByteTrack-id, потому что id живёт только внутри одного прогона
трекера, а координата в кадре не зависит ни от conf, ни от версии весов.
"""
import argparse, base64, json, os, sys
import cv2
try:
    from ultralytics import YOLO
except ImportError:
    sys.exit("Нужен ultralytics:  ~/kf_venv/bin/pip install ultralytics opencv-python")

HTML = """<meta charset="utf-8">
<title>Кого анимируем — %(title)s</title>
<style>
  body{font-family:system-ui,Arial;margin:16px;background:#111;color:#eee}
  #wrap{position:relative;display:inline-block;border:1px solid #444;line-height:0}
  img{display:block;max-width:100%%}
  .box{position:absolute;border:3px solid #0f0;background:rgba(0,255,0,.10);cursor:pointer}
  .box:hover{background:rgba(0,255,0,.30)}
  .box.sel{border-color:#ff0;background:rgba(255,255,0,.30)}
  .num{position:absolute;top:0;left:0;transform:translate(-2px,-100%%);
       background:#0f0;color:#000;font:bold 15px/1 system-ui;padding:3px 7px}
  .box.sel .num{background:#ff0}
  #cmd{white-space:pre-wrap;word-break:break-all;background:#000;padding:12px;
       border:1px solid #333;min-height:3em;font-family:ui-monospace,Consolas,monospace;font-size:13px}
  .hint{color:#888;font-size:13px}
  button{padding:6px 12px;margin:8px 8px 0 0;cursor:pointer}
</style>

<h3>Кликни того, кто говорит — %(title)s</h3>
<p class="hint">Кадр %(frame)d, %(W)dx%(H)d. Найдено людей: %(n)d.
Боксы — по всему телу (модель обучена прямоугольником, не силуэтом).
Если нужного нет — открой box_picker.html и обведи руками.</p>

<div id="wrap"><img id="im" src="data:image/jpeg;base64,%(jpg)s"></div>

<div><button id="copy">Копировать команду</button>
<span class="hint">потом вставь в терминал WSL</span></div>
<div id="cmd">— выбери человека —</div>

<script>
const BOXES = %(boxes)s, VIDEO = %(video)s, W = %(W)d, H = %(H)d, INTERVAL = %(interval)d;
const wrap = document.getElementById('wrap'), im = document.getElementById('im'),
      cmdEl = document.getElementById('cmd');
let cmd = '';

function draw(){
  wrap.querySelectorAll('.box').forEach(e => e.remove());
  const k = im.clientWidth / W;                 // экранный масштаб, клики считаем в пикселях оригинала
  BOXES.forEach((b, i) => {
    const d = document.createElement('div');
    d.className = 'box';
    d.style.left = (b[0]*k)+'px';  d.style.top = (b[1]*k)+'px';
    d.style.width = ((b[2]-b[0])*k)+'px'; d.style.height = ((b[3]-b[1])*k)+'px';
    d.innerHTML = '<span class="num">' + (i+1) + '</span>';
    d.onclick = () => {
      wrap.querySelectorAll('.box').forEach(e => e.classList.remove('sel'));
      d.classList.add('sel');
      const cx = Math.round((b[0]+b[2])/2), cy = Math.round((b[1]+b[3])/2);
      cmd = '~/kf_venv/bin/python auto_boxes.py --video ' + VIDEO +
            ' --target-point ' + cx + ',' + cy +
            ' --interval ' + INTERVAL + ' --out ./mask_seq --preview';
      cmdEl.textContent = 'Человек №' + (i+1) + ', точка ' + cx + ',' + cy + '\\n\\n' + cmd;
    };
    wrap.appendChild(d);
  });
}
im.complete ? draw() : im.onload = draw;
addEventListener('resize', draw);
document.getElementById('copy').onclick = () => { if(cmd) navigator.clipboard.writeText(cmd); };
</script>
"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--frame", type=int, default=0, help="на каком кадре выбирать")
    ap.add_argument("--model", default="yolov8n.pt")
    ap.add_argument("--conf", type=float, default=0.35)
    ap.add_argument("--interval", type=int, default=75, help="кадров между опорными (3с*25fps=75)")
    ap.add_argument("--out", help="куда положить html (по умолчанию рядом со скриптом)")
    args = ap.parse_args()

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened(): sys.exit(f"не открыл видео: {args.video}")
    if args.frame: cap.set(cv2.CAP_PROP_POS_FRAMES, args.frame)
    ok, frame = cap.read(); cap.release()
    if not ok: sys.exit(f"не прочитал кадр {args.frame}")
    H, W = frame.shape[:2]

    r = YOLO(args.model)(frame, classes=[0], conf=args.conf, verbose=False)[0]
    boxes = [list(map(int, b)) for b in r.boxes.xyxy.cpu().numpy()]
    boxes.sort(key=lambda b: b[0])              # слева направо — как глаз читает кадр
    if not boxes: sys.exit("людей не нашёл: понизь --conf или обведи руками в box_picker.html")

    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if not ok: sys.exit("не сжал кадр в jpg")

    name = os.path.splitext(os.path.basename(args.video))[0]
    out = args.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), f"picker_{name}.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(HTML % dict(title=name, frame=args.frame, W=W, H=H, n=len(boxes),
                            jpg=base64.b64encode(buf).decode(),
                            boxes=json.dumps(boxes),
                            video=json.dumps(os.path.abspath(args.video)),
                            interval=args.interval))
    for i, b in enumerate(boxes, 1):
        print(f"  №{i}: box {tuple(b)}  центр {((b[0]+b[2])//2, (b[1]+b[3])//2)}")
    print(f"\nНайдено {len(boxes)}. Открой: {out}")

if __name__ == "__main__":
    main()
