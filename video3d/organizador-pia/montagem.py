"""Monta o vídeo do organizador de pia. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("A esponja", 0, .76, 0), ("vive nadando", .76, 1.64, 1), ("na pia?", 1.64, 2.24, 0), ("Nesse suporte", 2.40, 3.38, 0), ("ela escorre", 3.38, 4.18, 1),
       ("e a bandeja", 4.18, 4.74, 0), ("joga a água", 4.74, 5.24, 1), ("na pia", 5.24, 5.92, 0), ("Cabe detergente", 6.02, 7.10, 1), ("escova", 7.20, 7.72, 1),
       ("e tem barra", 7.72, 8.42, 0), ("pro pano", 8.42, 9.02, 1), ("Manda pra quem", 9.12, 9.80, 0), ("afoga a esponja!", 9.80, 11.2, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Tua esponja mora", 84, BR, caixa=PR), texto("na água suja?", 92, PR, caixa=AM)
G3, G4, G5 = (texto(x, 88, PR, caixa=AM) for x in ("escorre sozinha", "bandeja inclinada", "barra pro pano"))
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TB, TF, TC, TD, TE = 2.6, 4.4, 6.2, 8.0, 9.4
TI, TJ, TL = .13, 1.42, 2.02
APERTA = [TL + x for x in (1.08, 1.88, 2.95, 3.65)]


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < TJ + .02:                               # sai da frente do salto
        cola(q, G1, W / 2, 285)
        cola(q, G2, W / 2, 437, 1 + .05 * max(0, 1 - t / .2))
    for g, a, b in ((G3, TB + .12, TF - .1), (G4, TF + .12, TC - .1), (G5, TD + .58, TE - .06)):
        if a <= t < b:
            cola(q, g, W / 2, 290, pula(t - a), min(1, (b - t) / .12))
    if t >= TE + .1:
        a = t - TE - .1
        cola(q, C1, W / 2, 235, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1600, 1, min(1, a / .4))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1490, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 2 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        n = int(d * SR)
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2, t, v)

    def sino(t, f, v, d=.10):
        n = int(.7 * SR)
        k = np.arange(n) / SR
        poe(sum(np.sin(2 * np.pi * f * h * k) * a * np.exp(-k * h / d) for h, a in ((1, 1), (2.76, .4), (5.4, .15))) * np.minimum(k / .002, 1), t, v)

    def tchibum(t, v):
        n = int(.55 * SR)
        poe(m.ruido(.55, 350, 5000) * m.ev(n, .004, .13), t, .55 * v)
        poe(m.baque(75, .12, .4), t, v)
        for _ in range(26):
            poe(m.gota(rng.uniform(280, 950)), t + .04 + .6 * rng.beta(1.2, 2.5), rng.uniform(.06, .22) * v)

    def corre(a, b, v):
        """Água correndo."""
        d = b - a
        n = int(d * SR)
        k = np.arange(n) / SR
        poe(m.ruido(d, 500, 4500) * (.7 + .3 * np.sin(k * 21) * np.sin(k * 8.3)) * np.minimum(k / .1, 1) * np.minimum((d - k) / .12, 1), a, .26 * v)
        for _ in range(int(d * 26)):
            poe(m.gota(rng.uniform(380, 1150)), a + rng.random() * d, rng.uniform(.03, .12) * v)
    tchibum(TI, 1.1)
    for k in range(5):
        poe(m.gota(260 + 45 * k), .62 + .15 * k, .12)
    tchibum(TJ + .04, .6)
    sopro(TJ + .05, .5, .36)
    poe(m.baque(110, .08, .4), TL, 1.0)
    sino(TL, 720, .28, .16)
    corre(TL + .05, TB, .8)
    corre(TB, TF, .8)
    corre(TF, TC, 1.15)
    for a in APERTA:                               # esponja espremida
        n = int(.24 * SR)
        poe(m.ruido(.24, 250, 1700) * np.sin(np.linspace(0, np.pi, n)) * (.6 + .4 * np.sin(np.arange(n) / SR * 2 * np.pi * 46)), a - .10, .62)
        for _ in range(12):
            poe(m.gota(rng.uniform(300, 800)), a + .3 * rng.random(), rng.uniform(.08, .2))
    for ti, f, g in ((.42, 480, 90), (.76, 640, 125), (1.06, 1150, 170), (1.38, 820, 130)):
        sopro(TC + ti - .28, .28, .22)
        poe(m.baque(g, .08, .4), TC + ti, 1.0)
        poe(m.clique(1400 + f), TC + ti, .5)
        sino(TC + ti, f, .24, .14)
    sopro(TD + .10, .42, .30, 300, 2500)           # pano
    poe(m.baque(100, .09, .3), TD + .50, .75)
    sopro(TD + .52, .35, .22, 1200, 6000)
    for tb in (.18, .78):                          # pulinhos
        for i, xi in enumerate((-1.05, -.40, 0, .52, 1.07)):
            t = TE + tb + .10 * (xi + 1.1) + .30
            poe(m.baque(105 + 18 * i, .06, .4), t, .5)
            sino(t, 520 + 140 * i, .12, .10)
    sopro(dur - .60, .58, .42)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
