@echo off
echo ========================================
echo Starting C# Compatible Test Server
echo ========================================
echo.

cd /d "%~dp0"

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed!
    echo Please install Python 3.8 or higher
    pause
    exit /b 1
)

echo [INFO] Python version:
python --version
echo.

echo [INFO] Starting test server on port 8888...
echo [INFO] Server will listen for C# client connections
echo [INFO] Press Ctrl+C to stop the server
echo.
echo ========================================
echo.

cd python_capture
python csharp_server.py

pause
