
@echo off
setlocal
cd /d "%~dp0"
title Green Guardian Shutdown
color 0A

echo Stopping Green Guardian...

powershell -NoProfile -Command "$root=(Get-Location).Path; Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'sensor_simulator.exe' -and $_.ExecutablePath -eq (Join-Path $root 'build\sensor_simulator.exe') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"

powershell -NoProfile -Command "$root=(Get-Location).Path; Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -like '*backend.main:app*' -and $_.ExecutablePath -eq (Join-Path $root '.venv\Scripts\python.exe') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"

echo.
echo Shutdown commands completed.
echo Green Guardian data remains saved.
pause
