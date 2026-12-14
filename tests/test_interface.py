import os
import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from organizador import categorias

APP = str(Path(__file__).parent.parent / "app.py")


class TesteInterface(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.raiz = Path(temporaria.name).resolve()
        os.environ["ORGANIZADOR_CATEGORIAS"] = str(self.raiz / "categorias.json")
        self.addCleanup(os.environ.pop, "ORGANIZADOR_CATEGORIAS")
        self.app = AppTest.from_file(APP, default_timeout=30).run()

    def test_portao_exige_o_token(self):
        os.environ["ORGANIZADOR_TOKEN"] = "segredo"
        self.addCleanup(os.environ.pop, "ORGANIZADOR_TOKEN")

        sem_token = AppTest.from_file(APP, default_timeout=30).run()
        self.assertIn("Acesso negado", sem_token.error[0].value)
        self.assertEqual(len(sem_token.text_input), 0)

        errado = AppTest.from_file(APP, default_timeout=30)
        errado.query_params["t"] = "ççç"
        self.assertIn("Acesso negado", errado.run().error[0].value)

        certo = AppTest.from_file(APP, default_timeout=30)
        certo.query_params["t"] = "segredo"
        self.assertFalse(certo.run().exception)
        self.assertEqual(len(certo.text_input), 1)

    def test_navega_e_escolhe_uma_pasta(self):
        destino = self.raiz / "Minha Pasta"
        destino.mkdir()
        app = self.app
        app.text_input(key="pasta").input(str(self.raiz)).run()

        app.button(key="escolher_pasta").click().run()
        app.button(key="abrir_Minha Pasta").click().run()
        app.button(key="confirmar_pasta").click().run()

        self.assertFalse(app.exception, app.exception)
        self.assertEqual(app.text_input(key="pasta").value, str(destino))

    def test_cria_altera_e_exclui_categoria(self):
        app = self.app.switch_page("paginas/categorias.py").run()

        app.selectbox(key="categoria_escolhida").select("➕ Nova categoria").run()
        app.text_input[0].input("Livros")
        app.multiselect[0].select("cbz")
        app.button(key="salvar_categoria").click().run()
        self.assertFalse(app.exception, app.exception)
        self.assertEqual(categorias.carregar()["Livros"], {"cbz"})
        self.assertEqual(app.selectbox(key="categoria_escolhida").value, "Livros")

        app.multiselect[0].select("cbr")
        app.button(key="salvar_categoria").click().run()
        self.assertEqual(categorias.carregar()["Livros"], {"cbz", "cbr"})

        app.multiselect[0].unselect("cbz")
        app.button(key="salvar_categoria").click().run()
        self.assertEqual(categorias.carregar()["Livros"], {"cbr"})

        app.button(key="excluir_categoria").click().run()
        self.assertFalse(app.exception, app.exception)
        self.assertNotIn("Livros", categorias.carregar())

    def test_mostra_erro_sem_salvar(self):
        app = self.app.switch_page("paginas/categorias.py").run()
        app.selectbox(key="categoria_escolhida").select("➕ Nova categoria").run()
        app.text_input[0].input("Cópia")
        app.multiselect[0].select("mp3")
        app.button(key="salvar_categoria").click().run()

        self.assertIn(".mp3", app.error[0].value)
        self.assertNotIn("Cópia", categorias.carregar())


if __name__ == "__main__":
    unittest.main()
