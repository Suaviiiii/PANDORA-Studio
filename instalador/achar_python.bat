@echo off
rem Acha o Python do PANDORA e guarda em %PY%. O ambiente (.venv) mora na pasta dos DADOS: a do programa, ou a que a
rem variavel PANDORA_DADOS ou a chave "pasta_dados" do config.json desta pasta apontar (pandora\nucleo\caminhos.py).
rem O Python que a pessoa ja tem no Windows fica de fora: com o PYTHONHOME dele, o do PANDORA nem abria (23/12).
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
set "DADOS=%PANDORA_DADOS%"
if not defined DADOS if exist "%~dp0..\config.json" for /f "tokens=1,* delims=:" %%A in ('findstr /c:"pasta_dados" "%~dp0..\config.json"') do set "DADOS=%%B"
rem sem PANDORA_DADOS nem "pasta_dados": a pasta do programa. Vem antes da limpeza, que quebra com a variavel vazia.
if not defined DADOS set "DADOS=%~dp0.."
if defined DADOS set "DADOS=%DADOS:"=%"
if defined DADOS for /f "tokens=* delims= " %%X in ("%DADOS%") do set "DADOS=%%X"
if defined DADOS if "%DADOS:~-1%"=="," set "DADOS=%DADOS:~0,-1%"
if /i "%DADOS%"=="null" set "DADOS=%~dp0.."
if defined DADOS set "DADOS=%DADOS:\\=\%"
if not defined DADOS set "DADOS=%~dp0.."
set "PY=%DADOS%\.venv\Scripts\python.exe"
