$nvidiaRoot = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\Lib\site-packages\nvidia"
$paths = Get-ChildItem -Path $nvidiaRoot -Directory | ForEach-Object { Join-Path $_.FullName "bin" } | Where-Object { Test-Path $_ }
$env:PATH = ($paths -join ";") + ";" + $env:PATH
$env:PATH = "C:\Users\NikitaLisin\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-7.0.2-full_build\bin;" + $env:PATH
Set-Location C:\Users\NikitaLisin\facefusion

$PY  = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\python.exe"
$SRC = "C:\Users\NikitaLisin\Documents\sound_5s.mp3"
$TGT = "C:\Users\NikitaLisin\Documents\6278035-uhd_3840_2160_25fps.mp4"
$OUT = "C:\Users\NikitaLisin\Documents\ff_matrix"
$LOG = "C:\Users\NikitaLisin\Documents\ff_matrix\matrix.log"
New-Item -ItemType Directory -Force -Path $OUT | Out-Null
"$(Get-Date) START" | Out-File $LOG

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

# 1. baseline edtalk, default mask
Run-Variant "v01_edtalk_base" @("--processors","lip_syncer","--lip-syncer-model","edtalk_256")

# 2. edtalk + occlusion mask
Run-Variant "v02_edtalk_occ" @("--processors","lip_syncer","--lip-syncer-model","edtalk_256","--face-mask-types","box","occlusion")

# 3. edtalk weight 0.3
Run-Variant "v03_edtalk_w03" @("--processors","lip_syncer","--lip-syncer-model","edtalk_256","--lip-syncer-weight","0.3","--face-mask-types","box","occlusion")

# 4. edtalk weight 0.7
Run-Variant "v04_edtalk_w07" @("--processors","lip_syncer","--lip-syncer-model","edtalk_256","--lip-syncer-weight","0.7","--face-mask-types","box","occlusion")

# 5. edtalk + gfpgan blend 100
Run-Variant "v05_edtalk_gfpgan100" @("--processors","lip_syncer","face_enhancer","--lip-syncer-model","edtalk_256","--face-enhancer-model","gfpgan_1.4","--face-enhancer-blend","100","--face-mask-types","box","occlusion")

# 6. edtalk + gfpgan blend 50
Run-Variant "v06_edtalk_gfpgan50" @("--processors","lip_syncer","face_enhancer","--lip-syncer-model","edtalk_256","--face-enhancer-model","gfpgan_1.4","--face-enhancer-blend","50","--face-mask-types","box","occlusion")

# 7. edtalk + codeformer 80
Run-Variant "v07_edtalk_codeformer80" @("--processors","lip_syncer","face_enhancer","--lip-syncer-model","edtalk_256","--face-enhancer-model","codeformer","--face-enhancer-blend","80","--face-mask-types","box","occlusion")

# 8. wav2lip_gan
Run-Variant "v08_wav2lipgan" @("--processors","lip_syncer","--lip-syncer-model","wav2lip_gan_96","--face-mask-types","box","occlusion")

# 9. wav2lip_gan + gfpgan
Run-Variant "v09_wav2lipgan_gfpgan" @("--processors","lip_syncer","face_enhancer","--lip-syncer-model","wav2lip_gan_96","--face-enhancer-model","gfpgan_1.4","--face-enhancer-blend","100","--face-mask-types","box","occlusion")

# 10. wav2lip_96 base
Run-Variant "v10_wav2lip_base" @("--processors","lip_syncer","--lip-syncer-model","wav2lip_96","--face-mask-types","box","occlusion")

"$(Get-Date) ALL DONE" | Out-File $LOG -Append
