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
import hashlib
import json
import shutil
import os
import re
import subprocess
import sys
import tempfile
import time
import textwrap
import unicodedata
from pathlib import Path

import requests

MAX_VIDEOS = int(os.getenv("MAX_VIDEOS", "18"))
TTS_MODELS = [m for m in os.getenv(
    "TTS_MODELS", "gemini-3.1-flash-tts-preview,gemini-3.8-flash-tts,gemini-2.5-flash-preview-tts,gemini-3.8-flash-lite-tts").split(",") if m]
QA_MODELS = [m for m in os.getenv(
    "QA_MODELS", "gemini-3.6-flash,gemini-3.8-flash,gemini-3.7-flash,gemini-3.5-flash,gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-flash-latest").split(",") if m]
QA_NOTA_MIN = float(os.getenv("QA_NOTA_MIN", "7"))
VOICE = os.getenv("VOICE") or "Fenrir"
HOOK_PREFIX = os.getenv("HOOK_PREFIX", "")  # frase fixa opcional antes do gancho
FECHO_PADRAO = "O link tá na bio. Segue a página, que tem mais achado assim todo dia."
CTA_FALA = os.getenv("CTA_FALA") or "E segue a página, que todo dia tem achado novo assim."
CTA_TELA = os.getenv("CTA_TELA") or "Segue pra mais achados"
VOICE_STYLE = os.getenv(
    "VOICE_STYLE",
    "Leia em português do Brasil, com sotaque carioca natural, voz de homem jovem, "
    "animado e confiante, ritmo rápido de vídeo de achadinhos, sem soar robótico "
    "e sem sotaque estrangeiro. Texto: ")
ESTILO_CURTO = "Diga animado, com sotaque carioca: "  # flash-lite lê instrução longa em voz alta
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
    sec["_tela"] = [l for l in tela if l and not PRECO_RE.fullmatch(l)
                    and not re.search(r"R\$|reais|\d+ ?conto", l, re.I)][:5]
    return sec


PRECO_RE = re.compile(r"[^.!?]*(R\$|reais|\bpor (apenas |só )?\d|menos de \d|\d+ ?(reais|conto)|barat|preço|preco)[^.!?]*[.!?]?",
                      re.I)


def sem_preco(txt):
    """Tira da fala qualquer frase com preço: o valor muda e pode divergir da página."""
    return re.sub(r"\s+", " ", PRECO_RE.sub("", txt)).strip()


def garantir_palavra_chave(titulo, sec):
    """A primeira linha da tela precisa ter o nome do produto (régua da Qualidade). Se não tiver, entra uma linha curta com ele."""
    tela = sec.get("_tela") or []
    base = re.sub(r"^(kit\s+)?\d+\s+", "", titulo.strip(), flags=re.I)
    palavras = []
    for p in base.split():
        if p.lower() in ("pra", "para", "com", "e", "sem", "que"):
            break
        palavras.append(p)
        if len(palavras) == 4:
            break
    chave = [p.lower() for p in palavras if len(p) >= 4]
    if not palavras or not chave:
        return sec
    if tela and any(c[:5] in tela[0].lower() for c in chave):
        return sec
    sec["_tela"] = ([" ".join(palavras)] + tela)[:5]
    return sec


def narracao(sec):
    fecho = sec.get("FECHAMENTO", "")
    partes = [HOOK_PREFIX, sec.get("GANCHO", ""),
              sem_preco(sec.get("PROVA/BENEFÍCIO", "")), sem_preco(fecho),
              "" if "segue" in fecho.lower() else CTA_FALA]
    # cada parte termina com pontuação: a voz respira e a legenda não emenda o gancho no benefício
    return " ".join(p.strip() if p.strip()[-1] in ".!?" else p.strip() + "." for p in partes if p.strip())


# ---------------- Chaves do Gemini (varias contas = varias cotas) ----------------
def _chaves():
    nomes = ["GEMINI_API_KEYS", "GEMINI_API_KEY"] + [f"GEMINI_API_KEY_{i}" for i in range(2, 11)]
    bruto = ",".join(filter(None, [os.getenv(n, "") for n in nomes]))
    vistas, out = set(), []
    for k in re.split(r"[,\s;]+", bruto):
        if k and k not in vistas:
            vistas.add(k)
            out.append(k)
    return out


_contador = [0]
_batidas = {}
_mortas = {}  # (chave, modelo) -> cota do DIA acabou: não insiste nessa combinação até o fim da rodada


def _modelo_da_url(url):
    m = re.search(r"models/([^:/?]+)", url)
    return m.group(1) if m else url


def cota_acabou(url):
    """True quando todas as chaves já bateram na cota diária deste modelo nesta rodada."""
    chaves = _chaves()
    mod = _modelo_da_url(url)
    return bool(chaves) and all((k, mod) in _mortas for k in chaves)


def gemini_post(url, **kw):
    """Faz o POST girando entre as chaves; se uma bater no limite (429), tenta a próxima.
    Cota do dia esgotada ("exceeded your current quota") não volta esperando: a chave é marcada
    e não é mais usada pra esse modelo. Antes cada 429 custava ~70 s de espera e o trabalhador
    estourava os 45 min sem entregar nada."""
    chaves = _chaves()
    if not chaves:
        raise RuntimeError("nenhuma chave do Gemini configurada")
    mod = _modelo_da_url(url)
    inicio = (SHARD + _contador[0]) % len(chaves)
    _contador[0] += 1
    r = None
    for volta in range(3):
        vivas = 0
        for i in range(len(chaves)):
            k = chaves[(inicio + i) % len(chaves)]
            if (k, mod) in _mortas:
                continue
            vivas += 1
            try:
                r = requests.post(url, headers={"x-goog-api-key": k}, **kw)
            except (requests.Timeout, requests.ConnectionError) as e:
                # Google lento: vira 503 pra quem chamou passar pro próximo modelo, em vez de reprovar o vídeo
                r = requests.Response()
                r.status_code = 503
                r._content = json.dumps({"error": {"code": 503, "message": f"sem resposta ({type(e).__name__})"}}).encode()
            if r.status_code != 429:
                return r
            t = r.text.lower()
            if "perday" in t:  # quotaId ...PerDay...: só volta amanhã
                _mortas[(k, mod)] = True
            elif "exceeded your current quota" in t:  # pode ser de minuto: só desiste na 2ª vez seguida
                _batidas[(k, mod)] = _batidas.get((k, mod), 0) + 1
                if _batidas[(k, mod)] >= 2:
                    _mortas[(k, mod)] = True
        if not vivas or cota_acabou(url):
            break
        time.sleep(12 * (volta + 1))
    if r is None:  # todas as chaves já estavam mortas: resposta falsa de 429, sem rede
        r = requests.Response()
        r.status_code = 429
        r._content = b'{"error": {"code": 429, "message": "cota do dia esgotada em todas as chaves (pulado)"}}'
    return r


