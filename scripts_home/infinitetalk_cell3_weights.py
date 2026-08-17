import os
from pathlib import Path

# Чистим всё, что могло остаться от прошлых попыток
!rm -rf /root/.cache/huggingface
!rm -rf /content/InfiniteTalk/weights
!df -h /content

LOCAL_W = Path('/content/InfiniteTalk/weights')
LOCAL_W.mkdir(parents=True, exist_ok=True)

os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'

%cd /content/InfiniteTalk
!hf download Wan-AI/Wan2.1-I2V-14B-480P --local-dir ./weights/Wan2.1-I2V-14B-480P
!hf download TencentGameMate/chinese-wav2vec2-base --local-dir ./weights/chinese-wav2vec2-base
!hf download TencentGameMate/chinese-wav2vec2-base model.safetensors --revision refs/pr/1 --local-dir ./weights/chinese-wav2vec2-base
!hf download MeiGen-AI/InfiniteTalk --local-dir ./weights/InfiniteTalk

print('\nWeights ready.')
!df -h /content
!ls -la weights/InfiniteTalk/multi/ | head
