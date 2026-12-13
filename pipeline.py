"""Esteira de achadinhos: agentes Voz, Editor e Qualidade, na nuvem (GitHub Actions).

Modo fila (padrão no workflow): lê fila/pedidos.json, gera voz (Gemini TTS) e vídeo
(ffmpeg), passa pela Qualidade (regras + revisão do Gemini com a régua QUALIDADE.md),
publica numa Release e escreve fila/resultados.json pra Ponte levar ao Notion.

Uso:
  python pipeline.py --fila
  python pipeline.py --teste-local --imagem a.jpg --imagem b.jpg   # sem chaves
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

MAX_VIDEOS = int(os.getenv("MAX_VIDEOS", "6"))
TTS_MODELS = [m for m in os.getenv(
    "TTS_MODELS", "gemini-3.1-flash-tts-preview,gemini-2.5-flash-preview-tts").split(",") if m]
QA_MODELS = [m for m in os.getenv(
    "QA_MODELS", "gemini-flash-latest,gemini-2.5-flash,gemini-2.5-flash-lite").split(",") if m]
QA_NOTA_MIN = float(os.getenv("QA_NOTA_MIN", "7"))
VOICE = os.getenv("VOICE") or "Fenrir"
HOOK_PREFIX = os.getenv("HOOK_PREFIX", "")  # frase fixa opcional antes do gancho
VOICE_STYLE = os.getenv(
    "VOICE_STYLE",
    "Leia em português do Brasil, com sotaque carioca natural, voz de homem jovem, "
    "animado e confiante, ritmo rápido de vídeo de achadinhos, sem soar robótico "
    "e sem sotaque estrangeiro. Texto: ")
FONT = os.getenv("FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
OUT = Path(os.getenv("OUT_DIR", "saida"))
REGUA = Path(__file__).with_name("QUALIDADE.md")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
W, H = 1080, 1920
GEMINI = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"


def log(*a):
    print(*a, flush=True)


def run(cmd):
    subprocess.run(cmd, check=True)


class Reprovar(Exception):
    """Problema que reprova o vídeo sem gastar voz."""


# ---------------- Roteiro ----------------
SECOES = ["GANCHO", "DEMONSTRAÇÃO", "PROVA/BENEFÍCIO", "FECHAMENTO", "TEXTO NA TELA",
          "SUGESTÃO DE CENAS"]


def parse_roteiro(txt):
    pat = "(" + "|".join(re.escape(s) for s in SECOES) + r")\s*:"
    partes = re.split(pat, txt or "")
    sec = {}
    for i in range(1, len(partes) - 1, 2):
        sec[partes[i]] = partes[i + 1].strip()
    tela = [re.sub(r"^[-•*]\s*", "", l).strip() for l in sec.get("TEXTO NA TELA", "").splitlines()]
    sec["_tela"] = [l for l in tela if l][:5]
    return sec


def narracao(sec):
    partes = [HOOK_PREFIX, sec.get("GANCHO", ""), sec.get("PROVA/BENEFÍCIO", ""),
              sec.get("FECHAMENTO", "")]
    return " ".join(p.strip() for p in partes if p.strip())


# ---------------- Voz (Gemini TTS) ----------------
def tts(texto, destino_wav):
    key = os.environ["GEMINI_API_KEY"]
    erro = None
    for model in TTS_MODELS:
        body = {"contents": [{"parts": [{"text": VOICE_STYLE + texto}]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {
                                         "prebuiltVoiceConfig": {"voiceName": VOICE}}}}}
        r = requests.post(GEMINI.format(model), headers={"x-goog-api-key": key}, json=body,
                          timeout=180)
        if r.status_code != 200:
            erro = f"{model}: HTTP {r.status_code} {r.text[:300]}"
            log("  TTS falhou,", erro)
            continue
        part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
        m = re.search(r"rate=(\d+)", part.get("mimeType", ""))
        with tempfile.NamedTemporaryFile(suffix=".pcm", delete=False) as f:
            f.write(base64.b64decode(part["data"]))
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar",
             m.group(1) if m else "24000", "-ac", "1", "-i", f.name, str(destino_wav)])
        os.unlink(f.name)
        log(f"  voz ok ({model})")
        return
    raise RuntimeError(erro or "nenhum modelo de TTS configurado")


# ---------------- Fotos ----------------
def baixar(url, destino):
    if url.startswith("//"):
        url = "https:" + url
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=30)
        if r.ok and r.headers.get("content-type", "").startswith("image") and len(r.content) > 5000:
            destino.write_bytes(r.content)
            jpg = destino.with_suffix(".jpg")  # normaliza (webp/png quebram o resto)
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(destino), "-frames:v", "1",
                 "-vf", "scale='min(1600,iw)':-2", str(jpg)])
            return jpg
    except (requests.RequestException, subprocess.CalledProcessError) as e:
        log("  foto falhou:", url[:80], e)
    return None


def fotos_do_pedido(p, tmp):
    urls = [p.get("imagem") or ""] + re.split(r"\s+", p.get("imagens_extras") or "")
    urls = [u for u in urls if u.startswith(("http", "//"))]
    if not urls and p.get("link_produto"):
        try:
            html = requests.get(p["link_produto"], headers={"User-Agent": UA}, timeout=30).text
            urls = re.findall(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)',
                              html)[:1]
        except requests.RequestException:
            pass
    fotos = []
    for i, u in enumerate(dict.fromkeys(urls)):
        f = baixar(u, tmp / f"foto{i}.img")
        if f:
            fotos.append(f)
        if len(fotos) == 5:
            break
    return fotos


# ---------------- Editor (ffmpeg) ----------------
def duracao(arq):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(arq)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def volume_medio(arq):
    out = subprocess.run(["ffmpeg", "-i", str(arq), "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True)
    m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", out.stderr)
    return float(m.group(1)) if m else -99.0


def clipe_foto(foto, dur, destino):
    """Foto grande no centro, fundo desfocado, zoom leve. Produto visível desde o 1º quadro."""
    n = max(1, int(dur * 30))
    run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(foto), "-filter_complex",
         f"[0:v]split[a][b];"
         f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
         f"boxblur=30:2,eq=brightness=-0.18[bg];"
         f"[b]scale=1000:1250:force_original_aspect_ratio=decrease,"
         f"scale='trunc(iw*(1.0+0.06*n/{n})/2)*2':-2:eval=frame[fg];"
         f"[bg][fg]overlay=(W-w)/2:(H-h)/2+60,format=yuv420p,setsar=1",
         "-frames:v", str(n), "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         str(destino)])


def montar_video(titulo, linhas_tela, audio, fotos, destino, tmp):
    dur = duracao(audio) + 0.6
    trocas = max(1, round(dur / 2.5))  # troca de foto a cada ~2,5s
    fatia_foto = dur / trocas
    lista = tmp / "clipes.txt"
    itens = []
    for i in range(trocas):
        c = tmp / f"clipe{i}.mp4"
        clipe_foto(fotos[i % len(fotos)], fatia_foto, c)
        itens.append(f"file '{c}'")
    lista.write_text("\n".join(itens))
    base = tmp / "base.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lista),
         "-c", "copy", str(base)])

    linhas = linhas_tela or [titulo]
    fatia = dur / len(linhas)
    filtros, atual, k = [], "0:v", 0

    def texto(partes, tam, y0, borda, caixa, quando):
        # uma drawtext por linha: o ffmpeg de alguns servidores desenha a quebra de linha como um quadrado
        nonlocal atual, k
        for j, parte in enumerate(partes):
            tf = tmp / f"txt_{k}.txt"
            tf.write_text(parte.strip() or " ", encoding="utf-8")
            prox = f"v{k}"
            k += 1
            extra = (f":box=1:boxcolor=black@0.35:boxborderw=22" if caixa else "")
            filtros.append(
                f"[{atual}]drawtext=fontfile={FONT}:textfile={tf}:fontsize={tam}:fontcolor=white:"
                f"borderw={borda}:bordercolor=black{extra}:x=(w-text_w)/2:y={y0 + j * int(tam * 1.25)}"
                f"{quando}[{prox}]")
            atual = prox

    for i, linha in enumerate(linhas):
        texto(textwrap.wrap(linha, 20), 80, 160, 7, True,
              f":enable='between(t,{i * fatia:.2f},{(i + 1) * fatia:.2f})'")
    tit = textwrap.wrap(titulo, 26)
    texto(tit, 52, H - 300 - 65 * (len(tit) - 1), 5, False, "")
    filtros[-1] = filtros[-1].rsplit("[", 1)[0] + "[vout]"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(base), "-i", str(audio),
         "-filter_complex", ";".join(filtros), "-map", "[vout]", "-map", "1:a",
         "-t", f"{dur:.2f}", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(destino)])


def quadro(video, t, destino):
    run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v",
         "1", "-vf", "scale=540:-2", str(destino)])
    return destino


# ---------------- Qualidade ----------------
def checar_regras(sec, video, audio):
    probs = []
    gancho = sec.get("GANCHO", "")
    if not gancho:
        probs.append("roteiro sem GANCHO")
    elif len(gancho.split()) > 12:
        probs.append(f"gancho longo ({len(gancho.split())} palavras, máximo 10)")
    if re.search(r"\b(oi gente|e aí|olha o que eu achei)\b", gancho, re.I):
        probs.append("gancho com saudação")
    if re.search(r"\b(tu|caralho|porra|merda)\b", narracao(sec), re.I):
        probs.append("linguagem fora do padrão (tu ou palavrão)")
    d = duracao(video)
    if not 10 <= d <= 31:
        probs.append(f"duração {d:.1f}s fora de 10 a 30s")
    if volume_medio(audio) < -45:
        probs.append("áudio quase mudo")
    if not sec.get("FECHAMENTO"):
        probs.append("sem fechamento/CTA")
    return probs


def revisar_ia(titulo, sec, texto, frames):
    """Agente de Qualidade: o Gemini lê a régua e olha quadros do vídeo."""
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    roteiro = {k: v for k, v in sec.items() if not k.startswith("_")}
    pedido = (
        "Você é o agente de Qualidade de uma conta de vídeos de achadinhos. Siga a régua abaixo "
        "à risca e seja exigente: na dúvida, desconte. As imagens são quadros do vídeo: o "
        "primeiro em 0,3s, o segundo em 1,5s e o último perto da metade.\n\n"
        f"RÉGUA:\n{REGUA.read_text(encoding='utf-8')}\n\n"
        f"PRODUTO: {titulo}\nNARRAÇÃO FALADA: {texto}\nTEXTO NA TELA: {sec.get('_tela')}\n"
        f"ROTEIRO: {json.dumps(roteiro, ensure_ascii=False)}\n\n"
        "Responda só com JSON neste formato: {\"nota\": número de 0 a 10, "
        "\"produto_visivel_no_inicio\": true ou false, \"eliminatorios\": [itens violados, vazia "
        "se nenhum], \"problemas\": [até 3 frases curtas], \"gancho_tipo\": \"problema|resultado|"
        "preço|contraintuitivo|outro\", \"gancho_melhor\": \"sugestão de gancho de até 10 "
        "palavras, português do dia a dia, com você\"}")
    partes = [{"text": pedido}] + [
        {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(f.read_bytes()).decode()}}
        for f in frames]
    for model in QA_MODELS:
        r = requests.post(GEMINI.format(model), headers={"x-goog-api-key": key}, timeout=120,
                          json={"contents": [{"parts": partes}],
                                "generationConfig": {"responseMimeType": "application/json",
                                                     "temperature": 0.2}})
        if r.status_code != 200:
            log(f"  QA {model} falhou: HTTP {r.status_code} {r.text[:200]}")
            continue
        try:
            res = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            if isinstance(res, list):
                res = res[0]
            res["modelo"] = model
            return res
        except (KeyError, ValueError, IndexError) as e:
            log(f"  QA {model} resposta ruim: {e}")
    return None


# ---------------- Publicação ----------------
def publicar(arquivos):
    if os.getenv("FAKE_PUBLISH"):
        return lambda nome: f"https://exemplo/{nome}"
    repo = os.environ["GITHUB_REPOSITORY"]
    tag = "videos-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")
    run(["gh", "release", "create", tag, "--repo", repo, "--title", tag,
         "--notes", "Vídeos gerados pela esteira.", *map(str, arquivos)])
    return lambda nome: f"https://github.com/{repo}/releases/download/{tag}/{nome}"


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()[:50] or "video"


# ---------------- Um pedido ----------------
def processar(p, tmp, fake_tts=False):
    fake_tts = fake_tts or bool(os.getenv("FAKE_TTS"))
    titulo = p.get("titulo") or "Produto"
    sec = parse_roteiro(p.get("roteiro", ""))
    texto = narracao(sec)
    if not texto:
        raise Reprovar("roteiro sem GANCHO/PROVA/FECHAMENTO pra narrar")
    fotos = [Path(f) for f in p.get("_fotos_locais", [])] or fotos_do_pedido(p, tmp)
    if not fotos:
        raise Reprovar("sem foto do produto (preencher 'Imagem do produto' e voltar pra 'Gerando voz')")

    base = slug(titulo)
    wav, audio, video = tmp / f"{base}.wav", OUT / f"{base}.m4a", OUT / f"{base}.mp4"
    if fake_tts:
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
             "sine=frequency=220:duration=14", str(wav)])
    else:
        tts(texto, wav)
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "aac", "-b:a", "160k",
         str(audio)])
    montar_video(titulo, sec["_tela"], wav, fotos, video, tmp)

    probs = checar_regras(sec, video, wav)
    d = duracao(video)
    frames = [quadro(video, t, tmp / f"q{i}.jpg") for i, t in enumerate((0.3, 1.5, d / 2))]
    ia = None if fake_tts else revisar_ia(titulo, sec, texto, frames)
    r = {"etapa": "Revisão Felipe", "fotos": len(fotos)}
    if ia:
        r["nota"] = ia.get("nota")
        r["gancho_tipo"] = ia.get("gancho_tipo")
        if ia.get("produto_visivel_no_inicio") is False:
            probs.append("IA: produto não aparece claro no começo")
        probs += [f"IA eliminatório: {e}" for e in ia.get("eliminatorios") or []]
        if (ia.get("nota") or 0) < QA_NOTA_MIN:
            probs.append(f"IA: nota {ia.get('nota')} abaixo de {QA_NOTA_MIN:g}")
        obs = "; ".join(ia.get("problemas") or [])
        if ia.get("gancho_melhor"):
            obs += f" | Gancho sugerido: {ia['gancho_melhor']}"
        r["obs"] = obs.strip(" |;")
    else:
        r["obs"] = "Revisão por IA indisponível nesta rodada (só regras automáticas)."
    if probs:
        r["etapa"] = "Reprovado"
        r["motivo"] = "Qualidade: " + "; ".join(probs)
    log(f"  qualidade: {r['etapa']} nota={r.get('nota')} {r.get('motivo', '')} {r['obs']}")
    return audio, video, r


def rodar_fila():
    fila = Path("fila")
    pedidos = json.loads((fila / "pedidos.json").read_text(encoding="utf-8"))
    res_arq = fila / "resultados.json"
    resultados = json.loads(res_arq.read_text(encoding="utf-8")) if res_arq.exists() else {}
    novos = [p for p in pedidos if p["id"] not in resultados][:MAX_VIDEOS]
    log(f"{len(novos)} pedido(s) novo(s) na fila")
    feitos = []
    with tempfile.TemporaryDirectory() as t:
        for p in novos:
            log(f"- {p.get('titulo')}")
            tmp = Path(t) / p["id"]
            tmp.mkdir()
            try:
                feitos.append((p, *processar(p, tmp)))
            except Reprovar as e:
                resultados[p["id"]] = {"etapa": "Reprovado", "motivo": f"Qualidade: {e}"}
                log("  REPROVADO:", e)
            except Exception as e:
                resultados[p["id"]] = {"etapa": "Reprovado",
                                       "motivo": f"Erro na esteira: {e}"[:1500]}
                log("  ERRO:", e)
        if feitos:
            link = publicar([x for f in feitos for x in (f[1], f[2])])
            for p, audio, video, r in feitos:
                r["audio"], r["video"] = link(audio.name), link(video.name)
                resultados[p["id"]] = r
    res_arq.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    log(json.dumps({"feitos": len(feitos), "total_resultados": len(resultados)}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fila", action="store_true")
    ap.add_argument("--teste-local", action="store_true")
    ap.add_argument("--imagem", action="append", default=[])
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    if a.fila:
        rodar_fila()
    elif a.teste_local:
        p = {"titulo": "Organizador giratório 360°", "_fotos_locais": a.imagem,
             "roteiro": "GANCHO: Sua pia vive bagunçada?\nDEMONSTRAÇÃO: x\n"
                        "PROVA/BENEFÍCIO: Gira 360 graus e você pega tudo sem tirar nada do lugar.\n"
                        "FECHAMENTO: O link tá na bio.\nTEXTO NA TELA:\n- Temperos organizados em segundos\n"
                        "- Gira 360 graus\n- 2 camadas\n- Link na bio\nSUGESTÃO DE CENAS: x"}
        with tempfile.TemporaryDirectory() as t:
            print(processar(p, Path(t), fake_tts=True)[2])
    else:
        sys.exit("use --fila ou --teste-local")


if __name__ == "__main__":
    main()