# ---------------- OpenRouter (reserva quando o Gemini falha) ----------------
OR_URL = "https://openrouter.ai/api/v1/chat/completions"
OR_MODELS = [m.strip() for m in os.getenv("OR_MODELS", "google/gemma-4-31b-it:free,nvidia/nemotron-3.5-super-vl:free,z-ai/glm-5.3:free,google/gemma-4-26b-a4b-it:free").split(",") if m.strip()]


def openrouter_json(texto, imagens=(), timeout=90):
    """Pede JSON pra modelos do OpenRouter, na ordem de OR_MODELS. Devolve dict/list ou None.
    Só roda se OPENROUTER_API_KEY existir. imagens = lista de caminhos .jpg."""
    chave = os.getenv("OPENROUTER_API_KEY")
    if not chave or not OR_MODELS:
        return None
    partes = [{"type": "text", "text": texto}] + [
        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(Path(i).read_bytes()).decode()}}
        for i in imagens]
    for model in OR_MODELS:
        try:
            r = requests.post(OR_URL, headers={"Authorization": "Bearer " + chave, "X-Title": "esteira-achadinhos"},
                              json={"model": model, "messages": [{"role": "user", "content": partes}],
                                    "response_format": {"type": "json_object"}, "temperature": 0.3}, timeout=timeout)
        except Exception as e:  # noqa: BLE001
            log(f"  OpenRouter {model}: {type(e).__name__}")
            continue
        if r.status_code != 200:
            log(f"  OpenRouter {model} falhou: HTTP {r.status_code} {r.text[:120]}")
            continue
        try:
            txt = r.json()["choices"][0]["message"]["content"].strip()
            txt = re.sub(r"^```(?:json)?|```$", "", txt).strip()
            return json.loads(txt)
        except (KeyError, ValueError, IndexError) as e:
            log(f"  OpenRouter {model} resposta ruim: {e}")
    return None


# ---------------- Voz (Gemini TTS) ----------------
def tts(texto, destino_wav):
    erro = None
    for model in TTS_MODELS:
        body = {"contents": [{"parts": [{"text": (ESTILO_CURTO if "lite" in model else VOICE_STYLE) + texto}]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {
                                         "prebuiltVoiceConfig": {"voiceName": VOICE}}}}}
        r = gemini_post(GEMINI.format(model), json=body, timeout=180)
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


def _f0(path):
    import numpy as np
    import wave
    w = wave.open(str(path))
    sr = w.getframerate()
    y = np.frombuffer(w.readframes(10 ** 9), dtype=np.int16).astype(float) / 32768
    n, hop, out = int(sr * 0.04), int(sr * 0.01), []
    lo, hi = int(sr / 300), int(sr / 70)
    for i in range(0, len(y) - n, hop):
        s = y[i:i + n] - y[i:i + n].mean()
        if np.sqrt((s ** 2).mean()) < 0.02:
            continue
        ac = np.correlate(s, s, "full")[n - 1:]
        ac = ac / (ac[0] + 1e-9)
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.5:
            out.append(sr / k)
    return np.array(out)


VOZ_TOMADAS = int(os.getenv("VOZ_TOMADAS", "3"))
VOZ_CUSTO_OK = float(os.getenv("VOZ_CUSTO_OK", "1.5"))  # custo abaixo disso: para de gerar tomadas
VOZ_REF = Path(__file__).with_name("sons") / "voz_ref.wav"  # voz aprovada pelo Felipe (brincos); as novas tentam soar igual


def _perfil(path):
    """Timbre: altura mediana (f0) + espectro medio por faixas."""
    import numpy as np
    import wave
    w = wave.open(str(path))
    sr = w.getframerate()
    y = np.frombuffer(w.readframes(10 ** 9), dtype=np.int16).astype(float) / 32768
    seg = np.array([y[i:i + 2048] * np.hanning(2048) for i in range(0, len(y) - 2048, 1024)
                    if np.sqrt((y[i:i + 2048] ** 2).mean()) > 0.02])
    esp = np.abs(np.fft.rfft(seg, axis=1)).mean(0)
    f = np.fft.rfftfreq(2048, 1 / sr)
    bordas = np.geomspace(100, 7000, 17)
    faixas = np.log([esp[(f >= bordas[i]) & (f < bordas[i + 1])].mean() + 1e-6 for i in range(16)])
    return np.median(_f0(path)), faixas - faixas.mean()


PIPER_VOZ = Path(os.getenv("PIPER_VOZ", str(Path.home() / "piper" / "pt_BR-faber-medium.onnx")))


def tts_reserva(texto, destino_wav):
    """Voz reserva offline (Piper, pt-BR) quando o Gemini TTS falha. Não depende de chave nem de cota."""
    if not PIPER_VOZ.exists():
        log("  reserva de voz indisponível (modelo Piper não baixado)")
        return False
    try:
        bruto = destino_wav.with_name(destino_wav.stem + "_piper.wav")
        subprocess.run([sys.executable, "-m", "piper", "-m", str(PIPER_VOZ), "-f", str(bruto),
                        "--length-scale", "0.92"], input=texto.encode("utf-8"), check=True,
                       capture_output=True, timeout=180)
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(bruto), "-ar", "24000", "-ac", "1", str(destino_wav)])
        log("  voz ok (reserva Piper)")
        return True
    except Exception as e:  # noqa: BLE001
        log("  reserva de voz falhou:", str(e)[:150])
        return False


def tts_melhor(texto, destino_wav):
    """Gera varias tomadas e fica com a que mais se parece com a voz aprovada (brincos)."""
    import numpy as np
    try:
        ref_f0, ref_esp = _perfil(VOZ_REF)
    except Exception as e:
        log("  sem referencia de voz:", e)
        try:
            return tts(texto, destino_wav)
        except Exception as e2:  # noqa: BLE001
            if tts_reserva(texto, destino_wav):
                return
            raise e2
    tomadas, erros_voz = [], []
    for i in range(VOZ_TOMADAS):
        d = destino_wav.with_name(f"{destino_wav.stem}_t{i}.wav")
        try:
            tts(texto, d)
            limpar_voz(d, texto)
            f0, esp = _perfil(d)
            custo = 0.5 * abs(12 * np.log2(f0 / ref_f0)) + float(np.sqrt(((esp - ref_esp) ** 2).mean())) * 4
            log(f"  tomada {i}: {f0:.0f} Hz (ref {ref_f0:.0f}), custo {custo:.2f}")
            tomadas.append((custo, d))
            if custo <= VOZ_CUSTO_OK:  # já soa igual à voz aprovada: poupa cota do Gemini
                break
        except Exception as e:
            log("  tomada falhou:", str(e)[:150])
            erros_voz.append(str(e)[:300])
            if tomadas:
                break
            if "429" in str(e) and all(cota_acabou(GEMINI.format(m)) for m in TTS_MODELS):
                log("  cota de voz do Gemini acabou em todas as chaves: vai direto pra voz reserva")
                break
            time.sleep(25 if ("429" in str(e) or "RESOURCE" in str(e)) else 8)
    if not tomadas and tts_reserva(texto, destino_wav):
        return
    if not tomadas:
        raise RuntimeError("nenhuma tomada de voz funcionou: " + (erros_voz[-1] if erros_voz else "sem detalhe"))
    tomadas.sort(key=lambda x: x[0])
    shutil.copy(tomadas[0][1], destino_wav)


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


