"""Проверка утверждения «nearest+>0 раздувает маску» — на резкой и на мягкой маске."""
import torch
import torch.nn.functional as F

H, W, N_h, N_w = 480, 832, 30, 52


def tokens(m, mode, rule):
    t = F.interpolate(m.unsqueeze(0).unsqueeze(0), size=(N_h, N_w), mode=mode).squeeze()
    return (t > 0).sum().item() if rule == ">0" else (t >= 0.5).sum().item()


def blur(m, k):
    ker = torch.ones(1, 1, k, k) / (k * k)
    return F.conv2d(m.unsqueeze(0).unsqueeze(0), ker, padding=k // 2).squeeze()


sharp = torch.zeros(H, W)
sharp[150:330, 300:500] = 1.0                     # резкий прямоугольник (CreateShapeMask)

print(f"{'маска':22s} {'nearest+>0':>12s} {'area+>=0.5':>12s} {'разница':>9s}")
for name, m in [
    ("резкая (shape-нода)", sharp),
    ("размытая k=9", blur(sharp, 9)),
    ("размытая k=33", blur(sharp, 33)),
    ("размытая k=65", blur(sharp, 65)),
]:
    a, b = tokens(m, "nearest", ">0"), tokens(m, "area", ">=0.5")
    print(f"{name:22s} {a:12d} {b:12d} {a-b:+9d}")

# реальная маска из трекера (мягких краёв нет, но форма не прямоугольная)
import glob, numpy as np
from PIL import Image
fs = sorted(glob.glob("/home/nikitalisin/comfyui/ComfyUI/input/masks_black_eminem/mask_*.png"))
if fs:
    real = torch.from_numpy(np.array(Image.open(fs[0]).convert("L"), dtype=np.float32) / 255.0)
    Hs, Ws = real.shape
    nh, nw = Hs // 16, Ws // 16
    t1 = F.interpolate(real[None, None], size=(nh, nw), mode="nearest").squeeze()
    t2 = F.interpolate(real[None, None], size=(nh, nw), mode="area").squeeze()
    print(f"\nреальная маска auto_boxes ({Ws}x{Hs} -> {nw}x{nh}): "
          f"nearest+>0 {(t1>0).sum().item()}, area+>=0.5 {(t2>=0.5).sum().item()}")
