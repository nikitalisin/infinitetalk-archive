import os
import torch
from comfy.utils import load_torch_file


class TargetSelector:
    """One knob to choose the speaking target (legacy 3-class helper).

    You set a single `target_id`. Outputs:
      - target_id    : same number (wire to the TARGET SAM3VideoOutput.obj_id)
      - silence_id_0 : smallest object id != target (wire to silence SAM node)
      - silence_id_1 : next smallest object id != target (wire to inverse-silence SAM node)

    NOTE: this helper only makes sense for 3+ real people. For 2 people it emits an
    obj_id that does not exist (phantom). Prefer `MultiTalkSAM3TargetRouter` instead,
    which works for any number of people with a single voice and no silence wiring.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "target_id": ("INT", {"default": 0, "min": 0, "max": 999, "step": 1}),
            }
        }

    RETURN_TYPES = ("INT", "INT", "INT")
    RETURN_NAMES = ("target_id", "silence_id_0", "silence_id_1")
    FUNCTION = "pick"
    CATEGORY = "MultiTalk"

    def pick(self, target_id):
        sil = []
        i = 0
        while len(sil) < 2:
            if i != target_id:
                sil.append(i)
            i += 1
        return (int(target_id), int(sil[0]), int(sil[1]))


def _find_encoded_silence():
    """Locate WanVideoWrapper's encoded_silence.safetensors next to this custom_node."""
    custom_nodes = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # Common folder names for the WanVideoWrapper checkout.
    for name in ("ComfyUI-WanVideoWrapper", "comfyui-wanvideowrapper", "WanVideoWrapper"):
        p = os.path.join(custom_nodes, name, "multitalk", "encoded_silence.safetensors")
        if os.path.exists(p):
            return p
    # Fallback: scan custom_nodes for any encoded_silence.safetensors under */multitalk/.
    for entry in os.listdir(custom_nodes):
        p = os.path.join(custom_nodes, entry, "multitalk", "encoded_silence.safetensors")
        if os.path.exists(p):
            return p
    return None


def _as_obj_stack(frame_mask, h, w):
    """Normalize one frame's SAM3 mask to [num_obj, H, W] float in 0..1."""
    if frame_mask is None:
        return torch.zeros(0, h, w)
    if not torch.is_tensor(frame_mask):
        frame_mask = torch.as_tensor(frame_mask)
    frame_mask = frame_mask.float().cpu()
    # Collapse leading singleton/batch dims down to [num_obj, H, W].
    while frame_mask.dim() > 3:
        frame_mask = frame_mask.squeeze(0) if frame_mask.shape[0] == 1 else frame_mask.squeeze(1)
        if frame_mask.dim() > 3 and 1 not in frame_mask.shape[:-2]:
            # Can't safely squeeze further; keep last 3 dims as [num_obj,H,W].
            frame_mask = frame_mask.reshape(-1, frame_mask.shape[-2], frame_mask.shape[-1])
            break
    if frame_mask.dim() == 2:          # [H,W] single object
        frame_mask = frame_mask.unsqueeze(0)
    elif frame_mask.dim() != 3:        # anything odd -> flatten to objects
        frame_mask = frame_mask.reshape(-1, frame_mask.shape[-2], frame_mask.shape[-1])
    if frame_mask.numel() > 0 and frame_mask.max() > 1.0:
        frame_mask = frame_mask / 255.0
    return frame_mask


def _match_len(emb, seq_len):
    """Repeat/trim an audio-embedding [F, L, D] to exactly seq_len frames."""
    if emb.shape[0] == seq_len:
        return emb
    if emb.shape[0] < seq_len:
        reps = (seq_len + emb.shape[0] - 1) // emb.shape[0]
        emb = emb.repeat(reps, *([1] * (emb.dim() - 1)))
    return emb[:seq_len].contiguous()


