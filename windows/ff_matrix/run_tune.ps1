$nvidiaRoot = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\Lib\site-packages\nvidia"
$paths = Get-ChildItem -Path $nvidiaRoot -Directory | ForEach-Object { Join-Path $_.FullName "bin" } | Where-Object { Test-Path $_ }
$env:PATH = ($paths -join ";") + ";" + $env:PATH
$env:PATH = "C:\Users\NikitaLisin\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-7.0.2-full_build\bin;" + $env:PATH
Set-Location C:\Users\NikitaLisin\facefusion

$PY  = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\python.exe"
$SRC = "C:\Users\NikitaLisin\Documents\sound_5s.mp3"
$V1080P = "C:\Users\NikitaLisin\Documents\video_1080p.mp4"
$V720P = "C:\Users\NikitaLisin\Documents\video_720p.mp4"
$OUT = "C:\Users\NikitaLisin\Documents\ff_matrix"
$LOG = "C:\Users\NikitaLisin\Documents\ff_matrix\tune.log"
"$(Get-Date) START tune" | Out-File $LOG

function Run-Variant {
    param([string]$name, [string]$tgt, [string[]]$extra)
    "$(Get-Date) === $name ===" | Out-File $LOG -Append
    $out = Join-Path $OUT "$name.mp4"
    $args = @(
        "facefusion.py","headless-run",
        "--source-paths",$SRC,
        "--target-path",$tgt,
        "--output-path",$out,
        "--face-selector-mode","one",
        "--face-selector-gender","male",
        "--execution-providers","cuda"
    ) + $extra
    & $PY @args 2>&1 | Out-File $LOG -Append
    "$(Get-Date) DONE $name" | Out-File $LOG -Append
}

# Tune 1: wav2lip + GFPGAN at different blends
Run-Variant "v_1080p_wav2lip_gfpgan30" $V1080P @("--processors","lip_syncer","face_enhancer","--lip-syncer-model","wav2lip_96","--face-enhancer-model","gfpgan_1.4","--face-enhancer-blend","30","--face-mask-types","box","occlusion")
Run-Variant "v_1080p_wav2lip_gfpgan70" $V1080P @("--processors","lip_syncer","face_enhancer","--lip-syncer-model","wav2lip_96","--face-enhancer-model","gfpgan_1.4","--face-enhancer-blend","70","--face-mask-types","box","occlusion")

# Tune 2: wav2lip_gan + GFPGAN 50 (GAN variant of model)
Run-Variant "v_1080p_wav2lipgan_gfpgan50" $V1080P @("--processors","lip_syncer","face_enhancer","--lip-syncer-model","wav2lip_gan_96","--face-enhancer-model","gfpgan_1.4","--face-enhancer-blend","50","--face-mask-types","box","occlusion")

# Tune 3: mouth-region only mask
Run-Variant "v_1080p_wav2lip_gfpgan50_mouth" $V1080P @("--processors","lip_syncer","face_enhancer","--lip-syncer-model","wav2lip_96","--face-enhancer-model","gfpgan_1.4","--face-enhancer-blend","50","--face-mask-types","box","occlusion","region","--face-mask-regions","mouth","lower-lip","upper-lip")

# Tune 4: same on 720p (even more native scale)
Run-Variant "v_720p_wav2lip_gfpgan50" $V720P @("--processors","lip_syncer","face_enhancer","--lip-syncer-model","wav2lip_96","--face-enhancer-model","gfpgan_1.4","--face-enhancer-blend","50","--face-mask-types","box","occlusion")
Run-Variant "v_720p_wav2lipgan_gfpgan50" $V720P @("--processors","lip_syncer","face_enhancer","--lip-syncer-model","wav2lip_gan_96","--face-enhancer-model","gfpgan_1.4","--face-enhancer-blend","50","--face-mask-types","box","occlusion")

"$(Get-Date) ALL DONE" | Out-File $LOG -Append
