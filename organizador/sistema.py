"""Pastas do computador: Downloads, atalhos e listagem de subpastas.

Não abre janelas nem executa outros programas: a escolha de pasta acontece dentro do app.
"""

import os
import stat
import sys
from pathlib import Path

# Nome na tela: (nome no registro do Windows, nome padrão da pasta)
# O Windows guarda onde ficam Downloads, Documentos etc. no "registro". Se o usuário moveu
# a pasta (ex.: para o OneDrive), o caminho real está lá e não em C:\Users\fulano\Downloads.
_PASTAS_DO_USUARIO = {
    "Downloads": ("{374DE290-123F-4565-9164-39C4925E467B}", "Downloads"),
    "Área de Trabalho": ("Desktop", "Desktop"),
    "Documentos": ("Personal", "Documents"),
    "Imagens": ("My Pictures", "Pictures"),
    "Músicas": ("My Music", "Music"),
    "Vídeos": ("My Video", "Videos"),
}

# Soma (com `|`) dos bits "oculto" e "sistema". getattr(..., 0) evita erro em Linux/Mac,
# onde essas constantes não existem.
_OCULTO = getattr(stat, "FILE_ATTRIBUTE_HIDDEN", 0) | getattr(stat, "FILE_ATTRIBUTE_SYSTEM", 0)


def _pasta_do_usuario(nome: str) -> Path:
    """Respeita o caso em que o usuário mudou a pasta de lugar (ex.: para o OneDrive)."""
    chave_registro, nome_padrao = _PASTAS_DO_USUARIO[nome]  # "desempacota" a tupla em duas variáveis
    if sys.platform == "win32":
        # winreg só existe no Windows, por isso o import fica aqui dentro, e não no topo.
        import winreg

        try:
            chave = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, chave) as k:
                valor, _ = winreg.QueryValueEx(k, chave_registro)  # `_` = valor que não vamos usar
            # O registro guarda coisas como %USERPROFILE%\Downloads; aqui expandimos a variável.
            return Path(winreg.ExpandEnvironmentStrings(valor))
        except OSError:
            pass  # não achou no registro: cai no caminho padrão logo abaixo
    return Path.home() / nome_padrao


def pasta_downloads() -> Path:
    return _pasta_do_usuario("Downloads")


def atalhos() -> dict[str, Path]:
    """Pastas mais usadas e os discos do computador."""
    # `:=` (operador "walrus") atribui e usa o valor na mesma expressão: guarda a pasta em `p`
    # e depois testa se ela existe, mantendo só as que existem.
    encontrados = {nome: p for nome in _PASTAS_DO_USUARIO if (p := _pasta_do_usuario(nome)).is_dir()}
    if sys.platform == "win32":
        # `|=` junta dois dicionários. os.listdrives() lista C:\, D:\ ...; disco[:2] pega "C:".
        encontrados |= {f"Disco {disco[:2]}": Path(disco) for disco in os.listdrives()}
    return encontrados


def subpastas(pasta: Path) -> list[Path]:
    """Subpastas visíveis, em ordem alfabética. Levanta OSError se não puder ler."""
    encontradas = []
    # os.scandir é mais rápido que iterdir quando precisamos de informações de cada item.
    with os.scandir(pasta) as itens:
        for item in itens:
            try:
                # Ignora o que não é pasta e nomes que começam com "." ou "$" (ocultos/sistema).
                if not item.is_dir() or item.name.startswith((".", "$")):
                    continue
                atributos = getattr(item.stat(follow_symlinks=False), "st_file_attributes", 0)
            except OSError:
                continue
            if not atributos & _OCULTO:  # só entra se NÃO estiver marcada como oculta/sistema
                encontradas.append(Path(item.path))
    return sorted(encontradas, key=lambda p: p.name.lower())
