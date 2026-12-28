#!/usr/bin/env python3
"""Monta fila/site.json sozinho: todo produto que já foi postado entra na vitrine (link da bio).
Antes dependia da Ponte (agente do Claude) e de alguém colar o link de afiliado no Notion, então o
site parou em 13/12 e os produtos dos Reels não estavam lá. Link de afiliado, quando existir em
fila/afiliados.json (id -> link), tem prioridade sobre o link normal do produto."""
import datetime as dt
import json
from pathlib import Path

F = Path(__file__).parent / "fila"
BRT = dt.timezone(dt.timedelta(hours=-3))


def ler(nome, vazio):
    p = F / nome
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else vazio


def host_paga(link):
    return str(link or "").startswith("https://onelink.shein.com/")


def main():
    pos, ped = ler("postados.json", {}), {p["id"]: p for p in ler("pedidos.json", [])}
    prod = {p["id"]: p for p in ler("produtos.json", [])}
    afil, atual = ler("afiliados.json", {}), {r["id"]: r for r in ler("site.json", [])}
    rows = dict(atual)
    for id_, r in rows.items():
        if afil.get(id_):
            r["afiliado"] = afil[id_]
    for id_, v in pos.items():
        p = ped.get(id_) or prod.get(id_) or {}
        link, img = afil.get(id_) or p.get("link_produto"), (p.get("imagem") or "").split("\n")[0].strip()
        if not (link and img):
            continue
        data = (atual.get(id_) or {}).get("data") or dt.datetime.fromisoformat(v["em"]).astimezone(BRT).date().isoformat()
        rows[id_] = {"id": id_, "titulo": v.get("titulo") or p.get("titulo", ""), "esteira": p.get("esteira", ""),
                     "imagem": img, "afiliado": link, "data": data, "em": v["em"]}
    com = ler("comissao.json", {})
    for id_, r in rows.items():  # comissão encerrada não vai pro destaque
        r["ativa"] = bool(com[id_].get("valor")) if id_ in com else host_paga(r.get("afiliado"))
    novo = sorted(rows.values(), key=lambda r: r["data"], reverse=True)
    if novo != list(ler("site.json", [])):
        (F / "site.json").write_text(json.dumps(novo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"vitrine: {len(novo)} produto(s)")


if __name__ == "__main__":
    main()
