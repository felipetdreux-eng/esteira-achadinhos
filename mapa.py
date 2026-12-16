"""Atualiza o mapa Mermaid do README com as contagens reais de fila/*.json."""
import json
import re
from pathlib import Path

F = Path(__file__).with_name("fila")


def carregar(nome, vazio):
    try:
        return json.loads((F / f"{nome}.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return vazio


def contagens():
    prod = {x["id"] for x in carregar("produtos", [])}
    res, post, rot = carregar("resultados", {}), carregar("postados", {}), carregar("roteiros", {})
    ids = prod | set(res) | set(post)
    c = dict(fila=0, roteiro=0, abaixo=0, semfoto=0, erro=0, postado=0)
    for i in ids:
        x = res.get(i, {})
        if i in post:
            c["postado"] += 1
        elif x.get("etapa") == "Reprovado":
            m = x.get("motivo", "")
            c["erro" if m.startswith("Erro na esteira") else "semfoto"] += 1
        elif x:
            c["abaixo" if x.get("nota", 0) < 8 else "postado"] += 1
        elif i in rot:
            c["roteiro"] += 1
        else:
            c["fila"] += 1
    return c


def mapa(c):
    return f"""```mermaid
flowchart LR
  A[Garimpo] --> B["Fila: {c['fila']}<br/>esperando roteiro"]
  B --> C["Roteirista Gemini<br/>roteiro pronto: {c['roteiro']}"]
  C --> D["Voz + vídeo + Qualidade"]
  D -->|nota 8 ou mais| E["Postador<br/>postados: {c['postado']}"]
  D -->|abaixo de 8| F["Refaz com gancho novo<br/>abaixo da nota: {c['abaixo']}"]
  D -->|sem foto| G["Parado: {c['semfoto']}"]
  D -->|erro de voz ou rede| H["2ª chance: {c['erro']}"]
  F --> D
  H --> D
```"""


def main():
    ini, fim = "<!-- mapa:inicio -->", "<!-- mapa:fim -->"
    p = Path(__file__).with_name("README.md")
    t = p.read_text(encoding="utf-8")
    bloco = f"{ini}\n{mapa(contagens())}\n{fim}"
    if ini in t:
        t = re.sub(re.escape(ini) + r".*?" + re.escape(fim), lambda _: bloco, t, flags=re.S)
    else:
        t = t.replace("\n", "\n\n## Mapa (atualiza sozinho)\n" + bloco + "\n", 1)
    p.write_text(t, encoding="utf-8")


if __name__ == "__main__":
    main()
