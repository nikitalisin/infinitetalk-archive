$nvidiaRoot = "C:\Users\NikitaLisin\miniconda3\envs\facefusion\Lib\site-packages\nvidia"
$paths = Get-ChildItem -Path $nvidiaRoot -Directory | ForEach-Object { Join-Path $_.FullName "bin" } | Where-Object { Test-Path $_ }
$env:PATH = ($paths -join ";") + ";" + $env:PATH
$env:PATH = "C:\Users\NikitaLisin\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-7.0.2-full_build\bin;" + $env:PATH
Set-Location C:\Users\NikitaLisin\facefusion
& C:\Users\NikitaLisin\miniconda3\envs\facefusion\python.exe facefusion.py run --execution-providers cuda 2>&1 | Out-File C:\Users\NikitaLisin\Documents\ff_ui.log -Encoding utf8
