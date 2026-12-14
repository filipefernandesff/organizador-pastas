"""Guarda o que foi movido, para permitir desfazer.

Cada organização vira um arquivo (ex.: 20261214-153000-123456.jsonl) com a lista
"de onde -> para onde" de cada arquivo. Para desfazer, basta mover tudo de volta.

O registro é gravado DURANTE a organização, uma linha por arquivo movido (formato "JSON Lines":
um JSON por linha). Assim, se o programa for fechado ou o computador desligar no meio, o que
já foi movido continua aparecendo no histórico e pode ser desfeito.
Registros antigos (.json, um único objeto) continuam sendo lidos normalmente.
"""

import json
import os
from datetime import datetime
from pathlib import Path

from organizador import motor


def pasta_dados() -> Path:
    """Onde os registros ficam: %LOCALAPPDATA%\\OrganizadorPastas\\historico."""
    # Os testes definem ORGANIZADOR_DADOS para gravar numa pasta temporária.
    base = os.environ.get("ORGANIZADOR_DADOS")
    if base:
        return Path(base)
    return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "OrganizadorPastas" / "historico"


def _gravar(arquivo: Path, registro: dict) -> None:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    # json.dumps transforma o dicionário em texto JSON; indent=2 deixa legível para humanos.
    arquivo.write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")


class Diario:
    """Registro de UMA organização, gravado em disco a cada arquivo movido.

    Uso (o `with` fecha o arquivo e descarta o registro se nada foi movido):
        with historico.Diario(pasta) as diario:
            motor.executar(plano, diario.anotar)
    """

    def __init__(self, pasta: Path):
        agora = datetime.now()
        # O nome usa data e hora (com microssegundos) para ser único e ordenável.
        self.arquivo = pasta_dados() / f"{agora:%Y%m%d-%H%M%S-%f}.jsonl"
        self.arquivo.parent.mkdir(parents=True, exist_ok=True)
        self._saida = self.arquivo.open("a", encoding="utf-8")
        self._quantidade = 0
        # Primeira linha: quando e em qual pasta. JSON não guarda Path, então usamos str().
        self._linha({"data": agora.isoformat(timespec="seconds"), "pasta": str(pasta)})

    def _linha(self, dados: dict) -> None:
        self._saida.write(json.dumps(dados, ensure_ascii=False) + "\n")
        self._saida.flush()  # empurra para o sistema operacional já: não fica só na memória

    def anotar(self, origem: Path, destino: Path, pastas_novas: list[Path]) -> None:
        """Chamado pelo motor logo após cada arquivo ser movido."""
        self._linha({"movido": [str(origem), str(destino)], "criadas": [str(p) for p in pastas_novas]})
        self._quantidade += 1

    def __enter__(self) -> "Diario":
        return self

    def __exit__(self, *_erro) -> None:
        self._saida.close()
        if not self._quantidade:
            self.arquivo.unlink(missing_ok=True)  # nada foi movido: não há o que desfazer


def _ler(arquivo: Path) -> dict:
    """Lê um registro (formato novo .jsonl ou antigo .json) como
    {"data", "pasta", "movidos": [[origem, destino], ...], "pastas_criadas": [...]}."""
    texto = arquivo.read_text(encoding="utf-8")
    if arquivo.suffix == ".json":
        return json.loads(texto)
    linhas = texto.splitlines()
    registro = json.loads(linhas[0])  # cabeçalho; se estiver quebrado, o chamador trata o ValueError
    registro["movidos"] = []
    registro["pastas_criadas"] = []
    for linha in linhas[1:]:
        try:
            dados = json.loads(linha)
        except ValueError:
            continue  # última linha cortada por um desligamento no meio da gravação
        registro["movidos"].append(dados["movido"])
        registro["pastas_criadas"].extend(dados["criadas"])
    return registro


def listar() -> list[tuple[Path, dict]]:
    """Organizações registradas, da mais recente para a mais antiga."""
    registros = []
    pasta = pasta_dados()
    # Como o nome começa pela data, ordenar pelo nome = ordenar por data.
    for arquivo in sorted([*pasta.glob("*.jsonl"), *pasta.glob("*.json")], key=lambda a: a.name, reverse=True):
        try:
            registro = _ler(arquivo)
            if registro["movidos"]:
                registros.append((arquivo, registro))
        except (OSError, ValueError, KeyError, IndexError):
            continue  # arquivo ilegível ou JSON quebrado: ignora e segue
    return registros


def desfazer(arquivo: Path) -> tuple[int, list[str]]:
    """Devolve os arquivos ao lugar original. Retorna (quantidade, erros)."""
    registro = _ler(arquivo)
    # O registro é só um arquivo de texto na pasta do usuário: não confiamos nele às cegas.
    try:
        pasta = motor.validar_pasta(registro["pasta"])
    except ValueError as erro:
        return 0, [f"Registro recusado: {erro}"]

    restaurados = 0
    pendentes = []  # o que falhou, para tentar de novo depois
    erros = []

    # reversed(): desfaz do último movido para o primeiro, a ordem inversa de como foi feito.
    for origem, destino in reversed(registro["movidos"]):  # cada item é um par [origem, destino]
        try:
            # Todo arquivo veio de DENTRO da pasta organizada e foi para dentro dela.
            if Path(origem).parent != pasta or not Path(destino).is_relative_to(pasta):
                erros.append(f"{Path(destino).name}: registro inconsistente, ignorado.")
                continue
            if not Path(destino).exists():
                erros.append(f"{Path(destino).name}: não está mais onde foi colocado.")
                continue
            # Reaproveita a função mover do motor, só que no sentido contrário (destino -> origem).
            motor.mover(Path(destino), Path(origem), [])
            restaurados += 1
        except OSError as erro:
            # erro.strerror é a mensagem do sistema operacional (ex.: "Permission denied").
            erros.append(f"{Path(destino).name}: {erro.strerror or erro}")
            pendentes.append([origem, destino])

    # Remove só as pastas que o app criou, e só se ficaram vazias (mais profundas primeiro).
    # key=len ordena pelo tamanho do caminho: caminhos longos são subpastas, então vêm antes.
    for criada in sorted(registro["pastas_criadas"], key=len, reverse=True):
        try:
            Path(criada).rmdir()  # rmdir só remove pasta VAZIA; se tiver algo, dá OSError
        except OSError:
            pass  # `pass` = não faz nada (aqui é o comportamento desejado)

    if pendentes:  # ex.: arquivo aberto em outro programa; dá para tentar de novo
        registro["movidos"] = pendentes[::-1]  # [::-1] inverte a lista
        # Reescreve no formato simples (.json); se era .jsonl, o antigo sai.
        _gravar(arquivo.with_suffix(".json"), registro)
        if arquivo.suffix != ".json":
            arquivo.unlink()
    else:
        arquivo.unlink()  # tudo restaurado: o registro não é mais necessário

    return restaurados, erros
