# -*- coding: utf-8 -*-
"""Собирает самодостаточный Colab .ipynb под НАШ ComfyUI+WanVideoWrapper рецепт
(single-window face-mask + start_step=2). Встраивает auto_boxes.py, submit_wf.py,
рабочий воркфлоу и локальный патч WanVideoWrapper — чтобы Colab воспроизвёл 1-в-1."""
import json, os
KF="/home/nikitalisin/Downloads/keyframe_mask"

def rd(p):
    return open(p, encoding="utf-8").read()

auto_boxes = rd(f"{KF}/auto_boxes.py")
submit_wf  = rd(f"{KF}/submit_wf.py")
workflow   = rd(f"{KF}/WF_black_eminem_ss2.json")
patch      = rd(f"{KF}/wanwrapper_patches.diff")

def md(*lines):  return {"cell_type":"markdown","metadata":{},"source":list(l+"\n" for l in lines)}
def code(s):     return {"cell_type":"code","metadata":{},"execution_count":None,"outputs":[],"source":[l+"\n" for l in s.rstrip("\n").split("\n")]}
def writefile(path, content):
    # ячейка %%writefile — пишет content дословно в path
    body = f"%%writefile {path}\n" + content
    return {"cell_type":"code","metadata":{},"execution_count":None,"outputs":[],"source":[l+"\n" for l in body.split("\n")]}

cells=[]
cells.append(md(
 "# InfiniteTalk (ComfyUI + WanVideoWrapper) — липсинк одного человека, без перерисовки, без шва",
 "",
 "Рабочий рецепт из локальной отладки: **video-to-video, single-window, face-маска (ByteTrack), sampler `denoise=1.0 / start_step=2`.**",
 "- Говорит только цель (маска по лицу, едет за головой).",
 "- Лицо не перерисовывается (start_step=2 держит 50% исходного латента).",
 "- Клип ≤245 кадров (~10с) = одно окно = **шва нет**.",
 "",
 "**Требования Colab:** GPU с **≥24 ГБ VRAM** (A100 40GB надёжнее; на fp8 + block_swap может влезть в L4 24GB). База в fp8 ≈ 16ГБ скачки. Ставь Runtime → A100/L4, High-RAM.",
))

cells.append(md("## 0. GPU"))
cells.append(code("!nvidia-smi"))

cells.append(md("## 1. ComfyUI + кастомные ноды",
 "Клоним ComfyUI, WanVideoWrapper (на тот же коммит, что локально), VideoHelperSuite, KJNodes."))
cells.append(code(r"""
%cd /content
![ -d ComfyUI ] || git clone https://github.com/comfyanonymous/ComfyUI.git
%cd /content/ComfyUI
!pip -q install -r requirements.txt

%cd /content/ComfyUI/custom_nodes
# WanVideoWrapper — пин на коммит, под который сделан наш патч
![ -d ComfyUI-WanVideoWrapper ] || git clone https://github.com/kijai/ComfyUI-WanVideoWrapper.git
%cd ComfyUI-WanVideoWrapper
!git checkout 86ad93d || echo "коммит недоступен — берём HEAD, патч может не лечь чисто"
!pip -q install -r requirements.txt || true
%cd /content/ComfyUI/custom_nodes
![ -d ComfyUI-VideoHelperSuite ] || git clone https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git
![ -d ComfyUI-KJNodes ] || git clone https://github.com/kijai/ComfyUI-KJNodes.git
!pip -q install -r ComfyUI-VideoHelperSuite/requirements.txt || true
!pip -q install -r ComfyUI-KJNodes/requirements.txt || true
!pip -q install ultralytics sageattention imageio-ffmpeg librosa || true
print("ноды установлены")
"""))

cells.append(md("## 2. Наш патч WanVideoWrapper",
 "Локальные правки (per-frame маска, token_gate, N-class, mask-tighten). Пишем diff и накладываем."))
cells.append(writefile("/content/wanwrapper_patches.diff", patch))
cells.append(code(r"""
%cd /content/ComfyUI/custom_nodes/ComfyUI-WanVideoWrapper
!git apply --whitespace=nowarn /content/wanwrapper_patches.diff && echo "ПАТЧ НАЛОЖЕН" || echo "патч не лёг — проверь коммит/конфликты"
"""))

