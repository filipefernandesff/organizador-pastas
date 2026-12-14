@echo off
cd /d "%~dp0"

if not exist .venv (
    echo Preparando o ambiente pela primeira vez...
    py -m venv .venv || python -m venv .venv || goto erro
)
.venv\Scripts\python -m pip install -q --require-hashes -r requirements.lock || goto erro
.venv\Scripts\python executar.py
goto :eof

:erro
echo.
echo Algo deu errado. Veja a mensagem acima.
pause
exit /b 1
