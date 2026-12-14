"""Inicia o app. É este arquivo que vira o executável.

Normalmente você rodaria `streamlit run app.py` no terminal. Este script faz o mesmo
chamando o Streamlit por código, para que o PyInstaller consiga empacotar tudo num .exe.
"""

import os
import socket
import sys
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


def main() -> None:
    # No .exe, os arquivos do app ficam na pasta indicada em sys._MEIPASS.
    # getattr(objeto, "nome", padrão) lê um atributo e devolve o padrão se ele não existir.
    # Fora do .exe, usamos a pasta deste próprio arquivo (__file__).
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    # sys.argv é a lista de argumentos da linha de comando. Montamos aqui o equivalente a:
    #   streamlit run app.py --server.address=127.0.0.1 --server.port=... (etc.)
    sys.argv = [
        "streamlit",
        "run",
        str(base / "app.py"),  # o operador / junta partes de caminho com pathlib
        "--global.developmentMode=false",
        # Só este computador acessa: o app move arquivos, não deve ficar exposto na rede.
        # 127.0.0.1 em vez de "localhost": não herda os cookies de outros projetos em localhost.
        "--server.address=127.0.0.1",
        f"--server.port={porta_livre()}",
        "--server.headless=false",
        "--server.showEmailPrompt=false",
        "--server.fileWatcherType=none",
        "--browser.gatherUsageStats=false",
        "--client.toolbarMode=minimal",
        # O * "desempacota" a lista: repassa ao Streamlit qualquer argumento extra
        # que o usuário tenha digitado ao abrir o programa.
        *sys.argv[1:],
    ]
    sys.exit(cli.main())


# Só executa main() quando o arquivo é rodado diretamente (python executar.py),
# e não quando é importado por outro arquivo.
if __name__ == "__main__":
    main()
