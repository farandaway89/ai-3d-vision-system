Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

Write-Host "=== Listing all top-level windows ==="
Write-Host ""

$windows = [System.Windows.Automation.AutomationElement]::RootElement.FindAll(
    [System.Windows.Automation.TreeScope]::Children,
    [System.Windows.Automation.Condition]::TrueCondition
)

$index = 1
foreach ($w in $windows) {
    $name = $w.Current.Name
    $processId = $w.Current.ProcessId

    if ($name -ne "" -or $processId -gt 0) {
        Write-Host "$index. Name: '$name'"
        Write-Host "   ProcessId: $processId"
        Write-Host ""
        $index++
    }
}

Write-Host "Done!"