MAX_FOTOS = 8   # fotos distintas por vídeo
MIN_LADO = 400  # lado menor mínimo (px); menor que isso fica borrado em 1080x1920


def hash_foto(path):
    """(lado menor, hash 8x8 da foto) ou None se o Pillow não estiver instalado."""
    try:
        from PIL import Image
        with Image.open(path) as im:
            lado = min(im.size)
            g = im.convert("L").resize((8, 8))
        px = list(g.tobytes())
        med = sum(px) / 64
        return lado, sum(1 << i for i, v in enumerate(px) if v > med)
    except Exception:
        return None


def parecidas(a, b, limite=6):
    """Duas fotos com no máximo `limite` bits de diferença no hash são a mesma foto."""
    return bin(a ^ b).count("1") <= limite


def plano_trocas(dur, n_visuais, ideal_s=2.2, max_s=3.4):
    """(trocas, fatia): uma cena nova a cada ~2,2 s, sem repetir foto enquanto houver foto nova.
    Faltou foto: cada cena dura mais (até 3,4 s) em vez de repetir; só repete se passar disso."""
    ideal = max(2, round(dur / ideal_s))
    trocas = max(2, min(ideal, n_visuais))
    if dur / trocas > max_s:
        trocas = -(-int(dur * 1000) // int(max_s * 1000))
    return trocas, dur / trocas


def _urls_da_pagina(link):
    """Fotos da própria página do produto (og:image + galeria). Sem captcha: se a Shein pedir, volta vazio."""
    try:
        l = re.sub(r"^https?://(br|www)\.shein\.com", "https://m.shein.com", link)
        html = requests.get(l, headers={"User-Agent": UA}, timeout=30).text
    except requests.RequestException:
        return []
    achadas = re.findall(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', html)
    achadas += re.findall(r'(?:https:)?//img\.ltwebstatic\.com/[^"\'\s\\<>]+?_thumbnail_\d+x\d*\.(?:jpg|webp)'
                          r'|(?:https:)?//img\.ltwebstatic\.com/[^"\'\s\\<>]+?\.(?:jpg|webp)', html)
    limpas = []
    for u in achadas:
        u = re.sub(r"_thumbnail_\d+x\d*", "", u.replace("\\u002F", "/"))
        if u not in limpas and "/images3_spmp/" in u or "/v4/j/spmp/" in u or "/pi/" in u:
            if u not in limpas:
                limpas.append(u)
    return limpas[:14]


def _baixar_lista(urls, tmp, ini=0, hashes=None, ja=0):
    fotos = []
    hashes = [] if hashes is None else hashes
    for i, u in enumerate(dict.fromkeys(urls), ini):
        f = baixar(u, tmp / f"foto{i}.img")
        if not f:
            continue
        h = hash_foto(f)
        if h is not None and (h[0] < MIN_LADO or any(parecidas(h[1], x) for x in hashes)):
            log("  foto descartada (pequena ou repetida):", u[:70])
            continue
        if h is not None:
            hashes.append(h[1])
        fotos.append(f)
        if len(fotos) + ja >= MAX_FOTOS:
            break
    return fotos


def fotos_do_pedido(p, tmp):
    extras = p.get("imagens_extras") or ""
    extras = "\n".join(extras) if isinstance(extras, list) else extras
    urls = [p.get("imagem") or ""] + re.split(r"\s+", extras)
    urls = [u for u in urls if u.startswith(("http", "//"))]
    hashes = []
    fotos = _baixar_lista(urls, tmp, hashes=hashes)
    if len(fotos) < 6 and p.get("link_produto"):  # poucas fotos (ou placeholder): completa com a galeria da página
        log(f"  {len(fotos)} foto(s) no pedido; completando com a galeria da página do produto")
        fotos += _baixar_lista(_urls_da_pagina(p["link_produto"]), tmp, ini=100, hashes=hashes, ja=len(fotos))
    return fotos


def triagem_fotos(fotos, titulo, tmp):
    """Olha as fotos antes do vídeo: tira as de catálogo (texto, medidas, outro produto)
    e põe as de uso primeiro. Uma chamada ao Gemini por vídeo; se falhar, não mexe."""
    if len(fotos) < 2 or not _chaves():
        return fotos
    miniaturas = []
    for i, f in enumerate(fotos):
        m = tmp / f"tri{i}.jpg"
        try:
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(f), "-vf", "scale=384:-2", "-frames:v", "1", str(m)])
            miniaturas.append(m)
        except Exception:  # noqa: BLE001
            return fotos
    pedido = (f"Produto: {titulo}. São {len(fotos)} fotos, na ordem. Para cada uma responda: "
              "texto = tem texto, letreiro, seta, tabela ou medida escrita por cima; "
              "uso = mostra o produto sendo usado (na mão, no corpo, no ambiente); "
              "outro = mostra outro produto ou não dá pra ver este produto. "
              'Responda só JSON: [{"texto": true/false, "uso": true/false, "outro": true/false}, ...]')
    partes = [{"text": pedido}] + [{"inlineData": {"mimeType": "image/jpeg",
              "data": base64.b64encode(m.read_bytes()).decode()}} for m in miniaturas]
    av, erro = None, "sem modelo"
    for model in QA_MODELS:  # antes só tentava o 1º modelo: com 429/503 a foto de catálogo passava e a Qualidade reprovava
        if cota_acabou(GEMINI.format(model)):
            continue
        try:
            r = gemini_post(GEMINI.format(model), timeout=90, json={"contents": [{"parts": partes}],
                            "generationConfig": {"responseMimeType": "application/json", "temperature": 0}})
            if r.status_code != 200:
                erro = f"{model} HTTP {r.status_code}"
                continue
            av = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            break
        except Exception as e:  # noqa: BLE001
            erro = f"{model} {type(e).__name__}"
    if av is None:
        av = openrouter_json(pedido, miniaturas)
    if av is None:
        log(f"  triagem de fotos indisponível: {erro}")
        return fotos
    if not isinstance(av, list) or len(av) != len(fotos):
        return fotos
    boas = [(f, a) for f, a in zip(fotos, av) if isinstance(a, dict) and not a.get("texto") and not a.get("outro")]
    boas.sort(key=lambda x: not x[1].get("uso"))  # uso primeiro, resto na ordem original
    if len(boas) < 2:  # uma foto só fica repetitiva: completa com as de texto, mas nunca com outro produto
        boas += [(f, a) for f, a in zip(fotos, av) if isinstance(a, dict) and a.get("texto") and not a.get("outro")]
    if not boas:
        return fotos
    log(f"  triagem: {len(boas)} de {len(fotos)} fotos ficaram, {sum(bool(a.get('uso')) for _, a in boas)} de uso")
    return [f for f, _ in boas]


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


SONS = Path(__file__).with_name("sons")
TRANSICOES = ["slideleft", "zoomin", "slideup", "smoothleft", "wiperight", "slidedown"]
XF = 0.28  # duração da transição


