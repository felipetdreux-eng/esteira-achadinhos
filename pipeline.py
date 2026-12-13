"""Esteira de achadinhos: agentes Voz + Editor + checagem de Qualidade, na nuvem.

Pega no Notion as linhas com Etapa = "Gerando voz", gera a narração com o
Gemini TTS, monta um vídeo vertical 1080x1920 com ffmpeg, publica áudio e
vídeo numa Release do GitHub e devolve os links pro Notion, mandando a linha
pra "Revisão Felipe".

Uso:
  python pipeline.py               # roda de verdade (precisa dos Secrets)
  python pipeline.py --teste-local # sem Notion e sem Gemini, só testa o vídeo
"""
import argparse
import base64
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import unicodedata
from pathlib import Path

import requests

NOTION_VERSION = "2025-09-03"
DATA_SOURCE_ID = os.getenv("DATA_SOURCE_ID", "434539a7-214d-81f5-89c6-000bb8f0c890")
MAX_VIDEOS = int(os.getenv("MAX_VIDEOS", "6"))
TTS_MODELS = [m for m in os.getenv(
    "TTS_MODELS", "gemini-3.1-flash-tts-preview,gemini-2.5-flash-preview-tts").split(",") if m]
VOICE = os.getenv("VOICE", "Fenrir")  # vozes prontas do Gemini: Fenrir, Puck, Orus, Charon...
HOOK_PREFIX = os.getenv("HOOK_PREFIX", "")  # frase fixa opcional antes do gancho
VOICE_STYLE = os.getenv(
    "VOICE_STYLE",
    "Leia em português do Brasil, com sotaque carioca natural, voz de homem jovem, "
    "animado e confiante, ritmo rápido de vídeo de achadinhos no TikTok, sem soar robótico "
    "e sem sotaque estrangeiro. Texto: ")
FONT = os.getenv("FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
OUT = Path(os.getenv("OUT_DIR", "saida"))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
W, H = 1080, 1920


def log(*a):
    print(*a, flush=True)


# ---------------- Notion ----------------
def notion_headers():
    return {"Authorization": f"Bearer {os.environ['NOTION_TOKEN']}",
            "Notion-Version": NOTION_VERSION, "Content-Type": "application/json"}


def notion_rows(etapa="Gerando voz"):
    r = requests.post(f"https://api.notion.com/v1/data_sources/{DATA_SOURCE_ID}/query",
                      headers=notion_headers(), timeout=60,
                      json={"filter": {"property": "Etapa", "status": {"equals": etapa}},
                            "page_size": MAX_VIDEOS})
    r.raise_for_status()
    return r.json()["results"][:MAX_VIDEOS]


def prop_text(page, name):
    p = page["properties"].get(name) or {}
    t = p.get("type")
    if t in ("title", "rich_text"):
        return "".join(x.get("plain_text", "") for x in p.get(t) or [])
    if t == "url":
        return p.get("url") or ""
    if t == "select":
        return (p.get("select") or {}).get("name", "")
    return ""


def notion_update(page_id, props):
    r = requests.patch(f"https://api.notion.com/v1/pages/{page_id}", headers=notion_headers(),
                       json={"properties": props}, timeout=60)
    r.raise_for_status()


def rich(text):
    return {"rich_text": [{"text": {"content": text[:1900]}}]}


# ---------------- Roteiro ----------------
SECOES = ["GANCHO", "DEMONSTRAÇÃO", "PROVA/BENEFÍCIO", "FECHAMENTO", "TEXTO NA TELA",
          "SUGESTÃO DE CENAS"]


def parse_roteiro(txt):
    pat = "(" + "|".join(re.escape(s) for s in SECOES) + r")\s*:"
    partes = re.split(pat, txt)
    sec = {}
    for i in range(1, len(partes) - 1, 2):
        sec[partes[i]] = partes[i + 1].strip()
    tela = [re.sub(r"^[-•*]\s*", "", l).strip() for l in sec.get("TEXTO NA TELA", "").splitlines()]
    sec["_tela"] = [l for l in tela if l]
    return sec


def narracao(sec):
    partes = [HOOK_PREFIX, sec.get("GANCHO", ""), sec.get("PROVA/BENEFÍCIO", ""),
              sec.get("FECHAMENTO", "")]
    return " ".join(p.strip() for p in partes if p.strip())


# ---------------- Voz (Gemini TTS) ----------------
def tts(texto, destino_wav):
    key = os.environ["GEMINI_API_KEY"]
    ultimo_erro = None
    for model in TTS_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = {"contents": [{"parts": [{"text": VOICE_STYLE + texto}]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {
                                         "prebuiltVoiceConfig": {"voiceName": VOICE}}}}}
        r = requests.post(url, headers={"x-goog-api-key": key}, json=body, timeout=180)
        if r.status_code != 200:
            ultimo_erro = f"{model}: HTTP {r.status_code} {r.text[:300]}"
            log("  TTS falhou,", ultimo_erro)
            continue
        part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
        pcm = base64.b64decode(part["data"])
        rate = 24000
        m = re.search(r"rate=(\d+)", part.get("mimeType", ""))
        if m:
            rate = int(m.group(1))
        with tempfile.NamedTemporaryFile(suffix=".pcm", delete=False) as f:
            f.write(pcm)
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(rate), "-ac", "1",
             "-i", f.name, str(destino_wav)])
        os.unlink(f.name)
        log(f"  voz ok ({model})")
        return
    raise RuntimeError(ultimo_erro or "nenhum modelo de TTS configurado")


