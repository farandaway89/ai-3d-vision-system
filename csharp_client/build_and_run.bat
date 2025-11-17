@echo off
echo ========================================
echo AI 3D Vision Client - Build and Run
echo ========================================
echo.

REM Check if .NET SDK is installed
dotnet --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] .NET SDK is not installed!
    echo Please install .NET 8.0 SDK from https://dotnet.microsoft.com/download
    pause
    exit /b 1
)

echo [INFO] .NET SDK version:
dotnet --version
echo.

cd /d "%~dp0"

REM Close existing instance if running
echo [INFO] Checking for running instances...
taskkill /F /IM AI3DVisionClient.exe >nul 2>&1
if %errorlevel% equ 0 (
    echo [INFO] Closed existing instance
    timeout /t 1 /nobreak >nul
)

echo [INFO] Restoring NuGet packages...
dotnet restore
if %errorlevel% neq 0 (
    echo [ERROR] Failed to restore packages
    pause
    exit /b 1
)

echo.
echo [INFO] Building project...
dotnet build --configuration Release
if %errorlevel% neq 0 (
    echo [ERROR] Build failed!
    pause
    exit /b 1
)

echo.
echo [SUCCESS] Build completed successfully!
echo.

REM Check if executable exists
if not exist "bin\Release\net8.0-windows\AI3DVisionClient.exe" (
    echo [ERROR] Executable not found: bin\Release\net8.0-windows\AI3DVisionClient.exe
    pause
    exit /b 1
)

echo [INFO] Starting AI 3D Vision Client...
echo.

cd bin\Release\net8.0-windows
start AI3DVisionClient.exe

echo [INFO] Application started!
echo.
echo Executable location: %CD%\AI3DVisionClient.exe
echo.
timeout /t 2 /nobreak >nul
