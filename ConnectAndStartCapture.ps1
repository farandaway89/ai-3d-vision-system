Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

Write-Host "Waiting for UI to be ready..."
Start-Sleep -Seconds 1

# Find the AI3DVisionClient window by exact name
Write-Host "Searching for AI-Driven 3D Vision Client window..."
$windows = [System.Windows.Automation.AutomationElement]::RootElement.FindAll(
    [System.Windows.Automation.TreeScope]::Children,
    [System.Windows.Automation.Condition]::TrueCondition
)

$window = $null
foreach ($w in $windows) {
    if ($w.Current.Name -eq 'AI-Driven 3D Vision Client') {
        $window = $w
        Write-Host "Found window: $($w.Current.Name) (PID: $($w.Current.ProcessId))"
        break
    }
}

if (-not $window) {
    Write-Host "ERROR: AI-Driven 3D Vision Client window not found"
    exit 1
}

# Find Connect button
Write-Host "Searching for Connect to Server button..."
$connectCondition = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::NameProperty,
    'Connect to Server'
)
$connectButton = $window.FindFirst(
    [System.Windows.Automation.TreeScope]::Descendants,
    $connectCondition
)

if ($connectButton -and $connectButton.Current.IsEnabled) {
    Write-Host "Found Connect button, clicking..."
    try {
        $invokePattern = $connectButton.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
        $invokePattern.Invoke()
        Write-Host "Connect button clicked!"
        Start-Sleep -Seconds 3
    } catch {
        Write-Host "ERROR: Failed to click Connect button: $_"
        exit 1
    }
} else {
    Write-Host "Connect button not found or not enabled"
}

# Wait for Start Capture button to become enabled
Write-Host "Waiting for Start Capture button to become enabled..."
$maxWaitTime = 10
$startTime = Get-Date

$startButton = $null
$isEnabled = $false

while (((Get-Date) - $startTime).TotalSeconds -lt $maxWaitTime) {
    $startCondition = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::NameProperty,
        'Start Capture'
    )
    $startButton = $window.FindFirst(
        [System.Windows.Automation.TreeScope]::Descendants,
        $startCondition
    )

    if ($startButton -and $startButton.Current.IsEnabled) {
        $isEnabled = $true
        Write-Host "Start Capture button is now enabled!"
        break
    }

    Start-Sleep -Milliseconds 500
}

if ($isEnabled -and $startButton) {
    Write-Host "Clicking Start Capture button..."
    try {
        $invokePattern = $startButton.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
        $invokePattern.Invoke()
        Write-Host "Start Capture button clicked!"
        Write-Host ""
        Write-Host "=== Waiting 3 seconds to allow camera feed to start ===" -ForegroundColor Green
        Start-Sleep -Seconds 3
    } catch {
        Write-Host "ERROR: Failed to click Start Capture button: $_"
        exit 1
    }
} else {
    Write-Host "ERROR: Start Capture button did not become enabled within $maxWaitTime seconds"
    exit 1
}

Write-Host ""
Write-Host "=== Checking UI status ===" -ForegroundColor Cyan

# Read text elements to verify state
$textElements = $window.FindAll(
    [System.Windows.Automation.TreeScope]::Descendants,
    [System.Windows.Automation.Condition]::TrueCondition
)

Write-Host ""
foreach ($element in $textElements) {
    $type = $element.Current.ControlType.ProgrammaticName
    $name = $element.Current.Name

    if ($type -eq "ControlType.Text" -and $name -ne "") {
        # Look for specific status indicators
        if ($name -match "FPS|Camera|Stage|Photo|Angle") {
            Write-Host "Status: $name" -ForegroundColor Yellow
        }
    }
}

Write-Host ""
Write-Host "Done!" -ForegroundColor Green
