"""Monta o vídeo da tiara ondulada. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
V = 1.06
LEG = [("Cabelo na cara", 0, 1.0, 0), ("de novo?", 1.0, 1.60, 1), ("Bota essa", 1.74, 2.24, 0), ("tiara!", 2.24, 2.92, 1), ("Os dentinhos", 3.08, 3.66, 1), ("puxam tudo", 3.66, 4.48, 0),
       ("pra trás,", 4.48, 5.24, 1), ("e por cima", 5.30, 5.98, 0), ("fica igual", 5.98, 6.54, 0), ("uma trança.", 6.54, 7.40, 1), ("Tem várias", 7.46, 8.16, 0), ("cores!", 8.16, 8.78, 1),
       ("Manda pra quem", 8.92, 9.38, 0), ("sopra a franja!", 9.38, 10.5, 1)]
LEG = [(t, a / V, b / V, k) for t, a, b, k in LEG]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Soprou a franja", 84, BR, caixa=PR), texto("e ela voltou?", 88, PR, caixa=AM)
G3 = texto("OLHA ELA!", 120, AM, 14)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)
TB, TC, TD, TE = 3.2, 5.2, 7.3, 8.7


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.42:
        k = min(1, (1.42 - t) / .12)
        cola(q, G1, W / 2, 252, 1, k)
        cola(q, G2, W / 2, 384, 1 + .05 * max(0, 1 - t / .2), k)
    if 2.16 <= t < TB:
        cola(q, G3, W / 2, 330, pula(t - 2.16))
    if t >= TE + .15:
        a = t - TE - .15
        cola(q, C1, W / 2, 290, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1690, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1545, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def puff(t, v):
        n = int(.40 * SR)
        a = np.arange(n) / SR
        poe(m.ruido(.40, 350, 2200) * np.minimum(a / .05, 1) * np.exp(-np.maximum(0, a - .12) * 11), t, v)

    def boing(t, v, f0, d=.34):
        a = np.arange(int(d * SR)) / SR
        poe(np.sin(2 * np.pi * (f0 * a + 5 * np.sin(2 * np.pi * 15 * a) * np.exp(-a * 6))) * np.exp(-a * 9) * np.minimum(a / .003, 1), t, v)

    def sino(t, f, v):
        a = np.arange(int(1.1 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * k * np.exp(-a * h * 3.5) for h, k in ((1, 1), (2.76, .4))) * np.minimum(a / .002, 1), t, v)

    def pente(t, d, n, v):
        """Dentes correndo pelos fios: estalinhos cada vez mais juntos + chiado."""
        for i in range(n):
            poe(m.clique(rng.uniform(2300, 4200)), t + d * (i / n) ** .85, v * rng.uniform(.5, 1))
        sopro(t, d, 1.6 * v, 1500, 7000)
    # A
    puff(0, .30)
    poe(m.baque(170, .06, .5), .30, .30)
    puff(.60, .75)
    poe(m.baque(170, .06, .5), 1.22, .45)
    sopro(1.12, .40, .40, 300, 2600)
    poe(m.clique(1800), 1.50, .6)
    pente(1.50, .46, 20, .24)
    sopro(1.62, .50, .35, 500, 4500)
    poe(m.baque(115, .09, .4), 1.98, .45)
    for i, f in enumerate((1047, 1319, 1568, 2093)):
        sino(2.14 + .07 * i, f, .11)
    # B
    pente(TB + .12, 1.20, 46, .24)
    poe(m.baque(140, .08, .4), TB + 1.37, .7)
    # C
    sopro(TC, .22, .35)
    poe(m.baque(190, .06, .4), TC + .20, .6)
    sopro(TC + .25, .65, .12, 300, 1500)
    poe(m.clique(1600), TC + .98, .6)
    boing(TC + .98, .55, 300, .42)
    boing(TC + 1.42, .22, 360)
    # D
    for i, t in enumerate((.02, .38, .72, 1.06)):
        sopro(TD + t, .20, .22, 600, 4500)
        poe(m.clique(2100), TD + t + .15, .48)
        poe(m.baque(170 + 25 * i, .06, .4), TD + t + .15, .48)
        sino(TD + t + .16, (1047, 1319, 1568, 2093)[i], .08)
    # E
    e = dur
    boing(e - 1.50, .40, 420, .28)
    sopro(e - 1.38, .62, .40, 400, 3500)
    poe(m.baque(140, .09, .6), e - .78, .7)
    puff(e - .34, .75)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", sys.argv[2], "-af", f"atempo={V}", "voz.wav"], check=True)
    m.voz = "voz.wav"
    m.main()
