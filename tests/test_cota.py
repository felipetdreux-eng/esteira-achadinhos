import requests
import pipeline


class Resp:
    def __init__(self, code, text):
        self.status_code, self.text = code, text


def test_cota_do_dia_nao_espera(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEYS", "k1,k2")
    pipeline._mortas.clear()
    pipeline._batidas.clear()
    chamadas = []
    monkeypatch.setattr(pipeline.time, "sleep", lambda s: (_ for _ in ()).throw(AssertionError("dormiu")))
    monkeypatch.setattr(requests, "post", lambda url, **kw: chamadas.append(kw["headers"]) or
                        Resp(429, "You exceeded your current quota. quotaId: GenerateRequestsPerDayPerProjectPerModel-FreeTier"))
    url = pipeline.GEMINI.format("modelo-x")
    assert pipeline.gemini_post(url, json={}).status_code == 429
    assert len(chamadas) == 2 and pipeline.cota_acabou(url)
    assert pipeline.gemini_post(url, json={}).status_code == 429  # nem chama a rede de novo
    assert len(chamadas) == 2
    assert not pipeline.cota_acabou(pipeline.GEMINI.format("outro-modelo"))


def test_429_de_minuto_ainda_espera(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEYS", "k1")
    pipeline._mortas.clear()
    dormiu = []
    monkeypatch.setattr(pipeline.time, "sleep", dormiu.append)
    seq = iter([Resp(429, "rate limit per minute"), Resp(200, "ok")])
    monkeypatch.setattr(requests, "post", lambda url, **kw: next(seq))
    assert pipeline.gemini_post(pipeline.GEMINI.format("m"), json={}).status_code == 200
    assert dormiu == [12]


def test_google_lento_vira_503(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEYS", "k1")
    pipeline._mortas.clear()

    def lento(url, **kw):
        raise requests.ReadTimeout("120")
    monkeypatch.setattr(requests, "post", lento)
    r = pipeline.gemini_post(pipeline.GEMINI.format("m2"), json={})
    assert r.status_code == 503 and "sem resposta" in r.text