def still_foto(foto, destino):
    """Quadro parado: foto grande no centro sobre fundo desfocado da própria foto."""
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(foto), "-filter_complex",
         f"[0:v]split[a][b];"
         f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
         f"boxblur=30:2,eq=brightness=-0.18[bg];"
         f"[b]scale={W}:1500:force_original_aspect_ratio=decrease[fg];"
         f"[bg][fg]overlay=(W-w)/2:(H-h)/2+40,scale={2 * W}:{2 * H}",
         "-frames:v", "1", str(destino)])


def clipe_foto(still, dur, destino):
    """Entra com um 'soco' de zoom rápido (0,3s) e depois fica firme: sem tremedeira."""
    n = max(2, int(round(dur * 30)))
    z = "if(lte(on,9),1.14-0.0155*on,1)"
    run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(still), "-vf",
         f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps=30,"
         f"format=yuv420p,setsar=1",
         "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", str(destino)])


def montar_video(titulo, linhas_tela, audio, fotos, destino, tmp):
    dur = duracao(audio) + 0.9
    stills = []
    for i, f in enumerate(fotos):
        st = tmp / f"still{i}.png"
        still_foto(f, st)
        stills.append(st)
    ideal = max(2, round(dur / 2.2))
    if len(stills) < min(ideal, 6):  # poucas fotos: closes firmes (cima, meio, baixo), depois das fotos reais
        reais, j = list(stills), 0
        posicoes = ((0.18, "cima"), (0.5, "meio"), (0.78, "baixo"))
        while len(stills) < min(ideal, 6) and j < 3 * len(reais):
            yy, _ = posicoes[j // len(reais)]
            c = tmp / f"close{j}.png"
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(reais[j % len(reais)]), "-vf",
                 f"crop=iw/1.45:ih/1.45:(iw-iw/1.45)/2:(ih-ih/1.45)*{yy},scale={2 * W}:{2 * H}",
                 "-frames:v", "1", str(c)])
            stills.append(c)
            j += 1
    trocas, fatia = plano_trocas(dur, len(stills))
    if trocas >= 3 and len(stills) >= 3:  # gancho: a 1ª foto troca rápido (1,1 s) pra o começo não ficar parado
        trocas = min(trocas + 1, len(stills)) if dur / trocas > 2.0 else trocas
        primeira = 1.1
        resto = (dur - primeira) / (trocas - 1)
        duracoes = [primeira] + [resto] * (trocas - 1)
    else:
        duracoes = [fatia] * trocas
    clipes = []
    for i in range(trocas):
        c = tmp / f"clipe{i}.mp4"
        clipe_foto(stills[i % len(stills)], duracoes[i] + (XF if i < trocas - 1 else 0), c)
        clipes.append(c)
    # encadeia com transições
    base = tmp / "base.mp4"
    entradas, fil, ant, off = [], [], "0:v", 0.0
    for c in clipes:
        entradas += ["-i", str(c)]
    for i in range(1, len(clipes)):
        off += duracoes[i - 1]
        prox = f"x{i}"
        fil.append(f"[{ant}][{i}:v]xfade=transition={TRANSICOES[(i - 1) % len(TRANSICOES)]}:"
                   f"duration={XF}:offset={off - XF / 2:.3f}[{prox}]")
        ant = prox
    if fil:
        run(["ffmpeg", "-y", "-loglevel", "error", *entradas, "-filter_complex", ";".join(fil),
             "-map", f"[{ant}]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", str(base)])
    else:
        base = clipes[0]
    trocas_t = [sum(duracoes[:i]) for i in range(1, trocas)]

    linhas = list(linhas_tela or [titulo])
    if not any("segue" in l.lower() for l in linhas):
        linhas.append(CTA_TELA)
    fat_txt = dur / len(linhas)
    filtros, atual, k = [], "0:v", 0

    def texto(partes, tam, y0, borda, caixa, ini=None, fim=None):
        # uma drawtext por linha: o ffmpeg de alguns servidores desenha a quebra de linha como um quadrado
        nonlocal atual, k
        for j, parte in enumerate(partes):
            tf = tmp / f"txt_{k}.txt"
            tf.write_text(parte.strip() or " ", encoding="utf-8")
            prox = f"v{k}"
            k += 1
            extra = ":box=1:boxcolor=black@0.45:boxborderw=22" if caixa else ""
            quando = ""
            if ini is not None:
                quando = (f":enable='gte(t,{ini:.2f})*lt(t,{fim:.2f})'"
                          f":alpha='0.6+0.4*min(1,(t-{ini:.2f})/0.1)'")
            filtros.append(
                f"[{atual}]drawtext=fontfile={FONT}:textfile={tf}:fontsize={tam}:fontcolor=white:"
                f"borderw={borda}:bordercolor=black{extra}:x=(w-text_w)/2:"
                f"y={y0 + j * int(tam * 1.25)}{quando}[{prox}]")
            atual = prox

    for i, linha in enumerate(linhas):
        ultimo = i == len(linhas) - 1
        texto(textwrap.wrap(linha, 18 if i == 0 else 20), 92 if i == 0 else 80,
              H - 420 if ultimo and "segue" in linha.lower() else 150, 8, True,
              i * fat_txt, (i + 1) * fat_txt)
    filtros[-1] = filtros[-1].rsplit("[", 1)[0] + "[vout]"

    # áudio: voz + trilha abaixando sob a voz + whoosh no gancho e nas trocas + pop no primeiro texto
    a = "aformat=sample_rates=44100:channel_layouts=stereo"
    au = [f"[1:a]{a},apad=pad_dur=1.2,asplit=2[voz][sc]",
          f"[2:a]{a},volume=0.16,afade=t=out:st={max(0, dur - 1.2):.2f}:d=1.2[mus]",
          "[mus][sc]sidechaincompress=threshold=0.04:ratio=10:attack=15:release=350[musd]"]
    au.append(f"[3:a]{a},volume=1.0,adelay=0|0[wd0]")
    mix = ["[voz]", "[musd]", "[wd0]"]
    au.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=longest,"
              f"alimiter=limit=0.95[aout]")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(base), "-i", str(audio),
         "-stream_loop", "-1", "-i", str(SONS / "trilha.m4a"), "-i", str(SONS / "whoosh.wav"),
         "-filter_complex", ";".join(filtros + au), "-map", "[vout]", "-map", "[aout]",
         "-t", f"{dur:.2f}", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(destino)])


# ---------------- Formato B: legenda falada (teste A/B, 25/12) ----------------
# Metade dos vídeos sai no formato novo, sempre a mesma metade (pelo id), pra comparar as views.
# Imagem firme (regra do Felipe): o ritmo vem de cortes mais curtos e da legenda que acompanha a voz.
FORMATO_B = float(os.getenv("FORMATO_B", "0.5"))
FONTE_B = Path(__file__).with_name("fontes") / "Poppins-Bold.ttf"


