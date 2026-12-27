"""Junta o render 3D com voz, legenda, rótulos e efeitos. Uso: montagem.py base.mp4 voz.m4a saida.mp4"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
W, H, FPS, SR = 1080, 1920, 30, 44100
base, voz, saida = sys.argv[1:4]
FONTE = str(RAIZ / "fontes" / "Poppins-Bold.ttf")
AMARELO, BRANCO, PRETO = (255, 225, 77), (255, 255, 255), (12, 20, 24)
CORTE_VOZ, ENTRA_VOZ = 2.58, 1.16  # tira a promessa de durabilidade do começo da fala
D = ENTRA_VOZ - CORTE_VOZ

LEG = [("É um kit", 2.66, 3.28, 0), ("com 3 potes", 3.30, 4.34, 1), ("de geladeira", 4.34, 4.96, 0),
       ("que possuem", 4.96, 5.36, 0), ("cesto interno", 5.36, 6.12, 0), ("escorredor", 6.12, 6.75, 1),
       ("Você consegue", 6.98, 7.48, 0), ("lavar", 7.48, 8.05, 1), ("tampar", 8.20, 8.68, 1),
       ("e guardar", 8.68, 9.28, 1), ("a sua salada", 9.28, 9.82, 0), ("usando o mesmo", 9.82, 10.38, 0),
       ("recipiente", 10.38, 11.05, 0), ("O link tá na bio", 11.28, 12.05, 1), ("Segue a página", 12.30, 12.94, 1),
       ("que tem mais achado", 12.94, 13.80, 0), ("assim todo dia", 13.80, 14.75, 0)]


def texto(t, tam, cor, contorno=0, caixa=None, pad=(30, 14), raio=26):
    f = ImageFont.truetype(FONTE, tam)
    x0, y0, x1, y1 = f.getbbox(t, stroke_width=contorno)
    asc, desc = f.getmetrics()
    w, h = x1 - x0, asc + desc
    im = Image.new("RGBA", (w + 2 * pad[0] + 12, h + 2 * pad[1] + 12))
    d = ImageDraw.Draw(im)
    if caixa:
        d.rounded_rectangle((6, 6, im.width - 6, im.height - 6), raio, fill=caixa)
    d.text((pad[0] + 6 - x0, pad[1] + 6), t, font=f, fill=cor, stroke_width=contorno, stroke_fill=PRETO)
    return im


def cola(q, im, cx, cy, esc=1.0, alfa=1.0):
    if esc <= .02 or alfa <= .01:
        return
    if abs(esc - 1) > 1e-3:
        im = im.resize((max(1, round(im.width * esc)), max(1, round(im.height * esc))), Image.LANCZOS)
    if alfa < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alfa)))
    q.alpha_composite(im, (round(cx - im.width / 2), round(cy - im.height / 2))) if (
        cx - im.width / 2 >= 0 and cy - im.height / 2 >= 0) else q.paste(im, (round(cx - im.width / 2), round(cy - im.height / 2)), im)


def pula(x):
    """0→1 com passadinha, em ~0,2 s."""
    x = max(0, x / .2)
    return 1 if x > 1.6 else 1 + 2.2 * (min(x, 1) - 1) ** 3 + 1.2 * (min(x, 1) - 1) ** 2 if x < 1 else 1


sp = {(t, k): texto(t, 104 if k else 92, AMARELO if k else BRANCO, 10) for t, _, _, k in LEG}
G1, G2 = texto("Lava, escorre e guarda", 78, PRETO, caixa=AMARELO), texto("no mesmo pote", 78, BRANCO, caixa=PRETO)
ROT = [("tampa", "Tampa com travas", 3.95), ("cesto", "Cesto escorredor", 4.2), ("pote", "Pote transparente", 4.45)]
RS = {k: texto(t, 46, PRETO, caixa=(255, 255, 255, 242), pad=(26, 8), raio=40) for k, t, _ in ROT}
POS = {int(k): v for k, v in json.load(open(AQUI / "rotulos.json")).items()}
C1, AV = texto("Link na bio", 76, PRETO, caixa=AMARELO), texto("animação 3D ilustrativa", 28, (255, 255, 255, 190))


def quadro(im, f):
    t = f / FPS
    q = im.convert("RGBA")
    if t < 2.0:  # já inteiro no quadro 0: é a capa e o gancho
        cola(q, G1, W / 2, 205, 1 + .05 * max(0, 1 - t / .25))
        cola(q, G2, W / 2, 336, pula(t - .30) if t > .3 else 0)
    if 3.95 <= t < 5.44:
        p = POS[min(max(f, min(POS)), max(POS))]
        d = ImageDraw.Draw(q)
        for k, _, t0 in ROT:
            if t >= t0:
                x, y = p[k]
                e = pula(t - t0)
                xx, yy = {"tampa": (330, y - 128), "cesto": (300, y - 205), "pote": (300, y + 95)}[k]
                xx = max(xx, RS[k].width / 2 + 40)
                d.line((xx, yy, xx + (x - xx) * e, yy + (y - yy) * e), fill=(255, 255, 255, 255), width=5)
                r = 11 * e
                d.ellipse((x - r, y - r, x + r, y + r), fill=AMARELO, outline=(255, 255, 255), width=3)
                cola(q, RS[k], xx, yy, e)
    if t >= 10.15:
        cola(q, C1, W / 2, 262, pula(t - 10.15) * (1 + .025 * np.sin((t - 10.15) * 6)))
    if t >= 9.7:
        cola(q, AV, W / 2, 1590, 1, min(1, (t - 9.7) / .4))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D and t >= 1.2:
            if t < 2.0 and a + D < 2.0:
                pass
            cola(q, sp[(tx, k)], W / 2, 1490, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


# ---------------------------------------------------------------- som
rng = np.random.default_rng(4)


def ruido(dur, lo, hi):
    n = int(dur * SR)
    S, fr = np.fft.rfft(rng.standard_normal(n)), np.fft.rfftfreq(n, 1 / SR)
    S *= np.exp(-.5 * (np.log2(np.maximum(fr, 1) / np.sqrt(lo * hi)) / (np.log2(hi / lo) / 2)) ** 2)
    x = np.fft.irfft(S, n)
    return x / np.abs(x).max()


def ev(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def baque(f0=95, d=.09, br=.25):
    n = int(.32 * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * (f0 * t + 28 * (1 - np.exp(-t * 30)) / 30)) * ev(n, .002, d)
    return x + br * ruido(.32, 500, 2600) * ev(n, .001, .03)


def clique(f=2300):
    n = int(.09 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * .5 + ruido(.09, 1800, 7000)) * ev(n, .0006, .012)


def gota(f):
    n = int(.13 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * (f * t + f * 1.6 * t * t * 4)) * ev(n, .003, .03)


def efeitos(dur):
    x = np.zeros(int(dur * SR) + SR)

    def poe(s, t, v):
        i = int(t * SR)
        x[i:i + len(s)] += s * v
    n = int(1.1 * SR)
    poe(ruido(1.1, 350, 5200) * ev(n, .012, .26), 0, .85)       # água explode
    poe(baque(60, .16, .1), 0, .8)
    n = int(2.0 * SR)
    poe(ruido(2.0, 1400, 7000) * np.linspace(1, .1, n) ** 1.5, .05, .17)
    for _ in range(46):
        poe(gota(rng.uniform(500, 1500)), rng.uniform(.1, 1.9), rng.uniform(.04, .14))
    for t, v, f in ((2.12, .75, 85), (2.36, .6, 105), (2.58, .5, 125)):
        poe(baque(f), t, v)
    for t in (3.97, 4.22, 4.47):
        poe(gota(900), t, .28)
    n = int(1.15 * SR)
    poe(ruido(1.15, 1200, 7500) * np.minimum(np.linspace(0, 6, n), 1) * np.linspace(1, .5, n), 5.45, .20)
    for _ in range(26):
        poe(baque(rng.uniform(150, 260), .035, .3), rng.uniform(5.5, 6.45), rng.uniform(.08, .2))
    poe(baque(75, .13, .5), 6.86, .95)                             # cesto e tampa encaixam
    for i in range(4):
        poe(clique(2100 + 160 * i), 6.97 + .035 * i, .5)
    poe(baque(100), 7.80, .7)
    poe(baque(125), 8.17, .6)
    for _ in range(70):
        poe(baque(rng.uniform(140, 300), .035, .3), 9.85 + 1.35 * rng.beta(2, 2), rng.uniform(.05, .17))
    return x[:int(dur * SR)]


def main():
    n = int(subprocess.check_output(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries",
                                     "stream=nb_read_packets", "-of", "csv=p=0", base]).split(b",")[0])
    dur = n / FPS
    import wave
    fx = efeitos(dur)
    with wave.open("fx.wav", "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((np.clip(fx, -1, 1) * 30000).astype("<i2").tobytes())
    le = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", base, "-vf",
                           f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.35", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
    som = (f"[1:a]atrim=start={CORTE_VOZ},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,aresample=44100,loudnorm=I=-15:TP=-1.5,"
           f"aresample=44100,adelay={int(ENTRA_VOZ * 1000)}:all=1,apad,asplit=2[v][sc];"
           "[2:a]volume=0.20,aresample=44100[m];[m][sc]sidechaincompress=threshold=0.05:ratio=6:attack=15:release=300[md];"
           "[3:a]volume=0.62[f];[v][md][f]amix=inputs=3:normalize=0:duration=longest,alimiter=limit=0.94,"
           f"afade=t=out:st={dur - .25:.2f}:d=0.25[a]")
    es = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", voz, "-stream_loop", "-1", "-i", str(RAIZ / "sons/trilha.m4a"),
                           "-i", "fx.wav", "-filter_complex", som, "-map", "0:v", "-map", "[a]", "-t", f"{dur:.3f}",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-c:a", "aac",
                           "-b:a", "192k", "-movflags", "+faststart", saida], stdin=subprocess.PIPE)
    so = [int(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else None
    for f in range(n):
        im = Image.frombytes("RGB", (W, H), le.stdout.read(W * H * 3))
        im = quadro(im, f)
        if so and f in so:
            im.save(f"ver{f:04d}.jpg", quality=90)
        es.stdin.write(im.tobytes())
    es.stdin.close()
    es.wait()


if __name__ == "__main__":
    main()
