@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0escritorio-vr\monitor-virtual.ps1" -Quitar
pause
