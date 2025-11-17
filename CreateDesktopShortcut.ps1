# Create Desktop Shortcut for AI 3D Vision System
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("C:\Users\Dave\Desktop\AI 3D Vision System.lnk")
$Shortcut.TargetPath = "C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
$Shortcut.Arguments = '-ExecutionPolicy Bypass -File "C:\ai_3d_vision_system_windows\TestNewUI.ps1"'
$Shortcut.WorkingDirectory = "C:\ai_3d_vision_system_windows"
$Shortcut.IconLocation = "C:\Windows\System32\imageres.dll,1"
$Shortcut.Description = "AI 3D Vision System - Auto Start All Components"
$Shortcut.Save()

Write-Host "=== Desktop Shortcut Created Successfully ===" -ForegroundColor Green
Write-Host ""
Write-Host "Shortcut Details:" -ForegroundColor Cyan
Write-Host "  Name: AI 3D Vision System" -ForegroundColor White
Write-Host "  Target: TestNewUI.ps1" -ForegroundColor White
Write-Host "  Execution Order:" -ForegroundColor White
Write-Host "    1. C++ Server (3 second wait)" -ForegroundColor Yellow
Write-Host "    2. Basler Camera Stream (3 second wait)" -ForegroundColor Yellow
Write-Host "    3. C# Client" -ForegroundColor Yellow
Write-Host ""
Write-Host "You can now double-click the desktop icon to start the system!" -ForegroundColor Green
