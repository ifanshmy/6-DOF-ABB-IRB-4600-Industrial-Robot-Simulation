# Renders a camera tour of the station into results/review/view_XX.png
param([double]$At = 24)
$root = Split-Path -Parent $PSScriptRoot
Remove-Item Env:EVLINE_AUTOTEST, Env:EVLINE_FKTEST -ErrorAction SilentlyContinue
$env:EVLINE_SHOTS = "$At"
& "C:\Program Files\Webots\msys64\mingw64\bin\webots.exe" --mode=realtime --stdout --stderr --batch "$root\worlds\ev_battery_module_loading.wbt" 2>&1 |
  ForEach-Object { "$_" } | Select-String "REVIEW|WARNING|ERROR|Error" | ForEach-Object { $_.Line }
Remove-Item Env:EVLINE_SHOTS
