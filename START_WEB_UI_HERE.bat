@echo off
title Voice AI Web Server
color 0A

echo.
echo ============================================================
echo          VOICE AI DATABASE SYSTEM - WEB SERVER
echo ============================================================
echo.
echo [STEP 1] Navigating to project directory...
cd /d "%~dp0\src"
echo           Done!
echo.
echo [STEP 2] Starting web server...
echo.
echo ============================================================
echo.
echo          Server will start in a moment...
echo.
echo          IMPORTANT: Keep this window OPEN!
echo          Close it only when you're done using the web UI
echo.
echo ============================================================
echo.
echo [STEP 3] Once you see "Running on http://127.0.0.1:5000"
echo          Open your browser and go to:
echo.
echo          http://localhost:5000
echo.
echo ============================================================
echo.

py web_app.py

echo.
echo.
echo ============================================================
echo          Web server stopped
echo ============================================================
echo.
pause
