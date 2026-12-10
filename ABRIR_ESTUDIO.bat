@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
title PANDORA
call "%~dp0instalador\achar_python.bat"
if not exist "%PY%" (
  echo.
  echo   A PANDORA ainda nao foi instalada neste PC.
  echo   Descompactar nao instala: clique duas vezes em INSTALAR_PANDORA.bat e espere
  echo   ^(de 10 min a 1 h, ele faz tudo sozinho^). Depois abra pelo atalho da area de trabalho.
  echo.
  pause
  exit /b 1
)
"%PY%" -m pandora web
pause
