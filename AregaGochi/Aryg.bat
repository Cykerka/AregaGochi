@echo off
setlocal
cd /d "%~dp0"

rem ============================================================
rem  AregaGochi launcher. Double-click to play.
rem  Finds Python (py launcher, PATH, or the standard install
rem  folders), installs dependencies on the first run, then
rem  starts the game without a console window.
rem ============================================================

call :find_python
if not defined PYTHON_EXE goto :no_python

if /i "%~1"=="--stop" (
    "%PYTHON_EXE%" -m aregagochi --stop
    exit /b
)

"%PYTHON_EXE%" -c "import pygame" >nul 2>nul
if errorlevel 1 (
    echo.
    echo   First launch: installing dependencies, please wait...
    "%PYTHON_EXE%" -m pip install --disable-pip-version-check -r requirements.txt
    "%PYTHON_EXE%" -c "import pygame" >nul 2>nul
    if errorlevel 1 (
        echo.
        echo   Could not install pygame automatically.
        echo   Run this command manually and try again:
        echo.
        echo       "%PYTHON_EXE%" -m pip install pygame
        echo.
        pause
        exit /b 1
    )
)

"%PYTHON_EXE%" -c "import aregagochi.app" >nul 2>nul
if errorlevel 1 (
    echo.
    echo   The game failed to start. Starting with a visible console
    echo   so you can see the error text:
    echo.
    "%PYTHON_EXE%" -m aregagochi
    echo.
    echo   Copy the text above and send it to fix the problem.
    pause
    exit /b 1
)

set "PYW=%PYTHON_EXE:python.exe=pythonw.exe%"
if exist "%PYW%" (
    start "" "%PYW%" -m aregagochi
) else (
    "%PYTHON_EXE%" -m aregagochi
)
exit /b 0

:no_python
echo.
echo   Python 3.10+ was not found on this computer.
echo.
echo   Easiest way - run "ustanovit-python.bat" from this folder.
echo   Or open Microsoft Store, find "Python 3.12" and click Install.
echo   Then start this file again.
echo.
pause
exit /b 1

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
