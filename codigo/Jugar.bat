@echo off
title Jugar a VRChat con Aikest
cd /d "%~dp0"
set "APP=%~dp0alvr\Aikest.exe"
if not exist "%APP%" set "APP=%~dp0ALVR\build\alvr_streamer_windows\Aikest.exe"
if not exist "%APP%" (
  echo No encuentro Aikest en "%APP%"
  pause
  exit /b 1
)

:virtualdesktop
"%SystemRoot%\System32\tasklist.exe" /fi "imagename eq VirtualDesktop.Streamer.exe" /fo csv /nh | "%SystemRoot%\System32\find.exe" /i "VirtualDesktop.Streamer.exe" >nul
if errorlevel 1 goto alvr
echo.
echo Virtual Desktop Streamer esta abierto y puede chocar con Aikest.
echo Cierralo desde su icono, junto al reloj, y pulsa una tecla.
pause >nul
goto virtualdesktop

:alvr
"%SystemRoot%\System32\tasklist.exe" /fi "imagename eq Aikest.exe" /fo csv /nh | "%SystemRoot%\System32\find.exe" /i "Aikest.exe" >nul
if errorlevel 1 (start "" "%APP%") else echo Aikest ya estaba abierto.
set "PANEL="
where uv >nul 2>nul && set "PANEL=1"
if defined PANEL start "Telemetria Aikest" /min /d "%~dp0telemetria" Telemetria.bat
if exist "%~dp0escritorio-vr\Aikest Escritorio.exe" start "Escritorio Aikest" /min "%~dp0escritorio-vr\Aikest Escritorio.exe"

echo.
echo Listo. Ahora:
echo   1. En Aikest, pulsa Iniciar SteamVR.
echo   2. En el Quest, abre Aikest.
echo   3. Si SteamVR se reinicia, espera a que vuelva.
echo   4. Abre VRChat.
echo.
if not defined PANEL (
  echo El panel de FPS no se abrira porque falta uv. Es opcional. Para tenerlo:
  echo   winget install --id astral-sh.uv -e
  echo Despues, cierra esta ventana y abre Jugar.bat otra vez.
  echo.
)
echo Puedes cerrar esta ventana.
if not defined PANEL pause >nul & exit /b
timeout /t 20 >nul 2>nul
