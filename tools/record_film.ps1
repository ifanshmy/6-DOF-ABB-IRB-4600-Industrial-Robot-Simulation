# Records one full loading cycle per camera at 1080p: <Out>\cam_01.mp4 ...
# Example: tools\record_film.ps1 -Out C:\temp\film -Cams "[1 3]"
param([string]$Out = "$env:TEMP\ev_film", [string]$Cams = "[1 2 3 4 5 6]")
$root = Split-Path -Parent $PSScriptRoot
New-Item -ItemType Directory -Force $Out | Out-Null
Remove-Item Env:EVLINE_AUTOTEST, Env:EVLINE_FKTEST, Env:EVLINE_SHOTS -ErrorAction SilentlyContinue
$env:EVLINE_FILM = $Out.Replace('\', '/')
$env:EVLINE_FILM_CAMS = $Cams
& "C:\Program Files\Webots\msys64\mingw64\bin\webots.exe" --mode=fast --stdout --stderr --batch `
  "$root\worlds\ev_battery_module_loading.wbt" *> "$Out\log.txt"
Remove-Item Env:EVLINE_FILM, Env:EVLINE_FILM_CAMS
