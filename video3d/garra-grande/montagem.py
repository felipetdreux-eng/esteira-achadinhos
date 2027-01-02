"""Monta o vídeo da garra grande. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("O coque com lápis", 0, 1.22, 0), ("caiu de novo?", 1.22, 2.30, 1), ("Essa garra grande", 2.40, 3.18, 0), ("abraça o coque", 3.18, 3.96, 1), ("inteiro.", 3.96, 4.60, 1),
       ("Os dentes", 4.66, 5.14, 0), ("se cruzam", 5.14, 5.72, 1), ("e seguram tudo.", 5.72, 6.86, 1), ("Tem três cores.", 6.96, 8.14, 1),
       ("Manda pra quem", 8.26, 8.84, 0), ("vive de coque!", 8.84, 10.1, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Coque no lápis", 78, BR, caixa=PR, pad=(30, 6)), texto("caiu de novo?", 82, PR, caixa=AM, pad=(30, 6))
G3, G4 = texto("NHAC!", 140, AM, 14), texto("3 cores", 130, AM, 14)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 30, BR, caixa=(12, 20, 24, 170), pad=(16, 6), raio=14)
TS, TP, TB = .46, 1.38, 2.02
CB, CC, CD, CE = 2.7, 4.7, 7.1, 8.5
CAI = (.20, .46, .72)


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.36:
        a = min(1, (1.36 - t) / .08)
        cola(q, G1, W / 2, 268, 1, a)
        cola(q, G2, W / 2, 396, 1 + .04 * max(0, 1 - t / .2), a)
    if TB <= t < CB:
        cola(q, G3, W / 2, 400, pula(t - TB))
    if CD + CAI[2] <= t < CE:
        cola(q, G4, W / 2, 430, pula(t - CD - CAI[2]))
    if t >= CE + .10:
        a = t - CE - .10
        cola(q, C1, W / 2, 250, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1770, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1490 if CC <= t < CE else 1600, .82 + .18 * pula(t - a - D))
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

    def mordida(t, v):
        poe(m.baque(150, .07, .5), t, v)
        for k, f in enumerate((1500, 2300, 1900, 2700)):
            poe(m.clique(f), t + .008 * k, .7 * v)

    def madeira(t, v, f=900):
        poe(m.clique(f), t, v)
        poe(m.baque(f * .45, .03, .2), t, .5 * v)
    # A: lápis escorrega, cabelo desaba, garra pula e morde
    sopro(.02, .42, .28, 900, 5000)
    madeira(TS, .9)
    boing(TS + .02, .30, 520, .25)
    sopro(TS + .10, .70, .42, 300, 2400)
    madeira(1.12, .35, 1100)
    boing(TP, .35, 380)
    sopro(TP + .05, .55, .34, 600, 4000)
    mordida(TB, 1.15)
    # B: balança
    for t, v in ((.05, .30), (.38, .26), (.71, .20), (1.05, .15)):
        sopro(CB + t, .34, v, 400, 2600)
    # C: abre, cruza, puxão
    poe(m.clique(1700), CC + .16, .5)
    boing(CC + .17, .20, 620, .22)
    sopro(CC + .70, .30, .35)
    mordida(CC + 1.02, 1.1)
    boing(CC + 1.62, .40, 240, .5)
    # D: três quedas e um pulo juntas
    for k, c in enumerate(CAI):
        poe(m.baque(130 + 25 * k, .08, .5), CD + c, .8)
        poe(m.clique(1700 + 300 * k), CD + c + .004, .6)
    sopro(CD + 1.02, .28, .25, 700, 4000)
    mordida(CD + 1.32, .6)
    # E: lápis bate e quebra; a garra pousa na cabeça
    sopro(CE + .22, .38, .36, 700, 5000)
    poe(m.baque(210, .05, .4), CE + .60, .6)
    madeira(CE + .60, 1.0, 1300)
    madeira(CE + .625, .7, 800)
    sopro(CE + .92, .32, .25, 500, 3500)
    poe(m.baque(170, .06, .3), CE + 1.22, .6)
    poe(m.clique(1900), CE + 1.225, .5)
    poe(m.clique(1900), CE + 1.48, .25)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
