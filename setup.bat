
@echo off
setlocal
cd /d "%~dp0"
title VN30 Liquidity Radar - Setup

echo ========================================
echo       VN30 LIQUIDITY RADAR
echo       Environment Setup
echo ========================================

if not exist ".venv\Scripts\python.exe" (
    echo Creating Python environment...
    py -3.12 -m venv .venv
    if errorlevel 1 goto error
)

set "REQ=requirements.txt"

if exist "requirements-lock.txt" (
    set "REQ=requirements-lock.txt"
)

if not exist "%REQ%" goto error

echo Installing dependencies...
".venv\Scripts\python.exe" -m pip install -r "%REQ%"
if errorlevel 1 goto error

echo Checking dependencies...
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto error

echo ========================================
echo Installation successful.
echo Run run_dashboard.bat to start.
echo ========================================

pause
exit /b 0

:error
echo Installation failed.
echo Check Python 3.12 and the error above.
pause
exit /b 1
