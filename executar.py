"""Inicia o app. É este arquivo que vira o executável.

Normalmente você rodaria `streamlit run app.py` no terminal. Este script faz o mesmo
chamando o Streamlit por código, para que o PyInstaller consiga empacotar tudo num .exe.
"""

import os
import secrets
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

# O navegador envia ao app os cookies guardados por outros programas locais. Acima de 8 KB
# (o padrão), a conexão é recusada e a tela fica carregando para sempre.
# Precisa vir antes de importar o Streamlit.
# `os.environ` é um dicionário com as variáveis de ambiente; `setdefault` só define o valor
# se a variável ainda não existir (respeita quem já configurou).
os.environ.setdefault("WEBSOCKETS_MAX_LINE_LENGTH", "65536")

from streamlit.web import cli  # noqa: E402  (import depois do os.environ de propósito)


def porta_livre(inicial: int = 8501) -> int:
    """Procura uma porta de rede desocupada, começando na 8501 (a padrão do Streamlit).

    Assim dá para abrir o app mesmo que outro já esteja rodando na porta 8501.
    As anotações `: int` e `-> int` são "type hints": indicam o tipo esperado e o devolvido.
    """
    for porta in range(inicial, inicial + 50):  # tenta 50 portas seguidas
        # `with` garante que o socket seja fechado ao sair do bloco, mesmo se der erro.
        with socket.socket() as s:
            try:
                # bind falha com OSError se a porta já estiver em uso.
                s.bind(("127.0.0.1", porta))
                return porta
            except OSError:
                continue  # porta ocupada: vai para a próxima
    return inicial


def abrir_navegador_quando_pronto(porta: int, token: str) -> None:
    """Espera o servidor responder e só então abre o navegador, já com o token na URL."""
    for _ in range(300):  # até ~30 s
        try:
            socket.create_connection(("127.0.0.1", porta), timeout=0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    webbrowser.open(f"http://127.0.0.1:{porta}/?t={token}")


def main() -> None:
    # No .exe, os arquivos do app ficam na pasta indicada em sys._MEIPASS.
    # getattr(objeto, "nome", padrão) lê um atributo e devolve o padrão se ele não existir.
    # Fora do .exe, usamos a pasta deste próprio arquivo (__file__).
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    porta = porta_livre()
    # Senha de uso único desta execução. O app move arquivos; sem isso, qualquer outro usuário
    # ou programa deste computador que achasse a porta conseguiria usá-lo. O app.py só mostra
    # a tela a quem abriu o endereço com este token (o navegador é aberto por aqui, já com ele).
    token = secrets.token_urlsafe(16)
    os.environ["ORGANIZADOR_TOKEN"] = token
    threading.Thread(target=abrir_navegador_quando_pronto, args=(porta, token), daemon=True).start()
    # sys.argv é a lista de argumentos da linha de comando. Montamos aqui o equivalente a:
    #   streamlit run app.py --server.address=127.0.0.1 --server.port=... (etc.)
    # Argumentos digitados pelo usuário NÃO são repassados: assim ninguém abre o app para a rede
    # (ex.: --server.address=0.0.0.0) por engano.
    sys.argv = [
        "streamlit",
        "run",
        str(base / "app.py"),  # o operador / junta partes de caminho com pathlib
        "--global.developmentMode=false",
        # Só este computador acessa: o app move arquivos, não deve ficar exposto na rede.
        # 127.0.0.1 em vez de "localhost": não herda os cookies de outros projetos em localhost.
        "--server.address=127.0.0.1",
        f"--server.port={porta}",
        "--server.headless=true",  # o navegador é aberto por abrir_navegador_quando_pronto
        "--server.showEmailPrompt=false",
        "--server.fileWatcherType=none",
        "--browser.gatherUsageStats=false",
        "--client.toolbarMode=minimal",
    ]
    sys.exit(cli.main())


# Só executa main() quando o arquivo é rodado diretamente (python executar.py),
# e não quando é importado por outro arquivo.
if __name__ == "__main__":
    main()
