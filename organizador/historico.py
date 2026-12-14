"""Guarda o que foi movido, para permitir desfazer.

Cada organização vira um arquivo JSON (ex.: 20261214-153000-123456.json) com a lista
"de onde -> para onde" de cada arquivo. Para desfazer, basta mover tudo de volta.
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


def salvar(pasta: Path, movidos: list[tuple[Path, Path]], pastas_criadas: list[Path]) -> None:
    """Registra uma organização. `movidos` é uma lista de tuplas (origem, destino)."""
    if not movidos:
        return  # nada foi movido, não há o que desfazer
    agora = datetime.now()
    # JSON não guarda objetos Path, então convertemos tudo para texto com str().
    registro = {
        "data": agora.isoformat(timespec="seconds"),
        "pasta": str(pasta),
        "movidos": [[str(origem), str(destino)] for origem, destino in movidos],
        "pastas_criadas": [str(p) for p in pastas_criadas],
    }
    # O nome do arquivo usa data e hora (com microssegundos) para ser único e ordenável.
    _gravar(pasta_dados() / f"{agora:%Y%m%d-%H%M%S-%f}.json", registro)


def listar() -> list[tuple[Path, dict]]:
    """Organizações registradas, da mais recente para a mais antiga."""
    registros = []
    # Como o nome começa pela data, ordenar pelo nome = ordenar por data.
    for arquivo in sorted(pasta_dados().glob("*.json"), reverse=True):
        try:
            registros.append((arquivo, json.loads(arquivo.read_text(encoding="utf-8"))))
        except (OSError, ValueError):
            continue  # arquivo ilegível ou JSON quebrado: ignora e segue
    return registros


def desfazer(arquivo: Path) -> tuple[int, list[str]]:
    """Devolve os arquivos ao lugar original. Retorna (quantidade, erros)."""
    registro = json.loads(arquivo.read_text(encoding="utf-8"))
    restaurados = 0
    pendentes = []  # o que falhou, para tentar de novo depois
    erros = []

    # reversed(): desfaz do último movido para o primeiro, a ordem inversa de como foi feito.
    for origem, destino in reversed(registro["movidos"]):  # cada item é um par [origem, destino]
        try:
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
        _gravar(arquivo, registro)
    else:
        arquivo.unlink()  # tudo restaurado: o registro não é mais necessário

    return restaurados, erros
