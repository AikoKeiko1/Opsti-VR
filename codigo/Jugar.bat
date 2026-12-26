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
if exist "%~dp0escritorio-vr\Aikest Escritorio.exe" start "Escritorio Aikest" /min "%~dp0escritorio-vr\Aikest Escritorio.exe"

echo.
echo Listo. Ahora:
echo   1. En Aikest, pulsa Iniciar SteamVR.
echo   2. En el Quest, abre Aikest.
echo   3. Si SteamVR se reinicia, espera a que vuelva.
echo   4. Abre VRChat.
echo.

rem Panel de FPS (opcional): necesita uv. Se pregunta una vez, tambien si uv ya estaba en el PC
if exist "%~dp0telemetria\sin-panel" goto fin
call :buscaruv
if exist "%~dp0telemetria\registros" if defined UV goto panel
if exist "%~dp0telemetria\con-panel" if defined UV goto panel
echo El panel de FPS de la muneca es opcional. Mientras se ve, guarda en tu PC
echo un registro del rendimiento. No se envia a nadie.
if not defined UV echo Necesita uv, un programa gratuito de Astral que se descarga con winget.
"%SystemRoot%\System32\choice.exe" /c SN /n /m "Quieres el panel? (S/N) "
if errorlevel 2 goto nopanel
if not errorlevel 1 goto fin
type nul > "%~dp0telemetria\con-panel"
if defined UV goto panel
goto instalar

:instalar
where winget >nul 2>nul || goto sinwinget
echo.
echo Instalando uv. Si te pregunta por las condiciones, leelas y responde.
call winget install --id astral-sh.uv -e
call :buscaruv
if defined UV goto panel
echo.
echo No se ha podido instalar uv. Aikest funciona igual, pero sin el panel.
echo Abre Jugar.bat otra vez para volver a intentarlo.
pause
exit /b

:sinwinget
echo.
echo Tu Windows no tiene winget. Puedes instalar uv desde su pagina:
echo   https://docs.astral.sh/uv/getting-started/installation/
echo Despues, abre Jugar.bat otra vez.
pause
exit /b

:nopanel
echo.
echo De acuerdo, sin panel. No volvere a preguntar.
echo Si cambias de idea, borra el archivo telemetria\sin-panel y abre Jugar.bat.
type nul > "%~dp0telemetria\sin-panel"
goto fin

:panel
start "Telemetria Aikest" /min /d "%~dp0telemetria" Telemetria.bat
echo Panel de FPS abierto. La primera vez puede tardar un poco en salir.

:fin
echo Puedes cerrar esta ventana.
timeout /t 20 >nul 2>nul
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
