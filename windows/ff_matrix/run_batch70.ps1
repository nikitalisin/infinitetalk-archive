$nvidiaRoot = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\Lib\site-packages\nvidia"
$paths = Get-ChildItem -Path $nvidiaRoot -Directory | ForEach-Object { Join-Path $_.FullName "bin" } | Where-Object { Test-Path $_ }
$env:PATH = ($paths -join ";") + ";" + $env:PATH
$env:PATH = "C:\Users\NikitaLisin\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-7.0.2-full_build\bin;" + $env:PATH
Set-Location C:\Users\NikitaLisin\facefusion

$PY  = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\python.exe"
$FF  = "C:\Users\NikitaLisin\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-7.0.2-full_build\bin\ffmpeg.exe"
$audioSrc = "C:\Users\NikitaLisin\Documents\sound_5s.mp3"
$outDir = "C:\Users\NikitaLisin\Documents\ff_matrix"
$LOG = "$outDir\batch70.log"
"$(Get-Date) START batch70 (GFPGAN blend 70)" | Out-File $LOG

$videos = @(
    "8683473-uhd_4096_2160_25fps.mp4",
    "198887-909564506_medium.mp4",
    "268230_medium.mp4",
    "6037145_Business_Office_3840x2160.mp4",
    "126855-737028228_medium.mp4",
    "22597-328624850_medium.mp4",
    "129932-745930644_medium.mp4",
    "168352-841391725_medium.mp4",
    "212511_medium.mp4",
    "15533009_1080_1920_30fps.mp4",
    "15527642_1080_1920_30fps.mp4",
    "73531-548642354_medium.mp4",
    "19706-304086900_medium.mp4"
)

for ($i = 0; $i -lt $videos.Count; $i++) {
    $src = "C:\Users\NikitaLisin\Downloads\$($videos[$i])"
    $idx = ($i + 1).ToString("00")
    $tmpFile = "$outDir\b${idx}_input.mp4"
    $outFile = "$outDir\b${idx}_out_g70.mp4"
    "$(Get-Date) === b${idx}: $($videos[$i]) ===" | Out-File $LOG -Append
    
    if (-not (Test-Path $src)) {
        "Source missing: $src" | Out-File $LOG -Append
        continue
    }
    
    & $FF -y -loglevel error -i $src -t 5 -vf "scale='if(gt(iw,ih),-2,1080)':'if(gt(iw,ih),1080,-2)':force_original_aspect_ratio=decrease" -c:v libx264 -crf 18 -an $tmpFile 2>&1 | Out-File $LOG -Append
    
    if (-not (Test-Path $tmpFile)) {
        "FFmpeg failed for b${idx}" | Out-File $LOG -Append
        continue
    }
    
    $ffArgs = @(
        "facefusion.py","headless-run",
        "--source-paths",$audioSrc,
        "--target-path",$tmpFile,
        "--output-path",$outFile,
        "--processors","lip_syncer","face_enhancer",
        "--lip-syncer-model","wav2lip_96",
        "--face-enhancer-model","gfpgan_1.4",
        "--face-enhancer-blend","70",
        "--face-mask-types","box","occlusion",
        "--face-selector-mode","one",
        "--execution-providers","cuda"
    )
    & $PY @ffArgs 2>&1 | Out-File $LOG -Append
    Remove-Item $tmpFile -ErrorAction SilentlyContinue
    "$(Get-Date) DONE b${idx}" | Out-File $LOG -Append
}

"$(Get-Date) ALL DONE" | Out-File $LOG -Append
