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
from collections.abc import Callable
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


_OCULTOS = getattr(stat, "FILE_ATTRIBUTE_HIDDEN", 0) | getattr(stat, "FILE_ATTRIBUTE_SYSTEM", 0)


def _deve_ignorar(item: os.DirEntry, info: os.stat_result) -> bool:
    """True para arquivos que nunca devem ser movidos (sistema, ocultos, em download...).

    `item` é uma entrada de os.scandir e `info` o seu stat. No Windows o scandir já traz
    esses dados da própria listagem da pasta, então não há nova ida ao disco por arquivo.
    """
    nome = item.name.lower()
    # startswith aceita uma tupla: "começa com . OU com ~$" (~$ são temporários do Office).
    if nome in NOMES_IGNORADOS or nome.startswith((".", "~$")):
        return True
    if Path(nome).suffix.lstrip(".") in EXTENSOES_IGNORADAS:
        return True
    # O próprio executável do app, caso esteja dentro da pasta organizada.
    # sys.frozen só existe quando o programa foi empacotado em .exe pelo PyInstaller.
    if getattr(sys, "frozen", False) and Path(item.path).resolve() == Path(sys.executable).resolve():
        return True
    # No Windows, "oculto" e "sistema" são bits dentro de um número (flags).
    # `&` testa se algum desses bits está ligado no arquivo.
    return bool(getattr(info, "st_file_attributes", 0) & _OCULTOS)


def planejar(pasta: Path, subpasta_por_extensao: bool = True) -> list[Movimento]:
    """Simula a organização. Não altera nada no disco."""
    movimentos = []
    categoria_por_extensao = mapa_por_extensao()  # {'mp3': 'Músicas', ...}
    # os.scandir devolve cada item já com os dados básicos (tipo, tamanho, atributos);
    # ordenamos pelo nome em minúsculas.
    with os.scandir(pasta) as itens:
        entradas = sorted(itens, key=lambda i: i.name.lower())
    for item in entradas:
        try:
            # Pula atalhos simbólicos, subpastas (só arquivos soltos) e os ignorados.
            if item.is_symlink() or not item.is_file(follow_symlinks=False):
                continue
            info = item.stat(follow_symlinks=False)
            if _deve_ignorar(item, info):
                continue
        except OSError:
            continue  # sem permissão de leitura, ou o arquivo sumiu
        arquivo = Path(item.path)
        tamanho = info.st_size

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


def executar(
    movimentos: list[Movimento],
    ao_mover: Callable[[Path, Path, list[Path]], None] | None = None,
) -> tuple[list[tuple[Path, Path]], list[Path], list[str]]:
    """Move os arquivos. Devolve (movidos, pastas_criadas, erros).

    `ao_mover(origem, final, pastas_novas)`, se informado, é chamado logo após CADA arquivo
    ser movido. É assim que o histórico fica gravado em disco a cada passo: se o programa
    for encerrado no meio, o que já foi movido ainda pode ser desfeito.
    """
    movidos: list[tuple[Path, Path]] = []
    pastas_criadas: list[Path] = []
    erros: list[str] = []
    for m in movimentos:
        # Trava: a pasta de destino precisa continuar DENTRO da pasta organizada. Pega o
        # caso de "Músicas" ter virado um atalho/junção apontando para outro lugar do disco.
        if not m.destino.parent.resolve().is_relative_to(m.origem.parent.resolve()):
            erros.append(f"{m.origem.name}: a pasta de destino aponta para fora da pasta escolhida.")
            continue
        novas: list[Path] = []
        try:
            final = mover(m.origem, m.destino, novas)
            movidos.append((m.origem, final))
            if ao_mover:
                ao_mover(m.origem, final, novas)
        except OSError as erro:
            # Um arquivo com problema (ex.: aberto em outro programa) não derruba os outros:
            # anotamos o erro e seguimos para o próximo.
            erros.append(f"{m.origem.name}: {erro.strerror or erro}")
        finally:
            pastas_criadas.extend(novas)  # mesmo se o movimento falhou, a pasta pode ter sido criada
    # Python permite devolver vários valores de uma vez (na verdade, uma tupla).
    return movidos, pastas_criadas, erros
