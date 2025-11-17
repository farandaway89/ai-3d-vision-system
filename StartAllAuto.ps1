Write-Host "=== AI 3D Vision System Auto Start ===" -ForegroundColor Cyan
Write-Host ""

# Clean up existing processes
Write-Host "Cleaning up existing processes..." -ForegroundColor Yellow
Stop-Process -Name "AI3DVisionServer" -Force -ErrorAction SilentlyContinue
Stop-Process -Name "AI3DVisionClient" -Force -ErrorAction SilentlyContinue
Stop-Process -Name "python" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# Step 1: Start Python camera stream
Write-Host "1. Starting Python camera stream..." -ForegroundColor Green
$pythonJob = Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd C:\ai_3d_vision_system_windows\python_capture; python basler_camera_stream.py --fps 10" -WindowStyle Minimized -PassThru
Write-Host "   - PID: $($pythonJob.Id)" -ForegroundColor Gray
Start-Sleep -Seconds 3

# Step 2: Start C++ server
Write-Host "2. Starting C++ server..." -ForegroundColor Green
$serverJob = Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd C:\ai_3d_vision_system_windows\cpp_server\build\bin\Release; .\AI3DVisionServer.exe" -WindowStyle Minimized -PassThru
Write-Host "   - PID: $($serverJob.Id)" -ForegroundColor Gray
Start-Sleep -Seconds 4

# Step 3: Start C# client
Write-Host "3. Starting C# client..." -ForegroundColor Green
$clientJob = Start-Process "C:\ai_3d_vision_system_windows\csharp_client\bin\Release\net8.0-windows\AI3DVisionClient.exe" -PassThru
Write-Host "   - PID: $($clientJob.Id)" -ForegroundColor Gray
Start-Sleep -Seconds 3

# Step 4: Auto connect
Write-Host "4. Connecting to server and starting camera..." -ForegroundColor Green
Start-Sleep -Seconds 2
& "C:\ai_3d_vision_system_windows\ConnectAndStartCapture.ps1"

Write-Host ""
Write-Host "=== System Ready! ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "Running components:" -ForegroundColor White
Write-Host "  - Python camera stream (PID: $($pythonJob.Id))" -ForegroundColor Gray
Write-Host "  - C++ server (PID: $($serverJob.Id))" -ForegroundColor Gray
Write-Host "  - C# client (PID: $($clientJob.Id))" -ForegroundColor Gray
Write-Host ""
Write-Host "Camera feed: Streaming at 10 FPS" -ForegroundColor Green
Write-Host "Ready to start capture!" -ForegroundColor Yellow
Write-Host ""
