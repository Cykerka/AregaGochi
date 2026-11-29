@echo off
setlocal
cd /d "%~dp0"

rem ============================================================
rem  Creates a desktop shortcut named "Aryg" (in Cyrillic)
rem  pointing to Aryg.bat in this folder. Run once.
rem  The shortcut name is built from Unicode codes, so this
rem  file stays pure ASCII and cannot break on encoding.
rem ============================================================

powershell -NoProfile -ExecutionPolicy Bypass -Command "$root = ('%~dp0').TrimEnd('\'); $bat = Join-Path $root 'Aryg.bat'; if (-not (Test-Path -LiteralPath $bat)) { Write-Host ''; Write-Host '  Aryg.bat not found next to this script.'; Write-Host ''; exit 1 }; $name = [string][char]0x0410 + [char]0x0440 + [char]0x044B + [char]0x0433; $desktop = [Environment]::GetFolderPath('Desktop'); $lnkPath = Join-Path $desktop ($name + '.lnk'); $ws = New-Object -ComObject WScript.Shell; $lnk = $ws.CreateShortcut($lnkPath); $lnk.TargetPath = $bat; $lnk.WorkingDirectory = $root; $lnk.Description = 'AregaGochi - tamagotchi with Aryg'; $lnk.WindowStyle = 7; $ico = Join-Path $root 'assets\aryg.ico'; if (Test-Path -LiteralPath $ico) { $lnk.IconLocation = $ico }; $lnk.Save(); Write-Host ''; Write-Host ('  Shortcut created: ' + $lnkPath); Write-Host ''"
if errorlevel 1 (
    echo   Something went wrong. Alternative way:
    echo   1^) Right-click Aryg.bat
    echo   2^) "Send to" - "Desktop (create shortcut)"
)
pause
endlocal
