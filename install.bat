@echo off
REM Voice-Driven AI System - Installation Script

echo ============================================================
echo Voice-Driven AI System - Installation
echo ============================================================
echo.

REM Check Python installation
echo [1/5] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo.
    echo Please install Python 3.8 or higher from:
    echo https://www.python.org/downloads/
    echo.
    echo Make sure to check "Add Python to PATH" during installation
    echo.
    pause
    exit /b 1
)

python --version
echo ✓ Python is installed
echo.

REM Check pip
echo [2/5] Checking pip...
python -m pip --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: pip is not available
    echo Installing pip...
    python -m ensurepip --upgrade
)
echo ✓ pip is available
echo.

REM Create virtual environment
echo [3/5] Creating virtual environment...
if not exist "venv\" (
    python -m venv venv
    echo ✓ Virtual environment created
) else (
    echo ✓ Virtual environment already exists
)
echo.

REM Activate virtual environment
echo [4/5] Activating virtual environment...
call venv\Scripts\activate
echo ✓ Virtual environment activated
echo.

REM Install dependencies
echo [5/5] Installing dependencies...
echo This may take several minutes...
echo.

python -m pip install --upgrade pip
pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo WARNING: Some packages failed to install
    echo Please check the error messages above
    echo.
    echo Common issues:
    echo - PyAudio: Requires Visual C++ Build Tools
    echo - Torch: Try CPU-only version: pip install torch --index-url https://download.pytorch.org/whl/cpu
    echo.
) else (
    echo.
    echo ============================================================
    echo Installation Complete!
    echo ============================================================
    echo.
    echo Next steps:
    echo 1. Get your OpenAI API key from: https://platform.openai.com/api-keys
    echo 2. Edit config\config.yaml and add your API key
    echo 3. Run: cd src
    echo 4. Run: python main.py
    echo.
    echo For detailed setup guide, read SETUP_GUIDE.md
    echo.
)

pause