def formato_do(id_):
    h = int(hashlib.md5(str(id_).encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return "B" if h < FORMATO_B else "A"


def pausas(arq, dur):
    """Pausas da voz [(início, fim)], pra legenda parar junto com ela."""
    out = subprocess.run(["ffmpeg", "-i", str(arq), "-af", "silencedetect=noise=-35dB:d=0.18",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    ini = [max(0.0, float(x)) for x in re.findall(r"silence_start: (-?[\d.]+)", out)]
    fim = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    return list(zip(ini, fim + [dur] * (len(ini) - len(fim))))


def blocos_legenda(texto, dur, silencios=(), max_letras=17):
    """Corta a fala em blocos de até 3 palavras e divide o tempo falado (sem as pausas) pelo
    tamanho de cada um. Fim de frase gruda na pausa mais próxima. Devolve [(bloco, início, fim)]."""
    blocos, atual = [], []
    for p in texto.split():
        if atual and (len(atual) == 3 or len(" ".join(atual + [p])) > max_letras):
            blocos.append(" ".join(atual))
            atual = []
        atual.append(p)
        if p[-1] in ".!?:,;":
            blocos.append(" ".join(atual))
            atual = []
    if atual:
        blocos.append(" ".join(atual))
    if not blocos:
        return []

    sil = [(a, b) for a, b in silencios if b > a]

    def falado(t):  # quanto de voz já passou até o instante t
        return t - sum(max(0.0, min(b, t) - a) for a, b in sil if a < t)

    def relogio(v):  # instante em que a voz acumulada chega em v
        t = v
        for a, b in sil:
            if t > a:
                t += b - a
        return min(t, dur)

    pesos = [len(re.sub(r"[^\w]", "", b)) + 1 for b in blocos]
    total, voz = sum(pesos), falado(dur)
    marcas, ac = [0.0], 0
    for w in pesos:
        ac += w
        marcas.append(relogio(voz * ac / total))
    # âncoras: fim de frase gruda na pausa mais próxima (até 1,2 s) e o miolo se ajusta entre elas
    ancoras = {0: 0.0, len(blocos): dur}
    for n, b in enumerate(blocos[:-1], 1):
        if b[-1] not in ".!?":
            continue
        perto = [(abs(y - marcas[n]), y) for x, y in sil if abs(y - marcas[n]) < 1.2]
        if perto and min(perto)[1] > max(ancoras[q] for q in ancoras if q < n) + 0.3:
            ancoras[n] = min(perto)[1]
    pontos = sorted(ancoras)
    for a, b in zip(pontos, pontos[1:]):
        v0, v1 = falado(ancoras[a]), falado(ancoras[b])
        soma, ac = sum(pesos[a:b]), 0
        marcas[a] = ancoras[a]
        for n in range(a, b - 1):
            ac += pesos[n]
            marcas[n + 1] = relogio(v0 + (v1 - v0) * ac / soma)
    marcas[len(blocos)] = dur
    return [(b.rstrip(".,;:"), marcas[n], marcas[n + 1]) for n, b in enumerate(blocos)]


_whisper = {}
ESCUTAS = ("base", "small")  # um só às vezes pula o trecho sobrando; os dois têm que aprovar


def palavras_ouvidas(arq, modelo="base"):
    """[(palavra, início, fim)] ouvidas pelo Whisper no próprio áudio. Vazio se ele não estiver aqui."""
    try:
        if modelo not in _whisper:
            from faster_whisper import WhisperModel
            _whisper[modelo] = WhisperModel(modelo, device="cpu", compute_type="int8")
        import numpy as np  # decodifica com o ffmpeg: o leitor próprio do Whisper quebra com PyAV novo
        pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(arq), "-ac", "1", "-ar", "16000",
                              "-f", "s16le", "-"], capture_output=True, check=True).stdout
        onda = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
        seg, _ = _whisper[modelo].transcribe(onda, language="pt", word_timestamps=True)
        return [(w.word.strip(), w.start, w.end) for s in seg for w in s.words]
    except Exception as e:  # noqa: BLE001  (sem Whisper a legenda usa a estimativa)
        log("  legenda sem Whisper:", type(e).__name__, str(e)[:120])
        return []


def _so_letras(p):
    p = unicodedata.normalize("NFKD", p.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", p)


def sincronizar(blocos, ouvidas, dur):
    """Acerta o começo de cada bloco pelo que foi ouvido. O texto continua o do roteiro (o Whisper
    erra grafia). Casou menos da metade das palavras: devolve None e fica a estimativa."""
    import difflib
    roteiro = [(_so_letras(p), n) for n, b in enumerate(blocos) for p in b[0].split()]
    a, b = [p for p, _ in roteiro], [_so_letras(w[0]) for w in ouvidas]
    tempo, casou = {}, 0
    for i, j, tam in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for q in range(tam):
            tempo[i + q] = ouvidas[j + q][1]
            casou += 1
    if not a or casou < len(a) / 2:
        return None
    # palavra não casada: interpola entre as vizinhas
    pts = sorted(tempo.items())
    pts = ([(0, 0.0)] if pts[0][0] else []) + pts + [(len(a), dur)]
    for (i0, t0), (i1, t1) in zip(pts, pts[1:]):
        for i in range(i0, i1):
            tempo.setdefault(i, t0 + (t1 - t0) * (i - i0) / (i1 - i0))
    inicio = {}
    for i, (_, n) in enumerate(roteiro):
        inicio.setdefault(n, tempo[i])
    ini = [0.0]
    for n in range(1, len(blocos)):
        ini.append(max(ini[-1] + 0.05, inicio.get(n, ini[-1] + 0.05)))
    fim = ini[1:] + [max(dur, ini[-1] + 0.05)]
    return [(b[0], x, y) for b, x, y in zip(blocos, ini, fim)]


MARCAS_INSTRUCAO = ("portugues", "brasil", "sotaque", "carioca", "animado", "confiante", "ritmo", "robotico",
                    "estrangeiro", "extranjeiro", "instrucao")


def corte_da_instrucao(ouvidas):
    """Às vezes o Gemini lê a instrução de estilo antes do roteiro (45 de 102 posts até 25/12).
    Devolve o instante em que o roteiro começa de verdade, ou None se a voz está limpa."""
    limpas = [_so_letras(w[0]) for w in ouvidas]
    pos = [i for i, p in enumerate(limpas) if p in MARCAS_INSTRUCAO]
    resto = [i for i in range(min(4, len(limpas))) if re.match(r"(estr?ang|extr?an|test[oa]?$|texto$)", limpas[i])]
    forte = any(p in ("sotaque", "robotico") for p in limpas)  # roteiro nenhum fala isso
    if len({limpas[i] for i in pos}) < 3 and not forte:
        if not resto:
            return None
        pos = resto  # sobrou só o rabo da instrução ("...estrangeiro. Texto.")
    fim = pos[0]
    for i in pos:  # só o trecho seguido; "brasil" solto lá na frente não conta
        if i - fim <= 14:
            fim = i
    i = fim + 1
    while i < len(ouvidas) and (limpas[i] in ("", "texto", "abaixo")
                                or re.match(r"(estr?ang|extr?an|test[oa]?$)", limpas[i])):
        i += 1
    if i >= len(ouvidas):
        return float(ouvidas[-1][2])
    # entre o fim da palavra anterior e o começo da próxima, mais perto da próxima
    return max(float(ouvidas[i - 1][2]), float(ouvidas[i][1]) - 0.12)


def inicio_do_roteiro(ouvidas, texto):
    """Rede de segurança sem lista de palavras: acha onde a primeira frase do roteiro é falada.
    Se vier algo antes (3+ palavras), devolve o instante do corte; senão None."""
    import difflib
    alvo = [p for p in (_so_letras(x) for x in texto.split()) if p][:7]
    b = [_so_letras(w[0]) for w in ouvidas]
    if len(alvo) < 4 or len(b) < 8:
        return None
    junto = "".join(alvo)
    notas = [difflib.SequenceMatcher(None, junto, "".join(b[i:i + len(alvo)]), autojunk=False).ratio()
             for i in range(min(len(b) - 4, 70))]
    # repetiu o gancho (gancho, instrução, gancho de novo)? vale a última vez, no ponto que casa melhor
    fortes = [n for n, x in enumerate(notas) if x >= 0.8]
    perto = [n for n in fortes if fortes[-1] - n <= len(alvo) // 2] or range(len(notas))
    i = max(perto, key=lambda n: notas[n])
    if notas[i] < 0.7 or i < 3:
        return None
    return max(float(ouvidas[i - 1][2]), float(ouvidas[i][1]) - 0.12)


def fala_confere(ouvidas, texto):
    """Fração das palavras do roteiro que dá pra ouvir (tolera erro de grafia do Whisper)."""
    import difflib
    a, b = [_so_letras(p) for p in texto.split()], [_so_letras(w[0]) for w in ouvidas]
    a, b = [p for p in a if p], [p for p in b if p]
    return sum(m.size for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()) / max(1, len(a))


def fala_pulada(ouvidas, wav):
    """O Whisper começou a transcrever tarde, mas já tinha voz antes? Devolve o começo do que ele ouviu."""
    t = float(ouvidas[0][1])
    mudo = sum(min(b, t) - a for a, b in pausas(wav, duracao(wav)) if a < t)
    return max(0.0, t - 0.12) if t - mudo > 1.0 else None


def limpar_voz(wav, texto):
    """Confere com cada modelo; o segundo já ouve o áudio cortado pelo primeiro."""
    for modelo in ESCUTAS:
        _limpar_voz(wav, texto, modelo)


def _limpar_voz(wav, texto, modelo):
    """Ouve a voz, corta a instrução lida e reprova fala que não bate com o roteiro. Sem Whisper, passa."""
    ouvidas = palavras_ouvidas(wav, modelo)
    if not ouvidas:
        return
    for _ in range(3):
        t = corte_da_instrucao(ouvidas)
        if t is None:
            t = inicio_do_roteiro(ouvidas, texto)
        if t is None:
            t = fala_pulada(ouvidas, wav)
        if t is None:
            break
        # corta na pausa de verdade mais próxima, pra não comer a primeira sílaba
        perto = [y - 0.06 for _x, y in pausas(wav, duracao(wav)) if abs(y - t) < 0.7]
        t = min(perto, key=lambda y: abs(y - t)) if perto else t
        log(f"  voz falou algo antes do roteiro: cortando os primeiros {t:.1f}s")
        novo = wav.with_name(wav.stem + "_limpo.wav")
        run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(wav), "-af",
             "afade=t=in:d=0.03", str(novo)])
        shutil.move(str(novo), str(wav))
        ouvidas = palavras_ouvidas(wav, modelo)
    if not ouvidas or corte_da_instrucao(ouvidas) is not None:
        raise RuntimeError("voz ainda lê a instrução depois do corte")
    ok = fala_confere(ouvidas, texto)
    log(f"  voz confere com o roteiro: {ok:.0%} ({modelo})")
    if ok < 0.55:
        raise RuntimeError(f"voz não bate com o roteiro ({ok:.0%})")
    # o gancho é a primeira coisa que se ouve: se ele sumiu, o vídeo começa no meio da frase
    comeco = " ".join(texto.split()[:6])
    if fala_confere(ouvidas[:14], comeco) < 0.4:
        raise RuntimeError("a voz não fala o gancho no começo")
    sobra = len(ouvidas) / max(1, len(texto.split()))
    if sobra > 1.4:  # inventou fala que não está no roteiro
        raise RuntimeError(f"voz falou {sobra:.1f}x o tamanho do roteiro")


def still_cheio(foto, destino):
    """Foto quase na tela toda (corta no máximo as bordas), com o fundo desfocado só no resto."""
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(foto), "-filter_complex",
         f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
         f"boxblur=30:2,eq=brightness=-0.18[bg];"
         f"[b]scale={W}:1350:force_original_aspect_ratio=increase,crop={W}:'min(ih,1500)'[fg];"
         f"[bg][fg]overlay=0:(H-h)/2+90,scale={2 * W}:{2 * H}",
         "-frames:v", "1", str(destino)])


