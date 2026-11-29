@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

rem ============================================================
rem  Installs Python 3.12 for AregaGochi, then starts the game.
rem  Uses winget (built into Windows 11) - no admin rights needed.
rem  If winget is missing, opens the python.org download page.
rem ============================================================

call :find_python
if defined PYTHON_EXE (
    echo.
    echo   Python is already installed:
    echo   !PYTHON_EXE!
    goto :launch
)

where winget >nul 2>nul
if errorlevel 1 goto :manual

echo.
echo   Installing Python 3.12. This can take a few minutes,
echo   please do not close this window...
echo.
winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements

call :find_python
if defined PYTHON_EXE (
    echo.
    echo   Python installed:
    echo   !PYTHON_EXE!
    goto :launch
)

echo.
echo   Automatic install did not succeed.

:manual
echo.
echo   Opening the Python download page in your browser...
start "" "https://www.python.org/downloads/"
echo.
echo   In the installer:
echo     1^) tick  "Add python.exe to PATH"   (very important)
echo     2^) click "Install Now"
echo   When it finishes, run Aryg.bat from this folder.
echo.
pause
exit /b 1

:launch
echo.
echo   Starting the game (first run also installs pygame and pillow)...
echo.
call "%~dp0Aryg.bat"
exit /b 0

rem --- helpers -----------------------------------------------------------

:find_python
set "PYTHON_EXE="
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 (
    for /f "delims=" %%P in ('py -3 -c "import sys;print(sys.executable)" 2^>nul') do set "PYTHON_EXE=%%P"
)
if defined PYTHON_EXE goto :eof
python -c "import sys" >nul 2>nul
if not errorlevel 1 (
    for /f "delims=" %%P in ('python -c "import sys;print(sys.executable)" 2^>nul') do set "PYTHON_EXE=%%P"
)
if defined PYTHON_EXE goto :eof
for %%R in ("%LOCALAPPDATA%\Programs\Python" "%ProgramFiles%\Python") do (
    for /d %%V in ("%%~R\Python3*") do (
        if exist "%%~V\python.exe" set "PYTHON_EXE=%%~V\python.exe"
    )
)
goto :eof
