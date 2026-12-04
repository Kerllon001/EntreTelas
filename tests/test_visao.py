"""Execute da raiz com python -m unittest discover -s tests -v."""

import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw

from src.visao import _filtrar_regioes, _rotular, abrir_imagem, analisar


def codificar(imagem, formato="PNG", **opcoes):
    arquivo = BytesIO()
    imagem.save(arquivo, format=formato, **opcoes)
    return arquivo.getvalue()


class TesteLeitura(unittest.TestCase):
    def test_png_real_em_caminho_e_jpeg_em_memoria(self):
        original = Image.new("RGB", (80, 60), "white")
        with TemporaryDirectory() as diretorio:
            arquivo = Path(diretorio) / "entrada.png"
            original.save(arquivo)
            self.assertEqual(abrir_imagem(arquivo).getpixel((0, 0)), (255, 255, 255))
        self.assertEqual(abrir_imagem(BytesIO(codificar(original, "JPEG"))).size, (80, 60))

    def test_conteudo_invalido_formato_nao_aceito_e_lado_excessivo(self):
        original = Image.new("RGB", (16, 16))
        for dados in (b"", b"isto nao e uma imagem", codificar(original, "GIF"),
                      codificar(Image.new("RGB", (8193, 1)))):
            with self.subTest(tamanho=len(dados)), self.assertRaises(ValueError):
                abrir_imagem(dados)

    def test_png_animado_e_recusado(self):
        frames = [Image.new("RGB", (10, 10), cor) for cor in ("red", "blue")]
        dados = codificar(frames[0], save_all=True, append_images=frames[1:])
        with self.assertRaisesRegex(ValueError, "estática"):
            abrir_imagem(dados)

    def test_cor_transparente_oculta_sobre_branco(self):
        transparente = Image.new("RGBA", (50, 40), (0, 10, 0, 0))
        normalizada = abrir_imagem(codificar(transparente))
        self.assertEqual((normalizada.mode, normalizada.getpixel((0, 0))), ("RGB", (255, 255, 255)))
        self.assertEqual(analisar(transparente, normalizada).caixas, [])

    def test_orientacao_exif(self):
        img = Image.new("RGB", (60, 40), "white")
        ImageDraw.Draw(img).rectangle((0, 0, 20, 20), fill="black")
        exif = Image.Exif()
        exif[274] = 6
        corrigida = abrir_imagem(codificar(img, "JPEG", exif=exif))
        self.assertEqual(corrigida.size, (40, 60))
        self.assertLess(max(corrigida.getpixel((35, 5))), 10)


class TesteVisao(unittest.TestCase):
    def test_entradas_identicas(self):
        imagem = Image.new("RGB", (100, 50), "#e1ff49")
        saida = analisar(imagem, imagem)
        self.assertEqual((saida.caixas, saida.pixels_alterados, saida.mascara.getbbox()), ([], 0, None))
        self.assertEqual(saida.anotada.tobytes(), imagem.tobytes())
        self.assertGreater(saida.tempo_ms, 0)

    def test_troca_de_cor_com_mesma_luminancia(self):
        referencia = Image.new("RGB", (100, 80), (255, 0, 0))
        atual = Image.new("RGB", referencia.size, (0, 130, 0))
        self.assertEqual(referencia.convert("L").getpixel((0, 0)), atual.convert("L").getpixel((0, 0)))
        saida = analisar(referencia, atual)
        self.assertEqual(saida.caixas, [(0, 0, 100, 80)])
        self.assertEqual(saida.pixels_alterados, 100 * 80)
        self.assertEqual(saida.mascara.getextrema(), (255, 255))
        self.assertNotEqual(saida.anotada.tobytes(), atual.tobytes())
        self.assertEqual(atual.getpixel((50, 40)), (0, 130, 0))

    def test_parametros_mudam_resultado(self):
        referencia = Image.new("RGB", (90, 60), "#ffffff")
        atual = referencia.copy()
        ImageDraw.Draw(atual).rectangle((20, 20, 39, 39), fill="#dedede")
        detectado = analisar(referencia, atual, limiar=20, area_minima=20)
        self.assertEqual(len(detectado.caixas), 1)
        self.assertEqual(detectado.mascara.getbbox(), detectado.caixas[0])
        self.assertEqual(detectado.pixels_alterados, detectado.mascara.histogram()[255])
        self.assertEqual(analisar(referencia, atual, limiar=40).caixas, [])
        self.assertEqual(analisar(referencia, atual, area_minima=600).caixas, [])

    def test_fechamento_conecta_sem_inflar_area(self):
        pixels = np.zeros((20, 30), dtype=bool)
        pixels[5:10, 5:10] = True
        pixels[5:10, 12:17] = True
        mascara, caixas = _filtrar_regioes(pixels, 50)
        self.assertEqual(caixas, [(5, 5, 17, 10)])
        self.assertTrue(np.array_equal(mascara, pixels))
        self.assertEqual(_filtrar_regioes(pixels, 51)[1], [])

    def test_componentes_diagonais_unioes_e_separacao(self):
        pixels = np.array([[1, 0, 1, 0, 0, 1], [0, 1, 0, 0, 0, 1]], dtype=bool)
        rotulos = _rotular(pixels)
        self.assertEqual(rotulos[0, 0], rotulos[1, 1])
        self.assertEqual(rotulos[0, 0], rotulos[0, 2])
        self.assertNotEqual(rotulos[0, 0], rotulos[0, 5])
        self.assertEqual(rotulos[0, 1], 0)

    def test_tamanhos_e_parametros_invalidos(self):
        img = Image.new("RGB", (16, 16))
        with self.assertRaisesRegex(ValueError, "largura"):
            analisar(img, Image.new("RGB", (16, 15)))
        for opcoes in ({"limiar": 0}, {"limiar": 256}, {"limiar": 4.5}, {"limiar": True},
                       {"area_minima": 0}, {"area_minima": 4_000_001}):
            with self.subTest(opcoes=opcoes), self.assertRaises(ValueError):
                analisar(img, img, **opcoes)


if __name__ == "__main__":
    unittest.main()
