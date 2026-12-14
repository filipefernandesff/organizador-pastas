"""Página de categorias: ver, criar, editar, excluir e restaurar as categorias.

A lógica de verdade (validar, salvar em JSON) está em organizador/categorias.py.
Este arquivo só cuida da tela e chama aquelas funções.
"""

import streamlit as st

from organizador import categorias

# Texto da opção especial no seletor, usada para criar uma categoria do zero.
NOVA = "➕ Nova categoria"


# Callbacks (on_click): rodam quando o botão é clicado, antes do script recarregar.
# Como não podem mostrar o erro na tela diretamente, guardam a mensagem no session_state
# e a página a exibe logo depois.
def salvar_categoria(antigo: str | None, sufixo: str):
    # Lê o que o usuário digitou nos campos (o `key` de cada campo é o nome no session_state).
    nome = st.session_state[f"nome_{sufixo}"].strip()
    try:
        novas = categorias.com_categoria(categorias.carregar(), antigo, nome, st.session_state[f"ext_{sufixo}"])
        categorias.salvar(novas)  # valida de novo e grava o JSON
    except (ValueError, OSError) as erro:  # captura dois tipos de erro de uma vez
        st.session_state.erro_categorias = str(erro)
        return
    concluir(f"Categoria **{nome}** salva.", selecionar=nome)


def excluir_categoria(nome: str):
    try:
        atuais = categorias.carregar()
        atuais.pop(nome, None)  # remove a chave do dicionário (None = não dá erro se não existir)
        categorias.salvar(atuais)
    except (ValueError, OSError) as erro:
        st.session_state.erro_categorias = str(erro)
        return
    concluir(f"Categoria **{nome}** excluída.")


def restaurar():
    categorias.restaurar_padrao()
    concluir("Categorias originais restauradas.")


def concluir(aviso: str, selecionar: str | None = None):
    st.session_state.aviso_categorias = aviso
    # Truque do Streamlit: o texto dos campos fica "preso" ao `key`. Mudando a versão, a key
    # muda, e os campos são recriados com os valores novos do arquivo.
    st.session_state.versao_categorias += 1  # recria os campos com os valores novos
    if selecionar:
        st.session_state.categoria_escolhida = selecionar
    else:
        st.session_state.pop("categoria_escolhida", None)


# setdefault só cria a chave se ela ainda não existir (valor inicial = 0).
st.session_state.setdefault("versao_categorias", 0)

st.title("📚 Categorias")
st.caption("Escolha para qual pasta vai cada tipo de arquivo.")

# Aviso de sucesso deixado por um callback (aparece uma vez só, por causa do pop).
if aviso := st.session_state.pop("aviso_categorias", None):
    st.success(aviso)

# Se o categorias.json estiver corrompido, oferece restaurar o padrão em vez de quebrar.
try:
    atuais = categorias.carregar()
except (ValueError, OSError) as erro:
    st.error(str(erro))
    st.button("Restaurar categorias originais", key="restaurar", type="primary", on_click=restaurar)
    st.stop()

# Tabela com todas as categorias. ", ".join(...) junta a lista num texto: ".mp3, .wav, ..."
st.dataframe(
    [
        {"Pasta": nome, "Extensões": ", ".join(f".{e}" for e in sorted(extensoes))}
        for nome, extensoes in atuais.items()
    ],
    width="stretch",
    hide_index=True,
    alt="Pastas de destino e as extensões de cada uma",
)
st.caption(f"Qualquer extensão que não esteja na lista vai para a pasta **{categorias.OUTROS}**.")

st.subheader("Alterar")
# `[*atuais, NOVA]` cria uma lista com os nomes das categorias + a opção "Nova categoria".
escolha = st.selectbox("Qual categoria você quer alterar?", [*atuais, NOVA], key="categoria_escolhida")
antigo = None if escolha == NOVA else escolha  # None significa "criando uma nova"
extensoes = sorted(atuais[antigo]) if antigo else []
# Sufixo único (versão + categoria) para as keys dos campos: ao trocar de categoria ou
# salvar, os campos são recriados com os valores corretos.
sufixo = f"{st.session_state.versao_categorias}_{escolha}"

st.text_input("Nome da pasta", value=antigo or "", key=f"nome_{sufixo}")
st.multiselect(
    "Extensões",
    options=extensoes,
    default=extensoes,
    accept_new_options=True,  # permite digitar extensões que não estão na lista
    key=f"ext_{sufixo}",
    placeholder="Digite uma extensão e aperte Enter",
    help="Para adicionar, digite (ex.: mp3) e aperte Enter. Para remover, clique no x.",
)

# Mostra o erro deixado pelo callback de salvar/excluir, se houver.
if erro := st.session_state.pop("erro_categorias", None):
    st.error(erro)

with st.container(horizontal=True):
    st.button(
        "Salvar",
        key="salvar_categoria",
        type="primary",
        icon=":material/save:",
        on_click=salvar_categoria,
        args=(antigo, sufixo),
    )
    if antigo:  # só dá para excluir uma categoria que já existe
        # popover = pequena janela de confirmação, para evitar exclusão sem querer.
        with st.popover("Excluir categoria", icon=":material/delete:"):
            st.write(f"Os arquivos **{antigo}** passarão a ir para **{categorias.OUTROS}**.")
            st.button("Confirmar exclusão", key="excluir_categoria", on_click=excluir_categoria, args=(antigo,))

st.divider()
with st.popover("Restaurar categorias originais", icon=":material/restart_alt:"):
    st.write("Todas as suas alterações nas categorias serão perdidas.")
    st.button("Confirmar restauração", key="restaurar", on_click=restaurar)

st.caption("Suas categorias ficam salvas em:")
st.code(str(categorias.arquivo_categorias()), language=None, wrap_lines=True)
