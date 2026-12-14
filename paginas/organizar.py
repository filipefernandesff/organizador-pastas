"""Página principal: escolher a pasta, ver a prévia e organizar.

COMO LER ESTE ARQUIVO:
- Tudo fora de funções (do `st.title` para baixo) roda de cima para baixo A CADA interação
  do usuário. É assim que o Streamlit funciona: clicou, o script roda de novo.
- `st.session_state` é um dicionário que SOBREVIVE entre essas execuções. É a "memória" do app.
- `st.stop()` interrompe o script naquele ponto (usado quando não há o que mostrar).
"""

import re
from collections import Counter
from pathlib import Path

import streamlit as st

from organizador import categorias, historico, motor, sistema


# ---------------------------------------------------------------------------
# Callbacks: funções chamadas pelo Streamlit QUANDO um botão é clicado (on_click).
# Elas rodam ANTES do resto do script, por isso podem alterar o session_state com segurança,
# inclusive o valor de um campo de texto que já está na tela.
# ---------------------------------------------------------------------------
def usar_downloads():
    st.session_state.pasta = str(sistema.pasta_downloads())


def usar_pasta(caminho: Path):
    st.session_state.pasta = str(caminho)


def navegar_para(caminho: Path):
    # Guarda em que pasta o seletor (janela de escolher pasta) está navegando.
    st.session_state.navegando = str(caminho)


def iniciar_navegacao():
    """O seletor começa na pasta que está no campo, se ela existir."""
    atual = Path(st.session_state.pasta.strip().strip('"'))
    # Expressão condicional: `A if condição else B`.
    navegar_para(atual if atual.is_absolute() and atual.is_dir() else sistema.pasta_downloads())


# @st.dialog transforma a função numa janela pop-up (modal) sobre a página.
@st.dialog("Escolher pasta", width="large")
def seletor_de_pasta():
    atual = Path(st.session_state.navegando)

    # Linha de botões de atalho (Downloads, Documentos, Disco C: ...).
    with st.container(horizontal=True):
        for nome, caminho in sistema.atalhos().items():
            # `key` precisa ser único por widget. `args` são passados para a função on_click.
            st.button(nome, key=f"atalho_{nome}", on_click=navegar_para, args=(caminho,))

    st.caption("Você está em:")
    st.code(str(atual), language=None, wrap_lines=True)
    st.button(
        "Voltar uma pasta",
        key="voltar",
        icon=":material/arrow_upward:",
        on_click=navegar_para,
        args=(atual.parent,),
        disabled=atual.parent == atual,  # na raiz do disco não há "pasta de cima"
    )

    # Caixa com rolagem (altura fixa) listando as subpastas.
    with st.container(height=280):
        try:
            pastas = sistema.subpastas(atual)
        except OSError:
            st.warning("Não foi possível abrir esta pasta.")
        else:  # `else` do try: só roda se NÃO houve erro
            if not pastas:
                st.caption("Não há outras pastas aqui dentro.")
            for p in pastas:
                st.button(
                    # re.sub coloca uma "\" antes de caracteres que o Markdown interpretaria
                    # (como * ou _), para o nome da pasta aparecer exatamente como é.
                    re.sub(r"([\\`*_\[\]~:$])", r"\\\1", p.name),  # nome literal, sem formatação
                    key=f"abrir_{p.name}",
                    icon=":material/folder:",
                    on_click=navegar_para,
                    args=(p,),
                    width="stretch",
                )

    # st.button devolve True no clique. O on_click já gravou a pasta; o rerun fecha a janela.
    if st.button("Usar esta pasta", key="confirmar_pasta", type="primary", on_click=usar_pasta, args=(atual,)):
        st.rerun()


LIMITE_PREVIA = 500  # linhas mostradas na tabela; pastas enormes não travam a tela


# O Streamlit roda o script inteiro a cada clique; sem cache, a pasta seria varrida de novo
# toda vez. Os argumentos formam a "chave": mudou a pasta (mtime), a opção ou o arquivo de
# categorias, o plano é recalculado. ttl=30 limita o quanto um tamanho de arquivo pode ficar velho.
@st.cache_data(ttl=30, show_spinner=False)
def planejar_com_cache(pasta: Path, por_extensao: bool, mtime_pasta: int, mtime_categorias: int):
    return motor.planejar(pasta, por_extensao)


def _mtime(caminho: Path) -> int:
    try:
        return caminho.stat().st_mtime_ns
    except OSError:
        return 0  # arquivo não existe (ex.: categorias nunca personalizadas)


def formatar_tamanho(bytes_: int) -> str:
    """Converte bytes em texto legível: 1536 -> '1,5 KB'."""
    valor = float(bytes_)
    for unidade in ("B", "KB", "MB", "GB"):
        if valor < 1024:
            break  # já cabe nesta unidade
        valor /= 1024  # sobe para a próxima unidade
    else:  # `else` do for: só roda se o laço terminou SEM `break` (passou de GB)
        unidade = "TB"
    # Bytes inteiros não precisam de casa decimal; as demais unidades usam vírgula (padrão BR).
    return f"{valor:.0f} {unidade}" if unidade == "B" else f"{valor:.1f} {unidade}".replace(".", ",")


