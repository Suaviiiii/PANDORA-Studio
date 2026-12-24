@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Atualizando o PANDORA
if not exist ".git" goto sem_git
where git >nul 2>nul || (echo   Falta o programa git neste PC. & pause & exit /b 1)
set "GIT_CONFIG_COUNT=1" & set "GIT_CONFIG_KEY_0=safe.directory" & set "GIT_CONFIG_VALUE_0=%CD:\=/%"
rem tudo num bloco so: o cmd le o bloco inteiro antes de rodar, e o git pull pode trocar este proprio arquivo
(
  git pull --ff-only
  if errorlevel 1 (
    echo.
    echo   Nao atualizei. A mensagem do git logo acima diz o motivo: sem internet, GitHub fora do ar ou algum
    echo   arquivo do programa mudado nesta pasta. Nada foi apagado. Se nao entender, mostre a mensagem a sua IA.
  ) else (
    echo.
    echo   Atualizado. Rode INSTALAR_PANDORA.bat de novo: ele so baixa o que a versao nova pedir.
  )
  echo.
  pause
  exit /b
)
:sem_git
set "PY=python" & set "PYTHONHOME=" & set "PYTHONPATH=" & set "PYTHONNOUSERSITE=1"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
(
  echo   Atualizando pelo GitHub...
  "%PY%" -c "from pandora.nucleo.atualizacao import buscar; r=buscar(); print(r['msg'])"
  pause
  exit /b
)
