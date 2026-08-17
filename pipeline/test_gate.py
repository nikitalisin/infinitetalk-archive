"""Оффлайн-проверка математики гейта: сравниваем ноду с патчем в model.py.
Патч (model.py:1351-1361) на тех же входах должен дать тот же тензор.
"""
import sys, importlib.util
import torch
import torch.nn.functional as F

spec = importlib.util.spec_from_file_location(
    "gate_nodes",
    "/home/nikitalisin/comfyui/ComfyUI/custom_nodes/ComfyUI-WanAudioTokenGate/nodes.py")
gn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gn)

torch.manual_seed(0)
N_t, N_h, N_w = 13, 30, 52          # сетка токенов (832x480 -> латент 60x104 -> токены 30x52)
S = N_h * N_w
C = 16
H, W = 480, 832

# маска: прямоугольник как от CreateShapeMask, батч по кадрам
T = 52
mask = torch.zeros(T, H, W)
for t in range(T):
    x0 = 100 + t                     # едет вправо
    mask[t, 150:330, x0:x0 + 200] = 1.0

out = torch.randn(1, N_t * S, C)

# --- вариант НОДЫ
gn.CTX["gate"] = mask
gn.CTX["threshold"] = 0.5
gn.CTX["strength"] = 1.0
node_out = gn._apply_gate(out.clone(), mask, (N_t, N_h, N_w))

# --- вариант ПАТЧА (model.py:2982-2990 + 1351-1361), дословно
_c, _t = 1, T
_flat = mask.unsqueeze(0).to(torch.float32).reshape(_c * _t, 1, H, W)
_flat = F.interpolate(_flat, size=(N_h, N_w), mode='area')
_flat = (_flat >= 0.5).view(_c, _t, -1).to(torch.float32)
perframe = _flat                                    # [classes, T, S]
_m = perframe[0]
_T, _S = _m.shape[0], _m.shape[1]
patch_out = out.clone()
if _S > 0 and patch_out.shape[1] % _S == 0:
    _rep = patch_out.shape[1] // _S
    if _T != _rep:
        _idx = (torch.arange(_rep).float() * (_T / _rep)).long().clamp(max=_T - 1)
        _m = _m.index_select(0, _idx)
    _full = _m.reshape(-1).to(patch_out.dtype)
    patch_out = patch_out * _full.view(1, -1, 1)

same = torch.equal(node_out, patch_out)
diff = (node_out - patch_out).abs().max().item()
zeroed = 100.0 * (node_out == 0).float().mean().item()
print(f"токенов {N_t}x{S}, маска {T} кадров")
print(f"нода == патч : {same}   макс. расхождение {diff:.3e}")
print(f"занулено токенов: {zeroed:.1f}%   (внутри маски остаётся {100-zeroed:.1f}%)")

# --- проверка порога: area+0.5 против апстримного nearest+>0
up = F.interpolate(mask[:1].unsqueeze(1), size=(N_h, N_w), mode='nearest').squeeze(1)
up = (up > 0).float()
ours = F.interpolate(mask[:1].unsqueeze(1), size=(N_h, N_w), mode='area').squeeze(1)
ours = (ours >= 0.5).float()
print(f"\nтокенов включено: апстрим (nearest,>0) {int(up.sum())}, наш (area,>=0.5) {int(ours.sum())}"
      f"  -> апстрим шире на {int(up.sum() - ours.sum())} токенов")

# --- strength
gn.CTX["strength"] = 0.5
half = gn._apply_gate(out.clone(), mask, (N_t, N_h, N_w))
outside = (node_out == 0) & (out != 0)
print(f"strength=0.5: вне маски осталось {half[outside].abs().mean() / out[outside].abs().mean():.2f} "
      f"от исходного (ожидаем 0.50)")
