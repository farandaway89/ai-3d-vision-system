# AI-Driven 3D Vision System - PowerShell Startup Script
# 전체 시스템을 실행하는 PowerShell 스크립트

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "AI-Driven 3D Vision System" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

# 1. 서버 실행 확인
Write-Host "[1/4] Checking server status..." -ForegroundColor Yellow
$serverRunning = (Get-NetTCPConnection -LocalPort 8888 -ErrorAction SilentlyContinue) -ne $null

if ($serverRunning) {
    Write-Host "✓ Server is already running on port 8888" -ForegroundColor Green
} else {
    Write-Host "Starting Python test server..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$projectRoot\python_capture'; python test_server.py" -WindowStyle Normal
    Start-Sleep -Seconds 3
    
    $serverRunning = (Get-NetTCPConnection -LocalPort 8888 -ErrorAction SilentlyContinue) -ne $null
    if ($serverRunning) {
        Write-Host "✓ Test server started" -ForegroundColor Green
    } else {
        Write-Host "⚠ Failed to start server, continuing anyway..." -ForegroundColor Yellow
    }
}

# 2. MySQL 확인
Write-Host ""
Write-Host "[2/4] MySQL Database status..." -ForegroundColor Yellow
$mysqlRunning = (Get-NetTCPConnection -LocalPort 3300 -ErrorAction SilentlyContinue) -ne $null

if ($mysqlRunning) {
    Write-Host "✓ MySQL is running on port 3300" -ForegroundColor Green
} else {
    Write-Host "⚠ MySQL may not be running on port 3300" -ForegroundColor Yellow
}

# 3. 실행 모드 선택
Write-Host ""
Write-Host "[3/4] Select execution mode:" -ForegroundColor Yellow
Write-Host "  1. System Test Mode"
Write-Host "  2. Single Frame Capture"
Write-Host "  3. Continuous Capture (30 FPS)"
Write-Host "  4. Exit"
Write-Host ""
$choice = Read-Host "Enter choice (1-4)"

# 4. 실행
Write-Host ""
Write-Host "[4/4] Executing..." -ForegroundColor Yellow

Set-Location "$projectRoot\python_capture"

switch ($choice) {
    "1" {
        Write-Host "Running system tests..." -ForegroundColor Cyan
        python main.py --test-mode
    }
    "2" {
        Write-Host "Running single frame capture..." -ForegroundColor Cyan
        python main.py --single-frame
    }
    "3" {
        $sessionId = Read-Host "Enter session ID (or press Enter for 'default_session')"
        if ([string]::IsNullOrWhiteSpace($sessionId)) {
            $sessionId = "default_session"
        }
        Write-Host "Starting continuous capture (Session: $sessionId)..." -ForegroundColor Cyan
        Write-Host "Press Ctrl+C to stop" -ForegroundColor Yellow
        python main.py --session-id $sessionId
    }
    default {
        Write-Host "Exiting..." -ForegroundColor Yellow
        exit
    }
}

Set-Location $projectRoot

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "System execution completed" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