# ---------------------------------------------------------------------------
# A TELA (esta parte roda a cada interação)
# ---------------------------------------------------------------------------
st.title("🗂️ Organizador de Pastas")
st.caption("Separa os arquivos soltos em pastas por tipo. Nada é apagado e dá para desfazer.")

# O Streamlit esquece o valor de um campo ao trocar de página; por isso guardamos uma cópia.
# Na 1ª execução "pasta" ainda não existe: usamos a última pasta usada ou Downloads.
if "pasta" not in st.session_state:
    st.session_state.pasta = st.session_state.get("ultima_pasta", str(sistema.pasta_downloads()))

# `key="pasta"` liga o campo de texto ao session_state: o que o usuário digita já fica lá.
st.text_input("Pasta que será organizada", key="pasta")
st.session_state.ultima_pasta = st.session_state.pasta

# Três colunas na proporção 1:1:2; a terceira (`_`) é só espaço vazio.
col1, col2, _ = st.columns([1, 1, 2])
col1.button("📥 Usar Downloads", on_click=usar_downloads, width="stretch")
if col2.button("📂 Escolher pasta...", key="escolher_pasta", on_click=iniciar_navegacao, width="stretch"):
    seletor_de_pasta()  # abre o pop-up

por_extensao = st.checkbox(
    "Criar subpasta por extensão",
    value=True,
    help="Ligado: Músicas/MP3/som.mp3. Desligado: Músicas/som.mp3.",
)

# Resultado da última execução (mostrado depois que a tela recarrega).
# pop(chave, None) lê E remove o valor: a mensagem aparece uma vez só.
# `if resultado := ...` atribui e testa ao mesmo tempo (None = não há mensagem pendente).
if resultado := st.session_state.pop("resultado", None):
    quantidade, erros = resultado  # desempacota a tupla
    if quantidade:
        st.success(f"{quantidade} arquivo(s) organizado(s). Para voltar atrás, use **Histórico e desfazer**.")
    if erros:
        st.warning("Não foi possível mover:\n\n" + "\n".join(f"- {e}" for e in erros))

# Valida a pasta e calcula o plano. Nenhum arquivo é alterado nesta etapa.
try:
    pasta = motor.validar_pasta(st.session_state.pasta)
    plano = planejar_com_cache(pasta, por_extensao, _mtime(pasta), _mtime(categorias.arquivo_categorias()))
except ValueError as erro:  # pasta inválida ou proibida
    st.error(str(erro))
    st.stop()
except OSError as erro:  # sem permissão, disco indisponível...
    st.error(f"Não foi possível ler a pasta: {erro.strerror or erro}")
    st.stop()

st.divider()

if not plano:  # lista vazia = nada para organizar
    st.info("Nenhum arquivo solto para organizar nesta pasta. 👍")
    st.stop()

st.subheader("Prévia")
# Counter conta quantas vezes cada valor aparece: {"Músicas": 3, "Imagens": 5, ...}
contagem = Counter(m.categoria for m in plano)
escolhidas = st.multiselect(
    "Categorias que serão organizadas",
    options=sorted(contagem),
    default=sorted(contagem),  # começa com todas marcadas
    format_func=lambda c: f"{c} ({contagem[c]})",  # mostra "Músicas (3)" em vez de só "Músicas"
)
# List comprehension com filtro: só os movimentos das categorias que o usuário deixou marcadas.
selecionados = [m for m in plano if m.categoria in escolhidas]

col1, col2 = st.columns(2)
col1.metric("Arquivos", len(selecionados))
col2.metric("Tamanho total", formatar_tamanho(sum(m.tamanho for m in selecionados)))

# Tabela da prévia: uma lista de dicionários vira uma tabela (chave = nome da coluna).
st.dataframe(
    [
        {
            "Arquivo": m.origem.name,
            # Mostra o destino relativo à pasta escolhida, ex.: "Músicas/MP3".
            "Vai para": m.destino.parent.relative_to(pasta).as_posix(),
            "Tamanho": formatar_tamanho(m.tamanho),
        }
        for m in selecionados[:LIMITE_PREVIA]
    ],
    width="stretch",
    hide_index=True,
)
if len(selecionados) > LIMITE_PREVIA:
    st.caption(f"Mostrando os primeiros {LIMITE_PREVIA} de {len(selecionados)} arquivos. Todos serão organizados.")

# O botão principal. Só aqui os arquivos são movidos de verdade.
if st.button(f"✅ Organizar {len(selecionados)} arquivo(s)", type="primary", disabled=not selecionados):
    with st.spinner("Organizando..."):  # mostra um "carregando" enquanto o bloco roda
        # O diário grava no histórico a cada arquivo movido, para o "Desfazer" funcionar
        # depois, mesmo que o programa seja fechado no meio.
        with historico.Diario(pasta) as diario:
            movidos, _, erros = motor.executar(selecionados, diario.anotar)
        planejar_com_cache.clear()  # a pasta mudou: o plano antigo não vale mais
    # Guarda o resultado para mostrá-lo após o rerun (que também atualiza a prévia).
    st.session_state.resultado = (len(movidos), erros)
    st.rerun()
