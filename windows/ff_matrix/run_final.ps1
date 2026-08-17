$nvidiaRoot = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\Lib\site-packages\nvidia"
$paths = Get-ChildItem -Path $nvidiaRoot -Directory | ForEach-Object { Join-Path $_.FullName "bin" } | Where-Object { Test-Path $_ }
$env:PATH = ($paths -join ";") + ";" + $env:PATH
$env:PATH = "C:\Users\NikitaLisin\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-7.0.2-full_build\bin;" + $env:PATH
Set-Location C:\Users\NikitaLisin\facefusion

$PY  = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\python.exe"
$FF  = "C:\Users\NikitaLisin\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-7.0.2-full_build\bin\ffmpeg.exe"
$audioSrc = "C:\Users\NikitaLisin\Documents\sound_5s.mp3"
$outDir = "C:\Users\NikitaLisin\Documents\ff_matrix"
$LOG = "$outDir\final.log"
"$(Get-Date) START final" | Out-File $LOG

# 3 representative videos
$videos = @(
    @{ src = "C:\Users\NikitaLisin\Downloads\8683473-uhd_4096_2160_25fps.mp4"; tag = "b01" },
    @{ src = "C:\Users\NikitaLisin\Downloads\168352-841391725_medium.mp4";    tag = "b08" },
    @{ src = "C:\Users\NikitaLisin\Downloads\15533009_1080_1920_30fps.mp4";    tag = "b10" }
)

# Common base
$baseFF = @(
    "facefusion.py","headless-run",
    "--source-paths",$audioSrc,
    "--processors","lip_syncer","face_enhancer",
    "--lip-syncer-model","wav2lip_96",
    "--face-enhancer-model","gfpgan_1.4",
    "--face-selector-mode","one",
    "--execution-providers","cuda",
    "--output-video-quality","100"
)

# Variants
$variants = @(
    @{ name = "mouth"; extra = @("--face-mask-types","box","occlusion","region","--face-mask-regions","mouth","upper-lip","lower-lip","--face-mask-blur","0.6","--face-mask-padding","0","5","10","5","--lip-syncer-weight","0.35","--face-enhancer-blend","70") },
    @{ name = "smooth"; extra = @("--face-mask-types","box","occlusion","--face-mask-blur","0.7","--face-mask-padding","0","8","10","8","--lip-syncer-weight","0.5","--face-enhancer-blend","50") },
    @{ name = "detect"; extra = @("--face-mask-types","box","occlusion","--face-detector-model","retinaface_10g","--face-detector-size","1024x1024","--lip-syncer-weight","0.5","--face-enhancer-blend","70") }
)

foreach ($v in $videos) {
    $tag = $v.tag
    $src = $v.src
    if (-not (Test-Path $src)) { "MISSING $src" | Out-File $LOG -Append; continue }
    $tmpFile = "$outDir\${tag}_tmp.mp4"
    & $FF -y -loglevel error -i $src -t 5 -vf "scale='if(gt(iw,ih),-2,1080)':'if(gt(iw,ih),1080,-2)':force_original_aspect_ratio=decrease" -c:v libx264 -crf 18 -an $tmpFile 2>&1 | Out-File $LOG -Append
    foreach ($var in $variants) {
        $name = $var.name
        $outFile = "$outDir\${tag}_final_${name}.mp4"
        "$(Get-Date) === $tag / $name ===" | Out-File $LOG -Append
        $ffArgs = $baseFF + @("--target-path",$tmpFile,"--output-path",$outFile) + $var.extra
        & $PY @ffArgs 2>&1 | Out-File $LOG -Append
        "$(Get-Date) DONE $tag / $name" | Out-File $LOG -Append
    }
    Remove-Item $tmpFile -ErrorAction SilentlyContinue
}

"$(Get-Date) ALL DONE" | Out-File $LOG -Append
