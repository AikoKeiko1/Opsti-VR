@echo off
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
cd /d "%~dp0"
rc /nologo icono.rc && cl /nologo /O2 /W3 /EHsc /std:c++17 /utf-8 /I..\ALVR\openvr\headers escritorio.cpp icono.res /Fe:"Aikest Escritorio.exe" /link ..\ALVR\openvr\lib\win64\openvr_api.lib d3d11.lib dxgi.lib d2d1.lib dwrite.lib ole32.lib windowscodecs.lib user32.lib gdi32.lib cfgmgr32.lib
set "R=%errorlevel%"
del escritorio.obj icono.res 2>nul
exit /b %R%
