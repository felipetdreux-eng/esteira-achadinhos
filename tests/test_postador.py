import json, os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ROT = ("GANCHO: Cabe seis temperos onde cabia dois.\nDEMONSTRAÇÃO: x\nPROVA/BENEFÍCIO: Gira e organiza.\n"
       "FECHAMENTO: O link tá na bio.\nTEXTO NA TELA:\n- Temperos\n- Link na bio\nSUGESTÃO DE CENAS: x")
VID = "https://github.com/felipetdreux-eng/esteira-achadinhos/releases/download/videos-1/kit.mp4"


class T(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        os.environ.update(FILA_DIR=str(self.d), CONFIG_POSTAGEM=str(self.d / "cfg.json"),
                          FAKE_IG="1", FAKE_NOW="2026-12-14T09:10:00-03:00")
        import postador
        self.p = postador
        postador.FILA = self.d
        postador.CFG_ARQ = self.d / "cfg.json"
        self.cfg = json.loads((Path(__file__).resolve().parent.parent / "config/postagem.json").read_text())
        self.cfg["postar"] = True
        self.res = {"etapa": "Revisão Felipe", "nota": 8.5, "obs": "ok", "video": VID}
        self.ped = {"id": "a", "titulo": "Kit porta temperos", "roteiro": ROT}
        self.apr = [{"id": "a", "origem": "felipe"}]
        self.afi = {i: "https://onelink.shein.com/64/" + i for i in "ab"}
        self.com = {"a": {"valor": 2.4}, "b": {"valor": 1.0}}
        self.salvar()

    def salvar(self):
        (self.d / "cfg.json").write_text(json.dumps(self.cfg))
        for nome, v in {"pedidos": [self.ped], "resultados": {"a": self.res}, "aprovados": self.apr, "afiliados": self.afi, "comissao": self.com}.items():
            (self.d / f"{nome}.json").write_text(json.dumps(v))

    def rodar(self):
        self.salvar()
        return self.p.rodar()["acao"]

    def test_desligado(self):
        self.cfg["postar"] = False
        self.assertEqual(self.rodar(), "desligado")
        self.assertFalse((self.d / "postados.json").exists())

    def test_posta_e_respeita_intervalo(self):
        self.assertEqual(self.rodar(), "postou")
        self.assertIn("a", json.loads((self.d / "postados.json").read_text()))
        self.apr.append({"id": "b", "origem": "felipe"})
        self.assertEqual(self.rodar(), "limite")  # mesmo dia, menos de 3h depois

    def test_entre_horarios(self):
        os.environ["FAKE_NOW"] = "2026-12-14T05:00:00-03:00"  # antes da janela das 6h
        self.assertEqual(self.rodar(), "limite")

    def test_cada_horario_um_post(self):
        self.assertEqual(self.rodar(), "postou")
        self.apr.append({"id": "b", "origem": "felipe"})
        self.assertEqual(self.rodar(), "limite")
        os.environ["FAKE_NOW"] = "2026-12-14T12:05:00-03:00"
        (self.d / "pedidos.json").write_text(json.dumps([self.ped, dict(self.ped, id="b")]))
        (self.d / "resultados.json").write_text(json.dumps({"a": self.res, "b": self.res}))
        self.assertEqual(self.p.rodar()["acao"], "postou")

    def test_legenda_dos_agentes(self):
        self.assertEqual(self.p.legenda("Kit", ROT, self.cfg, "Minha legenda #achadinhos"), "Minha legenda #achadinhos")
        self.assertNotIn("R$", self.p.legenda("Kit", ROT, self.cfg, "Só R$29,90 hoje"))

    def test_fora_da_janela(self):
        os.environ["FAKE_NOW"] = "2026-12-15T02:30:00-03:00"  # madrugada, fora da janela das 6h à 1h
        self.assertEqual(self.rodar(), "limite")

    def test_teto_diario(self):
        self.cfg["max_por_dia"] = 1
        (self.d / "postados.json").write_text(json.dumps({"x": {"em": "2026-12-14T07:00:00-03:00"}}))
        os.environ["FAKE_NOW"] = "2026-12-14T15:00:00-03:00"
        self.assertEqual(self.rodar(), "limite")

    def test_intervalo(self):
        (self.d / "postados.json").write_text(json.dumps({"x": {"em": "2026-12-14T09:30:00-03:00"}}))
        self.assertEqual(self.rodar(), "limite")

    def test_nota_baixa_mas_felipe_aprovou(self):
        self.res["nota"] = 7.0
        self.assertEqual(self.rodar(), "postou")

    def test_sem_revisao_ia_mas_felipe_aprovou(self):
        self.res["obs"] = "Revisão por IA indisponível nesta rodada (só regras automáticas)."
        self.res.pop("nota")
        self.assertEqual(self.rodar(), "postou")

    def test_auto_sem_treino(self):
        # sem trava de treino (decisão do Felipe, 14/12): auto_aprovar ligado já posta
        self.apr[0]["origem"] = "auto"
        self.cfg["auto_aprovar"] = True
        self.assertEqual(self.rodar(), "postou")

    def test_auto_com_treino(self):
        self.apr[0]["origem"] = "auto"
        self.cfg["auto_aprovar"] = True
        (self.d / "decisoes.json").write_text(json.dumps({str(i): {"felipe": "Aprovado"} for i in range(20)}))
        self.assertEqual(self.rodar(), "postou")

    def test_auto_treino_ruim(self):
        self.apr[0]["origem"] = "auto"
        self.cfg["auto_aprovar"] = True
        dec = {str(i): {"felipe": "Aprovado" if i < 16 else "Reprovado"} for i in range(20)}
        (self.d / "decisoes.json").write_text(json.dumps(dec))
        self.assertEqual(self.rodar(), "postou")

    def test_preco(self):
        self.ped["roteiro"] = ROT.replace("Gira e organiza.", "Custa menos de 30 reais.")
        self.assertEqual(self.rodar(), "nenhum")

    def test_video_de_outro_site(self):
        self.res["video"] = "https://evil.example/x.mp4"
        self.assertEqual(self.rodar(), "nenhum")

    def test_video_3d_so_com_ok_do_felipe(self):
        base = "https://raw.githubusercontent.com/felipetdreux-eng/esteira-achadinhos/main/video3d/prontos/"
        self.res["video"] = base + "x-3d.mp4"
        self.res.pop("nota")
        self.assertEqual(self.rodar(), "postou")
        (self.d / "postados.json").unlink()
        self.res["nota"] = 10
        self.apr[0]["origem"] = "auto"
        self.assertEqual(self.rodar(), "nenhum")
        self.apr[0]["origem"] = "felipe"
        self.res["video"] = base + "../x.mp4"
        self.assertEqual(self.rodar(), "nenhum")

    def test_hora_marcada(self):
        self.apr[0]["a_partir"] = "2999-01-01T12:00:00-03:00"
        self.assertEqual(self.rodar(), "nenhum")
        self.apr[0]["a_partir"] = "sem hora"
        self.assertEqual(self.rodar(), "nenhum")
        self.apr[0]["a_partir"] = "2020-01-01T12:00:00-03:00"
        self.assertEqual(self.rodar(), "postou")

    def test_sem_comissao_nao_posta(self):
        self.afi = {"a": "https://br.shein.com/x-p-1.html"}
        self.assertEqual(self.rodar(), "nenhum")
        self.afi = {}
        self.assertEqual(self.rodar(), "nenhum")

    def test_comissao_encerrada_nao_posta(self):
        self.com = {"a": {"valor": 0}}
        self.assertEqual(self.rodar(), "nenhum")
        self.com = {}
        self.assertEqual(self.rodar(), "nenhum")

    def test_ja_postado(self):
        (self.d / "postados.json").write_text(json.dumps({"a": {"em": "2026-12-10T10:00:00-03:00"}}))
        self.assertEqual(self.rodar(), "vazio")

    def test_legenda_sem_preco(self):
        cap = self.p.legenda("Kit", ROT, self.cfg)
        self.assertIn("Link de afiliado", cap)
        self.assertNotRegex(cap, r"R\$|reais")


if __name__ == "__main__":
    unittest.main()


class Site(unittest.TestCase):
    def test_sync(self):
        import datetime as dt, sync_site
        rows = [
            {"id": "1", "titulo": "Kit temperos", "nicho": "Casa e cozinha", "esteira": "A · Casa",
             "imagem": "https://img.ltwebstatic.com/a.avif", "afiliado": "https://onelink.shein.com/64/abc?x=1"},
            {"id": "2", "titulo": "Golpe", "imagem": "https://img.ltwebstatic.com/b.avif",
             "afiliado": "https://evil.example/shein.com"},
            {"id": "3", "titulo": "Sem foto boa", "imagem": "http://x/y.jpg", "afiliado": "https://onelink.shein.com/64/z"},
        ]
        novos = sync_site.montar(rows, [], dt.date(2026, 12, 14))
        self.assertEqual([p["id"] for p in novos], ["1"])
        self.assertEqual(novos[0]["categoria"], "Casa")
        self.assertTrue(novos[0]["semana"])
        self.assertEqual(novos[0]["data"], "2026-12-14")

    def test_repetido_vira_um_card(self):
        import datetime as dt, sync_site
        b = {"titulo": "Pote", "imagem": "https://img.ltwebstatic.com/a.avif"}
        rows = [dict(b, id="v", data="2026-12-10", em="2026-12-10T09:00:00-03:00", afiliado="https://onelink.shein.com/64/abc"),
                dict(b, id="n", data="2026-12-14", em="2026-12-14T19:00:00-03:00", afiliado="https://br.shein.com/x-p-1.html")]
        novos = sync_site.montar(rows, [], dt.date(2026, 12, 14))
        self.assertEqual([p["id"] for p in novos], ["n"])
        self.assertIn("onelink", novos[0]["link"])
