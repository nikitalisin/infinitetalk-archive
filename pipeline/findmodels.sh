#!/bin/bash
cd /home/nikitalisin/comfyui/ComfyUI/models
for f in Wan2_1-InfiniteTalk-Multi_fp8_e4m3fn_scaled_KJ.safetensors Wan2_1_VAE_bf16.safetensors wan2.1_i2v_480p_14B_fp16.safetensors clip_vision_h.safetensors umt5-xxl-enc-fp8_e4m3fn.safetensors MelBandRoformer_fp16.safetensors Wan21_I2V_14B_lightx2v_cfg_step_distill_lora_rank64.safetensors; do
  hit=$(find . -iname "$f" 2>/dev/null | head -1)
  if [ -n "$hit" ]; then sz=$(du -h "$hit" | cut -f1); echo "$sz  $hit"; else echo "NOTFOUND: $f"; fi
done
