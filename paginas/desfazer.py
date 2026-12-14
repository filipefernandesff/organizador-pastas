"""Página do histórico: lista as organizações feitas e permite desfazer cada uma."""

from datetime import datetime
from pathlib import Path

import streamlit as st

from organizador import historico

st.title("↩️ Histórico e desfazer")

# Mensagem do último "desfazer" (gravada no session_state antes do st.rerun abaixo).
# O pop lê e apaga, então ela só aparece uma vez.
if resultado := st.session_state.pop("desfeito", None):
    quantidade, erros = resultado
    st.success(f"{quantidade} arquivo(s) devolvido(s) ao lugar original.")
    if erros:
        st.warning("Atenção:\n\n" + "\n".join(f"- {e}" for e in erros))

# Lê os registros salvos em disco (mais recente primeiro).
registros = historico.listar()
if not registros:
    st.info("Nenhuma organização registrada ainda.")

# Cada registro vira uma "sanfona" (expander) com a lista de arquivos e o botão de desfazer.
for arquivo, registro in registros:
    # Converte a data do formato ISO ("2026-12-14T15:30:00") para o formato brasileiro.
    quando = datetime.fromisoformat(registro["data"]).strftime("%d/%m/%Y %H:%M")
    with st.expander(f"{quando} — {len(registro['movidos'])} arquivo(s) em {registro['pasta']}"):
        st.dataframe(
            # Cada item de "movidos" é um par [origem, destino]; mostramos o nome do arquivo
            # original e onde ele está agora.
            [{"Arquivo": Path(o).name, "Está em": d} for o, d in registro["movidos"]],
            width="stretch",
            hide_index=True,
        )
        # key precisa ser único por botão; o nome do arquivo de registro é único.
        if st.button("Desfazer esta organização", key=arquivo.name):
            st.session_state.desfeito = historico.desfazer(arquivo)
            st.rerun()  # recarrega a página para atualizar a lista
