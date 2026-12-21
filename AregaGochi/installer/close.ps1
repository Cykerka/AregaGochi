param([string]$Target)
$ErrorActionPreference = 'Stop'
function Get-InstalledAryg {
    Get-Process -Name Aryg -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $Target }
}
$running = @(Get-InstalledAryg)
if (!$running.Count) { exit 0 }
foreach ($app in $running) {
    if (!$app.HasExited) { [void]$app.CloseMainWindow() }
}
foreach ($app in $running) {
    if (!$app.WaitForExit(3000)) {
        $app.Kill()
        if (!$app.WaitForExit(5000)) { exit 1 }
    }
}
if (Get-InstalledAryg) { exit 1 }
exit 0
