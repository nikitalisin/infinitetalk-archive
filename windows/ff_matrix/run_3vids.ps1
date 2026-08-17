$nvidiaRoot = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\Lib\site-packages\nvidia"
$paths = Get-ChildItem -Path $nvidiaRoot -Directory | ForEach-Object { Join-Path $_.FullName "bin" } | Where-Object { Test-Path $_ }
$env:PATH = ($paths -join ";") + ";" + $env:PATH
$env:PATH = "C:\Users\NikitaLisin\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-7.0.2-full_build\bin;" + $env:PATH
Set-Location C:\Users\NikitaLisin\facefusion

$PY  = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\python.exe"
$SRC = "C:\Users\NikitaLisin\Documents\sound_5s.mp3"
$OUT = "C:\Users\NikitaLisin\Documents\ff_matrix"
$LOG = "C:\Users\NikitaLisin\Documents\ff_matrix\3vids.log"
"$(Get-Date) START" | Out-File $LOG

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
        "--execution-providers","cuda"
    ) + $extra
    & $PY @args 2>&1 | Out-File $LOG -Append
    "$(Get-Date) DONE $name" | Out-File $LOG -Append
}

$wav2lip = @("--processors","lip_syncer","face_enhancer","--lip-syncer-model","wav2lip_96","--face-enhancer-model","gfpgan_1.4","--face-enhancer-blend","50","--face-mask-types","box","occlusion")

# Video 1: 4K → 1080p (was huge close-up)
Run-Variant "vid1_v1080p_wav2lip" "$OUT\input_v1_5s.mp4" $wav2lip

# Video 2: 2.5K → 1080p
Run-Variant "vid2_v1080p_wav2lip" "$OUT\input_v2_5s.mp4" $wav2lip

# Video 3: native 720p
Run-Variant "vid3_v720p_wav2lip" "$OUT\input_v3_5s.mp4" $wav2lip

"$(Get-Date) ALL DONE" | Out-File $LOG -Append
