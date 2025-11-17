Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

Write-Host "Searching for AI3DVisionClient window..."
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

Write-Host ""
Write-Host "=== Reading UI Text Elements ==="
Write-Host ""

# Get all text elements
$textElements = $window.FindAll(
    [System.Windows.Automation.TreeScope]::Descendants,
    [System.Windows.Automation.Condition]::TrueCondition
)

foreach ($element in $textElements) {
    $type = $element.Current.ControlType.ProgrammaticName
    $name = $element.Current.Name
    $text = $element.Current.HelpText

    if ($type -eq "ControlType.Text" -and $name -ne "") {
        Write-Host "Text: '$name'"
    }
}

Write-Host ""
Write-Host "Done!"
