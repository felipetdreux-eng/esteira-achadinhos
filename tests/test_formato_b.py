import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pipeline as pl


def test_formato_fixo_e_metade():
    ids = [f"id-{i}" for i in range(1000)]
    a = [pl.formato_do(i) for i in ids]
    assert a == [pl.formato_do(i) for i in ids]
    assert 430 < a.count("B") < 570


def test_legenda_cobre_tudo_em_ordem():
    fala = "Prenda a franja em segundos. O kit tem 6 tiaras pretas de metal. O link tá na bio."
    b = pl.blocos_legenda(fala, 10, [(2.5, 3.0), (7.0, 7.4)])
    assert " ".join(x[0] for x in b) == fala.replace(".", "")
    assert b[0][1] == 0 and b[-1][2] == 10
    assert all(x[1] < x[2] for x in b)
    assert all(abs(x[2] - y[1]) < 1e-6 for x, y in zip(b, b[1:]))
    assert any(abs(x[2] - 3.0) < 1e-6 for x in b)  # fim da frase cai na pausa


def test_legenda_vazia():
    assert pl.blocos_legenda("", 5) == []


def test_narracao_pontua_o_gancho():
    assert pl.narracao({"GANCHO": "Corte sem chorar", "FECHAMENTO": "Segue a página."}) == \
        "Corte sem chorar. Segue a página."


def test_sincroniza_pela_voz_mesmo_com_grafia_errada():
    blocos = [("Prenda a franja", 0, 1), ("em segundos", 1, 2), ("O link tá", 2, 3), ("na bio", 3, 4)]
    ouv = [("prenda", 0.1, .4), ("a", .4, .5), ("franxa", .5, 1), ("em", 1.5, 1.6), ("segundos.", 1.6, 2),
           ("O", 3.0, 3.1), ("link", 3.1, 3.3), ("tá", 3.3, 3.5), ("na", 3.6, 3.7), ("bio", 3.7, 4)]
    r = pl.sincronizar(blocos, ouv, 4.2)
    assert [x[1] for x in r] == [0.0, 1.5, 3.0, 3.6] and r[-1][2] == 4.2
    assert pl.sincronizar(blocos, [], 4) is None


def _ouvidas(txt):
    return [(p, i * 0.3, i * 0.3 + 0.25) for i, p in enumerate(txt.split())]


def test_corta_a_instrucao_lida():
    ins = "Leia em português do Brasil, com sotaque carioca natural, voz animado e confiante, sem sotaque estrangeiro. Testo."
    w = _ouvidas(ins + " Prenda a franja em segundos")
    t = pl.corte_da_instrucao(w)
    ini = w[len(ins.split())][1]
    assert w[len(ins.split()) - 1][2] <= t <= ini
    assert pl.corte_da_instrucao(_ouvidas("Prenda a franja em segundos com ritmo do Brasil")) is None


def test_fala_confere():
    assert pl.fala_confere(_ouvidas("prenda a franja"), "Prenda a franja.") == 1
    assert pl.fala_confere(_ouvidas("outra coisa qualquer"), "Prenda a franja.") == 0


def test_corta_instrucao_no_meio():
    w = _ouvidas("Ache o porta-cartões. Sem sotaque estrangeiro. Testo. Ache o porta-cartões na bolsa")
    assert w[6][2] <= pl.corte_da_instrucao(w) <= w[7][1]


def test_acha_inicio_do_roteiro():
    txt = "O truque pra lavar e cortar com escorredor dobrável. Você consegue lavar, escorrer e cortar"
    w = _ouvidas("o rápido de vídeo sensu arrobótico " + txt)
    assert w[5][2] <= pl.inicio_do_roteiro(w, txt) <= w[6][1]
    assert pl.inicio_do_roteiro(_ouvidas(txt), txt) is None


def test_barra_promessa_de_saude():
    assert pl.SAUDE.search("Acabe com a caspa no banho") and pl.SAUDE.search("estimulam a circulação")
    assert not pl.SAUDE.search("Procurar a chave na bolsa e segurar o coque")


def test_gancho_perdido_reprova(monkeypatch, tmp_path):
    import pytest
    txt = "Como você prende todo o cabelo num movimento só. Essa garra é leve e prende o cabelo inteiro. O link tá na bio."
    monkeypatch.setattr(pl, "pausas", lambda *a: [])
    monkeypatch.setattr(pl, "duracao", lambda *a: 9.0)
    monkeypatch.setattr(pl, "palavras_ouvidas", lambda *a: _ouvidas("Leve e prende o cabelo inteiro. O link tá na bio. Essa garra é leve sempre"))
    with pytest.raises(RuntimeError):
        pl._limpar_voz(tmp_path / "x.wav", txt, "base")
    monkeypatch.setattr(pl, "palavras_ouvidas", lambda *a: _ouvidas(txt))
    pl._limpar_voz(tmp_path / "x.wav", txt, "base")
