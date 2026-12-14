import os
import unittest
from unittest import mock

import notion_sync as n


class T(unittest.TestCase):
    def test_sem_token(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(n.rodar(), 0)

    def test_volta_props(self):
        p = n.props_volta({"etapa": "Reprovado", "video": "https://x/v.mp4", "nota": 6, "motivo": "m", "obs": "o"})
        self.assertEqual(p["Etapa"]["status"]["name"], "Reprovado")
        self.assertEqual(p["Nota de qualidade"]["number"], 6)
        self.assertIn("m || o", p["Motivo da reprovação"]["rich_text"][0]["text"]["content"])

    def test_texto_grande_em_pedacos(self):
        self.assertEqual(len(n.texto("a" * 4000)["rich_text"]), 3)

    def test_preencher_so_em_pedido(self):
        page = {"properties": {"Etapa": {"status": {"name": "Editando"}}}}
        with mock.patch.dict(os.environ, {"NOTION_TOKEN": "x"}), \
                mock.patch.object(n, "ler", side_effect=[{}, {"id1": {"roteiro": "r", "legenda": "l"}}]), \
                mock.patch("requests.get") as g, mock.patch("requests.patch") as pa:
            g.return_value = mock.Mock(status_code=200, json=lambda: page)
            self.assertEqual(n.rodar(), 0)
            pa.assert_not_called()


if __name__ == "__main__":
    unittest.main()
