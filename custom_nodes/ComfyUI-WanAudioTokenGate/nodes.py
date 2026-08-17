"""Audio token gate for MultiTalk / InfiniteTalk in ComfyUI-WanVideoWrapper.

Restricts the audio cross-attention to the target mask, so only the masked person
is driven by the voice. Upstream routes speakers by rotary-position buckets (soft,
appearance-based argmax) and never zeroes anything, which leaks onto neighbours who
stand close or look alike. With a single audio track upstream skips speaker routing
entirely (`human_num <= 1` fall-through), so the mask does nothing at all -- this
node is what makes one-voice targeting work.

Outside the mask the audio contribution is NOT hard-zeroed by default. The model was
trained with an audio condition on every token (non-speakers get a *silence* track in
multi-speaker training), so an exact zero puts those tokens out of distribution: the
background is left unanchored, every window lands it on a different sample, and the
window seam explodes (measured: boundary jump x12.80 with hard zero vs x4.08 without
the gate). Instead, non-target tokens attend to the wav2vec embedding of silence
(`encoded_silence.safetensors`, shipped with the wrapper -- the same file upstream
uses to pad audio). Target tokens hear the voice, everyone else "hears" silence,
exactly like multi-speaker training. Hard zero is kept as an opt-in `background`
mode for comparison.

Multi-window clips: the sampler window has no idea which slice of the clip it is
generating, so a per-frame mask sequence used to be stretched over every window and
drifted off the speaker after the first seam. The node now counts windows by watching
`current_step` reset on the model forward and slices the mask sequence per window
(`start = window_index * (frame_window_size - motion_frame)`), matching upstream's
`audio_start_idx` arithmetic. `motion_frame` must be set to the same value as in the
sampler for the alignment to hold.

Implemented as runtime wrappers around the audio cross-attention module and the model
forward, so no files of ComfyUI-WanVideoWrapper are modified. The classes to wrap are
taken from the loaded model itself rather than guessed by module name.
"""

import copy
import inspect
import logging
import os

import torch
import torch.nn.functional as F

log = logging.getLogger("WanAudioTokenGate")

# Read by the wrappers inside the model. The node sits in the model path, so it always
# executes before the sampler.
CTX = {
    "gate": None,            # pixel mask, [T,H,W] float32 cpu (T=1 -> static)
    "threshold": 0.5,
    "strength": 1.0,
    "background": "silence",  # "silence" | "zero"
    "motion_frame": 25,       # must match the sampler; only used on multi-window clips
    "silence_raw": None,      # [T, blocks, 768] wav2vec embedding of silence
    "audio_proj": None,       # the model's multitalk_audio_proj module
    "sil_cache": {},          # n_latent_frames -> [n, 32, 768] context tokens (cpu fp32)
    "window_idx": 0,
    "last_step": None,
    "window_logged": -1,
}

_ATTN_MARKER = "_wan_audio_token_gate_orig"
_MODEL_MARKER = "_wan_audio_token_gate_model_orig"


def _iter_modules(obj, depth=0):
    """Walk down to the transformer without assuming the wrapper's object layout."""
    if depth > 6 or obj is None:
        return
    if isinstance(obj, torch.nn.Module):
        yield obj
        return
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _iter_modules(v, depth + 1)
        return
    for attr in ("model", "diffusion_model", "patcher", "transformer"):
        if hasattr(obj, attr):
            yield from _iter_modules(getattr(obj, attr), depth + 1)


def _find_audio_attn_class(model):
    """Return the class of the audio cross-attention module this model actually uses."""
    for root in _iter_modules(model):
        for sub in root.modules():
            attn = getattr(sub, "audio_cross_attn", None)
            if isinstance(attn, torch.nn.Module):
                return type(attn)
    return None


def _find_transformer(model):
    """The module that owns multitalk_audio_proj -- the top-level WanModel."""
    for root in _iter_modules(model):
        for sub in root.modules():
            if getattr(sub, "multitalk_audio_proj", None) is not None:
                return sub
    return None


