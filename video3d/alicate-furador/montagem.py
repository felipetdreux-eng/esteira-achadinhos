"""Monta o vídeo do alicate furador. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("A calça cai", 0, 1.16, 1), ("e o cinto não", 1.16, 1.82, 0), ("tem mais furo?", 1.82, 2.62, 1), ("Esse alicate", 2.76, 3.20, 0), ("morde o couro", 3.20, 4.20, 1),
       ("e abre um", 4.20, 4.56, 0), ("furo novo.", 4.56, 5.34, 1), ("Cinto firme,", 5.50, 6.50, 1), ("calça no lugar!", 6.54, 7.48, 1),
       ("Manda pra quem", 7.62, 8.18, 0), ("vive segurando", 8.18, 8.98, 0), ("a calça.", 8.98, 9.85, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("O cinto tá largo", 84, BR, caixa=PR), texto("e acabou o furo?", 84, PR, caixa=AM)
NH = texto("NHAC!", 130, AM, 14)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)
MORDE = [2.1 + x for x in (.34, 1.42, 2.02, 2.50)]
TLIM, SOBE = 5.5 + .87, 6.9 + .36
PULOS = [6.9 + x for x in (1.04, 1.66)]


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 2.1:
        cola(q, G1, W / 2, 250)
        cola(q, G2, W / 2, 392, 1 + .05 * max(0, 1 - t / .2))
    if MORDE[0] <= t < MORDE[0] + .55:
        cola(q, NH, W / 2 - 190, 1180, pula(t - MORDE[0]), min(1, (MORDE[0] + .55 - t) / .12))
    if t >= 8.0:
        cola(q, C1, W / 2, 262, pula(t - 8.0) * (1 + .02 * np.sin((t - 8.0) * 6)))
    if t >= 7.0:
        cola(q, AV, W / 2, 1712, 1, min(1, (t - 7.0) / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 318 if 5.5 <= t < 6.9 else 1585, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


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

    def boing(t, v, f0, f1, d=.28):
        a = np.arange(int(d * SR)) / SR
        f = f0 + (f1 - f0) * (1 - np.exp(-a * 14)) + 18 * np.sin(2 * np.pi * 17 * a)
        poe(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(a / .004, 1) * np.exp(-a / (d * .45)), t, v)
    # A: escorrega, cai, susto, salto
    sopro(.0, .45, .20, 300, 2200)
    n = int(.40 * SR)
    poe(m.ruido(.40, 300, 3000) * np.linspace(.1, 1, n) ** 1.5, .42, .36)
    poe(m.baque(85, .12, .5), .82, .85)
    tim(.84, .14, 2400, .07)
    sopro(.84, .22, .28, 250, 1800)
    boing(.96, .20, 320, 760)
    poe(m.baque(210, .04, .4), 1.30, .25)
    sopro(1.72, .42, .42)
    # B: mordidas
    for k, t in enumerate(MORDE):
        v = (1.0, .9, .75, .85)[k]
        poe(m.clique(1500), t - .02, .8 * v)
        poe(m.baque(150, .06, .7), t, .85 * v)
        poe(m.clique(950), t + .015, .9 * v)
        poe(m.ruido(.06, 900, 3500) * np.linspace(1, 0, int(.06 * SR)), t - .05, .35 * v)     # couro cedendo
        poe(m.clique(2600), t + .10, .25 * v)                                                  # mola abre
        poe(m.gota((440, 520, 600, 700)[k]), t + .12, .42 * v)                                 # rodelinha salta
        if k:
            sopro(t - .42, .28, .12, 600, 3500)
    sopro(4.72, .5, .25)
    # C: fivela
    sopro(5.48, .42, .24, 400, 2600)
    poe(m.baque(170, .05, .5), 6.16, .35)
    tim(TLIM, .36, 1865, .26)
    poe(m.clique(2200), TLIM, .9)
    sopro(6.42, .20, .14, 800, 4000)
    # D: sobe, pulos
    n = int(.34 * SR)
    poe(m.ruido(.34, 500, 4500) * np.linspace(.2, 1, n), SOBE - .34, .32)
    poe(m.baque(110, .09, .5), SOBE, .75)
    tim(SOBE + .01, .12, 2300, .08)
    for t in PULOS:
        boing(t, .15, 260, 620, .30)
        poe(m.baque(80, .12, .4), t + .42, .80)
        tim(t + .43, .07, 2500, .05)
    t = 7.45
    while t < 9.8:                                       # alicate bate palma
        poe(m.clique(1900), t, .20)
        t += 1 / 3.2
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