# ---------------- Imagem ----------------
def baixar_imagem(page, destino):
    urls = [prop_text(page, "Imagem do produto")]
    link = prop_text(page, "Link do produto")
    if link:
        try:
            html = requests.get(link, headers={"User-Agent": UA}, timeout=30).text
            m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', html)
            if m:
                urls.append(m.group(1))
        except requests.RequestException as e:
            log("  sem og:image:", e)
    for u in urls:
        if not u:
            continue
        if u.startswith("//"):
            u = "https:" + u
        try:
            r = requests.get(u, headers={"User-Agent": UA}, timeout=30)
            if r.ok and r.headers.get("content-type", "").startswith("image"):
                destino.write_bytes(r.content)
                return True
        except requests.RequestException:
            pass
    return False


# ---------------- Editor (ffmpeg) ----------------
def run(cmd):
    subprocess.run(cmd, check=True)


def duracao(arq):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(arq)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def volume_medio(arq):
    out = subprocess.run(["ffmpeg", "-i", str(arq), "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True)
    m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", out.stderr)
    return float(m.group(1)) if m else -99.0


def montar_video(titulo, linhas_tela, audio, imagem, destino, tmp):
    dur = duracao(audio) + 0.6
    linhas = linhas_tela or [titulo]
    fatia = dur / len(linhas)
    filtros, entradas = [], []
    if imagem:
        entradas += ["-loop", "1", "-i", str(imagem)]
        filtros.append(
            f"[0:v]split[a][b];"
            f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"boxblur=25:2,eq=brightness=-0.15[bg];"
            f"[b]scale=980:1100:force_original_aspect_ratio=decrease,"
            f"scale='trunc(iw*(1+0.04*t/{dur:.2f})/2)*2':-2:eval=frame[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2+80:shortest=1,format=yuv420p[v0]")
    else:
        entradas += ["-f", "lavfi", "-i", f"color=c=0x1d1d1f:s={W}x{H}:d={dur:.2f}"]
        filtros.append("[0:v]format=yuv420p[v0]")
    entradas += ["-i", str(audio)]

    atual = "v0"
    for i, linha in enumerate(linhas):
        tf = tmp / f"tela_{i}.txt"
        tf.write_text("\n".join(textwrap.wrap(linha, 20)) or " ", encoding="utf-8")
        ini, fim = i * fatia, (i + 1) * fatia
        prox = f"v{i + 1}"
        filtros.append(
            f"[{atual}]drawtext=fontfile={FONT}:textfile={tf}:fontsize=78:fontcolor=white:"
            f"line_spacing=12:borderw=6:bordercolor=black:box=1:boxcolor=black@0.35:boxborderw=24:"
            f"x=(w-text_w)/2:y=230:enable='between(t,{ini:.2f},{fim:.2f})'[{prox}]")
        atual = prox
    tf = tmp / "titulo.txt"
    tf.write_text("\n".join(textwrap.wrap(titulo, 26)), encoding="utf-8")
    filtros.append(
        f"[{atual}]drawtext=fontfile={FONT}:textfile={tf}:fontsize=54:fontcolor=white:"
        f"borderw=5:bordercolor=black:x=(w-text_w)/2:y=h-360[vout]")

    run(["ffmpeg", "-y", "-loglevel", "error", *entradas,
         "-filter_complex", ";".join(filtros), "-map", "[vout]", "-map", f"{1}:a",
         "-t", f"{dur:.2f}", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(destino)])


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()[:50] or "video"


# ---------------- Qualidade (checagem automática) ----------------
def checar(video, audio):
    problemas = []
    d = duracao(video)
    if not 8 <= d <= 40:
        problemas.append(f"duração {d:.1f}s fora de 8 a 40s")
    if volume_medio(audio) < -45:
        problemas.append("áudio quase mudo")
    return problemas


# ---------------- GitHub Release ----------------
def publicar(arquivos):
    if os.getenv("FAKE_PUBLISH"):
        return lambda nome: f"https://exemplo/{nome}"
    repo = os.environ["GITHUB_REPOSITORY"]
    tag = "videos-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")
    run(["gh", "release", "create", tag, "--repo", repo, "--title", tag,
         "--notes", "Vídeos gerados pela esteira.", *map(str, arquivos)])
    return lambda nome: f"https://github.com/{repo}/releases/download/{tag}/{nome}"


# ---------------- Principal ----------------
def processar(page, tmp, teste=False):
    titulo = prop_text(page, "Vídeo") if not teste else page["titulo"]
    roteiro = prop_text(page, "Roteiro") if not teste else page["roteiro"]
    sec = parse_roteiro(roteiro)
    texto = narracao(sec)
    if not texto:
        raise RuntimeError("roteiro sem GANCHO/FECHAMENTO pra narrar")
    base = slug(titulo)
    audio, video = OUT / f"{base}.m4a", OUT / f"{base}.mp4"
    wav = tmp / f"{base}.wav"
    if teste or os.getenv("FAKE_TTS"):
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
             "sine=frequency=220:duration=14", str(wav)])
    else:
        tts(texto, wav)
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "aac", "-b:a", "160k",
         str(audio)])
    img = tmp / f"{base}.img"
    tem_img = (page.get("imagem_local") and Path(page["imagem_local"])) if teste else (
        img if baixar_imagem(page, img) else None)
    montar_video(titulo, sec["_tela"], wav, tem_img, video, tmp)
    return titulo, audio, video, checar(video, wav), bool(tem_img)


