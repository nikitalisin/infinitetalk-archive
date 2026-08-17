"""Тесты обвязки ноды: поиск класса ЧЕРЕЗ МОДЕЛЬ, идемпотентность, независимость от
сигнатуры, гейтинг, отказы. Реальный multitalk.py в отрыве от ComfyUI не импортируется
(циклический импорт), поэтому строим модель-двойник той же формы.
"""
import importlib.util, sys
import torch
import torch.nn as nn

PACK = "/home/nikitalisin/comfyui/ComfyUI/custom_nodes/ComfyUI-WanAudioTokenGate/nodes.py"
N_t, N_h, N_w = 4, 30, 52
S = N_h * N_w


def load_pack():
    sys.modules.pop("gate_nodes", None)
    spec = importlib.util.spec_from_file_location("gate_nodes", PACK)
    gn = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gn)
    return gn


def make_model(sig="real"):
    """sig=real  -> как в multitalk.py:308-315
       sig=extra -> апстрим добавил параметр (нода должна пережить)
       sig=noshape -> нет 'shape' (нода должна отказаться)"""
    class Attn(nn.Module):
        if sig == "real":
            def forward(self, x, encoder_hidden_states, shape=None, x_ref_attn_map=None, human_num=None):
                return torch.ones(1, N_t * S, 8)
        elif sig == "extra":
            def forward(self, x, encoder_hidden_states, new_arg=None, shape=None,
                        x_ref_attn_map=None, human_num=None, another=None):
                return torch.ones(1, N_t * S, 8)
        else:
            def forward(self, x, encoder_hidden_states, grid=None):
                return torch.ones(1, N_t * S, 8)

    class Block(nn.Module):
        def __init__(self):
            super().__init__()
            self.audio_cross_attn = Attn()

    class Transformer(nn.Module):
        def __init__(self):
            super().__init__()
            self.blocks = nn.ModuleList([Block() for _ in range(3)])

    class Patcher:                      # как WANVIDEOMODEL: объект с .model.diffusion_model
        class _M:
            pass
        def __init__(self):
            self.model = Patcher._M()
            self.model.diffusion_model = Transformer()

    return Patcher(), Attn


mask = torch.zeros(1, 480, 832)
mask[0, 150:330, 300:500] = 1.0                     # 9.0% кадра

# --- 1. обычный случай: класс найден через модель
gn = load_pack()
model, Attn = make_model("real")
node = gn.WanVideoAudioTokenGate()
node.apply(model, mask, True, 1.0, 0.5)
print("1) класс найден через модель:", gn._find_audio_attn_class(model).__name__)
assert hasattr(Attn, gn._MARKER)

inst = model.model.diffusion_model.blocks[0].audio_cross_attn
out = inst(None, None, shape=(N_t, N_h, N_w))
frac = (out != 0).float().mean().item() * 100
print(f"   гейт включён -> ненулевых {frac:.1f}% (маска 9.0%)")
assert 5 < frac < 14

node.apply(model, mask, False, 1.0, 0.5)            # enabled=False
out = inst(None, None, shape=(N_t, N_h, N_w))
print("   enabled=False -> сумма", out.sum().item(), f"(ожидаем {N_t*S*8})")
assert out.sum().item() == N_t * S * 8

# --- 2. идемпотентность: повторный apply не должен обернуть второй раз
node.apply(model, mask, True, 0.5, 0.5)
node.apply(model, mask, True, 0.5, 0.5)
node.apply(model, mask, True, 0.5, 0.5)
out = inst(None, None, shape=(N_t, N_h, N_w))
outside = out[out < 1.0].mean().item()
print(f"2) тройной apply, strength=0.5 -> вне маски {outside:.3f} (ожидаем 0.500, "
      f"при двойном патче было бы 0.250)")
assert abs(outside - 0.5) < 1e-5

# --- 3. позиционная передача shape
gn.CTX["strength"] = 1.0
out = inst(None, None, (N_t, N_h, N_w))
print(f"3) shape позиционно -> ненулевых {(out != 0).float().mean().item()*100:.1f}%")
assert (out != 0).float().mean().item() < 0.14

# --- 4. апстрим добавил параметры — нода должна выжить
gn = load_pack()
model2, Attn2 = make_model("extra")
gn.WanVideoAudioTokenGate().apply(model2, mask, True, 1.0, 0.5)
inst2 = model2.model.diffusion_model.blocks[0].audio_cross_attn
out = inst2(None, None, shape=(N_t, N_h, N_w))
print(f"4) сигнатура с новыми параметрами -> ненулевых "
      f"{(out != 0).float().mean().item()*100:.1f}% (гейт работает)")
assert (out != 0).float().mean().item() < 0.14

# --- 5. нет 'shape' -> внятный отказ
gn = load_pack()
model3, _ = make_model("noshape")
try:
    gn.WanVideoAudioTokenGate().apply(model3, mask, True, 1.0, 0.5)
    raise AssertionError("должен был отказаться")
except RuntimeError as e:
    print("5) нет 'shape' -> отказ:", str(e)[:95])

# --- 6. модель без audio_cross_attn -> внятный отказ
gn = load_pack()


class Empty:
    def __init__(self):
        self.model = nn.Linear(2, 2)


try:
    gn.WanVideoAudioTokenGate().apply(Empty(), mask, True, 1.0, 0.5)
    raise AssertionError("должен был отказаться")
except RuntimeError as e:
    print("6) не мультиток-модель -> отказ:", str(e)[:95])

print("\nВСЁ ОК")