# ---------------------------------------------------------------------------
# Silence context tokens
# ---------------------------------------------------------------------------

def _silence_context_tokens(n_frames):
    """Context tokens the audio proj would emit for a window of pure silence.

    Reproduces the slicing in WanModel.forward (first frame + latter frames grouped
    by 4, seq_len window around each frame) on `encoded_silence`, then runs the
    model's own multitalk_audio_proj. Returns [n_frames, context_tokens, 768] fp32
    on cpu; cached per n_frames.
    """
    cached = CTX["sil_cache"].get(n_frames)
    if cached is not None:
        return cached

    raw = CTX["silence_raw"]
    proj = CTX["audio_proj"]
    if raw is None or proj is None:
        return None

    # fp8-quantized checkpoints keep the proj Linear weights in float8_e4m3fn; a matmul
    # against half inputs raises "self and mat2 must have the same dtype". The proj is
    # tiny and runs once per window length, so use a one-time fp32 copy instead.
    if any(p.dtype in (torch.float8_e4m3fn, torch.float8_e5m2) for p in proj.parameters()):
        proj32 = CTX.get("audio_proj_fp32")
        if proj32 is None:
            proj32 = copy.deepcopy(proj).to(torch.float32)
            CTX["audio_proj_fp32"] = proj32
        proj = proj32

    clip_len = 4 * (n_frames - 1) + 1
    reps = (clip_len + raw.shape[0] - 1) // raw.shape[0]
    track = raw.repeat(reps, 1, 1)[:clip_len + 2]

    # 5-frame window around each frame, clamped at the edges -- same as the sampler.
    offsets = torch.arange(5) - 2
    centers = torch.arange(clip_len).unsqueeze(1) + offsets.unsqueeze(0)
    centers = centers.clamp(0, track.shape[0] - 1)
    emb = track[centers].unsqueeze(0)                        # [1, clip_len, 5, blocks, C]

    p = next(proj.parameters())
    emb = emb.to(p.device, p.dtype)

    first = emb[:, :1]                                       # [1, 1, 5, blocks, C]
    latter = emb[:, 1:]                                      # [1, clip_len-1, 5, blocks, C]
    b, lt, w, s, c = latter.shape
    latter = latter.view(b, lt // 4, 4, w, s, c)             # groups of 4 pixel frames
    mid = proj.seq_len // 2
    lat_first = latter[:, :, :1, :mid + 1]
    lat_first = lat_first.reshape(b, lt // 4, -1, s, c)
    lat_last = latter[:, :, -1:, mid:]
    lat_last = lat_last.reshape(b, lt // 4, -1, s, c)
    lat_mid = latter[:, :, 1:-1, mid:mid + 1]
    lat_mid = lat_mid.reshape(b, lt // 4, -1, s, c)
    latter_s = torch.cat([lat_first, lat_mid, lat_last], dim=2)   # [1, n-1, seq_len_vf, blocks, C]

    with torch.no_grad():
        tokens = proj(first, latter_s)                       # [1, n_frames, 32, 768]
    tokens = tokens.squeeze(0).to("cpu", torch.float32)

    CTX["sil_cache"][n_frames] = tokens
    return tokens


# ---------------------------------------------------------------------------
# Gate weights
# ---------------------------------------------------------------------------

def _gate_weights(mask, shape, tokens):
    """Speech weight per token, [1, rep*S, 1] float32, or None if not applicable.

    shape: (N_t, N_h, N_w) token grid of the current window.
    """
    N_t, N_h, N_w = int(shape[0]), int(shape[1]), int(shape[2])
    S = N_h * N_w
    if S <= 0 or tokens % S:
        return None
    rep = tokens // S

    m = mask
    if m.dim() == 2:
        m = m.unsqueeze(0)
    elif m.dim() == 4:
        m = m.squeeze(1) if m.shape[1] == 1 else m.squeeze(-1)

    # Multi-window: the sampler advances (frame_window_size - motion_frame) source
    # frames per window; pick this window's slice of the mask sequence. A sequence
    # short enough for one window keeps the old stretch-to-fit behavior.
    frame_num = 4 * (rep - 1) + 1
    T_m = m.shape[0]
    if T_m > frame_num:
        start = CTX["window_idx"] * max(frame_num - int(CTX["motion_frame"]), 1)
        if start + frame_num > T_m and not CTX.get("short_warned"):
            CTX["short_warned"] = True
            log.warning("[WanAudioTokenGate] mask sequence is shorter than the clip: "
                        "window %d needs frames %d..%d but only %d masks were given. "
                        "The last mask frame is repeated, so the gated region stops "
                        "following the speaker. Build masks for the whole clip.",
                        CTX["window_idx"], start, start + frame_num - 1, T_m)
        start = min(start, T_m - 1)
        sl = m[start:start + frame_num]
        if sl.shape[0] < frame_num:
            sl = torch.cat([sl, sl[-1:].repeat(frame_num - sl.shape[0], 1, 1)], dim=0)
        m = sl
        if CTX["window_logged"] != CTX["window_idx"]:
            CTX["window_logged"] = CTX["window_idx"]
            log.info("[WanAudioTokenGate] window %d: mask frames %d..%d of %d",
                     CTX["window_idx"], start, start + frame_num - 1, T_m)

    # Pixel mask -> token grid, ~16x down. Area + coverage threshold rather than
    # upstream's nearest + >0. On hard-edged masks the two agree (measured: 143 vs 144
    # tokens on a rectangle), but nearest is point sampling and >0 accepts any nonzero
    # value, so a soft edge inflates it without bound: blur radius 33 -> 195 tokens,
    # radius 65 -> 255, while area+0.5 stays at ~140. Coverage is softness-invariant.
    t = F.interpolate(m.unsqueeze(1), size=(N_h, N_w), mode="area").squeeze(1)
    t = (t >= float(CTX["threshold"])).to(torch.float32).reshape(t.shape[0], S)

    if t.shape[0] != rep:
        # Resample the mask frames onto this window's latent frames.
        idx = (torch.arange(rep, dtype=torch.float32)
               * (t.shape[0] / rep)).long().clamp(max=t.shape[0] - 1)
        t = t.index_select(0, idx)

    strength = float(CTX["strength"])
    g = t * strength + (1.0 - strength)          # strength=1.0 -> pure split
    return g.reshape(1, rep * S, 1)


# ---------------------------------------------------------------------------
# Patches
# ---------------------------------------------------------------------------

def _extract_param(args, kwargs, params, name):
    if name in kwargs:
        return kwargs[name]
    if name in params:
        i = params.index(name) - 1             # minus self
        if 0 <= i < len(args):
            return args[i]
    return None


def _replace_param(args, kwargs, params, name, value):
    if name in kwargs:
        kwargs = dict(kwargs)
        kwargs[name] = value
        return args, kwargs
    i = params.index(name) - 1
    args = list(args)
    args[i] = value
    return tuple(args), kwargs


def _patch_attn(cls):
    """Wrap cls.forward. Signature-agnostic on purpose: upstream may add parameters,
    and a gate that silently stops applying is worse than one that errors."""
    if getattr(cls, _ATTN_MARKER, None) is not None:
        return True, "already patched"

    try:
        params = list(inspect.signature(cls.forward).parameters)
    except (TypeError, ValueError):
        params = []
    if "shape" not in params:
        return False, (f"{cls.__name__}.forward has no 'shape' parameter (got {params}); "
                       f"cannot locate the token grid. Refusing to patch.")
    if "encoder_hidden_states" not in params:
        return False, (f"{cls.__name__}.forward has no 'encoder_hidden_states' parameter "
                       f"(got {params}); cannot build the silence pass. Refusing to patch.")

    orig = cls.forward

    def forward(self, *args, **kwargs):
        out = orig(self, *args, **kwargs)
        gate = CTX.get("gate")
        if gate is None or not isinstance(out, torch.Tensor) or out.dim() != 3:
            return out
        shape = _extract_param(args, kwargs, params, "shape")
        if shape is None:
            return out
        try:
            g = _gate_weights(gate, shape, out.shape[1])
            if g is None:
                return out
            g = g.to(out.device, out.dtype)

            if CTX["background"] == "silence":
                ehs = _extract_param(args, kwargs, params, "encoder_hidden_states")
                if isinstance(ehs, torch.Tensor):
                    sil = _silence_context_tokens(ehs.shape[0] if ehs.dim() == 3
                                                  else ehs.shape[1])
                    if sil is not None:
                        sil = sil.to(ehs.device, ehs.dtype)
                        if ehs.dim() == 4:                     # [1, n, tok, C]
                            sil = sil.unsqueeze(0)
                        a2, k2 = _replace_param(args, kwargs, params,
                                                "encoder_hidden_states", sil)
                        out_sil = orig(self, *a2, **k2)
                        return out * g + out_sil * (1.0 - g)
            return out * g
        except Exception as exc:                                  # noqa: BLE001
            log.warning("[WanAudioTokenGate] gate not applied: %s", exc)
            return out

    forward.__name__ = "forward"
    cls.forward = forward
    setattr(cls, _ATTN_MARKER, orig)
    return True, f"{cls.__module__}.{cls.__name__}, params={params}"


def _patch_model_forward(transformer):
    """Count sampling windows: `current_step` restarts from its minimum each window.
    Needed to slice a per-frame mask sequence onto the right window of the clip."""
    cls = type(transformer)
    if getattr(cls, _MODEL_MARKER, None) is not None:
        return True

    try:
        params = list(inspect.signature(cls.forward).parameters)
    except (TypeError, ValueError):
        params = []
    if "current_step" not in params:
        log.warning("[WanAudioTokenGate] %s.forward has no 'current_step'; multi-window "
                    "mask sequences will be stretched over the whole clip instead of "
                    "sliced per window.", cls.__name__)
        return False

    orig = cls.forward

    def forward(self, *args, **kwargs):
        if CTX.get("gate") is not None:
            step = _extract_param(args, kwargs, params, "current_step")
            try:
                step = int(step) if step is not None else None
            except (TypeError, ValueError):
                step = None
            # Count conditional passes only: with cfg > 1 the sampler calls forward twice
            # per step with the SAME current_step, and those extra calls would be counted
            # as window boundaries below.
            uncond = _extract_param(args, kwargs, params, "is_uncond")
            if step is not None and not bool(uncond):
                last = CTX["last_step"]
                # Strictly `<`: current_step is the step index *within* the window
                # (`for i in range(len(timesteps)-1)`), so only a decrease starts a new
                # window. It must not be `<=`. The sampler calls forward more than once
                # per step (audio cfg pass) with the SAME current_step and is_uncond
                # False on every one of them, so `<=` counted each repeat as a window:
                # measured 14 "windows" on a 3-window clip, the mask sequence ran off its
                # end and the gate silenced everyone, target included.
                if os.environ.get("GATE_DEBUG"):
                    CTX["dbg"] = CTX.get("dbg", 0) + 1
                    if CTX["dbg"] <= 40:
                        log.info("[GATE_DEBUG] call %d: current_step=%s uncond=%s window_idx=%d",
                                 CTX["dbg"], step, uncond, CTX["window_idx"])
                if last is not None and step < last:
                    CTX["window_idx"] += 1
                    CTX["saw_step_rise"] = False
                elif last is not None and step > last:
                    CTX["saw_step_rise"] = True
                CTX["last_step"] = step
        return orig(self, *args, **kwargs)

    forward.__name__ = "forward"
    cls.forward = forward
    setattr(cls, _MODEL_MARKER, orig)
    return True


def _load_silence(attn_cls):
    """encoded_silence.safetensors ships with the wrapper, next to the multitalk code."""
    if CTX["silence_raw"] is not None:
        return True
    try:
        base = os.path.dirname(inspect.getfile(attn_cls))
        for cand in (os.path.join(base, "encoded_silence.safetensors"),
                     os.path.join(base, "..", "multitalk", "encoded_silence.safetensors")):
            if os.path.isfile(cand):
                from safetensors.torch import load_file
                CTX["silence_raw"] = load_file(cand)["audio_emb"].to(torch.float32)
                log.info("[WanAudioTokenGate] silence embedding: %s %s",
                         cand, tuple(CTX["silence_raw"].shape))
                return True
    except Exception as exc:                                      # noqa: BLE001
        log.warning("[WanAudioTokenGate] failed to load encoded_silence: %s", exc)
    return False


class WanVideoAudioTokenGate:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": ("WANVIDEOMODEL",),
                "mask": ("MASK", {"tooltip": "Target speaker mask in pixel space. Single mask = "
                                             "static gate. A batch is one mask per source frame; "
                                             "on multi-window clips it is sliced per window using "
                                             "motion_frame, so it may (and should) cover the whole "
                                             "clip."}),
                "enabled": ("BOOLEAN", {"default": True, "tooltip": "Use this to turn the gate off. "
                                                                   "Bypassing the node instead leaves "
                                                                   "the last mask active."}),
                "strength": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 1.0, "step": 0.05,
                                       "tooltip": "1.0 = non-target tokens get pure background "
                                                  "(silence or zero). Lower values mix some voice "
                                                  "back in outside the mask."}),
                "coverage_threshold": ("FLOAT", {"default": 0.5, "min": 0.05, "max": 1.0, "step": 0.05,
                                                 "tooltip": "How much of a token must be inside the "
                                                            "mask for it to stay on. Lower = wider "
                                                            "mask in token space, more leak onto "
                                                            "neighbours."}),
                "background": (["silence", "zero"], {"default": "silence",
                               "tooltip": "What non-target tokens hear. 'silence' = attend to the "
                                          "wav2vec embedding of silence (in distribution, background "
                                          "stays anchored across windows -- recommended). 'zero' = "
                                          "hard-zero the audio contribution (old behavior; known to "
                                          "unanchor the background and blow up window seams)."}),
                "motion_frame": ("INT", {"default": 25, "min": 1, "max": 1000,
                                 "tooltip": "MUST match the sampler's motion_frame. Used to align a "
                                            "per-frame mask sequence to sampling windows on clips "
                                            "longer than frame_window_size. Irrelevant for "
                                            "single-window clips and static masks."}),
            }
        }

    RETURN_TYPES = ("WANVIDEOMODEL",)
    RETURN_NAMES = ("model",)
    FUNCTION = "apply"
    CATEGORY = "WanVideoWrapper"
    DESCRIPTION = ("Restricts MultiTalk/InfiniteTalk audio cross-attention to the target mask: the "
                   "masked person hears the voice, everyone else hears silence, so only the target "
                   "lip-syncs. Place between the model loader and the sampler. Needed because with "
                   "one audio track upstream skips speaker routing entirely and the mask has no "
                   "effect.")

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        # Force re-execution every queue: the window counter must reset at the start
        # of each generation, and only apply() can do that.
        return float("nan")

    def apply(self, model, mask, enabled, strength, coverage_threshold,
              background="silence", motion_frame=25):
        cls = _find_audio_attn_class(model)
        if cls is None:
            raise RuntimeError(
                "[WanAudioTokenGate] no module with an 'audio_cross_attn' attribute found in this "
                "model. Load a MultiTalk/InfiniteTalk model (WanVideoModelLoader with a multitalk "
                "model) before this node.")

        ok, info = _patch_attn(cls)
        if not ok:
            raise RuntimeError(f"[WanAudioTokenGate] {info}")
        log.info("[WanAudioTokenGate] target: %s", info)

        transformer = _find_transformer(model)
        if transformer is not None:
            _patch_model_forward(transformer)
            CTX["audio_proj"] = getattr(transformer, "multitalk_audio_proj", None)

        if background == "silence" and not (_load_silence(cls) and CTX["audio_proj"] is not None):
            log.warning("[WanAudioTokenGate] silence background unavailable "
                        "(no encoded_silence file or no multitalk_audio_proj); "
                        "falling back to 'zero'.")
            background = "zero"

        CTX["threshold"] = float(coverage_threshold)
        CTX["strength"] = float(strength)
        CTX["background"] = background
        CTX["motion_frame"] = int(motion_frame)
        CTX["window_idx"] = 0
        CTX["last_step"] = None
        CTX["window_logged"] = -1
        if enabled:
            CTX["gate"] = mask.detach().to("cpu", torch.float32)
            frames = CTX["gate"].shape[0] if CTX["gate"].dim() >= 3 else 1
            cov = float((CTX["gate"] >= 0.5).float().mean()) * 100.0
            log.info("[WanAudioTokenGate] on: %d mask frame(s), coverage %.1f%%, "
                     "strength %.2f, threshold %.2f, background=%s, motion_frame=%d",
                     frames, cov, strength, coverage_threshold, background, motion_frame)
        else:
            CTX["gate"] = None
            log.info("[WanAudioTokenGate] off")
        return (model,)