cells.append(md("## 3. Модели",
 "Скачиваем в `ComfyUI/models/...`. База берётся в **fp8** (≈16ГБ) вместо fp16 (31ГБ).",
 "Источник — репозитории Kijai (`Kijai/WanVideo_comfy`). Если какой-то путь 404 — глянь репозиторий и поправь имя."))
cells.append(code(r"""
import os
from huggingface_hub import hf_hub_download
M="/content/ComfyUI/models"
os.makedirs(M+"/diffusion_models",exist_ok=True); os.makedirs(M+"/vae",exist_ok=True)
os.makedirs(M+"/text_encoders",exist_ok=True); os.makedirs(M+"/clip_vision",exist_ok=True); os.makedirs(M+"/loras",exist_ok=True)

# (repo_id, filename_в_репо, куда_класть)
REPO="Kijai/WanVideo_comfy"
jobs=[
 (REPO,"InfiniteTalk/Wan2_1-InfiniteTalk-Multi_fp8_e4m3fn_scaled_KJ.safetensors","diffusion_models"),
 (REPO,"Wan2_1_VAE_bf16.safetensors","vae"),
 (REPO,"Wan2_1-I2V-14B-480P_fp8_e4m3fn.safetensors","diffusion_models"),   # база fp8 (имя может отличаться — см. репо)
 (REPO,"umt5-xxl-enc-fp8_e4m3fn.safetensors","text_encoders"),
 (REPO,"MelBandRoformer_fp16.safetensors","diffusion_models"),
 ("Kijai/WanVideo_comfy_Lightx2v","Wan21_I2V_14B_lightx2v_cfg_step_distill_lora_rank64.safetensors","loras"),
 ("Comfy-Org/Wan_2.1_ComfyUI_repackaged","split_files/clip_vision/clip_vision_h.safetensors","clip_vision"),
]
for repo,fn,dst in jobs:
    try:
        out=os.path.join(M,dst,os.path.basename(fn))
        if os.path.exists(out): print("уже есть:",os.path.basename(fn)); continue
        p=hf_hub_download(repo_id=repo, filename=fn)
        os.symlink(p,out) if not os.path.exists(out) else None
        print("OK:",os.path.basename(fn))
    except Exception as e:
        print("!! не скачалось",fn,"->",repo,"|",str(e)[:160])
print("готово (wav2vec chinese-wav2vec2-base скачает сам узел при запуске)")
"""))

cells.append(md("## 4. Наши инструменты: маска, воркфлоу, сабмит"))
cells.append(writefile("/content/ComfyUI/auto_boxes.py", auto_boxes))
cells.append(writefile("/content/ComfyUI/submit_wf.py", submit_wf))
# воркфлоу — база fp8: заменим имя базовой модели node 374
wf=json.loads(workflow)
for n in wf["nodes"]:
    if n.get("type")=="WanVideoModelLoader":
        n["widgets_values"][0]="Wan2_1-I2V-14B-480P_fp8_e4m3fn.safetensors"  # синхронно с download выше
cells.append(writefile("/content/ComfyUI/WF_run.json", json.dumps(wf, ensure_ascii=False)))

cells.append(md("## 5. Запуск ComfyUI (фоном)"))
cells.append(code(r"""
import subprocess, time, urllib.request
%cd /content/ComfyUI
proc=subprocess.Popen(["python","main.py","--listen","127.0.0.1","--port","8188","--disable-auto-launch"],
                      stdout=open("/content/comfy.log","w"), stderr=subprocess.STDOUT)
for i in range(120):
    try:
        urllib.request.urlopen("http://127.0.0.1:8188/system_stats",timeout=3); print("ComfyUI поднят"); break
    except Exception: time.sleep(3)
else:
    print("не поднялся — смотри /content/comfy.log");
!tail -5 /content/comfy.log
"""))

cells.append(md("## 6. Загрузи видео и аудио",
 "Видео с говорящим (b-roll), аудио — голос под липсинк."))
cells.append(code(r"""
from google.colab import files
import shutil, os
os.makedirs("/content/ComfyUI/input",exist_ok=True)
print("Выбери ВИДЕО (mp4):"); up=files.upload()
vid=list(up)[0]; shutil.move(vid,"/content/ComfyUI/input/src.mp4")
print("Выбери АУДИО (mp3/wav):"); up=files.upload()
aud=list(up)[0]; shutil.move(aud,"/content/ComfyUI/input/snd.mp3")
print("готово: input/src.mp4 + input/snd.mp3")
"""))

