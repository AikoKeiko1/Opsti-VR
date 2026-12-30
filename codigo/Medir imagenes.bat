@echo off
title Medir imagenes de Aikest
chcp 65001 >nul
cd /d "%~dp0telemetria"
uv run medir_imagenes.py %*
echo.
pause
