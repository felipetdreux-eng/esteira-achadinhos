"""O Postador só pode marcar como postado quando o Make confirma."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import postador  # noqa: E402


class R:
    def __init__(self, code, text):
        self.status_code, self.text = code, text


def chama(monkeypatch, code, text):
    monkeypatch.setattr(postador.requests, "post", lambda *a, **k: R(code, text))
    return postador.postar_via_make("https://hook", "https://v.mp4", "oi", {"id": "abc"})


def test_confirmado(monkeypatch):
    assert chama(monkeypatch, 200, "POSTADO:1789 ") == "1789"


@pytest.mark.parametrize("code,text", [(200, "Accepted"), (200, "POSTADO:"), (200, "FALHOU:1 Error 2207076"), (500, "FALHOU"), (410, "gone")])
def test_sem_confirmacao_e_erro(monkeypatch, code, text):
    with pytest.raises(postador.ErroPost):
        chama(monkeypatch, code, text)


def test_make_lento_nao_repete(monkeypatch):
    rel = iter([0, 200])
    monkeypatch.setattr(postador.time, "monotonic", lambda: next(rel))
    assert chama(monkeypatch, 200, "Accepted").startswith("make-")
