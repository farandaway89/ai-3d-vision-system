@echo off
REM AI-Driven 3D Vision System - Windows Startup Script
REM 전체 시스템을 실행하는 배치 파일

echo ============================================================
echo AI-Driven 3D Vision System
echo ============================================================
echo.

cd /d "%~dp0"

REM 1. 서버 실행 확인
echo [1/4] Checking server status...
netstat -an | findstr "8888" >nul
if %errorlevel% equ 0 (
    echo Server is already running on port 8888
) else (
    echo Starting Python test server...
    start "Test Server" cmd /k "cd python_capture && python test_server.py"
    timeout /t 3 /nobreak >nul
    echo Test server started in new window
)

REM 2. MySQL 확인 (선택사항)
echo.
echo [2/4] MySQL Database status...
netstat -an | findstr "3300" >nul
if %errorlevel% equ 0 (
    echo MySQL is running on port 3300
) else (
    echo Warning: MySQL may not be running on port 3300
)

REM 3. 실행 모드 선택
echo.
echo [3/4] Select execution mode:
echo   1. System Test Mode
echo   2. Single Frame Capture
echo   3. Continuous Capture (30 FPS)
echo   4. Exit
echo.
set /p choice="Enter choice (1-4): "

if "%choice%"=="1" (
    echo.
    echo [4/4] Running system tests...
    cd python_capture
    python main.py --test-mode
    cd ..
) else if "%choice%"=="2" (
    echo.
    echo [4/4] Running single frame capture...
    cd python_capture
    python main.py --single-frame
    cd ..
) else if "%choice%"=="3" (
    echo.
    set /p session_id="Enter session ID (or press Enter for 'default_session'): "
    if "%session_id%"=="" set session_id=default_session
    echo [4/4] Starting continuous capture (Session: %session_id%)...
    echo Press Ctrl+C to stop
    cd python_capture
    python main.py --session-id %session_id%
    cd ..
) else (
    echo Exiting...
    exit /b
)

echo.
echo ============================================================
echo System execution completed
echo ============================================================
pause
