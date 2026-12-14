<div align="center">

# 🗂️ Organizador de Pastas

**Transforme a bagunça da pasta Downloads em categorias organizadas, com prévia antes de mexer e botão de desfazer.**

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=3776AB&labelColor=FFD43B)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.50+-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![PyInstaller](https://img.shields.io/badge/PyInstaller-6.10+-8A2BE2?style=for-the-badge&logo=python&logoColor=white)](https://pyinstaller.org/)
[![Windows](https://img.shields.io/badge/Windows-10%2F11-0078D4?style=for-the-badge&logoColor=white)](https://www.microsoft.com/windows)
[![JSON](https://img.shields.io/badge/Dados-JSON-F29111?style=for-the-badge&logo=json&logoColor=white)](https://www.json.org/)
[![Testes](https://img.shields.io/badge/Testes-unittest-009688?style=for-the-badge&logo=pytest&logoColor=white)](#-testes)
[![Comentado](https://img.shields.io/badge/C%C3%B3digo-comentado%20em%20PT--BR-E91E63?style=for-the-badge&logo=bookstack&logoColor=white)](#-para-quem-quer-aprender-python)
[![Status](https://img.shields.io/badge/Status-v1.0-2EA44F?style=for-the-badge)](#)
[![Licença](https://img.shields.io/badge/Licen%C3%A7a-MIT-yellow?style=for-the-badge)](LICENSE)

</div>

<div align="center">
  <img src="docs/screenshot.png" alt="Tela do Organizador de Pastas mostrando a prévia dos arquivos e para qual pasta cada um vai" width="850">
</div>

---

## ✨ O que ele faz

App em Python + Streamlit que organiza os arquivos de uma pasta (como Downloads) por tipo:

```
Downloads/
├── Músicas/MP3/musica.mp3
├── Documentos/PDF/boleto.pdf
├── Imagens/JPG/foto.jpg
└── Outros/...
```

| | Recurso |
|---|---|
| 👀 | **Prévia** de tudo que será movido antes de mexer em qualquer arquivo |
| ↩️ | **Histórico e desfazer** para devolver os arquivos ao lugar original |
| 📚 | **Categorias editáveis**: crie, renomeie, exclua ou restaure as padrão |
| 🛡️ | **Seguro por padrão**: nunca apaga nem sobrescreve nada |
| 📂 | **Seletor de pasta** embutido no app, sem janelas externas |
| 📦 | **Gera um `.exe`** que roda em outro Windows sem instalar Python |

## 🧰 Stack

| Tecnologia | Para que é usada |
|---|---|
| ![Python](https://img.shields.io/badge/-Python-3776AB?logo=python&logoColor=3776AB&labelColor=FFD43B) | Linguagem de todo o projeto (`pathlib`, `dataclasses`, `shutil`, `json`) |
| ![Streamlit](https://img.shields.io/badge/-Streamlit-FF4B4B?logo=streamlit&logoColor=white) | Interface web local (páginas, tabelas, diálogos, `session_state`) |
| ![PyInstaller](https://img.shields.io/badge/-PyInstaller-8A2BE2?logo=python&logoColor=white) | Empacota o app num executável para Windows |
| ![JSON](https://img.shields.io/badge/-JSON-F29111?logo=json&logoColor=white) | Guarda as categorias do usuário e o histórico de organizações |
| ![Batch](https://img.shields.io/badge/-Batch-E91E63?logo=gnometerminal&logoColor=white) | Atalhos de duplo clique: `iniciar.bat` e `gerar_executavel.bat` |
| ![unittest](https://img.shields.io/badge/-unittest-009688?logo=python&logoColor=white) | Testes automatizados da lógica e da interface |

## 🚀 Como usar

Dê dois cliques em **`iniciar.bat`**. Na primeira vez ele instala o que falta; depois o app abre no navegador.

Para fechar o app, feche a janela preta (terminal).

1. Escolha a pasta (Downloads já vem preenchida).
2. Confira a prévia. Nada foi movido ainda.
3. Clique em **Organizar**.
4. Se não gostou, vá em **Histórico e desfazer**.

Ou pelo terminal:

```bash
git clone https://github.com/filipefernandesff/organizador-pastas.git
cd organizador-pastas
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.lock --require-hashes
.venv\Scripts\python executar.py
```

## 📚 Personalizar categorias

Na tela **Categorias** dá para:

- adicionar ou remover extensões de uma pasta;
- renomear, criar ou excluir categorias;
- restaurar as categorias originais.

As alterações ficam em `%LOCALAPPDATA%\OrganizadorPastas\categorias.json`. Não é preciso distribuir nenhum arquivo junto com o `.exe`, e atualizar o app não apaga as alterações. Para levar suas categorias a outro computador, copie esse arquivo para o mesmo lugar.

## 🔒 Segurança

- Só mexe nos arquivos soltos; subpastas ficam como estão.
- Nunca apaga nem sobrescreve (nome repetido vira `arquivo (1).pdf`).
- Ignora arquivos ocultos e downloads ainda em andamento.
- Recusa a raiz do disco, a pasta do usuário e pastas do sistema.
- Roda só no seu computador (não fica acessível na rede).

## 📦 Gerar o executável

Dê dois cliques em **`gerar_executavel.bat`**. Demora alguns minutos e cria:

```
dist/OrganizadorPastas/OrganizadorPastas.exe   (para usar neste computador)
dist/OrganizadorPastas.zip                     (para enviar a outras pessoas)
```

Funciona em outro Windows sem precisar instalar Python. Quem receber o `.zip` deve extrair tudo e abrir o `OrganizadorPastas.exe`. O `.exe` precisa ficar junto da pasta `_internal`.

Para mudar o número da versão, edite `organizador/__init__.py` (aparece no menu do app) e `versao.txt` (propriedades do `.exe`).

### Alertas de antivírus

Como o `.exe` não é assinado digitalmente, o antivírus ou o SmartScreen do Windows podem desconfiar dele. Gerar uma pasta, em vez de um `.exe` único, costuma reduzir os alertas, mas não garante. Se acontecer, envie o arquivo como falso positivo ao fabricante do antivírus ([Kaspersky](https://opentip.kaspersky.com), [Microsoft](https://www.microsoft.com/en-us/wdsi/filesubmission)).

## 🏗️ Estrutura do projeto

| Arquivo | Para que serve |
|---|---|
| `app.py` | Menu do app (lista de páginas) |
| `paginas/` | As telas |
| `organizador/categorias.py` | Categorias padrão e as alterações do usuário |
| `organizador/motor.py` | Lógica de organizar os arquivos |
| `organizador/historico.py` | Registro para desfazer |
| `organizador/sistema.py` | Pasta Downloads e listagem de pastas para o seletor |
| `executar.py` | Inicia o app (base do executável) |

## 🎓 Para quem quer aprender Python

O código-fonte está comentado em português, explicando as partes importantes e os conceitos de Python usados em cada trecho. Uma boa ordem de leitura:

1. `app.py`: como o Streamlit monta o menu e as páginas.
2. `organizador/motor.py`: o coração do app (`validar_pasta` → `planejar` → `executar`).
3. `organizador/categorias.py`: dicionários, conjuntos, JSON e validação.
4. `organizador/historico.py`: como o "desfazer" funciona.
5. `paginas/organizar.py`: a tela principal e o `session_state`.

## 🧩 Como adicionar uma função nova

1. Coloque a lógica em um arquivo novo em `organizador/` (sem Streamlit, fica fácil de testar).
2. Crie a tela em `paginas/minha_funcao.py`.
3. Registre em `app.py`:

```python
st.Page("paginas/minha_funcao.py", title="Minha função", icon="✨"),
```

Se a função usar uma biblioteca nova, adicione em `requirements.txt` e regenere os arquivos travados com `uv pip compile requirements.txt --generate-hashes --python-platform windows -o requirements.lock` (o mesmo para `requirements-build.txt` -> `requirements-build.lock`). No `.exe`, pode ser preciso incluir `--collect-all nome_da_biblioteca` no `gerar_executavel.bat`.

## 🧪 Testes

```
.venv\Scripts\python -m unittest discover -s tests -t .
```

## 📄 Licença

Distribuído sob a licença [MIT](LICENSE): você pode usar, copiar, modificar e distribuir, desde que mantenha o aviso de copyright.
