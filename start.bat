@echo off
echo ========================================
echo Discord Moderation Bot - Quick Start
echo ========================================
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo Error: Failed to create virtual environment
        echo Make sure Python 3.10+ is installed
        pause
        exit /b 1
    )
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Check if .env exists
if not exist ".env" (
    echo.
    echo WARNING: .env file not found!
    echo Please copy .env.example to .env and configure it.
    echo.
    pause
    exit /b 1
)

REM Install/update dependencies
echo.
echo Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo Error: Failed to install dependencies
    pause
    exit /b 1
)

REM Ask what to run
echo.
echo What would you like to run?
echo 1. Bot only
echo 2. Dashboard only
echo 3. Both (in separate windows)
echo.
set /p choice="Enter your choice (1-3): "

if "%choice%"=="1" (
    echo.
    echo Starting Discord Bot...
    python bot/main.py
) else if "%choice%"=="2" (
    echo.
    echo Starting Dashboard...
    python dashboard/main.py
) else if "%choice%"=="3" (
    echo.
    echo Starting both services...
    start "Discord Bot" cmd /k "venv\Scripts\activate.bat && python bot/main.py"
    start "Discord Dashboard" cmd /k "venv\Scripts\activate.bat && python dashboard/main.py"
    echo.
    echo Both services started in separate windows!
    echo Press any key to exit this window...
    pause >nul
) else (
    echo Invalid choice!
    pause
    exit /b 1
)
