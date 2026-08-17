$nvidiaRoot = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\Lib\site-packages\nvidia"
$paths = Get-ChildItem -Path $nvidiaRoot -Directory | ForEach-Object { Join-Path $_.FullName "bin" } | Where-Object { Test-Path $_ }
$env:PATH = ($paths -join ";") + ";" + $env:PATH
$env:PATH = "C:\Users\NikitaLisin\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-7.0.2-full_build\bin;" + $env:PATH
Set-Location C:\Users\NikitaLisin\facefusion

$PY  = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\python.exe"
$SRC = "C:\Users\NikitaLisin\Documents\sound_5s.mp3"
$TGT = "C:\Users\NikitaLisin\Documents\video_1080p.mp4"
$OUT = "C:\Users\NikitaLisin\Documents\ff_matrix"
$LOG = "C:\Users\NikitaLisin\Documents\ff_matrix\1080p.log"
"$(Get-Date) START 1080p tests" | Out-File $LOG

function Run-Variant {
    param([string]$name, [string[]]$extra)
    "$(Get-Date) === $name ===" | Out-File $LOG -Append
    $out = Join-Path $OUT "$name.mp4"
    $args = @(
        "facefusion.py","headless-run",
        "--source-paths",$SRC,
        "--target-path",$TGT,
        "--output-path",$out,
        "--face-selector-mode","one",
        "--face-selector-gender","male",
        "--execution-providers","cuda"
    ) + $extra
    & $PY @args 2>&1 | Out-File $LOG -Append
    "$(Get-Date) DONE $name" | Out-File $LOG -Append
}

# Same as v10 winner but on 1080p
Run-Variant "v_1080p_wav2lip" @("--processors","lip_syncer","--lip-syncer-model","wav2lip_96","--face-mask-types","box","occlusion")

# Also edtalk on 1080p
Run-Variant "v_1080p_edtalk" @("--processors","lip_syncer","--lip-syncer-model","edtalk_256","--face-mask-types","box","occlusion")

# Edtalk + soft weight on 1080p
Run-Variant "v_1080p_edtalk_w03" @("--processors","lip_syncer","--lip-syncer-model","edtalk_256","--lip-syncer-weight","0.3","--face-mask-types","box","occlusion")

# Wav2lip_gan on 1080p (often best balance)
Run-Variant "v_1080p_wav2lipgan" @("--processors","lip_syncer","--lip-syncer-model","wav2lip_gan_96","--face-mask-types","box","occlusion")

# Same wav2lip but with GFPGAN at lower blend
Run-Variant "v_1080p_wav2lip_gfpgan50" @("--processors","lip_syncer","face_enhancer","--lip-syncer-model","wav2lip_96","--face-enhancer-model","gfpgan_1.4","--face-enhancer-blend","50","--face-mask-types","box","occlusion")

"$(Get-Date) ALL DONE" | Out-File $LOG -Append