def montar_video_b(gancho, fala, audio, fotos, destino, tmp):
    bruto = duracao(audio)
    sil = pausas(audio, bruto)
    # silêncio do fim do áudio não conta como fala
    voz = sil[-1][0] if sil and sil[-1][1] >= bruto - 0.05 and sil[-1][0] > bruto * 0.6 else bruto
    dur = voz + 0.4  # sem sobra parada no fim: o vídeo recomeça logo
    stills = []
    for i, f in enumerate(fotos):
        st = tmp / f"bstill{i}.png"
        still_cheio(f, st)
        stills.append(st)
    # cortes de ~1,7 s; faltou foto, entra close firme das mesmas fotos
    quer = max(4, round(dur / 1.7))
    reais, j = list(stills), 0
    while len(stills) < quer and j < 2 * len(reais):
        c = tmp / f"bclose{j}.png"
        yy = (0.3, 0.65)[j // len(reais)]
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(reais[j % len(reais)]), "-vf",
             f"crop=iw/1.4:ih/1.4:(iw-iw/1.4)/2:(ih-ih/1.4)*{yy},scale={2 * W}:{2 * H}",
             "-frames:v", "1", str(c)])
        stills.append(c)
        j += 1
    n = min(quer, len(stills))
    primeira = 1.0
    duracoes = [primeira] + [(dur - primeira) / (n - 1)] * (n - 1) if n > 1 else [dur]
    lista = tmp / "blista.txt"
    linhas, acum, usados = [], 0.0, 0
    for i in range(n):
        acum += duracoes[i]
        q = round(acum * 30) - usados  # soma em quadros inteiros: não acumula atraso
        usados += q
        c = tmp / f"bclipe{i}.mp4"
        clipe_foto(stills[i], q / 30, c)
        linhas.append(f"file '{c}'")
    lista.write_text("\n".join(linhas), encoding="utf-8")
    base = tmp / "bbase.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lista),
         "-c", "copy", str(base)])

    filtros, atual, k = [], "0:v", 0

    def escreve(partes, tam, y0, estilo, ini, fim):
        nonlocal atual, k
        for m, parte in enumerate(partes):
            tf = tmp / f"btxt_{k}.txt"
            tf.write_text(parte, encoding="utf-8")
            filtros.append(f"[{atual}]drawtext=fontfile={FONTE_B}:textfile={tf}:fontsize={tam}:{estilo}:"
                           f"x=(w-text_w)/2:y={y0 + m * int(tam * 1.45)}:y_align=font:"
                           f"enable='gte(t,{ini:.2f})*lt(t,{fim:.2f})'[b{k}]")
            atual = f"b{k}"
            k += 1

    amarelo = "fontcolor=black:box=1:boxcolor=0xFFE14D:boxborderw=16"
    contorno = "fontcolor={}:borderw=9:bordercolor=black"
    fim_gancho = min(2.8, dur * 0.25)
    # no alto, por cima do fundo desfocado: não pode tampar o produto no primeiro segundo
    partes = textwrap.wrap(gancho.strip().rstrip("."), 22)
    escreve(partes, 74, 150 if len(partes) > 2 else 200, amarelo, 0, fim_gancho)
    blocos = blocos_legenda(fala, voz, [x for x in sil if x[1] < voz])
    certos = sincronizar(blocos, palavras_ouvidas(audio), voz)
    log("  legenda:", "sincronizada pela voz" if certos else "tempo estimado")
    for m, (b, ini, fim) in enumerate(certos or blocos):
        if fim <= fim_gancho:
            continue  # o gancho já está escrito no alto
        cor = "0xFFE14D" if m % 2 else "white"
        ult = min(fim, dur)
        escreve(textwrap.wrap(b, 18), 96, 1340, contorno.format(cor), max(ini, fim_gancho), ult)
    escreve([CTA_TELA], 70, 260, amarelo, max(fim_gancho, dur - 2.6), dur + 1)
    filtros[-1] = filtros[-1].rsplit("[", 1)[0] + "[vout]"

    a = "aformat=sample_rates=44100:channel_layouts=stereo"
    au = [f"[1:a]{a},apad=pad_dur=1.2,asplit=2[voz][sc]",
          f"[2:a]{a},volume=0.16[mus]",
          "[mus][sc]sidechaincompress=threshold=0.04:ratio=10:attack=15:release=350[musd]",
          f"[3:a]{a}[wd0]",
          "[voz][musd][wd0]amix=inputs=3:normalize=0:duration=longest,alimiter=limit=0.95[aout]"]
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(base), "-i", str(audio),
         "-stream_loop", "-1", "-i", str(SONS / "trilha.m4a"), "-i", str(SONS / "whoosh.wav"),
         "-filter_complex", ";".join(filtros + au), "-map", "[vout]", "-map", "[aout]",
         "-t", f"{dur:.2f}", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(destino)])



