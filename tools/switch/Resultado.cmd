@echo off
cd /d "%~dp0..\..\.."
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "tools\switch\Result.ps1"
pause
