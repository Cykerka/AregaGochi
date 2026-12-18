# Установка уже собранного Арыга для текущего пользователя Windows.
#
#   .\install.ps1                      → в %LOCALAPPDATA%\Programs\Aryg + меню «Пуск»
#   .\install.ps1 -DesktopShortcut     → ещё ярлык на рабочем столе
#   .\install.ps1 -Autostart           → запускать при входе (потом можно выключить)
#   .\install.ps1 -NoShortcut          → без ярлыка в меню «Пуск»
#
# Это ручная установка из папки dist\Aryg. Обычным пользователям нужен
# установщик dist\installer\Aryg-Setup-<version>.exe: он умеет удалять себя
# через «Программы и компоненты».

param(
    [switch]$DesktopShortcut,
    [switch]$Autostart,
    [switch]$NoShortcut
)

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$Source = Join-Path $PSScriptRoot 'dist\Aryg'
$SourceExe = Join-Path $Source 'Aryg.exe'
if (-not (Test-Path $SourceExe)) {
    throw 'Сначала соберите приложение: .\build_windows.ps1'
}

$Dest = Join-Path $env:LOCALAPPDATA 'Programs\Aryg'
$DestExe = Join-Path $Dest 'Aryg.exe'

if (Test-Path $DestExe) {
    Write-Host 'Останавливаю запущенную копию...'
    try { & $DestExe --stop | Out-Null } catch { }
    Start-Sleep -Milliseconds 400
}

Write-Host "Устанавливаю в $Dest"
New-Item -ItemType Directory -Force -Path $Dest | Out-Null
Copy-Item (Join-Path $Source '*') $Dest -Recurse -Force

$Shell = New-Object -ComObject WScript.Shell

function New-Shortcut([string]$Link, [string]$Target) {
    $shortcut = $Shell.CreateShortcut($Link)
    $shortcut.TargetPath = $Target
    $shortcut.WorkingDirectory = Split-Path $Target -Parent
    $shortcut.WindowStyle = 7
    $shortcut.Description = 'Арыг — наглый питомец на рабочем столе'
    $shortcut.Save()
}

if (-not $NoShortcut) {
    $StartMenu = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'
    New-Item -ItemType Directory -Force -Path $StartMenu | Out-Null
    New-Shortcut (Join-Path $StartMenu 'Aryg.lnk') $DestExe
    Write-Host 'Ярлык в меню «Пуск» создан.'
}

if ($DesktopShortcut) {
    $Desktop = [Environment]::GetFolderPath('Desktop')
    New-Shortcut (Join-Path $Desktop 'Aryg.lnk') $DestExe
    Write-Host 'Ярлык на рабочем столе создан.'
}

if ($Autostart) {
    $Startup = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup'
    New-Item -ItemType Directory -Force -Path $Startup | Out-Null
    New-Shortcut (Join-Path $Startup 'Aryg.lnk') $DestExe
    Write-Host 'Автозапуск включён (ярлык в папке «Автозагрузка»).'
}

Write-Host ''
Write-Host 'Готово. Запуск:'
Write-Host "  $DestExe"
Write-Host "  $DestExe --window   # отладочное окно"
Write-Host "  $DestExe --stop     # остановить все копии"
Write-Host ''
Write-Host "Удалить: закройте Арыга, удалите папку $Dest и ярлыки."
Write-Host 'Автозапуск: удалите ярлык «Арыг» из папки «Автозагрузка» или выключите его в меню Арыга.'
