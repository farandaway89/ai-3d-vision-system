# Test New 3D Viewer UI
Write-Host "=== Testing New 3D Viewer UI ===" -ForegroundColor Cyan
Write-Host ""

# Step 1: Clean up processes
Write-Host "[1/5] Cleaning up existing processes..." -ForegroundColor Yellow
Stop-Process -Name AI3DVisionServer -Force -ErrorAction SilentlyContinue
Stop-Process -Name AI3DVisionClient -Force -ErrorAction SilentlyContinue
Stop-Process -Name python -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# Step 2: Start C++ Server
Write-Host "[2/5] Starting C++ Server..." -ForegroundColor Yellow
$serverPath = "C:\ai_3d_vision_system_windows\cpp_server\build\bin\Release"
Start-Process -FilePath "$serverPath\AI3DVisionServer.exe" -WorkingDirectory $serverPath -WindowStyle Normal
Start-Sleep -Seconds 3

# Step 3: Start Basler Camera Stream
Write-Host "[3/5] Starting Basler Camera Stream (3 second interval)..." -ForegroundColor Yellow
$pythonCapturePath = "C:\ai_3d_vision_system_windows\python_capture"
Start-Process -FilePath "python" -ArgumentList "basler_camera_stream.py --fps 0.33" -WorkingDirectory $pythonCapturePath -WindowStyle Normal
Start-Sleep -Seconds 3

# Step 4: Start C# Client
Write-Host "[4/5] Starting C# Client..." -ForegroundColor Yellow
$clientPath = "C:\ai_3d_vision_system_windows\csharp_client\bin\Debug\net8.0-windows"
Start-Process -FilePath "$clientPath\AI3DVisionClient.exe" -WorkingDirectory $clientPath -WindowStyle Normal
Start-Sleep -Seconds 2

# Step 5: Instructions
Write-Host ""
Write-Host "[5/5] Test Instructions:" -ForegroundColor Green
Write-Host "  1. Click 'Connect' button in client" -ForegroundColor White
Write-Host "  2. Verify camera preview appears in center panel" -ForegroundColor White
Write-Host "  3. Click 'Start Capture' button" -ForegroundColor White
Write-Host "  4. Wait a moment, then click 'Stop Capture'" -ForegroundColor White
Write-Host "  5. Click '3D Reconstruction' button" -ForegroundColor White
Write-Host "  6. Verify:" -ForegroundColor White
Write-Host "     - Left bottom panel shows '3D 모델 생성 중...'" -ForegroundColor Cyan
Write-Host "     - After 10 seconds, Python viewer window opens (maximized)" -ForegroundColor Cyan
Write-Host "     - Left bottom panel shows '3D 모델 완성'" -ForegroundColor Cyan
Write-Host ""
Write-Host "=== All processes started successfully ===" -ForegroundColor Green
Write-Host ""
