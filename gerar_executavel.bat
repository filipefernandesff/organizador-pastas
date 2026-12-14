@echo off
cd /d "%~dp0"

if not exist .venv (
    py -m venv .venv || python -m venv .venv || goto erro
)
.venv\Scripts\python -m pip install -q --require-hashes -r requirements-build.lock || goto erro

rem Nao gera o executavel se alguma biblioteca tiver vulnerabilidade conhecida.
echo Verificando vulnerabilidades nas bibliotecas...
.venv\Scripts\python -m pip_audit || goto erro

rem Gera uma pasta (--onedir) em vez de um .exe unico: o .exe unico se descompacta numa
rem pasta temporaria ao abrir, e isso faz antivirus desconfiarem.
.venv\Scripts\python -m PyInstaller --noconfirm --clean --onedir --noupx ^
    --name OrganizadorPastas ^
    --version-file versao.txt ^
    --collect-all streamlit ^
    --exclude-module altair ^
    --exclude-module pydeck ^
    --exclude-module pyarrow.flight ^
    --exclude-module pyarrow.dataset ^
    --exclude-module pyarrow.parquet ^
    --exclude-module pyarrow.substrait ^
    --exclude-module pyarrow.gandiva ^
    --collect-submodules organizador ^
    --add-data "app.py;." ^
    --add-data "paginas;paginas" ^
    executar.py || goto erro

echo.
echo Compactando para envio...
.venv\Scripts\python -c "import shutil; shutil.make_archive('dist/OrganizadorPastas', 'zip', 'dist', 'OrganizadorPastas')" || goto erro

rem Impressao digital do zip: quem baixar pode conferir que o arquivo nao foi alterado.
.venv\Scripts\python -c "import hashlib, pathlib; z = pathlib.Path('dist/OrganizadorPastas.zip'); pathlib.Path('dist/OrganizadorPastas.zip.sha256').write_text(hashlib.sha256(z.read_bytes()).hexdigest() + '  ' + z.name + '\n')" || goto erro

echo.
echo Pronto!
echo   Para usar:   dist\OrganizadorPastas\OrganizadorPastas.exe
echo   Para enviar: dist\OrganizadorPastas.zip  (+ dist\OrganizadorPastas.zip.sha256)
pause
goto :eof

:erro
echo.
echo Falha ao gerar o executavel. Veja a mensagem acima.
pause
exit /b 1
