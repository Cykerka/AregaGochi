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

try {
    # The pet, hub and tray can be separate Aryg.exe processes. Stop every process
    # launched from this exact installation directory before replacing _internal.
    $installRoot = [IO.Path]::GetFullPath($root).TrimEnd('\') + '\'
    Get-CimInstance Win32_Process -Filter "Name = 'Aryg.exe'" | ForEach-Object {
        $processPath = $_.ExecutablePath
        if ($processPath -and $processPath.StartsWith($installRoot, [StringComparison]::OrdinalIgnoreCase)) {
            Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
        }
    }
    for ($i = 0; $i -lt 100; $i++) {
        $running = Get-CimInstance Win32_Process -Filter "Name = 'Aryg.exe'" | Where-Object {
            $_.ExecutablePath -and $_.ExecutablePath.StartsWith($installRoot, [StringComparison]::OrdinalIgnoreCase)
        }
        if (!$running) { break }
        Start-Sleep -Milliseconds 100
    }
    if ($running) { throw 'Aryg processes did not exit' }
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
