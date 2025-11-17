# AI 3D Vision System - Run Both Projects
# Run C++ Server and C# Client simultaneously

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "AI 3D Vision System Starting..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 1. Start C++ Server (in background)
Write-Host "[1/2] Starting C++ Server..." -ForegroundColor Yellow
$serverPath = "C:\ai_3d_vision_system_windows\cpp_server\build\bin\Release\AI3DVisionServer.exe"

if (Test-Path $serverPath) {
    $serverProcess = Start-Process -FilePath $serverPath -PassThru -WindowStyle Normal
    Write-Host "OK C++ Server started (PID: $($serverProcess.Id))" -ForegroundColor Green
    Start-Sleep -Seconds 2
} else {
    Write-Host "ERROR: Cannot find C++ Server: $serverPath" -ForegroundColor Red
    Write-Host "Please build C++ project first." -ForegroundColor Red
    exit 1
}

Write-Host ""

# 2. Start C# Client
Write-Host "[2/2] Starting C# Client..." -ForegroundColor Yellow
$clientPath = "C:\ai_3d_vision_system_windows\csharp_client\bin\Release\net8.0-windows\AI3DVisionClient.exe"

if (Test-Path $clientPath) {
    Start-Process -FilePath $clientPath -WindowStyle Normal
    Write-Host "OK C# Client started" -ForegroundColor Green
} else {
    Write-Host "ERROR: Cannot find C# Client: $clientPath" -ForegroundColor Red
    Write-Host "Please build C# project first." -ForegroundColor Red

    # Stop server process
    Stop-Process -Id $serverProcess.Id -Force
    exit 1
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Both programs are now running!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "To stop:" -ForegroundColor Yellow
Write-Host "  - Close Client window" -ForegroundColor White
Write-Host "  - Close Server window" -ForegroundColor White
Write-Host ""