cells.append(md("## 7. Выбор цели + маски",
 "Показываем кадр 0 с боксами людей. Впиши координаты клика (центр лица цели) в `TARGET`.",
 "Затем генерим per-frame face-маски (едут за головой)."))
cells.append(code(r"""
import cv2, matplotlib.pyplot as plt
from ultralytics import YOLO
cap=cv2.VideoCapture("/content/ComfyUI/input/src.mp4"); ok,fr=cap.read()
N=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); cap.release()
FRAMES=min(200,N)   # ≤245 = single-window = без шва
r=YOLO("yolov8n.pt")(fr,classes=[0],conf=0.35,verbose=False)[0]
img=fr.copy()
for b in r.boxes:
    x1,y1,x2,y2=[int(v) for v in b.xyxy[0]]
    cx,cy=(x1+x2)//2,(y1+y2)//2
    cv2.rectangle(img,(x1,y1),(x2,y2),(0,255,0),3); cv2.putText(img,f"{cx},{cy}",(x1,y1-8),0,1.2,(0,0,255),3)
plt.figure(figsize=(14,8)); plt.imshow(cv2.cvtColor(img,cv2.COLOR_BGR2RGB)); plt.title("Кто цель? Возьми его cx,cy"); plt.axis("off"); plt.show()
print("Всего кадров:",N," берём:",FRAMES)
"""))
cells.append(code(r"""
TARGET = "960,540"   # <-- ВПИШИ cx,cy цели с картинки выше
!cd /content/ComfyUI && python auto_boxes.py --video input/src.mp4 --target-point {TARGET} \
   --region face --shape rect --crop-w 832 --crop-h 480 --frames {FRAMES} --out input/masks_run
print("маски готовы: input/masks_run")
"""))

cells.append(md("## 8. Прогон",
 "Патчим воркфлоу под наши файлы (видео/аудио/маски/кадры) и сабмитим. start_step=2, окно 245."))
cells.append(code(r"""
import json, subprocess, time, urllib.request
wf=json.load(open("/content/ComfyUI/WF_run.json",encoding="utf-8"))
nd={n["id"]:n for n in wf["nodes"]}
nd[373]["widgets_values"]["video"]="src.mp4"; nd[373]["widgets_values"]["skip_first_frames"]=0
nd[377]["widgets_values"]["audio"]="snd.mp3"
nd[270]["widgets_values"]=[FRAMES]
nd[506]["widgets_values"]["directory"]="/content/ComfyUI/input/masks_run"
nd[506]["widgets_values"]["image_load_cap"]=FRAMES
nd[131]["widgets_values"]["filename_prefix"]="colab_out"
json.dump(wf,open("/content/ComfyUI/WF_run.json","w",encoding="utf-8"),ensure_ascii=False)
print(subprocess.run(["python","/content/ComfyUI/submit_wf.py","/content/ComfyUI/WF_run.json"],
                     capture_output=True,text=True,cwd="/content/ComfyUI").stdout)
# ждём файл
import glob,os
for i in range(240):
    g=glob.glob("/content/ComfyUI/output/colab_out*-audio.mp4")
    if g: print("ГОТОВО:",g[-1]); RESULT=g[-1]; break
    time.sleep(10)
else: print("не дождались — смотри /content/comfy.log"); RESULT=None
"""))

cells.append(md("## 9. Просмотр + скачать"))
cells.append(code(r"""
from IPython.display import Video, display
if RESULT:
    display(Video(RESULT, embed=True, width=640))
    from google.colab import files; files.download(RESULT)
"""))

nb={"cells":cells,
    "metadata":{"accelerator":"GPU","colab":{"provenance":[]},
                "kernelspec":{"name":"python3","display_name":"Python 3"},
                "language_info":{"name":"python"}},
    "nbformat":4,"nbformat_minor":0}
out="/mnt/c/Users/NikitaLisin/Downloads/InfiniteTalk_Comfy_Colab.ipynb"
json.dump(nb,open(out,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("СОБРАН:",out,"| ячеек:",len(cells))
