@echo off
echo ========================================
echo AI 3D Vision Client Build Script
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
echo Executable location: bin\Release\net8.0-windows\AI3DVisionClient.exe
echo.
pause
