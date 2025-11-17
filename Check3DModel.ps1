# Check if 3D Model is displayed in Viewport3D
Write-Host "=== Checking 3D Model Display ===" -ForegroundColor Cyan
Write-Host ""

# Load UI Automation assembly
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

# Find the AI3DVisionClient window
Write-Host "Searching for AI-Driven 3D Vision Client window..." -ForegroundColor Yellow
$windows = Get-Process | Where-Object { $_.MainWindowTitle -like "*AI-Driven 3D Vision Client*" }

if (-not $windows) {
    Write-Host "ERROR: Could not find AI-Driven 3D Vision Client window!" -ForegroundColor Red
    exit 1
}

$window = $windows[0]
Write-Host "Found window: $($window.MainWindowTitle) (PID: $($window.Id))" -ForegroundColor Green

# Get automation element for the window
$windowHandle = $window.MainWindowHandle
$automation = [System.Windows.Automation.AutomationElement]::FromHandle($windowHandle)

if (-not $automation) {
    Write-Host "ERROR: Could not get automation element for window!" -ForegroundColor Red
    exit 1
}

# Find all text elements and display their content
Write-Host ""
Write-Host "=== Checking Status Messages ====" -ForegroundColor Cyan
Write-Host ""

$textCondition = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::Text)
$textElements = $automation.FindAll([System.Windows.Automation.TreeScope]::Descendants, $textCondition)

$statusMessages = @()

foreach ($element in $textElements) {
    $text = $element.Current.Name
    if ($text -and $text.Trim() -ne "") {
        if ($text -like "*Demo model loaded*" -or $text -like "*reconstruction complete*") {
            Write-Host "FOUND: $text" -ForegroundColor Green
            $statusMessages += $text
        }
    }
}

if ($statusMessages.Count -eq 0) {
    Write-Host "WARNING: No demo model or reconstruction messages found!" -ForegroundColor Red
} else {
    Write-Host ""
    Write-Host "SUCCESS: Demo model was loaded successfully!" -ForegroundColor Green
}

Write-Host ""
Write-Host "=== Visual Confirmation Required ====" -ForegroundColor Yellow
Write-Host "Please manually check the right panel of the application window." -ForegroundColor Yellow
Write-Host "You should see a GREEN CUBE displayed in the 3D viewport." -ForegroundColor Yellow
Write-Host ""
Write-Host "If you see the green cube, the 3D model display is working correctly!" -ForegroundColor Green
Write-Host "If you DON'T see the green cube, there may be an issue with the viewport rendering." -ForegroundColor Red
Write-Host ""
