@echo off
REM Voice-Driven AI System - Quick Launch Script

echo ========================================
echo Voice-Driven AI System
echo ========================================
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
    echo Virtual environment created!
    echo.
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate

REM Check if dependencies are installed
echo Checking dependencies...
pip show openai-whisper >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements.txt
)

echo.
echo Starting Voice-Driven AI System...
echo.

REM Run the application
cd src
python main.py

REM Deactivate virtual environment
deactivate

pause
