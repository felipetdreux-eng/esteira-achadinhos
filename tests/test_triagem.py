import json
from pathlib import Path
import pipeline


class R:
    status_code = 200
    def __init__(self, av): self.av = av
    def json(self): return {"candidates": [{"content": {"parts": [{"text": json.dumps(self.av)}]}}]}


def test_triagem_tira_catalogo_e_poe_uso_primeiro(tmp_path, monkeypatch):
    fotos = [tmp_path / f"f{i}.img" for i in range(4)]
    for f in fotos: f.write_bytes(b"x")
    monkeypatch.setattr(pipeline, "_chaves", lambda: ["k"])
    monkeypatch.setattr(pipeline, "run", lambda cmd: Path(cmd[-1]).write_bytes(b"x"))
    av = [{"texto": True}, {"uso": False}, {"outro": True}, {"uso": True}]
    monkeypatch.setattr(pipeline, "gemini_post", lambda *a, **k: R(av))
    assert pipeline.triagem_fotos(fotos, "t", tmp_path) == [fotos[3], fotos[1]]
    av[:] = [{"texto": True}] * 4
    assert pipeline.triagem_fotos(fotos, "t", tmp_path) == fotos
