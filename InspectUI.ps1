Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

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

Write-Host ""
Write-Host "=== Inspecting all UI elements in window ==="
Write-Host ""

# Get all buttons
$allElements = $window.FindAll(
    [System.Windows.Automation.TreeScope]::Descendants,
    [System.Windows.Automation.Condition]::TrueCondition
)

$buttonCount = 0
foreach ($element in $allElements) {
    $name = $element.Current.Name
    $controlType = $element.Current.ControlType.ProgrammaticName
    $isEnabled = $element.Current.IsEnabled

    if ($controlType -eq "ControlType.Button" -and $name -ne "") {
        $buttonCount++
        Write-Host "Button $buttonCount`: '$name' (Enabled: $isEnabled)"
    }
}

Write-Host ""
Write-Host "Total buttons found: $buttonCount"
