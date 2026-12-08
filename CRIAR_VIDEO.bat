@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
rem As perguntas (titulo, estilo, tamanho em caracteres) e a conferencia do resultado ficam em pandora\estudios\longo\criar_video.py
call "%~dp0instalador\achar_python.bat"
"%PY%" -m pandora.estudios.longo.criar_video
pause
