# Test Boston Bottle 3D Model Display
Write-Host "=== Testing Boston Bottle 3D Model Display ===" -ForegroundColor Cyan
Write-Host ""

# Wait for UI to be ready
Write-Host "Waiting for UI to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 2

# Load UI Automation assembly
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

# Find the AI3DVisionClient window
Write-Host "Searching for AI-Driven 3D Vision Client window..." -ForegroundColor Yellow
$timeout = 10
$found = $false
for ($i = 0; $i -lt $timeout; $i++) {
    $windows = Get-Process | Where-Object { $_.MainWindowTitle -like "*AI-Driven 3D Vision Client*" }
    if ($windows) {
        $window = $windows[0]
        Write-Host "Found window: $($window.MainWindowTitle) (PID: $($window.Id))" -ForegroundColor Green
        $found = $true
        break
    }
    Start-Sleep -Seconds 1
}

if (-not $found) {
    Write-Host "ERROR: Could not find AI-Driven 3D Vision Client window!" -ForegroundColor Red
    exit 1
}

# Get automation element for the window
$windowHandle = $window.MainWindowHandle
$automation = [System.Windows.Automation.AutomationElement]::FromHandle($windowHandle)

if (-not $automation) {
    Write-Host "ERROR: Could not get automation element for window!" -ForegroundColor Red
    exit 1
}

# Find and click Stop Capture button
Write-Host "Searching for Stop Capture button..." -ForegroundColor Yellow
$buttonCondition = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::Button)
$buttons = $automation.FindAll([System.Windows.Automation.TreeScope]::Descendants, $buttonCondition)

$stopButton = $null
foreach ($button in $buttons) {
    if ($button.Current.Name -eq "Stop Capture") {
        $stopButton = $button
        Write-Host "Found Stop Capture button!" -ForegroundColor Green
        break
    }
}

if ($stopButton) {
    $invokePattern = $stopButton.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
    $invokePattern.Invoke()
    Write-Host "Stop Capture button clicked!" -ForegroundColor Green
    Start-Sleep -Seconds 2
} else {
    Write-Host "WARNING: Stop Capture button not found or not enabled!" -ForegroundColor Yellow
}

# Find and click Request 3D Reconstruction button
Write-Host "Searching for Request 3D Reconstruction button..." -ForegroundColor Yellow
$reconstructButton = $null
foreach ($button in $buttons) {
    if ($button.Current.Name -eq "Request 3D Reconstruction") {
        $reconstructButton = $button
        Write-Host "Found Request 3D Reconstruction button!" -ForegroundColor Green
        break
    }
}

if ($reconstructButton) {
    $invokePattern = $reconstructButton.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
    $invokePattern.Invoke()
    Write-Host "Request 3D Reconstruction button clicked!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Waiting 15 seconds for Boston bottle model to load..." -ForegroundColor Cyan
    Start-Sleep -Seconds 15
} else {
    Write-Host "ERROR: Request 3D Reconstruction button not found!" -ForegroundColor Red
    exit 1
}

# Check the status message
Write-Host ""
Write-Host "=== Checking UI status ===" -ForegroundColor Cyan
Write-Host ""

$textCondition = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::Text)
$textElements = $automation.FindAll([System.Windows.Automation.TreeScope]::Descendants, $textCondition)

foreach ($element in $textElements) {
    $text = $element.Current.Name
    if ($text -and $text.Trim() -ne "") {
        Write-Host "Status: $text" -ForegroundColor Gray
    }
}

Write-Host ""
Write-Host "Done! Please check the right panel to see if the Boston bottle 3D model is displayed." -ForegroundColor Yellow
Write-Host ""
