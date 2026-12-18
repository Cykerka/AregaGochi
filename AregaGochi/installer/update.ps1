# The launcher supplies a verified installer, the live directory and its PID.
$ErrorActionPreference = 'Stop'
$root = $env:ARYG_ROOT
$work = $env:ARYG_WORK
$exe = Join-Path $root 'Aryg.exe'
$backup = Join-Path $work 'previous'
$setup = Join-Path $work 'setup.exe'
$installStarted = $false
$result = 0
Wait-Process -Id $env:ARYG_PARENT -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

try {
    if ((Get-FileHash -LiteralPath $setup).Hash -ne $env:ARYG_HASH) { throw 'hash' }
    Copy-Item -LiteralPath $root -Destination $backup -Recurse -Force
    $installStarted = $true
    $options = "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /NORESTARTAPPLICATIONS /DIR=`"$root`""
    $installer = Start-Process $setup -ArgumentList $options -PassThru -Wait
    if ($installer.ExitCode) { throw 'setup' }
    $check = Start-Process $exe -ArgumentList '--check-content' -PassThru -Wait
    if ($check.ExitCode) { throw 'content' }

    $env:ARYG_READY = Join-Path $work 'ready'
    $pet = Start-Process $exe -WorkingDirectory $root -PassThru
    for ($i = 0; $i -lt 300; $i++) {
        if ($pet.HasExited) { throw 'startup' }
        if (Test-Path -LiteralPath $env:ARYG_READY) { break }
        Start-Sleep -Milliseconds 100
    }
    if (!(Test-Path -LiteralPath $env:ARYG_READY)) {
        $pet.Kill()
        $pet.WaitForExit()
        throw 'timeout'
    }
} catch {
    $result = 1
    Remove-Item Env:ARYG_READY -ErrorAction SilentlyContinue
    if ($installStarted) {
        # If restoration fails, Stop leaves the backup available for recovery.
        Get-ChildItem -LiteralPath $backup -Force | Copy-Item -Destination $root -Force -Recurse
    }
    Start-Process $exe -WorkingDirectory $root
}
Remove-Item -LiteralPath $work -Recurse -Force
exit $result
