@echo off
REM Voice AI Database System - Quick Production Setup Script
REM Installs all dependencies and prepares the system for production

echo ========================================
echo Voice AI Database System
echo Quick Production Setup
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

echo Step 1: Installing production dependencies...
echo This may take a few minutes...
echo.

pip install flask-limiter python-dotenv waitress APScheduler openpyxl --quiet
if errorlevel 1 (
    echo [WARNING] Some packages failed to install individually
    echo Trying to install all dependencies from requirements.txt...
    pip install -r requirements.txt
) else (
    echo [OK] Production dependencies installed successfully
)

echo.
echo Step 2: Creating environment configuration...
echo.

if not exist .env (
    if exist .env.example (
        copy .env.example .env
        echo [OK] .env file created from template
        echo.
        echo [IMPORTANT] Please configure the following in .env:
        echo   1. SECRET_KEY - Generate with: python -c "import secrets; print(secrets.token_hex(32))"
        echo   2. JWT_SECRET_KEY - Generate another unique key
        echo   3. SMTP credentials (for email reports)
        echo.
    ) else (
        echo [WARNING] .env.example not found, skipping .env creation
    )
) else (
    echo [OK] .env file already exists
)

echo Step 3: Creating necessary directories...
if not exist data mkdir data
if not exist logs mkdir logs
if not exist uploads mkdir uploads
if not exist exports mkdir exports
echo [OK] Directories created
echo.

echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo   1. Edit .env file and configure:
echo      - SECRET_KEY and JWT_SECRET_KEY
echo      - SMTP credentials
echo.
echo   2. Start production server:
echo      - Run: python production_server.py
echo      - Or run: start_production.bat
echo.
echo   3. Access application at: http://localhost:5000
echo.
echo See DEPLOYMENT.md for detailed instructions
echo ========================================
pause
