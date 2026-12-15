"""Passa os resultados do GitHub pro Notion sem precisar de agente.

Precisa do segredo NOTION_TOKEN (integração do Notion com acesso ao banco "Esteira de Vídeos").
Sem o token, não faz nada e sai sem erro.
- VOLTA: fila/resultados.json -> linhas em "Editando" viram "Revisão Felipe" ou "Reprovado".
- PREENCHER: fila/roteiros.json -> linhas em "Pedido"/"Roteirizando" recebem Roteiro e Legenda e viram "Editando".
Uso: python notion_sync.py [--seco]
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

API = "https://api.notion.com/v1/pages/"
VERSAO = "2022-06-28"
FILA = Path("fila")


def cab():
    return {"Authorization": "Bearer " + os.environ["NOTION_TOKEN"].strip(),
            "Notion-Version": VERSAO, "Content-Type": "application/json"}


def texto(s):
    s = s or ""
    return {"rich_text": [{"type": "text", "text": {"content": s[i:i + 1900]}}
                          for i in range(0, len(s), 1900)][:100]}


def etapa_de(page):
    try:
        return page["properties"]["Etapa"]["status"]["name"]
    except Exception:  # noqa: BLE001
        return None


def props_volta(r):
    p = {"Etapa": {"status": {"name": r["etapa"]}},
         "Agente atual": {"select": {"name": "Qualidade"}}}
    if r.get("audio"):
        p["Link do áudio"] = {"url": r["audio"]}
    if r.get("video"):
        p["Link do vídeo"] = {"url": r["video"]}
    if r.get("nota") is not None:
        p["Nota de qualidade"] = {"number": r["nota"]}
    motivo = " || ".join(x for x in [r.get("motivo"), r.get("obs")] if x)
    if motivo:
        p["Motivo da reprovação"] = texto(motivo)
    return p


def props_preencher(r):
    return {"Roteiro": texto(r["roteiro"]), "Legenda": texto(r["legenda"]),
            "Etapa": {"status": {"name": "Editando"}},
            "Agente atual": {"select": {"name": "Editor"}}}


def ler(path, vazio):
    return json.loads(path.read_text()) if path.exists() else vazio


def rodar(seco=False):
    if not os.getenv("NOTION_TOKEN"):
        print("sem NOTION_TOKEN: nada a fazer")
        return 0
    feitos = 0
    trabalho = [("volta", ler(FILA / "resultados.json", {}), {"Editando"}, props_volta),
                ("preencher", ler(FILA / "roteiros.json", {}), {"Pedido", "Roteirizando"}, props_preencher)]
    for nome, dados, etapas, montar in trabalho:
        for pid, r in dados.items():
            if nome == "volta" and r.get("etapa") not in ("Revisão Felipe", "Reprovado"):
                continue
            try:
                g = requests.get(API + pid, headers=cab(), timeout=30)
                if g.status_code != 200:
                    print(f"  {nome} {pid}: GET {g.status_code}")
                    continue
                if etapa_de(g.json()) not in etapas:
                    continue
                if seco:
                    print(f"  {nome} {pid}: atualizaria")
                    continue
                u = requests.patch(API + pid, headers=cab(), json={"properties": montar(r)}, timeout=30)
                if u.status_code == 200:
                    feitos += 1
                    print(f"  {nome} {pid}: ok")
                else:
                    print(f"  {nome} {pid}: PATCH {u.status_code} {u.text[:200]}")
                time.sleep(0.4)
            except requests.RequestException as e:
                print(f"  {nome} {pid}: erro de rede {e}")
    print(f"{feitos} linha(s) atualizada(s) no Notion")
    return feitos


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seco", action="store_true")
    rodar(ap.parse_args().seco)
    sys.exit(0)
