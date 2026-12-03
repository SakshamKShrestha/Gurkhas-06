
@echo off
setlocal
cd /d "%~dp0"
title Green Guardian Demo Reset
color 0A

echo ========================================
echo       GREEN GUARDIAN DEMO RESET
echo ========================================
echo.
echo This will clear local environmental
echo correction targets.
echo Historical records will be preserved.
echo.

choice /C YN /M "Reset demonstration conditions"

if errorlevel 2 exit /b 0

powershell -NoProfile -Command "if ((Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) -or (Get-Process sensor_simulator -ErrorAction SilentlyContinue)) {exit 1}"

if errorlevel 1 (
    echo.
    echo Green Guardian is still running.
    echo Please stop the application first.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m backend.reset_demo

if errorlevel 1 (
    echo Demo reset failed.
    pause
    exit /b 1
)

echo.
echo You can now launch Green Guardian again.
pause
