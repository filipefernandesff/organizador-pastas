"""Quais extensões vão para qual pasta.

O usuário altera isso pela tela "Categorias". As mudanças ficam num arquivo JSON na pasta de
dados dele, e não dentro do .exe, então não se perdem quando o app é atualizado.
CATEGORIAS_PADRAO é o que vem de fábrica, usado enquanto o arquivo não existe.

CONCEITOS DE PYTHON USADOS AQUI:
- dict (dicionário): pares chave -> valor, como {"Músicas": {...}}.
- set (conjunto): coleção sem repetição e sem ordem; ótima para "esta extensão está na lista?".
- JSON: formato de texto para salvar dicionários e listas em arquivo.
- expressões regulares (módulo `re`): padrões para validar/separar texto.
"""

import json
import os
import re
from pathlib import Path

# Dicionário "nome da pasta" -> conjunto de extensões. `dict[str, set[str]]` é só uma
# anotação de tipo: chaves são texto, valores são conjuntos de texto.
CATEGORIAS_PADRAO: dict[str, set[str]] = {
    "Músicas": {"mp3", "wav", "flac", "aac", "ogg", "m4a", "wma", "opus", "mid"},
    "Vídeos": {"mp4", "mkv", "avi", "mov", "wmv", "flv", "webm", "m4v", "mpg", "mpeg", "3gp"},
    "Imagens": {"jpg", "jpeg", "png", "gif", "bmp", "webp", "svg", "tif", "tiff", "ico", "heic", "avif", "raw"},
    "Documentos": {"pdf", "doc", "docx", "txt", "rtf", "odt", "md", "epub", "mobi"},
    "Planilhas": {"xls", "xlsx", "xlsm", "csv", "ods"},
    "Apresentações": {"ppt", "pptx", "pps", "ppsx", "odp"},
    "Compactados": {"zip", "rar", "7z", "tar", "gz", "bz2", "xz"},
    "Programas": {"exe", "msi", "msix", "apk", "appx", "bat", "cmd", "deb", "dmg"},
    "Imagens de Disco": {"iso", "img", "vhd", "vhdx"},
    "Design": {"psd", "ai", "fig", "xd", "cdr", "indd", "blend"},
    "Fontes": {"ttf", "otf", "woff", "woff2"},
    "Código": {"py", "js", "ts", "html", "css", "java", "c", "cpp", "cs", "php", "sql", "json", "xml", "yml", "yaml", "ipynb", "ps1", "sh"},
    "Torrents": {"torrent"},
}

# Nome da pasta para tudo que não tem categoria. Em MAIÚSCULAS por convenção: é uma constante.
OUTROS = "Outros"

# O nome da categoria vira nome de pasta, então precisa ser aceito pelo Windows.
_CARACTERES_PROIBIDOS = '<>:"/\\|?*'
# O Windows proíbe pastas chamadas con, nul, com1... lpt9. Montamos o conjunto com uma
# "set comprehension": `*(... for i in range(10))` gera com0..com9 e lpt0..lpt9.
_NOMES_RESERVADOS = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(10)), *(f"lpt{i}" for i in range(10))}
# O "_" no início do nome é convenção: "uso interno deste arquivo, não importe de fora".


def arquivo_categorias() -> Path:
    """Caminho do categorias.json do usuário (em %LOCALAPPDATA%\\OrganizadorPastas)."""
    # A variável de ambiente permite redirecionar o arquivo (os testes usam isso para
    # não mexer nos dados reais).
    caminho = os.environ.get("ORGANIZADOR_CATEGORIAS")
    if caminho:
        return Path(caminho)
    return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "OrganizadorPastas" / "categorias.json"


def carregar() -> dict[str, set[str]]:
    """Categorias do usuário, ou as padrão se ele nunca alterou nada."""
    try:
        # utf-8-sig: aceita o arquivo mesmo se for salvo pelo Bloco de Notas com BOM.
        texto = arquivo_categorias().read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        # Sem arquivo = usuário nunca personalizou. Devolvemos uma CÓPIA do padrão
        # (set(extensoes)) para que quem receber possa alterar sem estragar o original.
        return {nome: set(extensoes) for nome, extensoes in CATEGORIAS_PADRAO.items()}
    try:
        # json.loads converte o texto JSON em dicionário/lista Python.
        return validar(json.loads(texto))
    except ValueError as erro:
        # `raise ... from erro` mantém o erro original encadeado, útil para depurar.
        raise ValueError(f"O arquivo de categorias está com problema: {erro}") from erro


def salvar(categorias: dict[str, set[str]]) -> None:
    limpas = validar(categorias)  # nunca grava dados inválidos
    arquivo = arquivo_categorias()
    arquivo.parent.mkdir(parents=True, exist_ok=True)  # cria a pasta se não existir
    # Grava em um temporário e troca, para não corromper o arquivo se algo falhar no meio.
    temporario = arquivo.with_suffix(".tmp")
    # JSON não aceita `set`, então convertemos cada conjunto em lista ordenada.
    dados = {nome: sorted(extensoes) for nome, extensoes in limpas.items()}
    # ensure_ascii=False mantém acentos legíveis ("Músicas" em vez de "Músicas").
    temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    temporario.replace(arquivo)  # troca atômica: ou fica o antigo ou fica o novo, nunca metade


