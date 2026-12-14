@echo off
cd /d "%~dp0"

if not exist .venv (
    py -m venv .venv || python -m venv .venv || goto erro
)
.venv\Scripts\python -m pip install -q -r requirements-build.txt || goto erro

rem Gera uma pasta (--onedir) em vez de um .exe unico: o .exe unico se descompacta numa
rem pasta temporaria ao abrir, e isso faz antivirus desconfiarem.
.venv\Scripts\python -m PyInstaller --noconfirm --clean --onedir --noupx ^
    --name OrganizadorPastas ^
    --version-file versao.txt ^
    --collect-all streamlit ^
    --collect-submodules organizador ^
    --add-data "app.py;." ^
    --add-data "paginas;paginas" ^
    executar.py || goto erro

echo.
echo Compactando para envio...
.venv\Scripts\python -c "import shutil; shutil.make_archive('dist/OrganizadorPastas', 'zip', 'dist', 'OrganizadorPastas')" || goto erro

echo.
echo Pronto!
echo   Para usar:   dist\OrganizadorPastas\OrganizadorPastas.exe
echo   Para enviar: dist\OrganizadorPastas.zip
pause
goto :eof

:erro
echo.
echo Falha ao gerar o executavel. Veja a mensagem acima.
pause
exit /b 1
