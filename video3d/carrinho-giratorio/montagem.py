"""Monta o vídeo do carrinho organizador. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Essa cadeira", 0, 1.06, 0), ("já virou", 1.06, 1.50, 0), ("armário, né?", 1.50, 2.45, 1), ("Nesse carrinho,", 2.62, 3.62, 0), ("cada coisa", 3.72, 4.40, 1),
       ("ganha um andar", 4.40, 5.30, 1), ("Tem rodinha,", 5.42, 6.05, 1), ("gira pra", 6.08, 6.48, 0), ("todo lado", 6.48, 6.94, 1), ("e cabe", 6.94, 7.40, 0), ("no cantinho", 7.40, 8.52, 1),
       ("Manda pro dono", 8.68, 9.48, 0), ("dessa cadeira!", 9.48, 10.6, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Tua cadeira", 90, BR, caixa=PR), texto("virou armário?", 92, PR, caixa=AM)
F1 = texto("gira 360°", 96, PR, caixa=AM)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TB, B, C, TD, E, F, FIM = .85, 3.0, 5.6, 6.5, 7.5, 9.0, 11.0


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.3:
        a = min(1, (1.3 - t) / .1)
        cola(q, G1, W / 2, 160, 1, a)
        cola(q, G2, W / 2, 312, 1 + .05 * max(0, 1 - t / .2), a)
    if TD + .05 <= t < E:
        cola(q, F1, W / 2, 300, pula(t - TD - .05))
    if t >= F + .1:
        a = t - F - .1
        cola(q, C1, W / 2, 215, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1720, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1600, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        n = int(d * SR)
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2, t, v)

    def plastico(t, v, f=170):
        poe(m.baque(f, .07, .5), t, v)
        poe(m.clique(1250), t, .55 * v)
        poe(m.clique(1900), t + .012, .35 * v)

    def rola(t, d, v):
        """Rodinha no piso: ronco grave com tremido."""
        n = int(d * SR)
        k = np.arange(n) / SR
        env = np.minimum(k / .08, 1) * np.minimum((d - k) / .10, 1)
        poe(m.ruido(d, 120, 900) * env * (1 + .5 * np.sin(k * 2 * np.pi * 27)), t, v)
        poe(m.ruido(d, 1500, 4500) * env * (.5 + .5 * np.sin(k * 2 * np.pi * 27)), t, .25 * v)
    # A
    sopro(.0, .30, .22)
    poe(m.baque(150, .06, .5), .38, .8)
    poe(m.clique(1100), .38, .5)
    poe(m.baque(170, .05, .4), .55, .35)
    rola(.35, .52, .5)
    poe(m.baque(80, .13, 1.0), TB, 1.5)
    plastico(TB, 1.0, 130)
    for _ in range(14):
        poe(m.baque(rng.uniform(140, 260), .04, .5), TB + .22 * rng.random(), .22)
    sopro(TB, .45, .5, 500, 5000)
    for j in range(4):                             # toalhas
        for l in (0, .02):
            poe(m.baque(110, .06, .9), TB + .40 + .045 * j + l, .40)
    for T in (.62, .95, 1.26):
        sopro(TB + T - .22, .22, .22)
        plastico(TB + T, 1.15, 125)
    for i in range(8):                             # livros
        poe(m.baque(150 + 8 * i, .05, .6), TB + .74 + .03 * i, .60)
        poe(m.clique(800 + 60 * i), TB + .74 + .03 * i, .30)
    for i, T in enumerate((1.05, 1.08, 1.11, 1.14, 1.17)):
        plastico(TB + T, .45, 220 + 25 * i)
    for T, f in ((1.33, 260), (1.39, 520), (1.45, 640)):
        poe(m.clique(f * 3), TB + T, .8)
        poe(m.baque(f * .6, .05, .4), TB + T, .6)
    # B: pulinho de cada andar
    for k in range(4):
        t = B + .22 + .52 * k
        sopro(t, .22, .18, 600, 4000)
        poe(m.gota(420 + 90 * k), t, .28)
        for i in range(5):
            poe(m.baque((330, 230, 160, 110)[k] * rng.uniform(.9, 1.1), .05, .5), t + .26 + .03 * i, .32)
    # C, D
    rola(C, .85, .95)
    poe(m.clique(1500), C + .50, .6)
    poe(m.clique(1900), C + .56, .5)
    sopro(TD, .97, .55, 300, 2600)
    rola(TD + .05, .85, .55)
    # E
    rola(E, .74, .95)
    sopro(E + .1, .6, .3)
    plastico(E + .72, 1.1, 115)
    for i in range(6):
        poe(m.clique(rng.uniform(900, 2200)), E + .74 + .05 * i, .28)
    # F
    sopro(F + .02, .45, .6, 400, 4000)
    rola(F, .45, .7)
    sopro(F + .62, .38, .35)
    poe(m.baque(85, .13, .9), F + 1.0, 1.4)
    poe(m.clique(850), F + 1.0, .7)
    for i in range(9):
        poe(m.baque(rng.uniform(150, 280), .04, .5), F + 1.03 + .28 * rng.random(), .22)
    rola(F + .3, 1.6, .35)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
