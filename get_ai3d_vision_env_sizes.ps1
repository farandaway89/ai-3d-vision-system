# Get ai3d_vision_env subdirectory sizes
$path = "C:\ai_3d_vision_system_windows\ai3d_vision_env"
Get-ChildItem $path -Directory | ForEach-Object {
    $size = (Get-ChildItem $_.FullName -Recurse -ErrorAction SilentlyContinue |
             Measure-Object -Property Length -Sum -ErrorAction SilentlyContinue).Sum
    $sizeMB = [math]::Round($size/1MB,2)
    [PSCustomObject]@{
        Name = $_.Name
        'Size(MB)' = $sizeMB
        'Size(GB)' = [math]::Round($size/1GB,2)
    }
} | Sort-Object 'Size(MB)' -Descending | Format-Table -AutoSize
