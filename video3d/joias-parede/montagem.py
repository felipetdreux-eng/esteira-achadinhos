"""Monta o vídeo do organizador de joias de parede (formato absurdo). Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Era só", 0, .82, 0), ("um nozinho.", .82, 1.80, 1), ("Virou", 2.02, 2.48, 0), ("um novelo.", 2.48, 3.62, 1), ("Engoliu", 3.88, 4.46, 0), ("a cama.", 4.46, 5.55, 1),
       ("Entra o", 5.76, 6.28, 0), ("organizador", 6.28, 7.02, 1), ("de parede.", 7.02, 8.15, 1), ("Dois colares", 8.58, 9.42, 0), ("continuam", 9.42, 10.40, 0), ("se vendo.", 10.40, 11.6, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Era só um nozinho", 84, BR, caixa=PR), texto("no colar", 92, PR, caixa=AM)
TAM = [(2.55, 3.97, texto("nós: 4.812", 100, PR, caixa=AM)), (4.50, 5.97, texto("nós: perdi a conta", 88, BR, caixa=(178, 22, 30))), (8.30, 10.56, texto("nós: 0", 100, PR, caixa=AM))]


def com_coracao(t, tam):
    a = texto(t + "     ", tam, BR, caixa=(178, 22, 30))
    d = ImageDraw.Draw(a)
    cx, cy, r = a.width - 92, a.height / 2, 34
    d.polygon([(cx + r * 16 * math.sin(u) ** 3 / 17, cy - r * (13 * math.cos(u) - 5 * math.cos(2 * u) - 2 * math.cos(3 * u) - math.cos(4 * u)) / 17) for u in np.linspace(0, math.tau, 80)], fill=BR)
    return a


FI = com_coracao("nós: 1", 100)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.86:
        k = min(1, (1.86 - t) / .12)
        cola(q, G1, W / 2, 262, 1, k)
        cola(q, G2, W / 2, 405, 1 + .05 * max(0, 1 - t / .2), k)
    for a, b, g in TAM:
        if a <= t < b:
            cola(q, g, W / 2, 235 if t > 8 else 262, pula(t - a))
    if t >= 10.56:
        cola(q, FI, W / 2, 235 - 62 * pula(t - 11.15) * (t >= 11.15), pula(t - 10.56))
    if t >= 11.15:
        cola(q, C1, W / 2, 300, pula(t - 11.15))
    if t >= 8.7:
        cola(q, AV, W / 2, 1735, 1, min(1, (t - 8.7) / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1600, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


T0 = [6 + .66 + .165 * i for i in range(8)]


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def tim(t, v, f=2100, d=.16):
        a = np.arange(int(.7 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * w * np.exp(-a * h / d) for h, w in ((1, 1), (2.32, .5), (3.9, .25))) * np.minimum(a / .001, 1), t, v)

    def boing(t, v, f0, f1, d=.30):
        a = np.arange(int(d * SR)) / SR
        f = f0 + (f1 - f0) * (1 - np.exp(-a * 14)) + 18 * np.sin(2 * np.pi * 17 * a)
        poe(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(a / .004, 1) * np.exp(-a / (d * .45)), t, v)

    def contas(t, d, n, v):                              # continhas batendo
        for u in np.sort(rng.random(n)):
            poe(m.clique(rng.uniform(2400, 5600)), t + d * u, v * rng.uniform(.3, 1))

    # A: cada colar sugado
    for te in (1.208, 1.41, 1.865):
        contas(te - .9, .9, 26, .07)
        boing(te, .16, 300, 620, .24)
    contas(0, .5, 16, .07)
    sopro(1.80, .42, .34)
    # B: rolando
    n = int(1.8 * SR)
    a = np.arange(n) / SR
    poe(m.ruido(1.8, 60, 320) * np.linspace(.25, 1, n) ** 1.3 * (1 + .35 * np.sin(2 * np.pi * (1.2 * a + .9 * a * a))), 2.2, .42)
    contas(2.2, 1.8, 90, .13)
    for t in (2.95, 3.12, 3.30, 3.46, 3.55, 3.70):
        poe(m.baque(210, .05, .5), t, .26)
    # C
    sopro(4.04, .38, .36, 300, 2500)
    poe(m.baque(66, .20, .5), 4.42, .52)
    contas(4.42, .35, 30, .16)
    boing(4.45, .15, 130, 70, .30)
    boing(4.84, .24, 180, 520, .36)
    sopro(4.88, .5, .30)
    poe(m.baque(72, .16, .5), 5.42, .55)
    contas(5.42, .3, 24, .15)
    # D: réguas estalam
    for t, f in ((6.22, 1760), (6.40, 2093)):
        sopro(t - .24, .24, .28, 600, 5000)
        poe(m.clique(1500), t, .85)
        poe(m.baque(240, .05, .4), t, .5)
        tim(t, .15, f, .14)
    notas = (1319, 1480, 1568, 1760, 1976, 2093, 2349, 2637)
    for i, t in enumerate(T0):
        n = int(.40 * SR)
        poe(m.ruido(.40, 1800, 8000) * np.linspace(.15, 1, n) ** 2 * np.minimum((n - np.arange(n)) / 900, 1), t, .15)
        contas(t + .05, .38, 12, .10)
        tim(t + .44, .20, notas[i], .22)
        poe(m.clique(2500), t + .44, .35)
    for k in range(8):
        tim(6 + 1.02 + .13 * k + .42, .07, 3100 + 120 * k, .08)
    # E
    for t, f in ((9.25, 700), (9.85, 820)):
        boing(t, .11, f, f * 1.35, .22)
        contas(t, .3, 7, .06)
    sopro(10.24, .32, .18)
    poe(m.clique(1900), 10.56, .9)
    tim(10.56, .26, 1568, .32)
    tim(10.64, .20, 1976, .32)
    tim(10.72, .18, 2349, .34)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
