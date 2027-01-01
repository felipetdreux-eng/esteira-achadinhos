"""Monta o vídeo do jogo americano. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Visita chegando", 0, 1.28, 1), ("e a mesa tá assim?", 1.28, 2.38, 0), ("Põe o jogo", 2.52, 3.16, 0), ("americano,", 3.16, 3.70, 1), ("e ela muda", 3.70, 4.30, 0), ("na hora!", 4.30, 5.06, 1),
       ("A borda é toda", 5.18, 6.06, 0), ("ondulada!", 6.06, 6.80, 1), ("E tem", 6.82, 7.18, 0), ("várias cores", 7.18, 7.84, 1), ("pra combinar", 7.84, 8.36, 0), ("com a louça.", 8.36, 8.98, 1),
       ("Manda pra quem", 9.04, 9.64, 0), ("ama receber!", 9.64, 10.85, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 12) for t, _, _, k in LEG}
G1, G2 = texto("Visita chegando", 88, BR, caixa=PR), texto("e a mesa assim?", 84, PR, caixa=AM)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 220))
TA, TB, TC, TD, TE = 1.12, 2.7, 5.4, 7.2, 9.3


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < TA + .08:
        a = min(1, (TA + .08 - t) / .08)
        cola(q, G1, W / 2, 225, 1, a)
        cola(q, G2, W / 2, 378, 1 + .05 * max(0, 1 - t / .2), a)
    if t >= TE + .1:
        a = t - TE - .1
        cola(q, C1, W / 2, 225, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1660, 1, min(1, a / .3))
    y = 1600 if TB <= t < TC else 1490
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, y, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def sino(f, d):
        k = np.arange(int(1.0 * SR)) / SR
        return sum(np.sin(2 * np.pi * f * h * k) * a * np.exp(-k * h / d) for h, a in ((1, 1), (2.71, .5), (5.2, .22))) * np.minimum(k / .0015, 1)

    def prato(t, v):
        poe(sino(rng.uniform(1500, 1750), .07), t, .30 * v)
        poe(m.baque(185, .05, .5), t, .8 * v)

    def talher(t, v):
        poe(sino(rng.uniform(3000, 3700), .10), t, .13 * v)
        poe(m.clique(3400), t, .3 * v)

    def pano(t, v):
        poe(m.baque(92, .08, .35), t, v)
        sopro(t - .02, .16, .30 * v, 300, 2200)

    def queda(h, k):
        return 2 * np.sqrt(2 * h * k / 30)

    def pouso(t0, h, v, extra=0.0):
        prato(t0 + queda(h, 1.0), v)
        prato(t0 + queda(h, 1.16), .6 * v)
        talher(t0 + extra + queda(h, .92), v)
        talher(t0 + extra + queda(h, 1.06), v)
        poe(sino(2350, .16), t0 + queda(h, 1.22), .12 * v)
    # A: prato dançando cada vez mais rápido, tranco, jogo entra, louça pousa
    t, fi = 0.02, 0
    while t < TA - .08:
        poe(sino(rng.uniform(1450, 1650), .035), t, .11)
        poe(m.baque(200, .03, .6), t, .22)
        t += np.pi / (9 + 18 * t)
    sopro(0, .85, .14, 200, 1200)
    poe(m.baque(80, .12, .5), TA, 1.2)
    talher(TA + .01, 1.2)
    sopro(TA + .02, .5, .42)
    pano(TA + .46, .7)
    pouso(TA, 1.95, 1.0, .02)
    pano(2.28, .35)
    # B: onda de seis
    for k in range(6):
        t0 = TB + .30 + .17 * k
        poe(m.baque(110, .05, .3), t0, .4)
        sopro(t0, .42, .24)
        pano(t0 + .46, .45)
        pouso(t0, 1.25, .5)
    for k in range(3):
        poe(m.baque(140, .07, .4), TB + 1.55 + .16 * k, .55)
    # C: jogo cai macio, pratos
    sopro(TC, .32, .32, 300, 2200)
    pano(TC + .30, 1.0)
    sopro(TC + .34, .45, .20, 300, 1800)
    prato(TC + 1.25, .9)
    prato(TC + 1.47, .7)
    # D: tac tac tac, subindo de tom, e o leque
    for k in range(9):
        poe(m.baque(95 + 9 * k, .06, .45), TD + .06 + .085 * k, .62)
        poe(m.clique(1200 + 130 * k), TD + .06 + .085 * k, .22)
    sopro(TD + .90, .55, .55, 500, 4200)
    poe(sino(1568, .25), TD + 1.32, .10)
    poe(sino(2349, .25), TD + 1.42, .08)
    # E: duas trocas
    for a in (.12, .92):
        t0 = TE + a
        poe(m.baque(86, .10, .4), t0, .75)
        sopro(t0 + .02, .45, .40)
        pano(t0 + .45, .5)
        pouso(t0, 1.30, .6)
    return .62 * x[:int(dur * SR)]   # a louça não pode tapar a fala


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