def quadro(video, t, destino):
    run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v",
         "1", "-vf", "scale=540:-2", str(destino)])
    return destino


# ---------------- Qualidade ----------------
# promessa de saúde ou estética que a conta não pode fazer
SAUDE = re.compile(r"\b(caspa|queda de cabelo|antiqueda|anti-queda|crescimento|circula[çc][ãa]o|celulite|emagrec\w*|"
                   r"cura\w*|dor de cabe[çc]a|enxaqueca|rugas?|acne)\b", re.I)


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
    if not 8 <= d <= 34:
        probs.append(f"duração {d:.1f}s fora de 8 a 30s")
    saude = SAUDE.search(narracao(sec) + " " + " ".join(sec.get("_tela") or []))
    if saude:
        probs.append(f"promessa de saúde ou estética: {saude.group(0)}")
    if volume_medio(audio) < -45:
        probs.append("áudio quase mudo")
    if not sec.get("FECHAMENTO"):
        probs.append("sem fechamento/CTA")
    return probs


def revisar_ia(titulo, sec, texto, frames, formato="A"):
    """Agente de Qualidade: o Gemini lê a régua e olha quadros do vídeo."""
    if not _chaves() and not os.getenv("OPENROUTER_API_KEY"):
        return None
    roteiro = {k: v for k, v in sec.items() if not k.startswith("_")}
    pedido = (
        "Você é o agente de Qualidade de uma conta de vídeos de achadinhos. Siga a régua abaixo "
        "à risca e seja exigente: na dúvida, desconte. As imagens são quadros do vídeo: o "
        "primeiro em 0,3s, o segundo em 2,3s, o terceiro na metade" +
        (" e o quarto no fim" if formato == "B" else "") +
        ". O pedido pra seguir a página está na narração: não diga que falta se ele estiver lá. "
        "A foto troca a cada 2 a 3 "
        "segundos, então o primeiro quadro ainda ser a primeira foto no começo é normal; só reclame "
        "de foto repetida se a mesma foto aparecer em quadros que deveriam ser fotos diferentes.\n\n"
        f"RÉGUA:\n{REGUA.read_text(encoding='utf-8')}\n\n"
        f"PRODUTO: {titulo}\nNARRAÇÃO FALADA: {texto}\n"
        + (f"TEXTO NA TELA: {sec.get('_tela')}\n" if formato == "A" else
           "TEXTO NA TELA: gancho no alto, depois legenda da fala em blocos curtos e, no fim, "
           f"'{CTA_TELA}'. Bloco curto da fala (até 3 palavras) é o formato, não é texto cortado.\n") +
        f"ROTEIRO: {json.dumps(roteiro, ensure_ascii=False)}\n\n"
        "Responda só com JSON neste formato: {\"nota\": número de 0 a 10, "
        "\"produto_visivel_no_inicio\": true ou false, \"eliminatorios\": [itens violados, vazia "
        "se nenhum], \"problemas\": [até 3 frases curtas], \"gancho_tipo\": \"problema|resultado|"
        "preço|contraintuitivo|outro\", \"gancho_melhor\": \"sugestão de gancho de até 10 "
        "palavras, português do dia a dia, com você\"}")
    partes = [{"text": pedido}] + [
        {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(f.read_bytes()).decode()}}
        for f in frames]
    for _volta, model in ((v, m) for v in range(3) for m in QA_MODELS):
        if cota_acabou(GEMINI.format(model)):
            continue
        if _volta:
            time.sleep(20 * _volta) if model == QA_MODELS[0] else None
        r = gemini_post(GEMINI.format(model), timeout=120,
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
    res = openrouter_json(pedido, frames)
    if isinstance(res, list) and res:
        res = res[0]
    if isinstance(res, dict) and "nota" in res:
        res["modelo"] = "openrouter"
        return res
    return None


# ---------------- Publicação ----------------
SHARD = int(os.getenv("SHARD", "0"))
NSHARDS = int(os.getenv("NSHARDS", "1"))  # 3 = tres trabalhadores em paralelo (voz+editor+qualidade)


def publicar(arquivos):
    if os.getenv("FAKE_PUBLISH"):
        return lambda nome: f"https://exemplo/{nome}"
    repo = os.environ["GITHUB_REPOSITORY"]
    tag = "videos-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S") + (
        f"-t{SHARD}" if NSHARDS > 1 else "")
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
    if "segue" not in sec.get("FECHAMENTO", "").lower():  # roteiros antigos não pediam pra seguir
        sec["FECHAMENTO"] = FECHO_PADRAO
    texto = narracao(sec)
    if not texto:
        raise Reprovar("roteiro sem GANCHO/PROVA/FECHAMENTO pra narrar")
    fotos = [Path(f) for f in p.get("_fotos_locais", [])] or fotos_do_pedido(p, tmp)
    if not fotos:
        raise Reprovar("sem foto do produto (preencher 'Imagem do produto' e voltar pra 'Gerando voz')")
    if not fake_tts:
        fotos = triagem_fotos(fotos, titulo, tmp)

    base = slug(titulo)
    wav, audio, video = tmp / f"{base}.wav", OUT / f"{base}.m4a", OUT / f"{base}.mp4"
    if fake_tts:
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
             "sine=frequency=220:duration=14", str(wav)])
    elif p.get("audio_pronto"):  # refazer só a edição: usa a voz que já existe e não gasta cota
        try:
            m4a = tmp / "voz_pronta.m4a"
            m4a.write_bytes(requests.get(p["audio_pronto"], timeout=60).content)
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(m4a), "-ar", "24000", "-ac", "1", str(wav)])
            limpar_voz(wav, texto)
        except (RuntimeError, subprocess.CalledProcessError, requests.RequestException) as e:
            log("  voz pronta não serve, gravando outra:", str(e)[:120])
            tts_melhor(texto, wav)
    else:
        tts_melhor(texto, wav)
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "aac", "-b:a", "160k",
         str(audio)])
    garantir_palavra_chave(titulo, sec)
    formato = p.get("formato") or formato_do(p.get("id") or titulo)
    if formato == "B":
        try:
            montar_video_b(sec.get("GANCHO") or titulo, texto, wav, fotos, video, tmp)
        except subprocess.CalledProcessError as e:  # formato novo quebrou: sai no antigo, não perde o vídeo
            log("  formato B falhou, usando o A:", e)
            formato = "A"
    if formato == "A":
        montar_video(titulo, sec["_tela"], wav, fotos, video, tmp)

    probs = checar_regras(sec, video, wav)
    d = duracao(video)
    frames = [quadro(video, t, tmp / f"q{i}.jpg") for i, t in enumerate((0.3, min(2.3, d * 0.3), d / 2))]
    if formato == "B":  # mostra o fim, onde aparece o pedido pra seguir
        frames.append(quadro(video, d - 1.2, tmp / "q3.jpg"))
    ia = None if fake_tts else revisar_ia(titulo, sec, texto, frames, formato)
    r = {"etapa": "Revisão Felipe", "fotos": len(fotos), "formato": formato}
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
        if ia.get("gancho_melhor"):
            r["_gancho_melhor"] = ia["gancho_melhor"].strip()
    else:
        r["obs"] = "Revisão por IA indisponível nesta rodada (só regras automáticas)."
    if probs:
        r["etapa"] = "Reprovado"
        r["motivo"] = "Qualidade: " + "; ".join(probs)
    log(f"  qualidade: {r['etapa']} nota={r.get('nota')} {r.get('motivo', '')} {r['obs']}")
    return audio, video, r


