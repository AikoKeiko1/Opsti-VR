@echo off
title Informe de rendimiento de Aikest
cd /d "%~dp0telemetria"
call :buscaruv
if not defined UV (
  echo Para el informe hace falta el panel de FPS. Abre Jugar.bat y acepta instalarlo.
  pause
  exit /b 1
)
uv run informe.py
echo.
pause
exit /b

:buscaruv
rem Recien instalado, uv todavia no esta en el PATH de esta ventana
set "UV="
where uv >nul 2>nul && set "UV=1" && exit /b
for /d %%d in ("%LOCALAPPDATA%\Microsoft\WinGet\Packages\astral-sh.uv_*") do if exist "%%~d\uv.exe" set "UV=%%~d"
if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe" set "UV=%LOCALAPPDATA%\Microsoft\WinGet\Links"
if exist "%USERPROFILE%\.local\bin\uv.exe" set "UV=%USERPROFILE%\.local\bin"
if defined UV set "PATH=%UV%;%PATH%"
exit /b
