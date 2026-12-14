"""Planeja e executa a organização dos arquivos.

Regras de segurança:
- só mexe nos arquivos soltos na pasta escolhida (não entra em subpastas);
- nunca sobrescreve: se o nome já existe, vira "arquivo (1).ext";
- nunca apaga arquivos;
- recusa pastas do sistema.

FLUXO PRINCIPAL (é o "coração" do app):
    validar_pasta()  ->  planejar()  ->  executar()
    (a pasta é válida?)  (o que seria movido? não mexe em nada)  (move de verdade)
Separar "planejar" de "executar" é o que permite mostrar a prévia antes de mexer nos arquivos.
"""

import os
import shutil
import stat
import sys
from dataclasses import dataclass
from pathlib import Path

from organizador.categorias import OUTROS, mapa_por_extensao

# Arquivos do sistema e downloads ainda em andamento.
NOMES_IGNORADOS = {"desktop.ini", "thumbs.db", ".ds_store"}
EXTENSOES_IGNORADAS = {"crdownload", "part", "partial", "tmp", "download"}


# @dataclass gera automaticamente __init__, __repr__ e __eq__ para uma classe que só guarda
# dados. frozen=True deixa o objeto imutável (não dá para alterar depois de criado).
@dataclass(frozen=True)
class Movimento:
    """Um arquivo que será movido: de onde, para onde, em qual categoria e quanto pesa."""

    origem: Path
    destino: Path
    categoria: str
    tamanho: int


def validar_pasta(caminho: str) -> Path:
    """Devolve a pasta pronta para uso ou levanta ValueError com a explicação."""
    # strip() tira espaços; strip('"') tira aspas (quem copia o caminho no Windows costuma trazê-las).
    texto = caminho.strip().strip('"')
    if not texto:
        raise ValueError("Informe uma pasta.")

    pasta = Path(texto).expanduser()  # expanduser transforma "~" na pasta do usuário
    if not pasta.is_dir():
        raise ValueError("Essa pasta não existe.")
    pasta = pasta.resolve()  # caminho absoluto e "limpo" (resolve .., atalhos, etc.)

    # Trava de segurança 1: nunca a raiz de um disco (C:\), onde está o sistema inteiro.
    if pasta == Path(pasta.anchor):
        raise ValueError("Por segurança, não é permitido organizar a raiz de um disco.")
    # Trava 2: nunca a pasta pessoal inteira (C:\Users\fulano).
    if pasta == Path.home().resolve():
        raise ValueError("Por segurança, escolha uma pasta dentro do seu usuário, como Downloads.")

    # Trava 3: nada dentro de Windows, Program Files e ProgramData.
    for variavel in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData"):
        valor = os.environ.get(variavel)
        if valor and pasta.is_relative_to(Path(valor).resolve()):
            raise ValueError("Por segurança, não é permitido organizar pastas do sistema.")

    return pasta


def _deve_ignorar(arquivo: Path) -> bool:
    """True para arquivos que nunca devem ser movidos (sistema, ocultos, em download...)."""
    nome = arquivo.name.lower()
    # startswith aceita uma tupla: "começa com . OU com ~$" (~$ são temporários do Office).
    if nome in NOMES_IGNORADOS or nome.startswith((".", "~$")):
        return True
    if arquivo.suffix.lower().lstrip(".") in EXTENSOES_IGNORADAS:
        return True
    # O próprio executável do app, caso esteja dentro da pasta organizada.
    # sys.frozen só existe quando o programa foi empacotado em .exe pelo PyInstaller.
    if getattr(sys, "frozen", False) and arquivo == Path(sys.executable).resolve():
        return True
    # No Windows, "oculto" e "sistema" são bits dentro de um número (flags).
    atributos = getattr(arquivo.stat(), "st_file_attributes", 0)
    # `|` junta os bits; `&` testa se algum deles está ligado no arquivo.
    ocultos = getattr(stat, "FILE_ATTRIBUTE_HIDDEN", 0) | getattr(stat, "FILE_ATTRIBUTE_SYSTEM", 0)
    return bool(atributos & ocultos)


def planejar(pasta: Path, subpasta_por_extensao: bool = True) -> list[Movimento]:
    """Simula a organização. Não altera nada no disco."""
    movimentos = []
    categoria_por_extensao = mapa_por_extensao()  # {'mp3': 'Músicas', ...}
    # iterdir() lista o conteúdo da pasta; ordenamos pelo nome em minúsculas.
    for arquivo in sorted(pasta.iterdir(), key=lambda p: p.name.lower()):
        try:
            # Pula atalhos simbólicos, subpastas (só arquivos soltos) e os ignorados.
            if arquivo.is_symlink() or not arquivo.is_file() or _deve_ignorar(arquivo):
                continue
            tamanho = arquivo.stat().st_size
        except OSError:
            continue  # sem permissão de leitura, ou o arquivo sumiu

        extensao = arquivo.suffix.lower().lstrip(".")  # "Foto.JPG" -> "jpg"
        # dict.get(chave, padrão): se a extensão não está em nenhuma categoria, vai para "Outros".
        categoria = categoria_por_extensao.get(extensao, OUTROS)
        destino = pasta / categoria
        if subpasta_por_extensao and extensao:
            destino = destino / extensao.upper()  # ex.: Músicas/MP3
        movimentos.append(Movimento(arquivo, destino / arquivo.name, categoria, tamanho))
    return movimentos


def caminho_livre(destino: Path) -> Path:
    """Se 'foto.jpg' já existe, devolve 'foto (1).jpg', e assim por diante."""
    candidato = destino
    numero = 1
    while candidato.exists():  # repete até achar um nome que não existe
        # stem = nome sem extensão ("foto"); suffix = extensão com ponto (".jpg")
        candidato = destino.with_name(f"{destino.stem} ({numero}){destino.suffix}")
        numero += 1
    return candidato


def mover(origem: Path, destino: Path, pastas_criadas: list[Path]) -> Path:
    """Move um arquivo sem sobrescrever. Anota em pastas_criadas o que precisou criar."""
    # Descobre quais pastas do caminho de destino ainda não existem (para poder remover
    # só essas ao desfazer). `(destino.parent, *destino.parent.parents)` = a pasta e todos os ancestrais.
    faltando = [p for p in (destino.parent, *destino.parent.parents) if not p.exists()]
    destino.parent.mkdir(parents=True, exist_ok=True)  # cria toda a cadeia de pastas
    pastas_criadas.extend(faltando)  # a lista é alterada "por referência": quem chamou vê o resultado
    final = caminho_livre(destino)  # garante que não vai sobrescrever nada
    shutil.move(origem, final)
    return final


def executar(movimentos: list[Movimento]) -> tuple[list[tuple[Path, Path]], list[Path], list[str]]:
    """Move os arquivos. Devolve (movidos, pastas_criadas, erros)."""
    movidos: list[tuple[Path, Path]] = []
    pastas_criadas: list[Path] = []
    erros: list[str] = []
    for m in movimentos:
        try:
            final = mover(m.origem, m.destino, pastas_criadas)
            movidos.append((m.origem, final))
        except OSError as erro:
            # Um arquivo com problema (ex.: aberto em outro programa) não derruba os outros:
            # anotamos o erro e seguimos para o próximo.
            erros.append(f"{m.origem.name}: {erro.strerror or erro}")
    # Python permite devolver vários valores de uma vez (na verdade, uma tupla).
    return movidos, pastas_criadas, erros
