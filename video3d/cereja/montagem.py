"""Junta o render 3D com voz, legenda, rótulos e efeitos. Uso: montagem.py base.mp4 voz.m4a saida.mp4"""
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
CORTE_VOZ, ENTRA_VOZ = 0.0, 0.32
COR = ""  # filtro de cor extra do ffmpeg
D = ENTRA_VOZ - CORTE_VOZ

LEG = [("Capa de escova", 0, 1.04, 0), ("que protege", 1.42, 1.94, 0), ("contra poeira", 1.94, 2.68, 1), ("Capinha", 2.68, 3.26, 0),
       ("transparente", 3.26, 3.98, 0), ("com design", 3.98, 4.40, 0), ("de cereja", 4.40, 5.12, 1), ("Feita de material", 5.12, 5.88, 0),
       ("resistente", 5.88, 6.58, 1), ("Ideal pra manter", 6.58, 7.44, 0), ("a higiene", 7.44, 7.86, 1), ("em casa", 7.86, 8.30, 0),
       ("e em viagens", 8.30, 9.10, 0), ("O link tá na bio", 9.10, 10.40, 1), ("Segue a página", 10.40, 11.30, 1),
       ("que tem mais achado", 11.30, 12.16, 0), ("assim todo dia", 12.16, 13.0, 0)]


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
G1, G2 = texto("Olha o que cai na", 78, BRANCO, caixa=PRETO), texto("sua escova", 84, PRETO, caixa=AMARELO)
G3 = texto("PLEC!", 120, AMARELO, 14)
C1, AV = texto("Link na bio", 76, PRETO, caixa=AMARELO), texto("animação 3D ilustrativa", 28, (255, 255, 255, 190))


def quadro(im, f):
    t = f / FPS
    q = im.convert("RGBA")
    if t < 1.68:  # já inteiro no quadro 0: é a capa e o gancho
        cola(q, G1, W / 2, 310)
        cola(q, G2, W / 2, 443, 1 + .06 * max(0, 1 - t / .25))
    if 1.74 <= t < 2.7:
        cola(q, G3, W / 2 + 60, 290, pula(t - 1.74), min(1, (2.7 - t) / .2))
    if t >= 9.5:
        cola(q, C1, W / 2, 262, pula(t - 9.5) * (1 + .025 * np.sin((t - 9.5) * 6)))
    if t >= 9.4:
        cola(q, AV, W / 2, 1590, 1, min(1, (t - 9.4) / .4))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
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
    n = int(1.7 * SR)
    poe(ruido(1.7, 300, 2400) * np.linspace(.35, 1, n) * (1 + .5 * np.sin(np.arange(n) / SR * 23)), 0, .16)   # vento com poeira
    for _ in range(40):
        poe(clique(rng.uniform(3000, 5200)), rng.uniform(0, 1.65), rng.uniform(.02, .07))
    n = int(.5 * SR)
    poe(ruido(.5, 500, 4200) * np.sin(np.linspace(0, np.pi, n)) ** 2, 1.15, .32)      # capa chega
    poe(clique(1900), 1.72, 1.0)
    poe(clique(2600), 1.745, .7)
    poe(baque(120, .10, .4), 1.72, .9)
    n = int(.7 * SR)
    poe(ruido(.7, 900, 6000) * ev(n, .004, .16), 1.73, .30)                            # poeira rebate
    def sino(f, d=.5):
        m = int(1.2 * SR)
        k = np.arange(m) / SR
        return sum(np.sin(2 * np.pi * f * h * k) * a * np.exp(-k * h / d) for h, a in ((1, 1), (2.76, .45), (5.4, .2))) * np.minimum(k / .002, 1)
    for t, f in ((3.18, 1568), (3.44, 1976), (3.64, 2349)):
        poe(sino(f, .35), t, .13)
        poe(clique(1500), t, .35)
    for t in (5.58, 6.22):
        poe(clique(1400), t, .4)
        poe(clique(2100), t + .43, .95)
        poe(baque(150, .06, .4), t + .43, .55)
    for t, v in ((7.16, .7), (7.46, .65)):
        poe(sino(1180, .12), t, .22)
        poe(baque(190, .06, .5), t, v)
    for _ in range(85):
        tt = 9.45 + 1.5 * rng.beta(1.8, 1.8)
        poe(clique(rng.uniform(2200, 4200)), tt, rng.uniform(.05, .22))
        if rng.random() < .3:
            poe(sino(rng.uniform(1900, 3600), .08), tt, .035)
    for t in (11.79, 12.24):
        poe(clique(2100), t, .8)
        poe(baque(150, .06, .4), t, .45)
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
                           f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.35{COR}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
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
