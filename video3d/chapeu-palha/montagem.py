"""Monta o vídeo do chapéu de palha (formato absurdo). Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Meio-dia", 0, .94, 1), ("na praia.", .94, 1.75, 0), ("O sol", 2.28, 2.66, 0), ("chega perto.", 2.66, 3.75, 1), ("Perto demais.", 4.12, 5.25, 1), ("Aí entra", 5.71, 6.51, 0), ("o chapéu.", 6.51, 7.45, 1),
       ("O sol tenta", 7.94, 8.68, 0), ("pelo lado.", 8.68, 9.55, 1), ("Pediu férias.", 10.1, 11.4, 1)]
sp = {(t, k): texto(t, 100 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Plantão na praia:", 84, BR, caixa=PR), texto("o sol encostou", 88, PR, caixa=AM)
TAM = [(2.70, 3.36, texto("40 graus", 92, BR, caixa=PR)), (3.38, 3.90, texto("90 graus", 98, BR, caixa=PR)), (4.60, 5.70, texto("4 MIL GRAUS", 112, PR, caixa=AM)), (6.75, 7.0, texto("ufa, sombra", 98, BR, caixa=PR)), (7.0, 7.9, texto("ufa, sombra", 98, BR, caixa=PR))]
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)
PASSOS = ((.45, .4), (1.35, .5), (2.62, .7), (3.30, .85), (4.50, 1.25))


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.9:
        cola(q, G1, W / 2, 165)
        cola(q, G2, W / 2, 300, 1 + .05 * max(0, 1 - t / .2))
    for a, b, g in TAM:
        if a <= t < b:
            cola(q, g, W / 2, 230, 1 if a == 7.0 else pula(t - a))
    if t >= 10.7:
        cola(q, C1, W / 2, 200, pula(t - 10.7) * (1 + .025 * np.sin((t - 10.7) * 6)))
    if t >= 10.3:
        cola(q, AV, W / 2, 1700, 1, min(1, (t - 10.3) / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1580, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def boing(t, v, f0, f1, d=.32):
        a = np.arange(int(d * SR)) / SR
        f = f0 + (f1 - f0) * (1 - np.exp(-a * 14)) + 18 * np.sin(2 * np.pi * 17 * a)
        poe(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(a / .004, 1) * np.exp(-a / (d * .45)), t, v)

    def tim(t, v, f=2100, d=.16):
        a = np.arange(int(.5 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * w * np.exp(-a * h / d) for h, w in ((1, 1), (2.32, .5), (3.9, .25))) * np.minimum(a / .001, 1), t, v)

    def fritura(t, d, v):
        n = int(d * SR)
        r = m.ruido(d, 3000, 9000) * (.6 + .4 * np.abs(m.ruido(d, 4, 30)))
        poe(r * np.minimum(np.arange(n) / SR / .15, 1) * np.minimum((d - np.arange(n) / SR) / .15, 1), t, v)
    # mar manso no começo e no fim
    for t, d in ((0, 2.2), (.9, 2.0), (8.2, 2.2), (9.8, 2.6)):
        sopro(t, d, .09, 250, 1600)
    # passos do sol: cada um mais pesado
    for t, v in PASSOS:
        sopro(t - .20, .24, .22 * v, 300, 2200)
        poe(m.baque(100 - 38 * v, .07 + .13 * v, .35), t + .10, 1.0 * v)
        boing(t + .06, .20 * v, 240 - 70 * v, 420 - 160 * v, .4)
    # pingos
    for t in np.arange(.15, 2.6, .37):
        poe(m.gota(rng.uniform(480, 800)), t + rng.uniform(0, .1), .16)
    for t in np.arange(2.7, 6.3, .16):
        poe(m.gota(rng.uniform(380, 760)), t + rng.uniform(0, .06), .13)
    fritura(2.75, 1.7, .05)
    fritura(4.55, 1.95, .13)
    # guarda-sol murcha
    boing(4.75, .28, 420, 130, .6)
    # bola estoura
    poe(m.ruido(.16, 700, 7000) * m.ev(int(.16 * SR), .0005, .035), 4.63, 1.1)
    poe(m.baque(170, .06, .6), 4.63, .8)
    for i in range(9):
        poe(m.clique(rng.uniform(1500, 3000)), 4.95 + .05 * i, .08)
    sopro(4.8, .8, .16, 250, 1500)                 # castelo escorre
    # chapéu: salto, voo, pouso
    boing(5.32, .22, 260, 420, .22)
    boing(5.76, .30, 200, 520, .26)
    sopro(5.78, .36, .40, 500, 4500)
    sopro(6.10, .32, .35, 500, 4500)
    poe(m.baque(120, .10, .5), 6.45, 1.1)
    poe(m.ruido(.25, 1500, 7000) * m.ev(int(.25 * SR), .002, .05), 6.45, .35)
    poe(m.gota(260), 6.47, .5)
    n = int(.9 * SR)
    poe(m.ruido(.9, 2500, 9000) * m.ev(n, .01, .22), 6.47, .22)      # chiado apagando
    for i, f in enumerate((1568, 1976, 2637)):
        tim(7.02 + .10 * i, .08, f, .4)
    # esquerda, direita
    sopro(8.12, .34, .30)
    poe(m.baque(140, .07, .5), 8.52, .8)
    boing(8.52, .28, 300, 180, .25)
    sopro(9.12, .42, .38, 500, 5000)
    poe(m.baque(135, .07, .5), 9.52, .85)
    boing(9.52, .30, 300, 170, .25)
    boing(9.76, .26, 330, 110, .6)                 # murchou
    # óculos, mala e tchau
    sopro(10.44, .18, .2)
    tim(10.62, .22, 2300, .12)
    poe(m.clique(2100), 10.62, .6)
    boing(11.0, .34, 160, 460, .4)                 # guarda-sol volta
    sopro(11.0, .3, .25)
    for i in range(3):
        boing(11.42 + .36 * i, .24 * (1 - .15 * i), 300, 480, .2)
        poe(m.baque(170, .05, .3), 11.42 + .36 * i, .35)
        poe(m.clique(1500), 11.47 + .36 * i, .25)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
