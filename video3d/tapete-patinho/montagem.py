"""Monta o vídeo do tapete de patinho. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Saiu do banho", .04, .85, 0), ("e quase caiu?", .85, 1.72, 1), ("Joga esse pato", 1.87, 2.92, 1), ("no chão!", 2.92, 3.46, 0),
       ("Ele bebe", 3.66, 4.15, 0), ("a água", 4.15, 4.70, 1), ("a base é", 4.78, 5.28, 0), ("antiderrapante", 5.28, 6.15, 1),
       ("e ele ainda", 6.18, 6.81, 0), ("faz charme", 6.81, 7.72, 1), ("Manda pra quem", 7.83, 8.49, 0), ("sai do banho", 8.49, 9.07, 0), ("pingando!", 9.07, 9.75, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Banho tomado,", 82, BR, caixa=PR), texto("tombo marcado?", 82, PR, caixa=AM)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.52:
        cola(q, G1, W / 2, 215)
        cola(q, G2, W / 2, 348, 1 + .05 * max(0, 1 - t / .2))
    if 8.2 <= t < 9.84:
        cola(q, C1, W / 2, 330, pula(t - 8.2) * (1 + .025 * np.sin((t - 8.2) * 6)))
    if t >= 8.2:
        cola(q, AV, W / 2, 1800, 1, min(1, (t - 8.2) / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1745 if t < 2.05 else (1690 if t > 8.1 else 1590), .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def agua(t, v, n=16):
        """Espirro: chiado curto e gotinhas."""
        k = int(.35 * SR)
        poe(m.ruido(.35, 700, 6000) * m.ev(k, .004, .08), t, .8 * v)
        for _ in range(n):
            poe(m.gota(rng.uniform(450, 1100)), t + .05 + .4 * rng.random() ** 1.4, v * rng.uniform(.1, .35))

    def tim(t, v, f=3200, d=.10):
        a = np.arange(int(.6 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * w * np.exp(-a * h / d) for h, w in ((1, 1), (1.62, .5), (2.7, .3))) * np.minimum(a / .001, 1), t, v)

    def chinelo(t, v):
        """Borracha batendo."""
        poe(m.baque(140, .06, .9), t, v)
        poe(m.clique(900), t + .005, .5 * v)

    def chia(t, d, v, f0=900, f1=1500):
        """Borracha freando."""
        n = int(d * SR)
        a = np.arange(n) / SR
        fr = np.linspace(f0, f1, n) * (1 + .03 * np.sin(2 * np.pi * 34 * a))
        poe(np.tanh(3 * np.sin(2 * np.pi * np.cumsum(fr) / SR)) * np.sin(np.linspace(0, np.pi, n)) ** .7, t, v)
    # A: derrapa, voa e se estatela
    agua(0, .55, 22)
    chia(0, .20, .10, 1500, 2100)
    sopro(.12, .55, .30)
    chinelo(.62, .8)
    agua(.62, .5)
    chinelo(.95, 1.0)
    agua(.95, .7, 24)
    poe(m.clique(2300), 1.50, .9)
    poe(m.clique(2000), 1.55, .9)
    sopro(1.62, .66, .32, 200, 1800)
    poe(m.baque(62, .16, .5), 2.30, .55)
    poe(m.baque(110, .08, .9), 2.31, .35)
    agua(2.31, .32, 26)
    chinelo(2.60, .35)
    for i in range(9):                                   # a poça sendo bebida
        poe(m.gota(360 + 45 * i), 2.75 + .10 * i, .13)
    # B: três gotonas
    for t, f, v in ((3.96, 300, .8), (4.26, 340, .75), (4.52, 240, 1.0)):
        poe(m.gota(f), t, v)
        poe(m.baque(120, .07, .3), t, .6 * v)
        agua(t, .28 * v, 9)
        sopro(t + .12, .34, .22 * v, 250, 1400)
    # C: mostra a borracha e freia
    sopro(5.06, .28, .28)
    sopro(5.56, .24, .30)
    poe(m.baque(75, .12, .6), 5.79, .5)
    agua(5.93, .30, 8)
    chia(6.05, .13, .11, 1100, 700)
    chia(6.10, .13, .09, 1250, 800)
    chinelo(6.13, .7)
    chinelo(6.18, .7)
    # D: brilho e bolhas
    for i, f in enumerate((2093, 2637, 3136, 4186)):
        tim(6.94 + .05 * i, .16, f, .22)
    for t in (6.7, 7.5, 7.85):
        poe(m.gota(rng.uniform(900, 1300)), t, .14)
    # E: pulinhos, pingos e a volta
    for tb in (0, .42, .84):
        chinelo(8.1 + tb + .26, .45)
        chinelo(8.1 + tb + .40, .40)
    for i in range(24):
        poe(m.gota(rng.uniform(500, 950)), 8.12 + 1.25 * i / 24, .13)
    chinelo(9.66, .6)
    agua(9.66, .35, 8)
    chinelo(9.81, .6)
    agua(9.81, .35, 8)
    n = int(.66 * SR)                                    # rebobina
    a = np.arange(n) / SR
    poe(np.sin(2 * np.pi * np.cumsum(500 + 2600 * (a / .66) ** 1.5 + 160 * np.sin(2 * np.pi * 26 * a)) / SR) * np.sin(np.linspace(0, np.pi, n)) ** .8, 9.82, .09)
    sopro(9.82, .62, .38, 500, 5000)
    poe(m.clique(2200), 10.04, .7)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