def trocar_gancho(roteiro, gancho):
    """Põe o gancho sugerido pela Qualidade no roteiro (fala e primeira linha da tela)."""
    gancho = gancho.strip().rstrip(".")
    novo = re.sub(r"(GANCHO:\s*)(.+)", lambda m: m.group(1) + gancho, roteiro, count=1)
    return re.sub(r"(TEXTO NA TELA:\s*\n?\s*-\s*)(.+)", lambda m: m.group(1) + gancho, novo, count=1)


def processar_com_retry(p, tmp):
    """Reprovou por nota e a IA sugeriu um gancho melhor: refaz uma vez com ele e fica com o melhor."""
    audio, video, r = processar(p, tmp)
    gm = r.pop("_gancho_melhor", None)
    if (r["etapa"] != "Reprovado" or not gm or p.get("audio_pronto") or len(gm.split()) > 12
            or re.match(r"(olha|veja|repara|gente|oi)\b", gm, re.I)):
        return audio, video, r
    mot = (r.get("motivo") or "").lower()
    if "eliminatório" in mot and "foto" in mot:
        return audio, video, r  # problema de foto não se resolve trocando o gancho
    log("  refazendo com o gancho sugerido:", gm)
    p2 = dict(p, roteiro=trocar_gancho(p.get("roteiro", ""), gm))
    tmp2 = tmp / "retry"
    tmp2.mkdir()
    try:
        a2, v2, r2 = processar(p2, tmp2)
    except Exception as e:
        log("  retry falhou:", e)
        return audio, video, r
    r2.pop("_gancho_melhor", None)
    r2["gancho_usado"] = gm
    if r2["etapa"] != "Reprovado" or (r2.get("nota") or 0) > (r.get("nota") or 0):
        return a2, v2, r2
    return audio, video, r


def usa_parte(nshards, em_actions=None):
    """No GitHub Actions todo trabalhador (mesmo se for só 1) grava fila/parte-N.json, que o job
    'juntar' recolhe. Antes, com 1 só trabalhador o resultado ia pra fila/resultados.json dentro do
    runner e se perdia (o vídeo ficava preso em 'Editando')."""
    if em_actions is None:
        em_actions = os.getenv("GITHUB_ACTIONS") == "true"
    return nshards > 1 or em_actions


def rodar_fila():
    fila = Path("fila")
    pedidos = json.loads((fila / "pedidos.json").read_text(encoding="utf-8"))
    res_arq = fila / "resultados.json"
    resultados = json.loads(res_arq.read_text(encoding="utf-8")) if res_arq.exists() else {}
    novos = [p for p in pedidos if p["id"] not in resultados][:MAX_VIDEOS]
    em_partes = usa_parte(NSHARDS)
    if NSHARDS > 1:
        novos = novos[SHARD::NSHARDS]
    if em_partes:
        resultados = {}  # cada trabalhador devolve só os seus; o job final junta tudo
    log(f"trabalhador {SHARD + 1}/{NSHARDS}: {len(novos)} pedido(s)")
    feitos = []
    inicio = time.monotonic()
    limite = float(os.getenv("TEMPO_MAX_MIN", "30")) * 60  # o job morre em 45 min: para antes e entrega
    with tempfile.TemporaryDirectory() as t:
        for p in novos:
            if time.monotonic() - inicio > limite:
                log(f"tempo acabando: {len(novos) - novos.index(p)} pedido(s) ficam pra próxima rodada")
                break
            log(f"- {p.get('titulo')}")
            tmp = Path(t) / p["id"]
            tmp.mkdir()
            try:
                feito = (p, *processar_com_retry(p, tmp))
                if "indisponível" in (feito[3].get("obs") or ""):
                    # sem nota da IA o vídeo não pode ser auto-aprovado: não entrega, deixa o pedido
                    # na fila e para; a próxima rodada (relógio da esteira) faz quando a cota voltar
                    log("  Qualidade por IA sem cota: pedido volta pra fila, rodada encerrada")
                    break
                feitos.append(feito)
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
    if em_partes:
        res_arq = fila / f"parte-{SHARD}.json"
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
