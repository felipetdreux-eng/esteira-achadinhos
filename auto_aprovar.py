"""Aprova sozinho os vídeos que a Qualidade passou (nota >= nota_minima), sem revisão do Felipe.
Grava em fila/aprovados.json com origem 'auto'. Só roda se auto_aprovar for true no config."""
import json
from pathlib import Path

R = Path(__file__).parent
cfg = json.loads((R / "config/postagem.json").read_text())


def ler(nome, vazio):
    p = R / "fila" / nome
    return json.loads(p.read_text()) if p.exists() else vazio


def main():
    if not cfg.get("auto_aprovar"):
        print("auto_aprovar desligado: nada a fazer")
        return 0
    res, rot, apr = ler("resultados.json", {}), ler("roteiros.json", {}), ler("aprovados.json", [])
    ja = {a.get("id") for a in apr}
    minimo = cfg.get("nota_minima", 8)
    novos = 0
    for id_, r in res.items():
        nota = r.get("nota")
        if id_ in ja or r.get("etapa") != "Revisão Felipe":
            continue
        if not isinstance(nota, (int, float)) or nota < minimo:
            continue
        if "indisponível" in (r.get("obs") or "").lower():
            continue
        item = {"id": id_, "origem": "auto"}
        leg = (rot.get(id_) or {}).get("legenda")
        if leg:
            item["legenda"] = leg
        apr.append(item)
        novos += 1
    if novos:
        (R / "fila/aprovados.json").write_text(json.dumps(apr, ensure_ascii=False, indent=1))
    print(f"{novos} aprovado(s) sozinho(s); total {len(apr)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
