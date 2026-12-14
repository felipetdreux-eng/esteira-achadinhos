import unittest
from unittest import mock

import roteirista
from pipeline import parse_roteiro

BOM = """GANCHO: Cabe seis temperos onde cabia dois.

DEMONSTRAÇÃO: Cena 1: mostra a prateleira vazia. Cena 2: encaixa os potes. Cena 3: fecha a tampa.

PROVA/BENEFÍCIO: Seis potes de acrílico com tampa e etiqueta.

FECHAMENTO: O link tá na bio. E segue a página, que todo dia tem achado novo.

TEXTO NA TELA:
- Cabe seis temperos
- Seis potes com tampa
- Segue pra mais achados

SUGESTÃO DE CENAS: foto principal e a segunda foto."""
LEG = "Cabe seis temperos onde cabia dois.\nSeis potes com tampa.\nLink de afiliado na bio.\nSegue a página: todo dia tem achado novo.\n#achadinhos #shein #sheinbrasil #cozinha #publi"


class T(unittest.TestCase):
    def test_roteiro_bom(self):
        self.assertEqual(roteirista.validar(BOM, LEG), [])

    def test_parse_compativel(self):
        self.assertTrue(parse_roteiro(BOM))

    def test_preco(self):
        self.assertIn("fala de preço", roteirista.validar(BOM + "\nCusta R$ 20", LEG))

    def test_gancho_fraco(self):
        self.assertIn("gancho fraco", roteirista.validar(BOM.replace("Cabe seis", "Olha, cabe seis", 1), LEG))

    def test_travessao(self):
        self.assertNotIn("—", roteirista.limpar("a — b"))

    def test_legenda_grande(self):
        self.assertTrue(roteirista.validar(BOM, "x" * 700))


if __name__ == "__main__":
    unittest.main()
