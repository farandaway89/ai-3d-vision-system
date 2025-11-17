Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

Write-Host "Waiting for UI to be ready..."
Start-Sleep -Seconds 2

# Find the AI3DVisionClient window
Write-Host "Searching for AI3DVisionClient window..."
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

if ($connectButton) {
    Write-Host "Found Connect button, clicking..."
    $invokePattern = $connectButton.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
    $invokePattern.Invoke()
    Write-Host "Connect button clicked!"
    Start-Sleep -Seconds 2
} else {
    Write-Host "Connect button not found in control panel, trying menu..."

    # Find Session menu
    $sessionMenuCondition = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::NameProperty,
        'Session'
    )
    $sessionMenu = $window.FindFirst(
        [System.Windows.Automation.TreeScope]::Descendants,
        $sessionMenuCondition
    )

    if ($sessionMenu) {
        Write-Host "Found Session menu, expanding..."
        $expandPattern = $sessionMenu.GetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern)
        $expandPattern.Expand()
        Start-Sleep -Milliseconds 500

        # Find Connect to Server menu item
        $connectMenuCondition = New-Object System.Windows.Automation.PropertyCondition(
            [System.Windows.Automation.AutomationElement]::NameProperty,
            '_Connect to Server'
        )
        $connectMenuItem = $window.FindFirst(
            [System.Windows.Automation.TreeScope]::Descendants,
            $connectMenuCondition
        )

        if ($connectMenuItem) {
            Write-Host "Found Connect to Server menu item, clicking..."
            $invokePattern = $connectMenuItem.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
            $invokePattern.Invoke()
            Write-Host "Connect menu item clicked!"
            Start-Sleep -Seconds 2
        } else {
            Write-Host "ERROR: Connect to Server menu item not found"
        }
    } else {
        Write-Host "ERROR: Session menu not found"
    }
}

# Wait for Start Capture button to become enabled
Write-Host "Waiting for Start Capture button to become enabled..."
$maxWaitTime = 10  # seconds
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
        Write-Host "=== Camera streaming should now be visible in the client window ==="
    } catch {
        Write-Host "ERROR: Failed to click Start Capture button: $_"
    }
} else {
    Write-Host "ERROR: Start Capture button did not become enabled within $maxWaitTime seconds"
    Write-Host "Please check:"
    Write-Host "  1. Server connection was successful"
    Write-Host "  2. Session ID is present"
    Write-Host "  3. Check client logs for errors"
}

Write-Host ""
Write-Host "Done!"
