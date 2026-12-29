"""Monta o vídeo da prateleira de bancada. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("A bancada", 0, .86, 0), ("sumiu", .86, 1.48, 1), ("embaixo", 1.48, 1.92, 0), ("da louça?", 1.92, 2.55, 1), ("Essa prateleira", 2.72, 3.54, 0), ("cria", 3.54, 3.82, 0),
       ("dois andares", 3.82, 4.80, 1), ("Panela em cima", 4.92, 5.92, 1), ("prato no meio", 6.04, 6.86, 1), ("Sobrou espaço", 6.96, 7.40, 0), ("até pra pizza!", 7.40, 8.55, 1),
       ("Manda pra quem", 8.72, 9.26, 0), ("empilha tudo!", 9.26, 10.35, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Cadê a bancada", 90, BR, caixa=PR), texto("que tava aqui?", 92, PR, caixa=AM)
G3, G4, G5 = (texto(x, 88, PR, caixa=AM) for x in ("2 andares", "cabe mais embaixo", "sobrou bancada"))
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TB, TC, TD, TE = 2.7, 5.1, 7.2, 9.0
TP, TR = .32, .80
# tempos de pouso (VOO de cena.py): (tempo, grave, sino)
POUSA = [(1.223, 120, 520), (1.403, 170, 900), (1.409, 230, 1500), (1.516, 210, 1250), (1.543, 140, 0), (1.586, 230, 1600), (1.630, 230, 1700), (1.655, 180, 0), (1.695, 210, 1320),
         (1.711, 230, 1800), (1.769, 180, 0), (1.774, 230, 1900), (1.812, 210, 1180), (1.836, 230, 2000), (1.971, 95, 430), (1.980, 210, 1280), (2.032, 180, 0), (2.204, 85, 380)]


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.17:                                   # sai da frente das panelas
        cola(q, G1, W / 2, 285, 1, min(1, (1.17 - t) / .1))
        cola(q, G2, W / 2, 437, 1 + .05 * max(0, 1 - t / .2), min(1, (1.17 - t) / .1))
    for g, a, b in ((G3, TB + 1.40, TC - .06), (G4, TC + 1.46, TD - .04), (G5, TD + .62, TE - .04)):
        if a <= t < b:
            cola(q, g, W / 2, 290, pula(t - a), min(1, (b - t) / .1))
    if t >= TE + .06:
        a = t - TE - .06
        cola(q, C1, W / 2, 265, pula(a) * (1 + .025 * np.sin(a * 6)), min(1, max(0, 10.30 - t) / .1))
        cola(q, AV, W / 2, 1600, 1, min(1, a / .3))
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

    def bate(t, g, f, v):
        poe(m.baque(g, .08, .4), t, v)
        poe(m.clique(1500 + g * 3), t, .4 * v)
        if f:
            sino(t, f, .22 * v, .10)
    # A: panela espreme, caneca cai, prateleira estoura
    bate(TP, 90, 400, 1.1)
    for k in range(7):
        sino(TP + .02 + .022 * k, 900 + 210 * k, .07, .07)
    sopro(.36, .34, .2)
    bate(.72, 210, 1180, .7)
    sopro(.40, .40, .34, 300, 2200)
    poe(m.baque(58, .16, .6), TR, 1.5)
    poe(m.clique(1300), TR, .9)
    for k in range(12):
        sino(TR + .16 * rng.random(), rng.uniform(700, 2200), .07, .08)
    sopro(TR + .02, .5, .42, 300, 4000)
    for t, g, f in POUSA:
        bate(t, g, f, .62 if t < 1.9 else .9)
    # B
    bate(TB + .20, 100, 0, 1.0)
    for i in range(6):
        poe(m.baque(250 + 26 * i, .05, .4), TB + .42 + .055 * i + .24, .5)
        poe(m.clique(1500 + 170 * i), TB + .42 + .055 * i + .24, .5)
    sopro(TB + .85, .50, .34)
    bate(TB + 1.34, 78, 0, 1.3)
    poe(m.clique(2100), TB + 1.345, .9)
    sino(TB + 1.34, 620, .16, .16)
    for i in range(6):
        for t0, g in ((1.62, 330), (1.72, 250)):
            poe(m.baque(g + 26 * i, .05, .4), TB + t0 + .055 * i + .24, .32)
            poe(m.clique(1700 + 170 * i), TB + t0 + .055 * i + .24, .32)
    # C
    for t, g, f in ((.28, 95, 430), (.52, 85, 380), (.72, 210, 1180), (.84, 210, 1280), (1.02, 210, 1250), (1.20, 210, 1320), (1.32, 180, 0), (1.42, 180, 0), (1.52, 180, 0), (1.58, 120, 520), (1.70, 140, 0), (1.82, 170, 900)):
        bate(TC + t, g, f, .95 if t < .6 or t > 1.55 else .55)
    for i in range(6):
        bate(TC + 1.10 + .07 * i, 230, 1500 + 110 * i, .62)
    # D: tábua, massa e cobertura
    z = TD + .10                                   # tp = 0
    bate(z + .16, 130, 0, .9)
    sopro(z + .12, .32, .3)
    poe(m.baque(66, .12, .3), z + .44, 1.5)
    n = int(.16 * SR)
    poe(m.ruido(.16, 200, 1100) * m.ev(n, .003, .05), z + .44, .9)
    for k in range(4):
        poe(m.gota(260 + 60 * k), z + .56 + .05 * k, .20)
    for _ in range(50):
        poe(m.clique(rng.uniform(2600, 4600)), z + .70 + .28 * rng.random(), rng.uniform(.04, .13))
    for i in range(15):
        poe(m.baque(260 + 12 * i, .04, .5), z + .94 + .035 * i, .42)
    for i in range(7):
        poe(m.gota(700 + 90 * i), z + 1.42 + .03 * i, .14)
    # E: fita rebobinando
    d = dur - TE
    n = int(d * SR)
    k = np.arange(n) / SR
    v = np.sin(np.pi * np.clip(k / d, 0, 1)) ** .8
    fase = 2 * np.pi * np.cumsum(260 + 900 * v) / SR
    poe((np.sin(fase) * (np.sin(2 * np.pi * np.cumsum(14 + 26 * v) / SR) > 0) * .5 + m.ruido(d, 900, 5200) * .7) * v, TE, .26)
    poe(m.clique(1800), TE + .02, .8)
    poe(m.baque(150, .05, .4), TE + .02, .6)
    for i in range(16):
        poe(m.baque(rng.uniform(120, 240), .05, .4), TE + .85 + .55 * rng.random(), rng.uniform(.15, .35))
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
