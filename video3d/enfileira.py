#!/usr/bin/env python3
"""Põe um vídeo 3D pronto na fila de postagem.

Uso: python video3d/enfileira.py <arquivo sem extensão em video3d/prontos> <id do produto original> legenda.txt "Gancho" [--aprovado] [--em 2026-12-29T19:00:00-03:00]
Sem --aprovado o vídeo fica registrado, mas não posta. Só use --aprovado depois que o Felipe viu e liberou.
O id novo é sempre o mesmo pro mesmo arquivo: rodar de novo não duplica."""
import json
import re
import sys
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
F = RAIZ / "fila"
RAW = "https://raw.githubusercontent.com/felipetdreux-eng/esteira-achadinhos/main/video3d/prontos/"


def ler(n):
    return json.loads((F / n).read_text(encoding="utf-8"))


def gravar(n, o):
    (F / n).write_text(json.dumps(o, ensure_ascii=False, indent=2), encoding="utf-8")


def com_gancho(roteiro, gancho):
    """Troca a linha do gancho; produto que veio sem roteiro ganha só ela."""
    if "GANCHO:" in roteiro:
        return re.sub(r"GANCHO:.*", lambda _: "GANCHO: " + gancho, roteiro, count=1)
    return ("GANCHO: " + gancho + "\n" + roteiro).strip()


def main():
    args = sys.argv[1:]
    ok = "--aprovado" in args
    em = args.pop(args.index("--em") + 1) if "--em" in args else None
    nome, origem, leg, gancho = [a for a in args if a not in ("--aprovado", "--em")]
    assert (RAIZ / "video3d/prontos" / f"{nome}.mp4").exists(), "vídeo não está em video3d/prontos"
    legenda = Path(leg).read_text(encoding="utf-8").strip()
    ped, res, apr = ler("pedidos.json"), ler("resultados.json"), ler("aprovados.json")
    base = next(p for p in ped if p["id"] == origem)
    novo = str(uuid.uuid5(uuid.NAMESPACE_URL, RAW + nome))
    p = dict(base, id=novo, roteiro=com_gancho(base.get("roteiro") or "", gancho))
    ped = [x for x in ped if x["id"] != novo] + [p]
    res[novo] = {"etapa": "Revisão Felipe" if ok else "Esperando o Felipe", "formato": "3D", "obs": "Vídeo 3D: sem nota da IA",
                 "audio": RAW + nome + ".m4a", "video": RAW + nome + ".mp4"}
    if ok and not any(a["id"] == novo for a in apr):
        apr.append({"id": novo, "origem": "felipe", "legenda": legenda, **({"a_partir": em} if em else {})})
    af = ler("afiliados.json")
    if af.get(origem):
        af[novo] = af[origem]
        gravar("afiliados.json", af)
    com = ler("comissao.json")
    if com.get(origem):
        com[novo] = com[origem]
        gravar("comissao.json", com)
    gravar("pedidos.json", ped), gravar("resultados.json", res), gravar("aprovados.json", apr)
    if ok:
        import postador
        motivos = postador.avaliar(apr[[a["id"] for a in apr].index(novo)], ler("../config/postagem.json"),
                                   {"pedidos": {p["id"]: p}, "resultados": res, "erros": {}, "afiliados": ler("afiliados.json"), "comissao": ler("comissao.json")})
        print("travas:", motivos or "nenhuma, pode postar")
    print(novo, "aprovado" if ok else "esperando aprovação")


if __name__ == "__main__":
    main()
