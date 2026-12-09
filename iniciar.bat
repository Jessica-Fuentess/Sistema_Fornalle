@echo off
REM Abre a Central de Pessoas da Fornalle: liga o servidor local e abre o navegador.
REM Na primeira vez, cria o ambiente Python e instala as bibliotecas (precisa de internet só nessa hora).
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Preparando o ambiente pela primeira vez...
  python -m venv .venv
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)
start "" http://127.0.0.1:5000
".venv\Scripts\python.exe" app.py
