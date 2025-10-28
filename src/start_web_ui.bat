@echo off
echo ============================================================
echo           Starting Voice AI Web UI
echo ============================================================
echo.
echo Web UI will open in your browser...
echo.
echo Press Ctrl+C to stop the server
echo ============================================================
echo.

cd /d "%~dp0"
py web_app.py

pause
