# Сборка Арыга для Windows: PyInstaller + (если есть) Inno Setup.
#
#   .\build_windows.ps1
#
# Результат:
#   dist\Aryg\Aryg.exe          — готовая папка приложения
#   dist\installer\Aryg-Setup-<version>.exe — установщик, если найден iscc.exe
#
# Скрипт ничего не устанавливает в систему и не трогает реестр.
# Для сборки нужен Python 3.10+; зависимости ставятся в .venv-build.
#
#   .\build_windows.ps1 -OneFile   → ещё dist\Aryg-<version>-portable.exe (один файл)

param(
    [switch]$OneFile
)

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function Find-Python {
    # setup-python sets pythonLocation, but py -3 picks the newest installed
    # interpreter on the runner, which may lack prebuilt pygame wheels.
    if ($env:pythonLocation) {
        $configured = Join-Path $env:pythonLocation 'python.exe'
        if (Test-Path $configured) { return $configured }
    }
    $candidates = @('python', 'py')
    foreach ($name in $candidates) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }
        try {
            if ($name -eq 'py') {
                $raw = & py -3 -c "import sys; print(sys.executable)" 2>$null
            } else {
                $raw = & python -c "import sys; print(sys.executable)" 2>$null
            }
            $path = ($raw | Select-Object -First 1)
            if ($path) { $path = $path.Trim() }
            if ($path -and (Test-Path $path)) { return $path }
        } catch { }
    }
    throw 'Python 3.10+ не найден. Установите Python и повторите сборку.'
}

$Python = Find-Python
Write-Host "Python: $Python"

$Venv = Join-Path $PSScriptRoot '.venv-build'
$VenvPython = Join-Path $Venv 'Scripts\python.exe'
if (-not (Test-Path $VenvPython)) {
    Write-Host 'Создаю окружение сборки...'
    & $Python -m venv $Venv
}
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r requirements.txt pyinstaller
if ($LASTEXITCODE) { throw 'Dependency installation failed' }

$Version = & $VenvPython -c "from aregagochi import RELEASE_VERSION; print(RELEASE_VERSION)"
if ($LASTEXITCODE -or !$Version) { throw 'Cannot determine release version' }
Write-Host "Собираю Aryg.exe $Version..."
& $VenvPython -m PyInstaller `
    --noconfirm --clean --windowed `
    --name Aryg `
    --icon 'assets/icon.ico' `
    --hidden-import comtypes --hidden-import pystray._win32 `
    --add-data 'installer/update.ps1;installer' `
    --add-data 'assets;assets' `
    --add-data 'data;data' `
    run.py
if ($LASTEXITCODE) { throw "PyInstaller failed" }

$Exe = Join-Path $PSScriptRoot 'dist\Aryg\Aryg.exe'
if (-not (Test-Path $Exe)) {
    throw "PyInstaller не создал $Exe"
}
Write-Host "Готово: $Exe"

if ($OneFile) {
    Write-Host "Собираю Aryg-$Version-portable.exe (один файл)..."
    & $VenvPython -m PyInstaller `
        --noconfirm --clean --windowed --onefile `
        --name Aryg `
        --icon 'assets/icon.ico' `
        --hidden-import comtypes --hidden-import pystray._win32 `
        --add-data 'assets;assets' `
        --add-data 'data;data' `
        --distpath 'build-one\dist' `
        --workpath 'build-one\work' `
        --specpath '.' `
        run.py
    if ($LASTEXITCODE) { throw "Portable build failed" }

    $OneFileExe = Join-Path $PSScriptRoot 'build-one\dist\Aryg.exe'
    if (-not (Test-Path $OneFileExe)) {
        throw "PyInstaller не создал $OneFileExe"
    }
    $PortableExe = Join-Path $PSScriptRoot "dist\Aryg-$Version-portable.exe"
    Copy-Item $OneFileExe $PortableExe -Force
    Write-Host "Готово: $PortableExe"
}

$Iscc = Get-Command iscc.exe -ErrorAction SilentlyContinue
if ($Iscc) {
    Write-Host 'Собираю установщик Inno Setup...'
    & $Iscc.Source "/DMyAppVersion=$Version" (Join-Path $PSScriptRoot 'installer\aryg.iss')
    if ($LASTEXITCODE) { throw 'Inno Setup failed' }
    Write-Host "Готово: dist\installer\Aryg-Setup-$Version.exe"
} else {
    Write-Host 'Inno Setup (iscc.exe) не найден — установщик пропущен.'
    Write-Host 'Установите Inno Setup 6 и повторите, либо запустите .\install.ps1'
}
