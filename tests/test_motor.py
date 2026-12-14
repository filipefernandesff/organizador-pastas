import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from organizador import categorias, historico, motor


class TesteOrganizador(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        raiz = Path(temporaria.name).resolve()
        self.pasta = raiz / "baguncada"
        self.pasta.mkdir()
        os.environ["ORGANIZADOR_DADOS"] = str(raiz / "dados")
        self.addCleanup(os.environ.pop, "ORGANIZADOR_DADOS")
        os.environ["ORGANIZADOR_CATEGORIAS"] = str(raiz / "categorias.json")
        self.addCleanup(os.environ.pop, "ORGANIZADOR_CATEGORIAS")

    def criar(self, nome, conteudo="x"):
        arquivo = self.pasta / nome
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(conteudo, encoding="utf-8")
        return arquivo

    def organizar(self, **opcoes):
        with historico.Diario(self.pasta) as diario:
            _, _, erros = motor.executar(motor.planejar(self.pasta, **opcoes), diario.anotar)
        self.assertEqual(erros, [])

    def arvore(self):
        return sorted(p.relative_to(self.pasta).as_posix() for p in self.pasta.rglob("*"))

    def test_categorias_padrao(self):
        self.assertEqual(categorias.validar(categorias.CATEGORIAS_PADRAO), categorias.CATEGORIAS_PADRAO)
        self.assertEqual(categorias.carregar(), categorias.CATEGORIAS_PADRAO)

    def test_categorias_do_usuario_sao_salvas_e_usadas(self):
        novas = categorias.com_categoria(categorias.carregar(), None, "Livros", [".CBZ, cbr"])
        novas = categorias.com_categoria(novas, "Músicas", "Sons", ["mp3"])
        del novas["Torrents"]
        categorias.salvar(novas)

        salvas = categorias.carregar()
        self.assertEqual(salvas["Livros"], {"cbz", "cbr"})
        self.assertEqual(list(salvas)[0], "Sons")  # renomear mantém a posição
        self.assertNotIn("Torrents", salvas)

        for nome in ("gibi.cbz", "som.mp3", "onda.wav", "filme.torrent"):
            self.criar(nome)
        self.organizar(subpasta_por_extensao=False)
        self.assertEqual(
            sorted(p.relative_to(self.pasta).as_posix() for p in self.pasta.rglob("*") if p.is_file()),
            ["Livros/gibi.cbz", "Outros/filme.torrent", "Outros/onda.wav", "Sons/som.mp3"],
        )

        categorias.restaurar_padrao()
        self.assertEqual(categorias.carregar(), categorias.CATEGORIAS_PADRAO)

    def test_recusa_categorias_invalidas(self):
        casos = {
            "nome vazio": ("", ["abc"]),
            "nome que sai da pasta": ("..\\fora", ["abc"]),
            "nome reservado do Windows": ("CON", ["abc"]),
            "nome repetido": ("músicas", ["abc"]),
            "nome Outros": ("Outros", ["abc"]),
            "sem extensão": ("Nova", []),
            "extensão de outra categoria": ("Nova", ["mp3"]),
            "extensão com barra": ("Nova", ["a/b"]),
        }
        for caso, (nome, extensoes) in casos.items():
            with self.subTest(caso), self.assertRaises(ValueError):
                categorias.salvar(categorias.com_categoria(categorias.carregar(), None, nome, extensoes))
        self.assertFalse(categorias.arquivo_categorias().exists())

    def test_avisa_quando_o_arquivo_esta_corrompido(self):
        categorias.arquivo_categorias().write_text("{ quebrado", encoding="utf-8")
        with self.assertRaises(ValueError):
            categorias.carregar()

    def test_organiza_com_subpasta_por_extensao(self):
        for nome in ("som.mp3", "nota.PDF", "estranho.xyz", "sem_extensao"):
            self.criar(nome)
        self.organizar()
        for esperado in ("Músicas/MP3/som.mp3", "Documentos/PDF/nota.PDF",
                         "Outros/XYZ/estranho.xyz", "Outros/sem_extensao"):
            self.assertTrue((self.pasta / esperado).is_file(), esperado)

    def test_organiza_sem_subpasta(self):
        self.criar("som.mp3")
        self.organizar(subpasta_por_extensao=False)
        self.assertTrue((self.pasta / "Músicas/som.mp3").is_file())

    def test_ignora_subpastas_ocultos_e_downloads_incompletos(self):
        for nome in ("pasta/dentro.mp3", ".env", "desktop.ini", "video.mp4.crdownload", "~$doc.docx"):
            self.criar(nome)
        self.assertEqual(motor.planejar(self.pasta), [])

    def test_nunca_sobrescreve(self):
        self.criar("Músicas/MP3/som.mp3", "antigo")
        self.criar("som.mp3", "novo")
        self.organizar()
        self.assertEqual((self.pasta / "Músicas/MP3/som.mp3").read_text(), "antigo")
        self.assertEqual((self.pasta / "Músicas/MP3/som (1).mp3").read_text(), "novo")

    def test_desfazer_volta_ao_estado_original(self):
        self.criar("Documentos/ja_existia.pdf")
        self.criar("som.mp3")
        self.criar("nota.pdf")
        antes = self.arvore()
        self.organizar()

        arquivo, _ = historico.listar()[0]
        restaurados, erros = historico.desfazer(arquivo)

        self.assertEqual((restaurados, erros), (2, []))
        self.assertEqual(self.arvore(), antes)
        self.assertEqual(historico.listar(), [])

    def test_queda_no_meio_ainda_permite_desfazer(self):
        for nome in ("a.mp3", "b.mp3", "c.mp3"):
            self.criar(nome)
        antes = self.arvore()

        def cai_no_segundo(origem, final, novas):
            diario.anotar(origem, final, novas)
            if diario._quantidade == 2:
                raise RuntimeError("queda de energia")

        with self.assertRaises(RuntimeError), historico.Diario(self.pasta) as diario:
            motor.executar(motor.planejar(self.pasta), cai_no_segundo)

        arquivo, registro = historico.listar()[0]
        self.assertEqual(len(registro["movidos"]), 2)
        self.assertEqual(historico.desfazer(arquivo)[0], 2)
        self.assertEqual(self.arvore(), antes)

    def test_diario_ignora_linha_cortada(self):
        self.criar("a.mp3")
        with historico.Diario(self.pasta) as diario:
            motor.executar(motor.planejar(self.pasta), diario.anotar)
        with diario.arquivo.open("a", encoding="utf-8") as f:
            f.write('{"movido": ["x"')  # linha cortada no meio
        self.assertEqual(len(historico.listar()[0][1]["movidos"]), 1)

    def test_le_historico_no_formato_antigo(self):
        self.criar("a.mp3")
        origem = self.pasta / "a.mp3"
        destino = self.pasta / "Músicas" / "MP3" / "a.mp3"
        destino.parent.mkdir(parents=True)
        origem.rename(destino)
        antigo = historico.pasta_dados() / "20260101-000000-000000.json"
        historico._gravar(antigo, {
            "data": "2026-01-01T00:00:00", "pasta": str(self.pasta),
            "movidos": [[str(origem), str(destino)]],
            "pastas_criadas": [str(destino.parent), str(destino.parent.parent)],
        })
        self.assertEqual(historico.desfazer(historico.listar()[0][0]), (1, []))
        self.assertTrue(origem.is_file())

    def test_desfazer_recusa_registro_adulterado(self):
        fora = Path(tempfile.mkdtemp())
        self.addCleanup(fora.rmdir)
        (fora / "alvo.txt").write_text("x")
        self.addCleanup((fora / "alvo.txt").unlink, missing_ok=True)
        # Registro mentindo: manda tirar um arquivo de FORA da pasta organizada.
        with historico.Diario(self.pasta) as diario:
            diario.anotar(self.pasta / "alvo.txt", fora / "alvo.txt", [])
        restaurados, erros = historico.desfazer(historico.listar()[0][0])
        self.assertEqual(restaurados, 0)
        self.assertTrue((fora / "alvo.txt").exists())
        self.assertIn("inconsistente", erros[0])

    @unittest.skipUnless(os.name == "nt", "junction só existe no Windows")
    def test_recusa_destino_que_aponta_para_fora(self):
        fora = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, fora, ignore_errors=True)
        subprocess.run(["cmd", "/c", "mklink", "/J", str(self.pasta / "Músicas"), str(fora)],
                       check=True, capture_output=True)
        self.criar("som.mp3")
        _, _, erros = motor.executar(motor.planejar(self.pasta))
        self.assertEqual(len(erros), 1)
        self.assertIn("fora", erros[0])
        self.assertTrue((self.pasta / "som.mp3").is_file())
        self.assertEqual(list(fora.iterdir()), [])

    def test_recusa_pastas_perigosas(self):
        for caminho in ("", str(Path.home()), Path.home().anchor, str(self.pasta / "nao_existe")):
            with self.assertRaises(ValueError, msg=caminho):
                motor.validar_pasta(caminho)


if __name__ == "__main__":
    unittest.main()
