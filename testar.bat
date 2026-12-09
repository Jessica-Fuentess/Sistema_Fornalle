@echo off
REM Roda os testes automaticos das regras (ferias, risco, promocao, gravacao e telas).
REM Usa sempre uma COPIA da planilha numa pasta temporaria: a planilha real nao e alterada.
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest -v
echo.
pause