def restaurar_padrao() -> None:
    # Apagar o arquivo do usuário faz carregar() voltar a usar CATEGORIAS_PADRAO.
    arquivo_categorias().unlink(missing_ok=True)


def com_categoria(atuais: dict[str, set[str]], antigo: str | None, nome: str, extensoes: list[str]) -> dict:
    """Cópia das categorias com uma criada (antigo=None) ou alterada, mantendo a ordem."""
    nome = nome.strip()
    # any(...) é True se ALGUM item satisfaz a condição. Compara em minúsculas para que
    # "música" e "Música" contem como o mesmo nome (o Windows não distingue).
    if any(n.lower() == nome.lower() for n in atuais if n != antigo):
        raise ValueError(f"Já existe uma categoria chamada {nome}.")
    # Aceita várias de uma vez, como "mp3, wav".
    # re.split quebra o texto em vírgula, ponto e vírgula ou espaço; `if parte` descarta vazios.
    separadas = {parte for item in extensoes for parte in re.split(r"[,;\s]+", item) if parte}
    # Reconstrói o dicionário: se for a categoria editada, usa o novo nome e as novas
    # extensões; as demais ficam como estavam. Reconstruir mantém a ordem original.
    novas = {nome if n == antigo else n: separadas if n == antigo else e for n, e in atuais.items()}
    if antigo is None:  # categoria nova: entra no final
        novas[nome] = separadas
    return novas


def validar(categorias: object) -> dict[str, set[str]]:
    """Devolve as categorias limpas ou levanta ValueError explicando o problema."""
    if not isinstance(categorias, dict):
        raise ValueError("Formato inválido.")

    limpas: dict[str, set[str]] = {}
    dono_da_extensao: dict[str, str] = {}  # extensão -> categoria que a usa (detecta duplicatas)
    for nome, extensoes in categorias.items():
        nome = _validar_nome(nome)
        if any(n.lower() == nome.lower() for n in limpas):
            raise ValueError(f"Já existe uma categoria chamada {nome}.")
        if not isinstance(extensoes, (list, set)) or not extensoes:
            raise ValueError(f"A categoria {nome} precisa de pelo menos uma extensão.")

        limpas[nome] = {_validar_extensao(e) for e in extensoes}
        # Uma extensão não pode estar em duas pastas, senão não saberíamos para onde mover.
        for extensao in sorted(limpas[nome]):
            if extensao in dono_da_extensao:
                raise ValueError(
                    f"A extensão .{extensao} está em duas categorias: {dono_da_extensao[extensao]} e {nome}. "
                    "Ela só pode ficar em uma."
                )
            dono_da_extensao[extensao] = nome
    return limpas


def _validar_nome(nome: str) -> str:
    nome = nome.strip()
    if not nome:
        raise ValueError("Dê um nome para a categoria.")
    if nome.lower() == OUTROS.lower():
        raise ValueError(f'O nome "{OUTROS}" é reservado para o que não tem categoria.')
    if (
        len(nome) > 60
        or nome.endswith(".")
        or nome.split(".")[0].lower() in _NOMES_RESERVADOS
        # ord(c) < 32 são caracteres de controle invisíveis (quebra de linha, tab...).
        or any(c in _CARACTERES_PROIBIDOS or ord(c) < 32 for c in nome)
    ):
        raise ValueError(f'"{nome}" não pode ser nome de pasta. Evite {_CARACTERES_PROIBIDOS} e ponto no final.')
    return nome


def _validar_extensao(texto: object) -> str:
    # Normaliza: tira espaços, deixa minúsculo e aceita ".mp3" ou "*.mp3" como "mp3".
    extensao = str(texto).strip().lower().removeprefix("*").removeprefix(".")
    # fullmatch exige que o texto INTEIRO case com o padrão: de 1 a 20 caracteres entre
    # letras, números, "_" e alguns símbolos permitidos em nomes de arquivo.
    if not re.fullmatch(r"[\w+\-~#!$&@()]{1,20}", extensao):
        raise ValueError(f'"{texto}" não é uma extensão válida. Digite só o final do arquivo, como mp3 ou pdf.')
    return extensao


def mapa_por_extensao() -> dict[str, str]:
    """{'mp3': 'Músicas', 'pdf': 'Documentos', ...}

    Inverte o dicionário (categoria -> extensões) para (extensão -> categoria), que é a
    forma ideal para consultar "em qual pasta vai este arquivo?" de maneira instantânea.
    """
    return {extensao: nome for nome, extensoes in carregar().items() for extensao in extensoes}
