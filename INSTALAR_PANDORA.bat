@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Instalando a PANDORA
echo Instalando a PANDORA. Baixa uns 11 GB das fontes oficiais; pode levar de 20 min a 1 h.
echo Se a internet cair, rode de novo: ele continua de onde parou.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalador\instalar.ps1" %*
pause
