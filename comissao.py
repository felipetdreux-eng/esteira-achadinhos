#!/usr/bin/env python3
"""Aplica o resultado do conversor de links da Shein. Uso: python comissao.py saida.json
saida.json = {"codigo do produto": {"link": onelink, "valor": reais}}. Vale pra todo id da fila com esse produto."""
import datetime as dt
import json
import re
import sys
from pathlib import Path

F = Path(__file__).parent / "fila"


def ler(n, v):
    return json.loads((F / n).read_text(encoding="utf-8")) if (F / n).exists() else v


def main(arq):
    novo = json.loads(Path(arq).read_text(encoding="utf-8"))
    ped = {p["id"]: p for p in ler("produtos.json", []) + ler("pedidos.json", [])}
    af, com, hoje, n, z = ler("afiliados.json", {}), ler("comissao.json", {}), dt.date.today().isoformat(), 0, 0
    for i, p in ped.items():
        m = re.search(r"-p-(\d+)|goods_id=(\d+)", p.get("link_produto") or "")
        r = novo.get((m[1] or m[2]) if m else "")
        if not r or not str(r.get("link") or "").startswith("https://onelink.shein.com/"):
            continue
        af.setdefault(i, r["link"])
        com[i] = {"valor": r["valor"], "em": hoje}
        n, z = n + 1, z + (not r["valor"])
    for nome, o in (("afiliados.json", af), ("comissao.json", com)):
        (F / nome).write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{n} item(ns) conferido(s), {z} com comissão encerrada")


if __name__ == "__main__":
    main(sys.argv[1])
