@echo off
cd /d "%~dp0..\..\.."
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\tools\windows\Start-Test.ps1" -Package "%~dp0."
if errorlevel 1 pause