class MaskToMouthBand:
    """Lower band of a tracked head mask: the mouth strip.

    Takes a per-frame mask of a face/head (e.g. one SAM object across a clip) and
    keeps only the bottom `mouth_frac` of its bounding box each frame, as a filled
    rectangle. A tight mouth strip keeps the gate's audio influence off the rest of
    the face and off close neighbours; the box follows the head because the source
    mask does. Frames where the mask is empty (tracker lost the head) reuse the
    previous frame's band, so the gate never collapses mid-clip."""

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "mask": ("MASK", {"tooltip": "Per-frame face/head mask, e.g. SAM3VideoOutput "
                                         "with a specific obj_id. Single frame works too."}),
            "mouth_frac": ("FLOAT", {"default": 0.45, "min": 0.10, "max": 1.0, "step": 0.05,
                                     "tooltip": "Fraction of the head bounding box height to keep, "
                                                "measured from the bottom. 0.45 = mouth and chin."}),
            "pad": ("INT", {"default": 0, "min": 0, "max": 128,
                            "tooltip": "Expand the band by N pixels on every side."}),
        }}

    RETURN_TYPES = ("MASK",)
    FUNCTION = "band"
    CATEGORY = "WanVideoWrapper"
    DESCRIPTION = "Mouth strip from a tracked head mask: bottom fraction of the per-frame bounding box."

    def band(self, mask, mouth_frac=0.45, pad=0):
        m = mask
        if m.dim() == 2:
            m = m.unsqueeze(0)
        m = m.to(torch.float32)
        T, H, W = m.shape
        out = torch.zeros_like(m)
        prev = None
        for i in range(T):
            ys, xs = torch.nonzero(m[i] > 0.5, as_tuple=True)
            if ys.numel() == 0:
                if prev is not None:
                    out[i] = prev
                continue
            y0, y1 = int(ys.min()), int(ys.max())
            x0, x1 = int(xs.min()), int(xs.max())
            by0 = y0 + int(round((1.0 - float(mouth_frac)) * (y1 - y0 + 1)))
            out[i,
                max(0, by0 - pad):min(H, y1 + 1 + pad),
                max(0, x0 - pad):min(W, x1 + 1 + pad)] = 1.0
            prev = out[i]
        return (out,)


NODE_CLASS_MAPPINGS = {"WanVideoAudioTokenGate": WanVideoAudioTokenGate,
                       "MaskToMouthBand": MaskToMouthBand}
NODE_DISPLAY_NAME_MAPPINGS = {"WanVideoAudioTokenGate": "WanVideo Audio Token Gate",
                              "MaskToMouthBand": "Mask To Mouth Band"}
