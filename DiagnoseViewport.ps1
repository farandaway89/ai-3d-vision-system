# Diagnose Viewport3D Setup
Write-Host "=== Diagnosing Viewport3D Setup ===" -ForegroundColor Cyan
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
Write-Host "=== All Text Elements in Window ===" -ForegroundColor Cyan
Write-Host ""

$textCondition = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::Text)
$textElements = $automation.FindAll([System.Windows.Automation.TreeScope]::Descendants, $textCondition)

$statusMessages = @()

foreach ($element in $textElements) {
    $text = $element.Current.Name
    if ($text -and $text.Trim() -ne "") {
        Write-Host "$text" -ForegroundColor Gray
        $statusMessages += $text
    }
}

Write-Host ""
Write-Host "=== Checking for Viewport3D-related messages ===" -ForegroundColor Cyan
Write-Host ""

$viewportKeywords = @("Viewport", "SetupViewport", "FOUND", "searching", "Loaded", "setup")
$foundViewportMessages = $false

foreach ($keyword in $viewportKeywords) {
    $matches = $statusMessages | Where-Object { $_ -like "*$keyword*" }
    if ($matches) {
        Write-Host "Found messages containing '$keyword':" -ForegroundColor Yellow
        foreach ($match in $matches) {
            Write-Host "  - $match" -ForegroundColor Green
        }
        $foundViewportMessages = $true
    }
}

if (-not $foundViewportMessages) {
    Write-Host "WARNING: No Viewport3D-related messages found!" -ForegroundColor Red
    Write-Host "This indicates that SetupViewport() may not have been called." -ForegroundColor Red
}

Write-Host ""
Write-Host "=== Checking for Model-related messages ===" -ForegroundColor Cyan
Write-Host ""

$modelKeywords = @("Model", "geometry", "positions", "UpdateModelVisual", "3D")
$foundModelMessages = $false

foreach ($keyword in $modelKeywords) {
    $matches = $statusMessages | Where-Object { $_ -like "*$keyword*" }
    if ($matches) {
        Write-Host "Found messages containing '$keyword':" -ForegroundColor Yellow
        foreach ($match in $matches) {
            Write-Host "  - $match" -ForegroundColor Green
        }
        $foundModelMessages = $true
    }
}

Write-Host ""
Write-Host "=== Diagnosis Complete ===" -ForegroundColor Cyan
Write-Host ""
