"""Monta o vídeo do kit de cachos sem calor. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
x_ = 1 / 1.15                               # a voz foi acelerada 1,15
LEG = [("Fritando", 0, .86, 0), ("a franja?", .86, 1.55, 1), ("Esse rolinho", 1.64, 2.32, 0), ("gruda sozinho", 2.32, 3.24, 1), ("e deixa ela", 3.24, 3.62, 0),
       ("curvada.", 3.62, 4.50, 1), ("No cabelo todo,", 4.74, 5.55, 0), ("enrola na faixa", 5.66, 6.40, 0), ("de cetim,", 6.40, 7.05, 1), ("prende", 7.16, 7.62, 0),
       ("e dorme.", 7.62, 8.65, 1), ("Acordou", 8.76, 9.22, 0), ("cacheada!", 9.22, 10.12, 1), ("Manda pra amiga", 10.32, 10.96, 0), ("da chapinha!", 10.96, 11.75, 1)]
LEG = [(t, a * x_, b * x_, k) for t, a, b, k in LEG]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Ainda fritando", 88, BR, caixa=PR), texto("a franja?", 96, PR, caixa=AM)
G3, G4, G5 = texto("SEM CALOR!", 104, AM, 14), texto("Zzz...", 120, BR, 12), texto("OLHA O CACHO!", 96, AM, 14)
C1, C2, AV = texto("Link na bio", 76, PR, caixa=AM), texto("kit com 8 peças", 56, BR, caixa=PR), texto("animação 3D ilustrativa", 30, BR, caixa=(12, 20, 24, 170), pad=(16, 6), raio=14)
TB, TG, TC, TD, TE = 1.6, 3.1, 4.4, 7.8, 9.2


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.30:
        a = min(1, (1.30 - t) / .08)
        cola(q, G1, W / 2, 172, 1, a)
        cola(q, G2, W / 2, 318, 1 + .05 * max(0, 1 - t / .2), a)
    if TG + .10 <= t < TC:
        cola(q, G3, W / 2, 350, pula(t - TG - .10))
    if TC + 2.72 <= t < TD:
        a = t - TC - 2.72
        cola(q, G4, W / 2 + 250 + 18 * np.sin(a * 5), 290 - 40 * a, pula(a))
    if TD + .55 <= t < TE:
        cola(q, G5, W / 2, 330, pula(t - TD - .55))
    if t >= TE + .12:
        a = t - TE - .12
        cola(q, C1, W / 2, 205, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, C2, W / 2, 335, pula(a - .15) if a > .15 else 0)
        cola(q, AV, W / 2, 1812, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1700 if t < TB or t >= TE else 1490, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def boing(t, v, f0, d=.34):
        a = np.arange(int(d * SR)) / SR
        poe(np.sin(2 * np.pi * (f0 * a + 5 * np.sin(2 * np.pi * 15 * a) * np.exp(-a * 6))) * np.exp(-a * 9) * np.minimum(a / .003, 1), t, v)

    def sino(t, f, v):
        a = np.arange(int(1.1 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * k * np.exp(-a * h * 3.5) for h, k in ((1, 1), (2.76, .4))) * np.minimum(a / .002, 1), t, v)

    def chia(t, d, v):                      # cabelo fritando
        n = int(d * SR)
        poe(m.ruido(d, 2500, 9000) * (.6 + .4 * np.abs(np.sin(np.arange(n) / SR * 31))) * np.minimum(1, np.linspace(0, 12, n)), t, v)
        for _ in range(int(d * 45)):
            poe(m.clique(rng.uniform(2500, 5000)), t + d * rng.random(), rng.uniform(.03, .10))

    def velcro(t, d, v):
        for i in range(int(d * 60)):
            poe(m.clique(rng.uniform(1400, 3200)), t + i / 60 + .004 * rng.random(), v * rng.uniform(.4, 1))
    # A: frita, pancada, enrola
    chia(0, .50, .34)
    sopro(.22, .30, .40)
    poe(m.baque(150, .09, .5), .50, 1.1)
    poe(m.clique(1500), .505, .8)
    sopro(.52, .45, .35, 300, 2400)
    velcro(.66, .68, .16)
    poe(m.baque(210, .05, .4), 1.36, .5)
    # B: sai e pula
    velcro(TB + .66, .16, .26)
    sopro(TB + .70, .30, .45, 700, 5000)
    boing(TB + .84, .50, 330)
    # G: toque por baixo
    sopro(TG + .02, .28, .28)
    poe(m.baque(190, .06, .4), TG + .30, .6)
    boing(TG + .31, .45, 400)
    # C: faixa cai, enrola, prende
    sopro(TC, .28, .45, 300, 2500)
    poe(m.baque(110, .10, .3), TC + .26, .8)
    for i in range(5):
        sopro(TC + .74 + .24 * i, .27, .30 + .03 * i, 600, 4200)
    poe(m.baque(230, .05, .4), TC + 2.35, .8)
    boing(TC + 2.35, .30, 520, .22)
    for i in range(3):
        sino(TC + 2.66 + .16 * i, 1047 * (1, .84, .667)[i], .10)
    # D: amanhece, puxa a faixa, cachos pulam
    sopro(TD + .10, .60, .50, 500, 4500)
    boing(TD + .42, .50, 300)
    boing(TD + .62, .55, 360)
    for i, f in enumerate((1047, 1319, 1568, 2093)):
        sino(TD + .50 + .08 * i, f, .11)
    # E: rolinhos pousam, a chapinha volta
    for tn in (0, .10, .16, .24):
        poe(m.baque(185, .06, .5), TE + tn + .22, .65)
        poe(m.baque(210, .05, .4), TE + tn + .46, .22)
    sopro(dur - .72, .35, .30, 300, 2400)
    chia(dur - .45, .45, .22)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
