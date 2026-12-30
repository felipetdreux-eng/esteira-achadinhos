#!/usr/bin/env python3
"""Fábrica de vídeos 3D: um comando por etapa. Leia video3d/RECEITA.md antes.

  fabrica.py proximo "<quem>"            reserva o próximo produto livre e baixa as fotos
  fabrica.py voz <slug> "<texto>"        gera a voz no GitHub e mostra o tempo de cada palavra
  fabrica.py testa <slug> 0,15,30,...    renderiza quadros de teste aqui e junta numa grade
  fabrica.py render <slug>               render final no GitHub (espera a vez), baixa e confere os quadros
  fabrica.py monta <slug> 0,15,30,...    junta voz, legenda e som; faz a grade pra conferir
  fabrica.py entrega <slug> "<gancho>"   põe na fila de postagem no próximo horário livre
  fabrica.py solta <slug> "<motivo>"     desiste do produto
  fabrica.py fila                        mostra a fila"""
import datetime as dt
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
V3 = RAIZ / "video3d"
TMP = Path("/tmp/fab")
REPO = "repos/felipetdreux-eng/esteira-achadinhos"
BRT = dt.timezone(dt.timedelta(hours=-3))
HORARIOS = [(0, 0), (9, 0), (12, 0), (15, 0), (18, 0), (20, 0)]  # 6 por dia; todos existem em config/postagem.json


def sh(*c, ok=False, **k):
    r = subprocess.run([str(x) for x in c], cwd=k.pop("cwd", RAIZ), capture_output=True, text=True, **k)
    if r.returncode and not ok:
        raise SystemExit(f"falhou: {' '.join(map(str, c))[:200]}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return r.stdout.strip()


def api(caminho, *extra):
    for i in range(5):
        r = subprocess.run(["gh", "api", f"{REPO}/{caminho}", *extra], capture_output=True)
        if not r.returncode:
            return r.stdout
        time.sleep(5 * (i + 1))
    raise SystemExit("GitHub não respondeu: " + r.stderr.decode()[:300])


def ler(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def envia():
    """Envia o que já está em commit; se alguém enviou antes, encaixa por cima."""
    for i in range(6):
        if not subprocess.run(["git", "push", "-q"], cwd=RAIZ, capture_output=True).returncode:
            return True
        if subprocess.run(["git", "pull", "-q", "--rebase"], cwd=RAIZ, capture_output=True).returncode:
            subprocess.run(["git", "rebase", "--abort"], cwd=RAIZ, capture_output=True)
            return False
        time.sleep(2 + 2 * i)
    return False


def commita(msg):
    sh("git", "add", "-A")
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=RAIZ).returncode == 0:
        return False
    sh("git", "commit", "-qm", msg)
    return True


def salvar(muda, msg):
    """Guarda primeiro os arquivos do trabalho; depois a mudança nas filas, refeita do zero se outro agente enviou antes."""
    if commita(msg + " (arquivos)") and not envia():
        raise SystemExit("conflito nos teus arquivos: rode git pull --rebase e resolva")
    for i in range(8):
        sh("git", "pull", "-q", "--rebase")
        r = muda()
        if not commita(msg) or envia():
            return r
        sh("git", "fetch", "-q")
        sh("git", "reset", "-q", "--hard", "origin/main")
        time.sleep(3 + 2 * i)
    raise SystemExit("não consegui enviar pro GitHub")


def produtos():
    return ler(V3 / "produtos.json")


def grava_produtos(ps):
    (V3 / "produtos.json").write_text(json.dumps(ps, ensure_ascii=False, indent=1), encoding="utf-8")


def acha(ps, slug):
    return next(p for p in ps if p["slug"] == slug)


def proximo(quem):
    agora = dt.datetime.now(BRT)

    def muda():
        ps, com = produtos(), ler(RAIZ / "fila/comissao.json")
        for p in ps:
            velho = p["status"] == "fazendo" and agora - dt.datetime.fromisoformat(p["em"]) > dt.timedelta(hours=5)
            if (p["status"] == "livre" or velho) and (com.get(p["id"]) or {}).get("valor"):
                p.update(status="fazendo", quem=quem, em=agora.isoformat(timespec="minutes"))
                grava_produtos(ps)
                return p
        return None
    p = salvar(muda, f"Fábrica 3D: {quem} pegou um produto")
    if not p:
        print("SEM PRODUTO LIVRE")
        return
    ped = next(q for q in ler(RAIZ / "fila/pedidos.json") if q["id"] == p["id"])
    d = TMP / p["slug"]
    d.mkdir(parents=True, exist_ok=True)
    fs = []
    for i, u in enumerate([ped["imagem"]] + [x for x in ped.get("imagens_extras", "").split("\n") if x][:7]):
        f = d / f"foto{i}"
        try:
            f.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read())
            sh("ffmpeg", "-y", "-loglevel", "error", "-i", f, "-vf", "scale=460:560:force_original_aspect_ratio=decrease,pad=460:560", f"{f}.jpg")
            fs.append(f"{f}.jpg")
        except Exception as e:  # noqa: BLE001
            print("foto falhou", i, str(e)[:80])
    if fs:
        grade(fs, d / "fotos.jpg", 4, 460)
    print(json.dumps(p, ensure_ascii=False, indent=1))
    print("FORMATO:", p.get("formato", "normal"), "(ver a seção do formato na RECEITA.md)")
    print("LEGENDA:", p.get("legenda", "normal"), "(ver a seção Legenda na RECEITA.md)")
    print("roteiro antigo (só referência de fatos):\n" + ped["roteiro"][:700])
    print("link:", ped["link_produto"][:200], "\nfotos:", d / "fotos.jpg")


