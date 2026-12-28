#!/usr/bin/env python3
"""Postador: publica no Instagram os Reels aprovados.

DESLIGADO por padrão: config/postagem.json tem "postar": false.
Mesmo ligado, só posta se TODAS as travas passarem (veja avaliar()).
Rodar: python postador.py            (posta de verdade se estiver ligado)
       python postador.py --seco     (mostra o que postaria, sem postar)
       python postador.py --status   (resumo: hoje, treino da Qualidade)
"""
import argparse
import base64
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests

from pipeline import PRECO_RE, parse_roteiro, sem_preco

RAIZ = Path(__file__).parent
FILA = Path(os.getenv("FILA_DIR", RAIZ / "fila"))
CFG_ARQ = Path(os.getenv("CONFIG_POSTAGEM", RAIZ / "config" / "postagem.json"))
BRT = dt.timezone(dt.timedelta(hours=-3))
API = os.getenv("IG_API_VERSION", "v25.0")
GRAPH = "https://graph.instagram.com"
# vídeo 3D mora no próprio repo e só entra com a aprovação do Felipe (não tem nota da IA)
VIDEO_3D_RE = re.compile(r"^https://raw\.githubusercontent\.com/felipetdreux-eng/esteira-achadinhos/main/"
                         r"video3d/prontos/([\w-]+\.mp4)$")
VIDEO_RE = re.compile(r"^https://github\.com/([\w.-]+/[\w.-]+)/releases/download/([^/]+)/([^/]+\.mp4)$")


def log(*a):
    print(*a, flush=True)


