"""Ponto de entrada da interface. Cada função do app é uma página.

COMO O STREAMLIT FUNCIONA (resumo para quem está aprendendo):
- O Streamlit transforma um script Python em um site. Não existe HTML nem JavaScript aqui:
  cada chamada `st.algumacoisa(...)` desenha um elemento na tela (título, botão, tabela...).
- A cada clique do usuário, o Streamlit executa o script INTEIRO de novo, de cima para baixo.
  Por isso o app guarda informações entre execuções em `st.session_state` (veja paginas/).
- Este arquivo (app.py) é o "menu". Ele só diz quais páginas existem; o conteúdo de cada
  uma fica na pasta paginas/.
"""

# `import ... as st` dá um apelido curto ao módulo: depois escrevemos st.title(...) em vez
# de streamlit.title(...). É uma convenção usada em todo projeto Streamlit.
import streamlit as st

# Importa a constante VERSAO definida em organizador/__init__.py.
from organizador import VERSAO

# Configurações da aba do navegador. Precisa ser a PRIMEIRA chamada do Streamlit no script.
st.set_page_config(page_title="Organizador de Pastas", page_icon="🗂️", layout="wide")

# Para adicionar uma função nova: crie um arquivo em paginas/ e acrescente uma linha aqui.
# `paginas` é uma lista (list) de objetos st.Page; cada um aponta para um arquivo .py.
paginas = [
    st.Page("paginas/organizar.py", title="Organizar", icon="🗂️", default=True),
    st.Page("paginas/desfazer.py", title="Histórico e desfazer", icon="↩️"),
    st.Page("paginas/categorias.py", title="Categorias", icon="📚"),
]

# Cria o menu lateral e devolve a página que o usuário escolheu.
pagina = st.navigation(paginas)
# f"..." é uma f-string: o que está entre {} é substituído pelo valor da variável.
st.sidebar.caption(f"Versão {VERSAO}")
# Executa o arquivo da página escolhida (ex.: paginas/organizar.py).
pagina.run()
