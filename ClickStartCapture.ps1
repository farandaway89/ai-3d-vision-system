Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

Write-Host "Finding AI3DVisionClient window..."
$windows = [System.Windows.Automation.AutomationElement]::RootElement.FindAll(
    [System.Windows.Automation.TreeScope]::Children,
    [System.Windows.Automation.Condition]::TrueCondition
)

$window = $null
foreach ($w in $windows) {
    if ($w.Current.Name -match 'AI.*3D.*Vision|AI3DVisionClient') {
        $window = $w
        Write-Host "Found window: $($w.Current.Name)"
        break
    }
}

if (-not $window) {
    Write-Host "ERROR: Window not found"
    exit 1
}

# Find Start Capture button
Write-Host "Searching for Start Capture button..."
$startCondition = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::NameProperty,
    'Start Capture'
)
$startButton = $window.FindFirst(
    [System.Windows.Automation.TreeScope]::Descendants,
    $startCondition
)

if ($startButton -and $startButton.Current.IsEnabled) {
    Write-Host "Found Start Capture button, clicking..."
    try {
        $invokePattern = $startButton.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
        $invokePattern.Invoke()
        Write-Host "Start Capture button clicked successfully!"
        Start-Sleep -Seconds 2
    } catch {
        Write-Host "ERROR: Failed to click Start Capture button: $_"
        exit 1
    }
} else {
    Write-Host "ERROR: Start Capture button not found or not enabled"
    exit 1
}

Write-Host ""
Write-Host "=== Camera preview should now be visible ==="
