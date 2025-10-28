@echo off
echo.
echo ============================================================
echo           Opening Voice AI Database System
echo ============================================================
echo.
echo Server should be running at: http://localhost:5000
echo.
echo Opening in your default browser...
echo.
timeout /t 2 /nobreak >nul
start http://localhost:5000
echo.
echo Browser opened!
echo.
echo If server is not running, run: START_WEB_UI_HERE.bat
echo.
pause
