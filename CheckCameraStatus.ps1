Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

# Find the AI-Driven 3D Vision Client window
$windows = [System.Windows.Automation.AutomationElement]::RootElement.FindAll(
    [System.Windows.Automation.TreeScope]::Children,
    [System.Windows.Automation.Condition]::TrueCondition
)

$window = $null
foreach ($w in $windows) {
    if ($w.Current.Name -eq 'AI-Driven 3D Vision Client') {
        $window = $w
        break
    }
}

if (-not $window) {
    Write-Host "ERROR: Client window not found"
    exit 1
}

Write-Host "=== Camera Feed Status ===" -ForegroundColor Cyan
Write-Host ""

# Read all text elements
$textElements = $window.FindAll(
    [System.Windows.Automation.TreeScope]::Descendants,
    [System.Windows.Automation.Condition]::TrueCondition
)

$foundFPS = $false
$foundCameraPreview = $false

foreach ($element in $textElements) {
    $type = $element.Current.ControlType.ProgrammaticName
    $name = $element.Current.Name

    if ($type -eq "ControlType.Text" -and $name -ne "") {
        if ($name -match "FPS") {
            Write-Host "  $name" -ForegroundColor Yellow
            $foundFPS = $true
        }
        elseif ($name -match "Camera|camera|frame") {
            Write-Host "  $name" -ForegroundColor Yellow
            $foundCameraPreview = $true
        }
        elseif ($name -match "Photo|Stage|Angle") {
            Write-Host "  $name" -ForegroundColor Green
        }
    }
}

Write-Host ""
if ($foundFPS -and $foundCameraPreview) {
    Write-Host "Camera feed status check complete" -ForegroundColor Cyan
} else {
    Write-Host "WARNING: Camera feed information incomplete" -ForegroundColor Red
}
