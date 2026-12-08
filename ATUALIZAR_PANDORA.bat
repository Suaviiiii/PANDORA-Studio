@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Atualizando o PANDORA
if not exist ".git" (
  echo.
  echo   Esta pasta veio de um ZIP, sem o git. Para atualizar: baixe o ZIP novo no GitHub e copie o conteudo
  echo   da pasta de dentro dele por cima desta, aceitando substituir. Projetos, vozes e configuracao nao sao tocados.
  echo.
  pause
  exit /b 1
)
where git >nul 2>nul || (echo   Falta o programa git neste PC. & pause & exit /b 1)
rem tudo num bloco so: o cmd le o bloco inteiro antes de rodar, e o git pull pode trocar este proprio arquivo
(
  git pull --ff-only
  if errorlevel 1 (
    echo.
    echo   Nao atualizei. A mensagem do git logo acima diz o motivo: sem internet, GitHub fora do ar ou algum
    echo   arquivo do programa mudado nesta pasta. Nada foi apagado. Se nao entender, mostre a mensagem a sua IA.
    echo.
  ) else (
    echo.
    echo   Atualizado. Rode INSTALAR_PANDORA.bat de novo: ele so baixa o que a versao nova pedir.
  )
  pause
  exit /b
)
