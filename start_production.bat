@echo off
REM Voice AI Database System - Production Server Startup Script
REM Windows Batch Script for starting the production server

echo ========================================
echo Voice AI Database System
echo Production Server Startup
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://www.python.org/
    pause
    exit /b 1
)

echo [OK] Python found
echo.

REM Check if .env file exists
if not exist .env (
    echo [WARNING] .env file not found!
    echo.
    echo Creating .env from template...
    if exist .env.example (
        copy .env.example .env
        echo.
        echo [OK] .env file created from .env.example
        echo [IMPORTANT] Please edit .env file and configure:
        echo   - SECRET_KEY and JWT_SECRET_KEY
        echo   - SMTP credentials for email reports
        echo   - Other production settings
        echo.
        echo Press any key to open .env in notepad, or Ctrl+C to exit...
        pause >nul
        notepad .env
    ) else (
        echo [ERROR] .env.example template not found!
        echo Please create a .env file with your configuration
        pause
        exit /b 1
    )
)

echo [OK] .env file found
echo.

REM Check if virtual environment exists
if not exist venv (
    echo [WARNING] Virtual environment not found
    echo Creating virtual environment...
    python -m venv venv
    echo [OK] Virtual environment created
    echo.
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo [ERROR] Failed to activate virtual environment
    pause
    exit /b 1
)

echo [OK] Virtual environment activated
echo.

REM Install/upgrade dependencies
echo Checking dependencies...
pip install -r requirements.txt --quiet --upgrade
if errorlevel 1 (
    echo [WARNING] Some dependencies failed to install
    echo Continuing anyway...
) else (
    echo [OK] Dependencies installed
)
echo.

REM Create necessary directories
if not exist data mkdir data
if not exist logs mkdir logs
if not exist uploads mkdir uploads
if not exist exports mkdir exports
echo [OK] Directories created/verified
echo.

REM Set production environment
set FLASK_ENV=production

echo Starting production server...
echo.
echo ========================================
echo.

REM Start the production server
python production_server.py

REM If server exits, show this message
echo.
echo ========================================
echo Server stopped
echo ========================================
pause
