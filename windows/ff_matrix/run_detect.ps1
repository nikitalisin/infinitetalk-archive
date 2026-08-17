$nvidiaRoot = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\Lib\site-packages\nvidia"
$paths = Get-ChildItem -Path $nvidiaRoot -Directory | ForEach-Object { Join-Path $_.FullName "bin" } | Where-Object { Test-Path $_ }
$env:PATH = ($paths -join ";") + ";" + $env:PATH
$env:PATH = "C:\Users\NikitaLisin\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-7.0.2-full_build\bin;" + $env:PATH
Set-Location C:\Users\NikitaLisin\facefusion

$PY  = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\python.exe"
$FF  = "C:\Users\NikitaLisin\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-7.0.2-full_build\bin\ffmpeg.exe"
$audioSrc = "C:\Users\NikitaLisin\Documents\sound_5s.mp3"
$outDir = "C:\Users\NikitaLisin\Documents\ff_matrix"
$LOG = "$outDir\detect.log"
"$(Get-Date) START detect" | Out-File $LOG

$videos = @(
    @{ src = "C:\Users\NikitaLisin\Downloads\8683473-uhd_4096_2160_25fps.mp4"; tag = "b01" },
    @{ src = "C:\Users\NikitaLisin\Downloads\168352-841391725_medium.mp4";    tag = "b08" },
    @{ src = "C:\Users\NikitaLisin\Downloads\15533009_1080_1920_30fps.mp4";    tag = "b10" }
)

foreach ($v in $videos) {
    $tag = $v.tag
    $src = $v.src
    $tmpFile = "$outDir\${tag}_tmp.mp4"
    $outFile = "$outDir\${tag}_final_detect.mp4"
    & $FF -y -loglevel error -i $src -t 5 -vf "scale='if(gt(iw,ih),-2,1080)':'if(gt(iw,ih),1080,-2)':force_original_aspect_ratio=decrease" -c:v libx264 -crf 18 -an $tmpFile 2>&1 | Out-File $LOG -Append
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
        "--face-detector-model","retinaface",
        "--face-detector-size","640x640",
        "--face-detector-score","0.3",
        "--lip-syncer-weight","0.5",
        "--face-selector-mode","one",
        "--execution-providers","cuda",
        "--output-video-quality","100"
    )
    & $PY @ffArgs 2>&1 | Out-File $LOG -Append
    Remove-Item $tmpFile -ErrorAction SilentlyContinue
    "$(Get-Date) DONE $tag" | Out-File $LOG -Append
}
"$(Get-Date) ALL DONE" | Out-File $LOG -Append
