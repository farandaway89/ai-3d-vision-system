Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

Write-Host "Finding AI3DVisionClient window..."
$windows = [System.Windows.Automation.AutomationElement]::RootElement.FindAll(
    [System.Windows.Automation.TreeScope]::Children,
    [System.Windows.Automation.Condition]::TrueCondition
)

$window = $null
foreach ($w in $windows) {
    if ($w.Current.Name -match 'AI.*3D.*Vision.*Client') {
        $window = $w
        Write-Host "Found window: $($w.Current.Name)"
        break
    }
}

if (-not $window) {
    Write-Host "ERROR: Window not found"
    exit 1
}

# Find and click Dismiss button if visible
Write-Host "Looking for Dismiss button..."
$dismissCondition = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::NameProperty,
    'Dismiss'
)
$dismissButton = $window.FindFirst(
    [System.Windows.Automation.TreeScope]::Descendants,
    $dismissCondition
)

if ($dismissButton -and $dismissButton.Current.IsEnabled) {
    Write-Host "Found Dismiss button, clicking..."
    try {
        $invokePattern = $dismissButton.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
        $invokePattern.Invoke()
        Write-Host "Dismiss button clicked!"
        Start-Sleep -Milliseconds 500
    } catch {
        Write-Host "Warning: Could not click Dismiss button: $_"
    }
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
    Write-Host "ERROR: Connect button not found or not enabled"
    exit 1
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
        Write-Host "SUCCESS! Start Capture button is now enabled!"
        break
    }

    Start-Sleep -Milliseconds 500
}

if ($isEnabled -and $startButton) {
    Write-Host ""
    Write-Host "=== Connection successful! ===" -ForegroundColor Green
    Write-Host "Start Capture button is ready to use" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "ERROR: Start Capture button did not become enabled within $maxWaitTime seconds" -ForegroundColor Red
    Write-Host "Connection may have failed" -ForegroundColor Red
}

Write-Host ""
Write-Host "Done!"
