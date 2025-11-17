Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

Write-Host "Starting 3D reconstruction test automation..."
Start-Sleep -Seconds 2

# Find the AI3DVisionClient window
$window = [System.Windows.Automation.AutomationElement]::RootElement.FindAll(
    [System.Windows.Automation.TreeScope]::Children,
    [System.Windows.Automation.Condition]::TrueCondition
) | Where-Object { $_.Current.Name -match 'AI.*3D.*Vision' }

if (-not $window) {
    Write-Host "ERROR: Window not found"
    exit 1
}

Write-Host "Found window: $($window.Current.Name)"

# Function to find and click a button
function Click-Button {
    param($buttonName)

    $button = $window.FindFirst(
        [System.Windows.Automation.TreeScope]::Descendants,
        (New-Object System.Windows.Automation.PropertyCondition(
            [System.Windows.Automation.AutomationElement]::NameProperty,
            $buttonName
        ))
    )

    if ($button) {
        Write-Host "Found '$buttonName' button, clicking..."
        $invokePattern = $button.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
        $invokePattern.Invoke()
        return $true
    } else {
        Write-Host "ERROR: '$buttonName' button not found"
        return $false
    }
}

# Step 1: Connect to server
Write-Host "`nStep 1: Connecting to server..."
if (Click-Button "Connect") {
    Write-Host "Clicked Connect button"
    Start-Sleep -Seconds 2
} else {
    Write-Host "Failed to click Connect button"
    exit 1
}

# Step 2: Start camera capture
Write-Host "`nStep 2: Starting camera capture..."
if (Click-Button "Start Capture") {
    Write-Host "Clicked Start Capture button"
    Start-Sleep -Seconds 2
} else {
    Write-Host "Failed to click Start Capture button"
    exit 1
}

# Step 3: Capture 15 images
Write-Host "`nStep 3: Capturing 15 images..."
for ($i = 1; $i -le 15; $i++) {
    Write-Host "Capturing image $i/15..."

    if (Click-Button "Capture Image") {
        Start-Sleep -Milliseconds 500
    } else {
        Write-Host "Failed to capture image $i"
        break
    }
}

Write-Host "`nAll images captured! Waiting 2 seconds before generating 3D model..."
Start-Sleep -Seconds 2

# Request 3D Reconstruction
Write-Host "`nRequesting 3D reconstruction..."
if (Click-Button "Request 3D Reconstruction") {
    Write-Host "3D reconstruction request sent!"
    Write-Host "This may take 30-60 seconds..."
    Write-Host "Check the client window and server logs for progress and results."
} else {
    Write-Host "Failed to send 3D reconstruction request"
}

Write-Host "`n=== 3D Reconstruction Test Complete ==="
Write-Host "Check the client window to see the 3D model in the viewer!"
