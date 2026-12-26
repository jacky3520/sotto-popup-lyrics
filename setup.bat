@echo off
title Sotto Setup
cd /d "%~dp0"

echo.
echo   Setting up Sotto...
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo   [!] Python 3.10+ was not found.
    echo   Opening https://www.python.org/downloads/
    echo   Please install Python ^(check "Add python.exe to PATH"^), then run setup.bat again.
    start "" "https://www.python.org/downloads/"
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo   Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo   [!] Could not create .venv
        pause
        exit /b 1
    )
)

echo   Installing dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
".venv\Scripts\python.exe" -m pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo   [!] Package installation failed. Check your internet connection and try again.
    pause
    exit /b 1
)

echo.
echo   All set! Starting Sotto...
start "" ".venv\Scripts\pythonw.exe" main.py --follow-spotify
echo.
timeout /t 2 >nul
exit /b 0
