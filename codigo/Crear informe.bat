@echo off
title Informe de rendimiento de Aikest
cd /d "%~dp0telemetria"
call :buscaruv
if not defined UV goto sinuv
uv run informe.py
echo.
pause
exit /b

:sinuv
echo Para el informe hace falta el panel de FPS.
if not exist sin-panel goto pedirpanel
echo La primera vez dijiste que no lo querias.
"%SystemRoot%\System32\choice.exe" /c SN /n /m "Quieres que Jugar.bat te lo vuelva a ofrecer? (S/N) "
if errorlevel 2 exit /b 1
if not errorlevel 1 exit /b 1
del sin-panel
:pedirpanel
echo Abre Jugar.bat y pulsa S. Despues juega un rato y vuelve aqui.
pause
exit /b 1

:buscaruv
rem Recien instalado, uv todavia no esta en el PATH de esta ventana
set "UV="
where uv >nul 2>nul && set "UV=1" && exit /b
for /d %%d in ("%LOCALAPPDATA%\Microsoft\WinGet\Packages\astral-sh.uv_*") do if exist "%%~d\uv.exe" set "UV=%%~d"
if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe" set "UV=%LOCALAPPDATA%\Microsoft\WinGet\Links"
if exist "%USERPROFILE%\.local\bin\uv.exe" set "UV=%USERPROFILE%\.local\bin"
if defined UV set "PATH=%UV%;%PATH%"
exit /b