class Pedido(dict):
    """Linha vinda da fila (fila/pedidos.json) no formato que o resto do código espera."""

    def __init__(self, p):
        props = {
            "Vídeo": {"type": "title", "title": [{"plain_text": p.get("titulo", "")}]},
            "Roteiro": {"type": "rich_text", "rich_text": [{"plain_text": p.get("roteiro", "")}]},
            "Link do produto": {"type": "url", "url": p.get("link_produto") or ""},
            "Imagem do produto": {"type": "url", "url": p.get("imagem") or ""},
        }
        super().__init__(id=p["id"], properties=props)


def rodar_fila(tmp):
    """Modo sem token do Notion: lê fila/pedidos.json e escreve fila/resultados.json."""
    fila = Path("fila")
    pedidos = json.loads((fila / "pedidos.json").read_text(encoding="utf-8"))
    res_arq = fila / "resultados.json"
    resultados = json.loads(res_arq.read_text(encoding="utf-8")) if res_arq.exists() else {}
    novos = [p for p in pedidos if p["id"] not in resultados][:MAX_VIDEOS]
    log(f"{len(novos)} pedido(s) novo(s) na fila")
    feitos = []
    for p in novos:
        log(f"- {p.get('titulo')}")
        try:
            feitos.append((p, *processar(Pedido(p), tmp)))
        except Exception as e:
            log("  ERRO:", e)
            resultados[p["id"]] = {"etapa": "Reprovado", "motivo": f"Esteira: {e}"}
    if feitos:
        link = publicar([x for f in feitos for x in (f[2], f[3])])
        for p, titulo, audio, video, problemas, tem_img in feitos:
            r = {"audio": link(audio.name), "video": link(video.name),
                 "etapa": "Reprovado" if problemas else "Revisão Felipe"}
            if problemas:
                r["motivo"] = "Qualidade: " + "; ".join(problemas)
            elif not tem_img:
                r["motivo"] = "Aviso: sem foto do produto (preencher 'Imagem do produto')"
            resultados[p["id"]] = r
    res_arq.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    log(json.dumps({"feitos": len(feitos), "total_resultados": len(resultados)}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--teste-local", action="store_true")
    ap.add_argument("--fila", action="store_true", help="usa fila/pedidos.json em vez do Notion")
    ap.add_argument("--imagem", help="imagem pro teste local")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    if a.fila:
        with tempfile.TemporaryDirectory() as t:
            rodar_fila(Path(t))
        return

    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        if a.teste_local:
            page = {"titulo": "Organizador giratório 360°", "imagem_local": a.imagem,
                    "roteiro": "GANCHO: Minha pia vivia bagunçada, até eu achar isso.\n"
                               "DEMONSTRAÇÃO: cena 1.\nPROVA/BENEFÍCIO: Gira 360 graus.\n"
                               "FECHAMENTO: Link na bio.\nTEXTO NA TELA:\n- Bagunça de armário?\n"
                               "- Gira 360 graus\n- 2 camadas\n- Link na bio\nSUGESTÃO DE CENAS: x"}
            print(processar(page, tmp, teste=True))
            return

        linhas = notion_rows()
        log(f"{len(linhas)} linha(s) em 'Gerando voz'")
        feitos, erros = [], 0
        for page in linhas:
            nome = prop_text(page, "Vídeo")
            log(f"- {nome}")
            try:
                feitos.append((page, *processar(page, tmp)))
            except Exception as e:  # uma linha ruim não derruba as outras
                erros += 1
                log("  ERRO:", e)
                notion_update(page["id"], {"Motivo da reprovação": rich(f"Esteira: {e}")})
        if not feitos:
            log("Nada gerado.")
            sys.exit(1 if erros else 0)

        arquivos = [x for f in feitos for x in (f[2], f[3])]
        link = publicar(arquivos)
        for page, titulo, audio, video, problemas, tem_img in feitos:
            obs = []
            if not tem_img:
                obs.append("sem foto do produto (preencher 'Imagem do produto')")
            props = {"Link do áudio": {"url": link(audio.name)},
                     "Link do vídeo": {"url": link(video.name)},
                     "Agente atual": {"select": {"name": "Qualidade"}}}
            if problemas:
                props["Etapa"] = {"status": {"name": "Reprovado"}}
                props["Motivo da reprovação"] = rich("Qualidade: " + "; ".join(problemas))
            else:
                props["Etapa"] = {"status": {"name": "Revisão Felipe"}}
                if obs:
                    props["Motivo da reprovação"] = rich("Aviso: " + "; ".join(obs))
            notion_update(page["id"], props)
            log(f"  {titulo}: {'REPROVADO ' + str(problemas) if problemas else 'pra revisão'}")
        log(json.dumps({"feitos": len(feitos), "erros": erros}))


if __name__ == "__main__":
    main()
