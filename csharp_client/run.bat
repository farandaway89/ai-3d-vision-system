@echo off
echo ========================================
echo AI 3D Vision Client Run Script
echo ========================================
echo.

cd /d "%~dp0"

REM Check if build exists
if not exist "bin\Release\net8.0-windows\AI3DVisionClient.exe" (
    echo [WARNING] Build not found. Building now...
    call build.bat
    if %errorlevel% neq 0 (
        echo [ERROR] Build failed. Cannot run.
        pause
        exit /b 1
    )
)

echo [INFO] Starting AI 3D Vision Client...
echo.

cd bin\Release\net8.0-windows
start AI3DVisionClient.exe

echo.
echo [INFO] Application started!
echo.
