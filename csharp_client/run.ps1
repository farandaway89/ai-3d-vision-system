# AI 3D Vision Client Run Script (PowerShell)
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "AI 3D Vision Client Run Script" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Get script directory
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath

# Check if build exists
$exePath = Join-Path $scriptPath "bin\Release\net8.0-windows\AI3DVisionClient.exe"
if (-not (Test-Path $exePath)) {
    Write-Host "[WARNING] Build not found. Building now..." -ForegroundColor Yellow
    & "$scriptPath\build.ps1"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERROR] Build failed. Cannot run." -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
}

Write-Host "[INFO] Starting AI 3D Vision Client..." -ForegroundColor Green
Write-Host ""

$exeDir = Join-Path $scriptPath "bin\Release\net8.0-windows"
Set-Location $exeDir
Start-Process "AI3DVisionClient.exe"

Write-Host ""
Write-Host "[INFO] Application started!" -ForegroundColor Green
Write-Host ""