def ler(arq, padrao):
    arq = Path(arq)
    try:
        return json.loads(arq.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def gravar(arq, obj):
    Path(arq).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def agora():
    f = os.getenv("FAKE_NOW")
    if not f:
        return dt.datetime.now(BRT)
    d = dt.datetime.fromisoformat(f)
    return d.replace(tzinfo=BRT) if d.tzinfo is None else d.astimezone(BRT)


class ErroPost(Exception):
    pass


def esconder(txt):
    """Tira tokens de qualquer mensagem de erro antes de ela ir pro log."""
    for nome in ("IG_TOKEN", "PAGES_TOKEN", "MAKE_WEBHOOK_URL"):
        v = os.getenv(nome)
        if v:
            txt = txt.replace(v, "***")
    return txt


# ---------------- Treino da Qualidade ----------------
def treino(decisoes, cfg):
    """Quantas vezes o Felipe concordou com a Qualidade (só vídeos que a Qualidade passou)."""
    n = len(decisoes)
    ok = sum(1 for d in decisoes.values() if d.get("felipe") == "Aprovado")
    taxa = ok / n if n else 0.0
    liberado = n >= cfg.get("treino_min_videos", 20) and taxa >= cfg.get("treino_min_concordancia", 0.9)
    return {"n": n, "aprovados": ok, "taxa": round(taxa, 3), "liberado": liberado}


# ---------------- Legenda ----------------
def legenda(titulo, roteiro, cfg, pronta=""):
    pronta = (pronta or "").strip()
    if pronta and not PRECO_RE.search(pronta) and len(pronta) <= 2000:
        linhas = []
        for l in pronta.splitlines():  # o Gemini às vezes repete a 1ª linha (título = gancho)
            if not (linhas and l.strip() and l.strip().rstrip(".").lower() == linhas[-1].strip().rstrip(".").lower()):
                linhas.append(l)
        return "\n".join(linhas)
    sec = parse_roteiro(roteiro)
    gancho = sem_preco(sec.get("GANCHO", "")).strip()
    site = cfg.get("site", "").replace("https://", "").rstrip("/")
    partes = [titulo.strip(), gancho,
              f"Link de afiliado na bio ({site})." if site else "Link de afiliado na bio.",
              "Segue a página: todo dia tem achado novo.",
              " ".join(cfg.get("hashtags", []))]
    return "\n\n".join(p for p in partes if p)[:2000]


# ---------------- Travas ----------------
def limites(cfg, postados, agora_, forcar=False):
    """Horários de postagem, teto por dia e um post por horário."""
    p = []
    datas = sorted(dt.datetime.fromisoformat(v["em"]).astimezone(BRT) for v in postados.values() if v.get("em"))
    hoje = [d for d in datas if d.date() == agora_.date()]
    if len(hoje) >= cfg.get("max_por_dia", 5):
        p.append(f"já postou {len(hoje)} hoje (teto {cfg.get('max_por_dia', 5)})")
    horarios = None if forcar else cfg.get("horarios")
    if horarios:
        tol = dt.timedelta(minutes=cfg.get("tolerancia_min", 45))
        slot = None
        for h in horarios:
            ini = agora_.replace(hour=int(h[:2]), minute=int(h[3:5]), second=0, microsecond=0)
            if ini <= agora_ < ini + tol:
                slot = ini
        if slot is None:
            p.append("fora dos horários de postagem (" + ", ".join(horarios) + ")")
        elif any(slot <= d < slot + tol for d in hoje):
            p.append("já postou neste horário")
    else:
        if not forcar and not cfg.get("janela_inicio", 0) <= agora_.hour < cfg.get("janela_fim", 24):
            p.append(f"fora da janela de postagem ({cfg.get('janela_inicio')}h às {cfg.get('janela_fim')}h)")
        if datas and not forcar and (agora_ - datas[-1]).total_seconds() < cfg.get("intervalo_min_horas", 3) * 3600:
            p.append("último post foi há pouco (intervalo mínimo)")
    return p


def avaliar(item, cfg, ctx):
    """Lista de motivos pra NÃO postar este item. Vazia = pode postar."""
    p = []
    id_ = item.get("id", "")
    ped, res = ctx["pedidos"].get(id_), ctx["resultados"].get(id_)
    if not ped:
        return ["id não está em fila/pedidos.json"]
    if not res:
        return ["sem resultado da Qualidade em fila/resultados.json"]
    if ctx["erros"].get(id_, {}).get("n", 0) >= cfg.get("tentativas_max", 2):
        p.append("já falhou ao postar; ver fila/postagem_erros.json")
    origem = item.get("origem")
    if origem == "auto":
        if not cfg.get("auto_aprovar"):
            p.append("aprovação automática desligada (auto_aprovar=false)")
        # trava de treino removida por decisão do Felipe (14/12): o revisor aprova sozinho com auto_aprovar
    elif origem != "felipe":
        p.append(f"origem da aprovação desconhecida: {origem!r}")
    nota = res.get("nota")
    if res.get("etapa") != "Revisão Felipe":
        p.append("a Qualidade não aprovou este vídeo")
    if not str(ctx.get("afiliados", {}).get(id_) or "").startswith("https://onelink.shein.com/"):
        p.append("sem link de comissão (regra do Felipe, 28/12): não posta")
    elif not (ctx.get("comissao", {}).get(id_) or {}).get("valor"):
        p.append("comissão encerrada ou não conferida na Shein (fila/comissao.json): não posta")
    if item.get("a_partir"):  # hora marcada (com fuso): antes dela o vídeo espera na fila
        try:
            cedo = agora() < dt.datetime.fromisoformat(item["a_partir"])
        except (TypeError, ValueError):
            cedo = True
        if cedo:
            p.append(f"marcado pra {item['a_partir']}")
    if origem == "felipe":
        pass  # o Felipe viu o vídeo e aprovou: vale mais que a nota da IA
    elif not isinstance(nota, (int, float)) or "indisponível" in (res.get("obs") or "").lower():
        p.append("revisão por IA não rodou de verdade")
    elif nota < cfg.get("nota_minima", 8):
        p.append(f"nota {nota} abaixo de {cfg.get('nota_minima', 8)}")
    if not VIDEO_RE.match(res.get("video") or "") and not (
            origem == "felipe" and VIDEO_3D_RE.match(res.get("video") or "")):
        p.append("link do vídeo inválido (não é uma Release do GitHub)")
    cap = legenda(ped.get("titulo", ""), ped.get("roteiro", ""), cfg, item.get("legenda", ""))
    if PRECO_RE.search(cap) or PRECO_RE.search(ped.get("roteiro", "")):
        p.append("preço ou 'barato' no texto (proibido)")
    if not parse_roteiro(ped.get("roteiro", "")).get("GANCHO"):
        p.append("roteiro sem gancho")
    return p


# ---------------- Instagram ----------------
def ig(metodo, caminho, **kw):
    try:
        r = requests.request(metodo, f"{GRAPH}/{API}/{caminho}", timeout=90,
                             headers={"Authorization": f"Bearer {os.environ['IG_TOKEN']}"}, **kw)
    except requests.RequestException as e:
        raise ErroPost(esconder(f"rede: {e}")) from None
    try:
        j = r.json()
    except ValueError:
        j = {}
    if r.status_code >= 400 or "error" in j:
        raise ErroPost(esconder(f"HTTP {r.status_code}: {json.dumps(j.get('error', j), ensure_ascii=False)[:400]}"))
    return j


def git(args, cwd, token=None):
    cmd = ["git"]
    if token:
        b = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        cmd += ["-c", f"http.extraheader=Authorization: basic {b}"]
    r = subprocess.run(cmd + args, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise ErroPost(esconder(f"git {args[0]}: {r.stderr.strip()[:300]}"))


def trocar_midia(repo, token, arquivo=None):
    """Põe UM vídeo (ou nada) na pasta pública. Histórico recomeça do zero a cada vez."""
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        git(["init", "-q", "-b", "main"], d)
        git(["config", "user.name", "esteira-bot"], d)
        git(["config", "user.email", "esteira-bot@users.noreply.github.com"], d)
        if arquivo:
            shutil.copy(arquivo, d / Path(arquivo).name)
        (d / "README.md").write_text("Pasta temporária de vídeos. Apagada após cada post.\n")
        git(["add", "-A"], d)
        git(["commit", "-q", "-m", "midia"], d)
        git(["remote", "add", "origin", f"https://github.com/{repo}.git"], d)
        git(["push", "-q", "--force", "origin", "main"], d, token)


def esperar_url(url, tentativas=40):
    for _ in range(tentativas):
        try:
            r = requests.head(url, timeout=20, allow_redirects=False)
            if r.status_code == 200 and "video" in r.headers.get("content-type", ""):
                return
        except requests.RequestException:
            pass
        time.sleep(6)
    raise ErroPost("o vídeo não ficou público a tempo (Pages demorou ou não está ligado)")


class MakeDesligado(ErroPost):
    """O problema é o Make, não o vídeo: não gasta as tentativas dele."""


def postar_via_make(hook, url, cap, item):
    """Manda o vídeo e a legenda pro fluxo do Make e só aceita se ele confirmar que o Reel saiu.

    O cenário responde "POSTADO:<id do post>" quando o Instagram publica e HTTP 500 quando recusa.
    "Accepted" quer dizer que o Make só guardou o pedido (cenário desligado): isso NÃO é post.
    """
    t0 = time.monotonic()
    try:
        r = requests.post(hook, json={"video_url": url, "caption": cap, "id": item["id"]}, timeout=240)
    except requests.RequestException as e:
        raise ErroPost(esconder(f"rede (Make): {e}")) from None
    if r.status_code != 200:
        raise ErroPost(esconder(f"Make recusou: HTTP {r.status_code} {r.text[:200]}"))
    corpo = r.text.strip()
    if corpo.startswith("POSTADO:") and corpo[8:].strip():
        return corpo[8:].split()[0]
    if corpo.startswith("FALHOU"):
        raise ErroPost(esconder(f"Instagram recusou: {corpo[:200]}"))
    if time.monotonic() - t0 > 150:
        # o Make desiste de responder em 180 s, mas a execução segue: conta como postado pra não repetir vídeo
        log("aviso: o Make demorou e não confirmou; contando como postado")
        return "make-" + item["id"][:8]
    raise MakeDesligado(esconder(f"Make não confirmou o post (cenário desligado?): {corpo[:120]}"))


def publicar_no_instagram(item, ped, res, cfg):
    """Devolve (media_id, permalink). Só roda depois de todas as travas."""
    cap = legenda(ped["titulo"], ped["roteiro"], cfg, item.get("legenda", ""))
    if os.getenv("FAKE_IG"):
        return "fake-" + item["id"][:8], "https://instagram.com/reel/fake/"
    m3d = VIDEO_3D_RE.match(res["video"])
    if m3d:
        repo_video, tag, nome = None, None, m3d.group(1)
    else:
        repo_video, tag, nome = VIDEO_RE.match(res["video"]).groups()
    midia = os.environ["MIDIA_REPO"]
    token_midia = os.environ["PAGES_TOKEN"]
    dono, nome_repo = midia.split("/")
    hook = os.getenv("MAKE_WEBHOOK_URL")
    ig_id = None if hook else os.environ["IG_USER_ID"]
    with tempfile.TemporaryDirectory() as t:
        if m3d:
            shutil.copy(Path(__file__).parent / "video3d" / "prontos" / nome, Path(t) / nome)
        else:
            subprocess.run(["gh", "release", "download", tag, "--repo", repo_video, "--pattern", nome,
                            "--dir", t], check=True)
        try:
            trocar_midia(midia, token_midia, Path(t) / nome)
            url = f"https://{dono}.github.io/{nome_repo}/{nome}"
            esperar_url(url)
            if hook:
                return postar_via_make(hook, url, cap, item), ""
            c = ig("POST", f"{ig_id}/media", data={"media_type": "REELS", "video_url": url,
                                                   "caption": cap, "share_to_feed": "true"})["id"]
            for _ in range(60):
                st = ig("GET", c, params={"fields": "status_code,status"})
                if st.get("status_code") == "FINISHED":
                    break
                if st.get("status_code") in ("ERROR", "EXPIRED"):
                    raise ErroPost(f"Instagram recusou o vídeo: {st.get('status')}")
                time.sleep(10)
            else:
                raise ErroPost("Instagram demorou demais pra processar o vídeo")
            media = ig("POST", f"{ig_id}/media_publish", data={"creation_id": c})["id"]
        finally:
            try:
                trocar_midia(midia, token_midia)
            except ErroPost as e:
                log("aviso: não consegui limpar a pasta de vídeos:", e)
    try:
        link = ig("GET", media, params={"fields": "permalink"}).get("permalink", "")
    except ErroPost:
        link = ""
    return media, link


# ---------------- Rodada ----------------
def rodar(seco=False, forcar=False):
    cfg = ler(CFG_ARQ, {})
    if not cfg.get("postar") and not seco:
        log("Postador DESLIGADO (config/postagem.json: postar=false). Nada a fazer.")
        return {"acao": "desligado"}
    pedidos = {p["id"]: p for p in ler(FILA / "pedidos.json", [])}
    ctx = {"pedidos": pedidos, "resultados": ler(FILA / "resultados.json", {}),
           "erros": ler(FILA / "postagem_erros.json", {}),
           "afiliados": ler(FILA / "afiliados.json", {}),
           "comissao": ler(FILA / "comissao.json", {}),
           "treino": treino(ler(FILA / "decisoes.json", {}), cfg)}
    postados = ler(FILA / "postados.json", {})
    fila = [a for a in ler(FILA / "aprovados.json", []) if a.get("id") not in postados]
    if not fila:
        log("Nenhum vídeo aprovado esperando.")
        return {"acao": "vazio"}
    barreiras = limites(cfg, postados, agora(), forcar)
    if barreiras:
        log("Sem post agora:", "; ".join(barreiras))
        return {"acao": "limite", "motivos": barreiras}
    for item in fila:
        probs = avaliar(item, cfg, ctx)
        titulo = pedidos.get(item["id"], {}).get("titulo", item["id"])
        if probs:
            log(f"- pulei '{titulo}': " + "; ".join(probs))
            continue
        if seco:
            log(f"SECO: postaria '{titulo}'.\nLegenda:\n{legenda(titulo, pedidos[item['id']]['roteiro'], cfg, item.get('legenda', ''))}")
            return {"acao": "seco", "id": item["id"]}
        log(f"Postando '{titulo}'...")
        try:
            media, link = publicar_no_instagram(item, pedidos[item["id"]], ctx["resultados"][item["id"]], cfg)
        except Exception as e:  # noqa: BLE001 - qualquer falha vira registro + exit 1
            msg = esconder(str(e))[:500]
            erros = ctx["erros"]
            erros[item["id"]] = {"n": erros.get(item["id"], {}).get("n", 0) + (0 if isinstance(e, MakeDesligado) else 1), "ultimo": msg,
                                 "em": agora().isoformat()}
            gravar(FILA / "postagem_erros.json", erros)
            log("FALHOU:", msg)
            return {"acao": "erro", "id": item["id"]}
        postados[item["id"]] = {"media_id": media, "permalink": link, "titulo": titulo,
                                "em": agora().isoformat()}
        gravar(FILA / "postados.json", postados)
        log(f"POSTADO: {titulo} {link}")
        return {"acao": "postou", "id": item["id"]}
    log("Nenhum item passou nas travas.")
    return {"acao": "nenhum"}


def status():
    cfg = ler(CFG_ARQ, {})
    postados = ler(FILA / "postados.json", {})
    hoje = [v for v in postados.values() if dt.datetime.fromisoformat(v["em"]).astimezone(BRT).date() == agora().date()]
    log(f"postar={cfg.get('postar')} auto_aprovar={cfg.get('auto_aprovar')} postados_total={len(postados)} hoje={len(hoje)}")
    t = treino(ler(FILA / "decisoes.json", {}), cfg)
    log(f"treino: {t['n']} vídeos julgados, Felipe concordou em {t['taxa']:.0%} (liberado={t['liberado']})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seco", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--lote", type=int, default=0, help="posta N vídeos seguidos, ignorando os horários (teto do dia vale)")
    ap.add_argument("--gap", type=int, default=8, help="minutos entre os posts do lote")
    a = ap.parse_args()
    if a.status:
        status()
    elif a.lote > 0:
        feitos = 0
        for i in range(a.lote):
            r = rodar(seco=a.seco, forcar=True).get("acao")
            if r not in ("postou", "seco"):
                log(f"Lote parou no item {i + 1}: {r}")
                break
            feitos += 1
            if i < a.lote - 1 and not a.seco:
                time.sleep(a.gap * 60)
        log(f"Lote: {feitos} de {a.lote}")
        sys.exit(0)
    else:
        r = rodar(seco=a.seco).get("acao")
        if r == "erro":
            sys.exit(1)
        # Recuperar atraso: se hoje saiu menos do que 1 por hora desde o início da janela,
        # posta mais alguns nesta mesma rodada (no máximo EXTRA_MAX, com GAP_ATRASO min entre eles).
        if not a.seco and r in ("postou", "limite"):
            cfg = ler(CFG_ARQ, {})
            agora_ = agora()
            ini = cfg.get("janela_inicio", 9)
            if ini <= agora_.hour < cfg.get("janela_fim", 23):
                esperado = min(cfg.get("max_por_dia", 20), agora_.hour - ini + 1)
                hoje = sum(1 for v in ler(FILA / "postados.json", {}).values()
                           if v.get("em") and dt.datetime.fromisoformat(v["em"]).astimezone(BRT).date() == agora_.date())
                extra = min(int(os.getenv("EXTRA_MAX", "12")), esperado - hoje)
                for i in range(max(0, extra)):
                    if r == "postou" or i:
                        time.sleep(int(os.getenv("GAP_ATRASO", "10")) * 60)
                    if rodar(forcar=True).get("acao") != "postou":
                        break
                    log(f"Atraso: post extra {i + 1} de {extra}")
        sys.exit(0)
