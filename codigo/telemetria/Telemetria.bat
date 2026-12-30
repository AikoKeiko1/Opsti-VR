@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Recien instalado, uv todavia no esta en el PATH
where uv >nul 2>nul && goto abrir
for /d %%d in ("%LOCALAPPDATA%\Microsoft\WinGet\Packages\astral-sh.uv_*") do set "PATH=%%~d;%PATH%"
set "PATH=%LOCALAPPDATA%\Microsoft\WinGet\Links;%USERPROFILE%\.local\bin;%PATH%"
:abrir
uv run telemetria.py %*
if errorlevel 3 if not errorlevel 4 exit /b
rem Abierto por Aikest no hay ventana donde pulsar una tecla
if "%~1"=="" pause
