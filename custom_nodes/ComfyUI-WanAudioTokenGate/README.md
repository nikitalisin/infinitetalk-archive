# ComfyUI-WanAudioTokenGate

One node that makes **single-target lip-sync actually work** in MultiTalk / InfiniteTalk
(`ComfyUI-WanVideoWrapper`): the masked person hears the voice, everyone else hears
**silence**, so only the target is driven by the audio.

No files of `ComfyUI-WanVideoWrapper` are modified — the node wraps two methods at runtime.

## Why it is needed

Upstream assigns speakers by **rotary-position buckets**: every visual token is matched to
the mask class it looks most like (`argmax` over `x_ref_attn_map`), and each class gets its
own RoPE frequency range. Nothing is ever zeroed — a token merely aligns *better* with one
voice than another. When people stand close or look alike, the wrong class wins and the
neighbour's mouth moves too.

Worse, with a **single audio track** the whole mechanism is skipped:

```python
# multitalk/multitalk.py — SingleStreamMultiAttention.forward
if human_num is None or human_num <= 1:
    return super().forward(x, encoder_hidden_states, shape)
```

`human_num` is the number of connected audio inputs. With one voice there is no routing at
all, so `ref_target_masks` has **no effect whatsoever** — the audio drives every face in
frame. Upstream's intended answer is one silent audio track per non-target person, which
also regenerates their faces expressionless.

This node selects the target tokens *after* cross-attention:

```python
x_audio_speech  = self.audio_cross_attn(x, voice_tokens, ...)    # [B, tokens, C]
x_audio_silence = self.audio_cross_attn(x, silence_tokens, ...)  # <- this node
x_audio = mask * x_audio_speech + (1 - mask) * x_audio_silence
x.add_(x_audio, alpha=audio_scale)
```

One mask, one voice, no silence tracks to wire up.

## Why silence, not zero

An earlier version hard-zeroed the audio contribution outside the mask. That targets
correctly but **corrupts multi-window clips**: the model was trained with an audio condition
on every token (non-speakers get a silence track in multi-speaker training), so an exact
zero puts the background out of distribution and leaves it unanchored. Within one window it
drifts coherently; the next window draws its own noise sample and the unanchored background
lands somewhere else. Measured on identical runs: boundary jump **x12.80 with hard zero vs
x4.08 without the gate**; a `|frame81 - frame80|` map shows the entire out-of-mask area
repainted (x5.5) while the masked box stays normal (x2.1).

`background="silence"` feeds non-target tokens the wav2vec embedding of actual silence
(`encoded_silence.safetensors`, shipped inside the wrapper — the same file upstream pads
audio with). That is exactly what those tokens would see in multi-speaker training: in
distribution, anchored, and identical in every window. `background="zero"` keeps the old
behavior for comparison.

## Install

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/nikitalisin/ComfyUI-WanAudioTokenGate
```

Restart ComfyUI. No dependencies beyond what the wrapper already needs.

## Use

Put **WanVideo Audio Token Gate** between the model loader and the sampler:

```
WanVideoModelLoader ──► WanVideo Audio Token Gate ──► WanVideoSampler
                              ▲
                            mask (the target speaker)
```

Feed the same mask you give `MultiTalkWav2VecEmbeds`. Inputs:

| input | meaning |
|---|---|
| `mask` | target speaker, pixel space. One mask = static gate; a batch = one mask per source frame, may cover the whole clip |
| `enabled` | turn the gate off. Use this rather than bypassing the node (see caveats) |
| `strength` | `1.0` = non-target tokens get pure background (silence/zero); lower mixes some voice back in |
| `coverage_threshold` | how much of a token must be inside the mask to stay on (default `0.5`) |
| `background` | what non-target tokens hear: `silence` (recommended) or `zero` (legacy) |
| `motion_frame` | **must equal the sampler's `motion_frame`**; aligns a per-frame mask sequence to sampling windows on long clips |

### Multi-window clips

Clips longer than `frame_window_size` are generated in overlapping windows, and the
attention code has no idea which slice of the clip a window covers. The node counts windows
by watching the sampler's step counter reset, then slices the mask sequence the same way
upstream advances audio: `start = window_index * (frame_window_size - motion_frame)`.
A wrong `motion_frame` makes the mask drift off the speaker after the first seam — set it
to the sampler's value.

### About `coverage_threshold`

The pixel mask is downscaled ~16x into token space. Upstream does this with `nearest` + `> 0`;
this node uses `area` + a coverage threshold. On **hard-edged** masks the two agree, so the
choice does not matter — measured on a plain rectangle: 143 tokens vs 144.

It matters for **soft-edged** masks. `nearest` is point sampling and `> 0` accepts any nonzero
value, so a feathered edge inflates the token mask without bound, while coverage is invariant
to softness:

| mask edge | `nearest` + `>0` | `area` + `>=0.5` |
|---|---|---|
| hard rectangle | 143 | 144 |
| blur radius 9 | 143 | 144 |
| blur radius 33 | 195 | 140 |
| blur radius 65 | 255 | 136 |

So if you feed a blurred mask (`GrowMaskWithBlur`, `blur_radius` on the shape nodes, feathered
SAM output), upstream's rule quietly grows the gated region onto whoever stands next to your
target. Lower the threshold only if the target is small and the gate is clipping the mouth.

## Caveats

- **The gate stops lip-sync, not repainting.** Wan re-renders the whole frame in v2v; what
  keeps non-target people close to the source is `start_step` on the sampler (a higher
  `start_step` keeps more of the source latent), not this node. For literally untouched
  pixels, composite the source back outside the mask.
- **Disable with `enabled`, not bypass.** The gate state lives in the process; bypassing the
  node leaves the last mask active until ComfyUI restarts.
- **It fails loudly on purpose.** If `SingleStreamMultiAttention.forward` changes signature
  upstream, the node refuses to patch and raises instead of silently doing nothing.
- **`background="silence"` needs the wrapper's `encoded_silence.safetensors`** (present in
  every normal install). If it or `multitalk_audio_proj` cannot be found, the node logs a
  warning and falls back to `zero`.
- The silence pass runs the audio cross-attention twice. Audio KV is 32 tokens — the
  overhead is not measurable next to self-attention.

Verified against `ComfyUI-WanVideoWrapper` @ `86ad93d`.

## License

MIT (see `LICENSE`). Patches, but does not include code from,
[ComfyUI-WanVideoWrapper](https://github.com/kijai/ComfyUI-WanVideoWrapper) (Apache-2.0).
