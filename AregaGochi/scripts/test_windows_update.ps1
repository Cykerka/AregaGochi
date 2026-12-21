param([string]$Target, [string]$Setup)
$ErrorActionPreference = 'Stop'
# Reinstall with an open hub holding the bundled Python DLLs.
$hub = Start-Process "$Target\Aryg.exe" -ArgumentList '--hub' -PassThru
Start-Sleep -Seconds 4
if ($hub.HasExited) { throw 'Hub failed to start before reinstall' }
$reinstall = Start-Process $Setup -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/NOCLOSEAPPLICATIONS', '/LOG=reinstall.log',"/DIR=`"$Target`"") -PassThru
if (!$reinstall.WaitForExit(90000) -or $reinstall.ExitCode -or !$hub.HasExited) {
    Get-Content reinstall.log -Tail 35
    throw "Reinstall failed: setup=$($reinstall.ExitCode), hub exited=$($hub.HasExited)"
}
$env:ARYG_ROOT = $Target
$env:ARYG_WORK = Join-Path $env:RUNNER_TEMP 'Update test'
New-Item $env:ARYG_WORK -ItemType Directory
Copy-Item $Setup "$env:ARYG_WORK\setup.exe"
$env:ARYG_HASH = (Get-FileHash $Setup).Hash
$env:ARYG_PARENT = '2147483647'
$script = Get-Content -LiteralPath "$Target\_internal\installer\update.ps1" -Raw
$encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($script))
powershell.exe -NoProfile -NonInteractive -EncodedCommand $encoded
if ($LASTEXITCODE) { throw 'Update failed' }
$pet = Get-Process Aryg | Where-Object Path -eq "$Target\Aryg.exe"
if (!$pet) { throw 'Restart failed' }
1..4 | ForEach-Object {
    Start-Sleep 3
    $pet.Refresh()
    Write-Host "Working set $($pet.WorkingSet64) private $($pet.PrivateMemorySize64) handles $($pet.HandleCount)"
}
Start-Process "$Target\Aryg.exe" -ArgumentList '--stop' -Wait
if (!$pet.WaitForExit(15000)) { throw 'Desktop process leaked' }
$desk = Start-Process "$Target\Aryg.exe" -ArgumentList '--hub' -PassThru
Start-Sleep 4
$desk.Refresh()
Write-Host "Control desk working set $($desk.WorkingSet64)"
$second = Start-Process "$Target\Aryg.exe" -ArgumentList '--hub' -PassThru
if (!$second.WaitForExit(10000) -or $second.ExitCode -or $desk.HasExited) { throw 'Duplicate control desk' }
$desk.CloseMainWindow()
if (!$desk.WaitForExit(10000)) { throw 'Control desk process leaked' }
