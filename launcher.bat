@echo off
cd /d %~dp0

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0updater.ps1"

start "" "%~dp0python\pythonw.exe" "%~dp0setup\main.py"
exit /b
