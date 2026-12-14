import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pipeline as p  # noqa: E402


class PlanoTrocas(unittest.TestCase):
    def test_muita_foto_troca_a_cada_2s(self):
        n, f = p.plano_trocas(16.0, 8)
        self.assertEqual(n, 7)
        self.assertAlmostEqual(f * n, 16.0)

    def test_pouca_foto_estica_em_vez_de_repetir(self):
        n, f = p.plano_trocas(15.0, 5)
        self.assertEqual(n, 5)          # nenhuma foto repete
        self.assertAlmostEqual(f, 3.0)  # cada cena dura mais, mas abaixo do teto

    def test_so_repete_quando_passa_do_teto(self):
        n, f = p.plano_trocas(18.0, 3)
        self.assertGreater(n, 3)        # 3 fotos x 3,4 s não cobre 18 s
        self.assertLessEqual(f, 3.4)

    def test_minimo_duas_cenas(self):
        self.assertGreaterEqual(p.plano_trocas(5.0, 1)[0], 2)


class Duplicadas(unittest.TestCase):
    def test_hash_acha_foto_repetida_e_diferente(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("sem Pillow")
        with tempfile.TemporaryDirectory() as d:
            def foto(nome, quad, tam=(600, 800)):
                im = Image.new("RGB", tam, "white")
                ImageDraw.Draw(im).rectangle(quad, fill="black")
                caminho = Path(d) / nome
                im.save(caminho)
                return caminho
            a = foto("a.png", (0, 0, 300, 400))
            a2 = foto("a2.png", (0, 0, 450, 600), tam=(900, 1200))  # mesma foto, outro tamanho
            b = foto("b.png", (300, 400, 600, 800))
            ha, ha2, hb = (p.hash_foto(x) for x in (a, a2, b))
            self.assertTrue(p.parecidas(ha[1], ha2[1]))
            self.assertFalse(p.parecidas(ha[1], hb[1]))
            self.assertEqual(ha[0], 600)
            self.assertLess(p.hash_foto(foto("p.png", (0, 0, 9, 9), tam=(300, 300)))[0], p.MIN_LADO)


class Partes(unittest.TestCase):
    def test_um_trabalhador_no_actions_tambem_grava_parte(self):
        self.assertTrue(p.usa_parte(1, em_actions=True))
        self.assertTrue(p.usa_parte(5, em_actions=False))
        self.assertFalse(p.usa_parte(1, em_actions=False))


if __name__ == "__main__":
    unittest.main()