def grade(fs, saida, cols, larg):
    ent = sum([["-i", str(f)] for f in fs], [])
    n = len(fs)
    cols = min(cols, n)
    esc = ";".join(f"[{i}]scale={larg}:-2[s{i}]" for i in range(n))
    alt = "".join(f"[s{i}]" for i in range(n))
    lay = "|".join("{}_{}".format("+".join(["w0"] * (i % cols)) or "0", "+".join(["h0"] * (i // cols)) or "0") for i in range(n))
    fil = f"{esc};{alt}xstack=inputs={n}:layout={lay}:fill=black" if n > 1 else esc.replace("[s0]", "")
    sh("ffmpeg", "-y", "-loglevel", "error", *ent, "-filter_complex", fil, "-frames:v", "1", saida)
    print("grade:", saida)


def voz(slug, texto):
    if re.search(r"R\$|\breais\b|\bbarat", texto, re.I):
        raise SystemExit("sem preço na voz")

    def muda():
        v = ler(V3 / "vozes.json")
        v[slug] = texto
        (V3 / "vozes.json").write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
        for e in ("m4a", "json"):
            (V3 / "vozes" / f"{slug}.{e}").unlink(missing_ok=True)
    salvar(muda, f"Voz 3D: texto de {slug}")
    for _ in range(80):
        time.sleep(15)
        sh("git", "pull", "-q", "--rebase", "--autostash", ok=True)
        if (V3 / "vozes" / f"{slug}.json").exists():
            break
    else:
        raise SystemExit("a voz não saiu em 20 min: veja o workflow 'Voz 3D'")
    j = ler(V3 / "vozes" / f"{slug}.json")
    print("duração", j["dur"], "\n" + "\n".join(f"{a:7.2f} {b:7.2f}  {w}" for w, a, b in j["palavras"]))
    print("no vídeo, some 0,32 s em cada tempo (a voz entra 0,32 s depois).")


def testa(slug, quadros, escala="28", spp="10"):
    d = TMP / slug / "teste"
    sh("rm", "-rf", d)
    r = subprocess.run([sys.executable, "cena.py", "--frames", quadros, "--saida", str(d), "--escala", escala, "--spp", spp], cwd=V3 / slug, capture_output=True, text=True)
    fs = sorted(d.glob("*.png")) if d.exists() else []
    if len(fs) < len(quadros.split(",")):
        print("ERRO:", "\n".join(x for x in (r.stdout + r.stderr).splitlines() if re.search(r"Error|line \d+|File", x) and "CUEW" not in x)[-2500:])
    if fs:
        grade(fs, TMP / slug / "teste.jpg", 8, 300)


def ativos():
    r = json.loads(api("actions/workflows/render3d.yml/runs?per_page=20"))["workflow_runs"]
    return sorted((x["id"], x["status"]) for x in r if x["status"] != "completed")


def total(slug):
    return int(re.search(r"^TOTAL = .*?(\d+)$", (V3 / slug / "cena.py").read_text(), re.M)[1])


def render(slug, escala="75", spp="28"):
    """Uma renderização por vez na conta: duas juntas travam o Postador (limite de 20 máquinas)."""
    salvar(lambda: None, f"3D: {slug}")
    marca = TMP / slug / "run"
    if not marca.exists():
        t0 = time.time()
        while True:
            if time.time() - t0 > 3 * 3600:
                raise SystemExit("fila de render parada há 3 h")
            if ativos():
                time.sleep(45)
                continue
            time.sleep(hash(slug) % 20)
            if ativos():
                continue
            antes = json.loads(api("actions/workflows/render3d.yml/runs?per_page=1"))["workflow_runs"]
            api("actions/workflows/render3d.yml/dispatches", "-X", "POST", "-f", "ref=main", "-f", f"inputs[cena]={slug}", "-f", f"inputs[escala]={escala}", "-f", f"inputs[spp]={spp}")
            for _ in range(20):
                time.sleep(5)
                r = [x for x in json.loads(api("actions/workflows/render3d.yml/runs?per_page=5"))["workflow_runs"] if not antes or x["id"] > antes[0]["id"]]
                meus = [x for x in r if x.get("display_title") == f"Render {slug} {escala}"]
                if meus:
                    break
            else:
                raise SystemExit("o render não começou")
            meu = meus[0]["id"]
            if ativos()[0][0] < meu:  # alguém entrou antes: sai e espera a vez
                api(f"actions/runs/{meu}/cancel", "-X", "POST")
                time.sleep(60)
                continue
            marca.parent.mkdir(parents=True, exist_ok=True)
            marca.write_text(str(meu))
            break
    run = marca.read_text().strip()
    print("render", run, flush=True)
    espera(slug)


def espera(slug, limite=560):
    """Espera até ~9 min por chamada; se não acabou, avisa pra chamar de novo."""
    run, t0 = (TMP / slug / "run").read_text().strip(), time.time()
    while True:
        r = json.loads(api(f"actions/runs/{run}"))
        if r["status"] == "completed":
            break
        if time.time() - t0 > limite:
            print("AINDA RENDERIZANDO: rode de novo `fabrica.py espera", slug + "`")
            return
        time.sleep(20)
    if r["conclusion"] != "success":
        (TMP / slug / "run").unlink()
        raise SystemExit(f"render {run} terminou em {r['conclusion']}: veja o log e rode render de novo")
    d = TMP / slug / "final"
    sh("rm", "-rf", d)
    d.mkdir(parents=True)
    arts = json.loads(api(f"actions/runs/{run}/artifacts?per_page=50"))["artifacts"]
    for a in [x for x in arts if x["name"] == "final"] or arts:
        z = d / f"{a['name']}.zip"
        z.write_bytes(api(f"actions/artifacts/{a['id']}/zip"))
        sh("unzip", "-qo", z, "-d", d)
        z.unlink()
    (d / "l.txt").write_text("".join(f"file '{f.name}'\n" for f in sorted(d.glob("*.mp4"))))
    sh("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "l.txt", "-c", "copy", "tudo.mp4", cwd=d)
    n = int(sh("ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", d / "tudo.mp4").strip(","))
    print("quadros", n, "de", total(slug), "OK" if n == total(slug) else "FALTANDO: NÃO USE")


def monta(slug, quadros):
    d = TMP / slug
    for f in d.glob("ver*.jpg"):
        f.unlink()
    r = subprocess.run([sys.executable, str(V3 / slug / "montagem.py"), "final/tudo.mp4", str(V3 / "vozes" / f"{slug}.m4a"), f"{slug}.mp4", quadros], cwd=d, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr[-2500:])
    grade(sorted(d.glob("ver*.jpg")), d / "grade.jpg", 8, 300)
    print("vídeo:", d / f"{slug}.mp4")


def vaga(ap, postados):
    agora = dt.datetime.now(BRT)
    ocup = {a["a_partir"] for a in ap if a.get("a_partir") and a["id"] not in postados}
    for k in range(0, 30):
        dia = (agora + dt.timedelta(days=k)).date()
        for h, m in HORARIOS:
            t = dt.datetime(dia.year, dia.month, dia.day, h, m, tzinfo=BRT)
            if t > agora + dt.timedelta(minutes=12) and t.isoformat() not in ocup:
                return t.isoformat()
    raise SystemExit("sem vaga em 30 dias")


def entrega(slug, gancho):
    d, leg = TMP / slug, V3 / slug / "legenda.txt"
    if not leg.exists():
        raise SystemExit("falta video3d/<slug>/legenda.txt")
    t = leg.read_text(encoding="utf-8")
    if re.search(r"R\$|\breais\b|\bbarat", t, re.I) or "#publi" not in t or not ("@achadinhos.shein.do.dia" in t and "link de afiliado" in t.lower()):
        raise SystemExit("legenda precisa da linha 'Link do produto no perfil, é só tocar: @achadinhos.shein.do.dia (link de afiliado)', #publi e nenhum preço")
    dur = float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", d / f"{slug}.mp4"))
    if not 8 <= dur <= 40:
        raise SystemExit(f"duração {dur}")

    def muda():
        sh("cp", d / f"{slug}.mp4", V3 / "prontos" / f"{slug}-3d.mp4")
        sh("cp", V3 / "vozes" / f"{slug}.m4a", V3 / "prontos" / f"{slug}-3d.m4a")
        ps = produtos()
        p = acha(ps, slug)
        quando = vaga(ler(RAIZ / "fila/aprovados.json"), ler(RAIZ / "fila/postados.json"))
        print(sh(sys.executable, V3 / "enfileira.py", f"{slug}-3d", p["id"], leg, gancho, "--aprovado", "--em", quando))
        p.update(status="pronto", postar_em=quando)
        grava_produtos(ps)
        return quando
    q = salvar(muda, f"3D pronto e na fila: {slug}")
    print("sai em", q)


def solta(slug, motivo):
    def muda():
        ps = produtos()
        acha(ps, slug).update(status="descartado", motivo=motivo)
        grava_produtos(ps)
    salvar(muda, f"Fábrica 3D: descartado {slug}")


def fila():
    for p in produtos():
        print(f"{p['status']:10} {p['slug']:24} {p.get('quem', ''):18} {p.get('postar_em', '')}")
    print("renders ativos:", ativos())


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    dict(proximo=proximo, voz=voz, testa=testa, render=render, espera=espera, monta=monta, entrega=entrega, solta=solta, fila=fila)[a[0]](*a[1:])
