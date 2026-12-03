
@echo off
setlocal
cd /d "%~dp0"
title Green Guardian Launcher
color 0A

echo ========================================
echo         GREEN GUARDIAN
echo   Intelligent Greenhouse Management
echo ========================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo Python environment not found.
    pause
    exit /b 1
)

if not exist ".env" (
    echo Application configuration not found.
    pause
    exit /b 1
)

if not exist "build\sensor_simulator.exe" (
    echo Sensor simulator not found.
    pause
    exit /b 1
)

powershell -NoProfile -Command "if ((Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) -or (Get-Process sensor_simulator -ErrorAction SilentlyContinue)) {exit 1}"

if errorlevel 1 (
    echo Green Guardian or another service is already running.
    echo Stop the existing application before restarting.
    pause
    exit /b 1
)

echo Starting Green Guardian backend...

start "Green Guardian Backend" /min ".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

echo Checking backend availability...

powershell -NoProfile -Command "$ready=$false; for($i=0;$i -lt 60;$i++){try{$r=Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 2; if($r.status -eq 'healthy'){$ready=$true;break}}catch{}; Start-Sleep -Seconds 1}; if(-not $ready){exit 1}"

if errorlevel 1 (
    echo Backend failed to become available.
    pause
    exit /b 1
)

echo Starting sensor simulator...

start "Green Guardian Simulator" /min ".venv\Scripts\python.exe" -c "from dotenv import load_dotenv; import subprocess; load_dotenv('.env', override=True); subprocess.run([r'build\sensor_simulator.exe'])"

echo Opening Green Guardian...

start "" "http://127.0.0.1:8000/login.html"

echo.
echo Green Guardian launched successfully.
exit /b 0
