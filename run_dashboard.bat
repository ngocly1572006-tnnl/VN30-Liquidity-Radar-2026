@echo off
setlocal
cd /d "%~dp0"
title VN30 Liquidity Radar - Offline Dashboard

set "OFFLINE_MODE=true"
set "DEMO_MODE=false"
set "ENABLE_DATA_COLLECTION=false"
set "DATABASE_PATH=data/vn30_liquidity.db"

echo ========================================
echo       VN30 LIQUIDITY RADAR
echo       OFFLINE - HISTORICAL DATA
echo ========================================

if not exist ".venv\Scripts\python.exe" (
    echo Please run setup.bat first.
    pause
    exit /b 1
)

if not exist "data\vn30_liquidity.db" (
    echo Historical SQLite database not found.
    pause
    exit /b 1
)

echo No SSI API credentials required.
echo Starting offline dashboard...
echo http://localhost:8503

".venv\Scripts\python.exe" -m streamlit run app.py --server.port 8503

set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
