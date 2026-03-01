@echo off
TITLE Farm-to-Market App Launcher
CLS

ECHO ========================================================
ECHO       FARM-TO-MARKET APP LAUNCHER
ECHO ========================================================
ECHO.
ECHO  1. Start Local Demo (Private, fast)
ECHO     - Runs on your PC only.
ECHO     - Link: http://127.0.0.1:5000
ECHO.
ECHO  2. Generate Public Link (Shareable)
ECHO     - Creates a link you can send to others.
ECHO     - Requires Internet.
ECHO.
ECHO ========================================================
ECHO.

SET /P S="Select an option (1 or 2): "

IF "%S%"=="1" (
    ECHO.
    ECHO Starting Local App...
    ECHO Open your browser to: http://127.0.0.1:5000
    python app.py
)

IF "%S%"=="2" (
    ECHO.
    ECHO Starting App with Public Tunnel...
    python share_app.py
)

PAUSE
