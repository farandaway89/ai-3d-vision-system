Write-Host "=== AI 3D Vision System 자동 시작 ===" -ForegroundColor Cyan
Write-Host ""

# 1단계: Python 카메라 스트림 시작
Write-Host "1. Python 카메라 스트림 시작 중..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd C:\ai_3d_vision_system_windows\python_capture; python basler_camera_stream.py --fps 10" -WindowStyle Normal
Start-Sleep -Seconds 2

# 2단계: C++ 서버 시작
Write-Host "2. C++ 서버 시작 중..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd C:\ai_3d_vision_system_windows\cpp_server\build\bin\Release; .\AI3DVisionServer.exe" -WindowStyle Normal
Start-Sleep -Seconds 3

# 3단계: C# 클라이언트 시작
Write-Host "3. C# 클라이언트 시작 중..." -ForegroundColor Yellow
Start-Process "C:\ai_3d_vision_system_windows\csharp_client\bin\Release\net8.0-windows\AI3DVisionClient.exe"
Start-Sleep -Seconds 2

Write-Host ""
Write-Host "=== 모든 컴포넌트 시작 완료 ===" -ForegroundColor Green
Write-Host ""
Write-Host "실행 순서:"
Write-Host "  1. Python 카메라 스트림 (10 FPS)"
Write-Host "  2. C++ 서버 (포트 8888)"
Write-Host "  3. C# 클라이언트"
Write-Host ""
Write-Host "클라이언트에서 'Connect to Server' 버튼을 클릭하세요."
Write-Host ""

# 연결 자동화 (선택사항)
$autoConnect = Read-Host "자동으로 연결하시겠습니까? (Y/N)"
if ($autoConnect -eq "Y" -or $autoConnect -eq "y") {
    Write-Host "5초 후 자동 연결을 시도합니다..." -ForegroundColor Cyan
    Start-Sleep -Seconds 5
    & "C:\ai_3d_vision_system_windows\ConnectAndStartCapture.ps1"
}
