@echo off
rem Запуск AregaGochi на Windows.
rem ВАЖНО: файл должен храниться с CRLF (см. .gitattributes).
rem %~dp0 = папка этого скрипта, .. = корень проекта.
cd /d "%~dp0.."
python -m aregagochi
if errorlevel 1 pause