class MultiTalkSAM3TargetRouter:
    """One knob, no silence wiring. Pick who speaks; everyone else is muted automatically.

    Wiring:
        SAM3 Propagate ── masks, video_state ─┐
        Wav2Vec (audio_1 = the ONE voice) ── voice_embeds ─┤── this node ── multitalk_embeds ── Sampler
                                              target_id ───┘

    What it does internally (no manual per-person silence, works for any N):
      * Builds the full per-frame mask stack [N, T, H, W] for ALL tracked objects
        straight from SAM3 Propagate (the raw stack SAM3VideoOutput would otherwise
        collapse to a single obj_id).
      * Routes the voice embedding to class `target_id`; every other object class
        gets the trained silence embedding (replicated internally).
      * Sets human_num = N automatically and aligns audio class k <-> mask class k,
        which is exactly the per-window N-class path the sampler already supports.

    Read `target_id` off the numbered faces in the SAM3 Video Output preview.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "masks": ("SAM3_VIDEO_MASKS", {"tooltip": "Raw mask stack from SAM3 Propagate (all tracked objects)."}),
                "video_state": ("SAM3_VIDEO_STATE", {"tooltip": "From SAM3 Propagate (for frame count / resolution)."}),
                "voice_embeds": ("MULTITALK_EMBEDS", {"tooltip": "MultiTalk Wav2Vec embeds carrying ONE voice (audio_1 only)."}),
                "target_id": ("INT", {"default": 0, "min": 0, "max": 999, "step": 1, "tooltip": "Object id of the speaker, read off the numbered faces in the SAM3 preview."}),
            },
            "optional": {
                "silence_embeds": ("MULTITALK_EMBEDS", {"tooltip": "Optional silence source (e.g. MultiTalkSilentEmbeds). If omitted, WanVideoWrapper's encoded_silence is used."}),
            },
        }

    RETURN_TYPES = ("MULTITALK_EMBEDS", "INT")
    RETURN_NAMES = ("multitalk_embeds", "num_people")
    FUNCTION = "route"
    CATEGORY = "MultiTalk"

    def route(self, masks, video_state, voice_embeds, target_id, silence_embeds=None):
        h = int(getattr(video_state, "height"))
        w = int(getattr(video_state, "width"))
        num_frames = int(getattr(video_state, "num_frames"))

        if not isinstance(masks, dict) or len(masks) == 0:
            raise ValueError("[TargetRouter] No SAM3 masks received. Wire 'masks' from SAM3 Propagate.")

        # --- pass 1: how many objects does SAM track? ---
        per_frame = {}
        num_obj = 0
        for f in range(num_frames):
            fm = _as_obj_stack(masks.get(f), h, w)
            per_frame[f] = fm
            num_obj = max(num_obj, fm.shape[0])
        if num_obj == 0:
            raise ValueError("[TargetRouter] SAM3 returned zero objects on every frame. Check the segmentation prompt/threshold.")

        N = num_obj
        tid = int(target_id)
        if tid < 0 or tid >= N:
            clamped = max(0, min(tid, N - 1))
            print(f"[TargetRouter] target_id={tid} out of range for {N} objects -> using {clamped}.")
            tid = clamped

        # --- build [N, T, H, W] mask stack (missing objects/frames -> zeros) ---
        mask_stack = torch.zeros(N, num_frames, h, w, dtype=torch.float32)
        for f in range(num_frames):
            fm = per_frame[f]
            for oid in range(fm.shape[0]):
                m = fm[oid]
                if m.shape[-2:] != (h, w):
                    m = torch.nn.functional.interpolate(
                        m[None, None].float(), size=(h, w), mode="nearest"
                    )[0, 0]
                mask_stack[oid, f] = m

        # --- voice embedding [S, L, D] ---
        v_feats = voice_embeds.get("audio_features")
        if isinstance(v_feats, (list, tuple)):
            if len(v_feats) == 0:
                raise ValueError("[TargetRouter] voice_embeds has no audio_features.")
            if len(v_feats) > 1:
                print(f"[TargetRouter] voice_embeds has {len(v_feats)} speakers; using the first as the voice.")
            voice = v_feats[0]
        else:
            voice = v_feats
        voice = voice.cpu()
        seq_len = voice.shape[0]

        # --- silence embedding, matched to the voice length ---
        silence = None
        if silence_embeds is not None:
            s_feats = silence_embeds.get("audio_features")
            silence = s_feats[0] if isinstance(s_feats, (list, tuple)) else s_feats
        if silence is None:
            sp = _find_encoded_silence()
            if sp is not None:
                silence = load_torch_file(sp)["audio_emb"]
        if silence is None:
            print("[TargetRouter] No silence embedding found; muting non-targets with zeros.")
            silence = torch.zeros_like(voice)
        silence = _match_len(silence.cpu().to(voice.dtype), seq_len)

        # --- assemble N audio classes: voice at target, silence elsewhere ---
        audio_features = [voice if k == tid else silence for k in range(N)]

        out = dict(voice_embeds)  # preserve audio_scale / audio_cfg_scale / any extras
        out["audio_features"] = audio_features
        out["ref_target_masks"] = None
        out["ref_target_masks_video"] = None
        out["ref_target_masks_video_multi"] = mask_stack
        out["audio_token_gate"] = False
        out.setdefault("audio_scale", voice_embeds.get("audio_scale", 1.0))
        out.setdefault("audio_cfg_scale", voice_embeds.get("audio_cfg_scale", 1.0))

        print(f"[TargetRouter] N={N} people, speaker=class {tid}, "
              f"mask stack {tuple(mask_stack.shape)}, audio seq_len={seq_len}.")
        return (out, N)


NODE_CLASS_MAPPINGS = {
    "TargetSelector": TargetSelector,
    "MultiTalkSAM3TargetRouter": MultiTalkSAM3TargetRouter,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "TargetSelector": "Target Selector (one knob)",
    "MultiTalkSAM3TargetRouter": "MultiTalk SAM3 Target Router (one knob, auto-silence)",
}
