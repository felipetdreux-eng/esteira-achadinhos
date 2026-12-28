#!/usr/bin/env python3
"""Atualiza o produtos.json do site com os produtos que têm link de afiliado.

Uso: python sync_site.py fila/site.json caminho/do/produtos.json
Só entra produto com link https da Shein e foto da Shein; o resto é ignorado.
Se nenhum produto passar, o arquivo do site não é tocado."""
import datetime as dt
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

CAT = {"Casa e cozinha": "Casa", "Casa e cama": "Casa",
       "Beleza e cabelo": "Beleza e moda", "Moda e acessórios": "Beleza e moda"}
MAX_SEMANA = 12
TOPO_NOVOS = 3  # os últimos vídeos postados abrem a página, pagando comissão ou não


def host_ok(url, sufixo):
    p = urlparse(url or "")
    return p.scheme == "https" and (p.hostname or "").endswith(sufixo)


def paga(p):
    """Link de afiliado (onelink) com comissão ativa. "ativa" vem de fila/comissao.json."""
    return host_ok(p.get("link"), "onelink.shein.com") and p.get("ativa", True)


def sem_repetir(lista):
    """Mesmo produto postado de novo (ex.: versão 3D) fica num card só, o mais novo, com o link que paga."""
    por_foto = {}
    for p in lista:
        v = por_foto.setdefault(p["imagem"], p)
        if v is not p and paga(p) and not paga(v):
            v["link"] = p["link"]
    return list(por_foto.values())


def categoria(r):
    if r.get("nicho") in CAT:
        return CAT[r["nicho"]]
    return "Casa" if str(r.get("esteira", "")).startswith("A") else "Beleza e moda"


def montar(rows, atual, hoje):
    antigos = {p["id"]: p for p in atual}
    novos = []
    for r in rows:
        if not (r.get("id") and r.get("titulo") and (host_ok(r.get("afiliado"), "shein.com") or host_ok(r.get("afiliado"), "onelink.shein.com"))
                and urlparse(r.get("imagem") or "").scheme == "https"):
            continue
        data = antigos.get(r["id"], {}).get("data") or r.get("data") or hoje.isoformat()
        novos.append({"id": r["id"], "titulo": r["titulo"].strip()[:80], "categoria": categoria(r),
                      "imagem": r["imagem"], "link": r["afiliado"], "data": data, "em": r.get("em") or data, "ativa": r.get("ativa", True)})
    ids = {p["id"] for p in novos}
    novos += [p for p in atual if p.get("id") not in ids]  # não apaga produto antigo da vitrine
    novos.sort(key=lambda p: p.get("em") or p["data"], reverse=True)  # último vídeo postado em primeiro
    novos = sem_repetir(novos)
    corte = (hoje - dt.timedelta(days=7)).isoformat()
    recentes = [p for p in novos if p["data"] >= corte]
    recentes = recentes[:TOPO_NOVOS] + sorted(recentes[TOPO_NOVOS:], key=paga, reverse=True)
    destaque = {p["id"] for p in recentes[:MAX_SEMANA]}
    for p in novos:
        p["semana"] = p["id"] in destaque
    return novos


def main(rows_arq, site_arq):
    rows = json.loads(Path(rows_arq).read_text(encoding="utf-8"))
    site = Path(site_arq)
    atual = json.loads(site.read_text(encoding="utf-8")) if site.exists() else []
    novos = montar(rows, atual, dt.date.today())
    if not novos:
        print("Nenhum produto com link de afiliado válido: site não mexido.")
        return 0
    if novos == atual:
        print("Site já está igual.")
        return 0
    site.write_text(json.dumps(novos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Site atualizado: {len(novos)} produto(s) (antes {len(atual)}).")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
