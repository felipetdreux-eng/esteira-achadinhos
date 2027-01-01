"""Monta o vídeo do pente de óleo. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Óleo escorrendo", 0, .90, 1), ("pela cabeça toda?", .90, 1.95, 0), ("Esse pente", 2.22, 2.84, 0), ("leva direto", 2.84, 3.72, 0), ("na raiz!", 3.72, 4.36, 1),
       ("Você enche,", 4.46, 5.24, 1), ("ele guarda dentro.", 5.30, 6.18, 0), ("Encostou,", 6.32, 6.88, 0), ("a bolinha gira", 6.88, 7.84, 1), ("e solta o óleo.", 7.84, 8.76, 1),
       ("Manda pra amiga", 8.90, 9.54, 0), ("da umectação!", 9.54, 10.75, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Óleo escorrendo", 88, BR, caixa=PR), texto("pela cabeça toda?", 84, PR, caixa=AM)
G3 = texto("CHEGA!", 140, AM, 14)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TI, TB, TC, TD, TE = 1.22, 2.3, 4.7, 6.6, 9.1


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < TI:
        a = min(1, (TI - t) / .08)
        cola(q, G1, W / 2, 235, 1, a)
        cola(q, G2, W / 2, 380, 1 + .05 * max(0, 1 - t / .2), a)
    if TI + .02 <= t < 2.05:
        cola(q, G3, W / 2 + 90, 380, pula(t - TI - .02))
    if t >= TE + .15:
        a = t - TE - .15
        cola(q, C1, W / 2, 262, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1640, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1490, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def glug(t0, t1, passo, v, lo=230, hi=420):
        for t in np.arange(t0, t1, passo):
            poe(m.gota(rng.uniform(lo, hi)), t + rng.uniform(0, .02), v * rng.uniform(.6, 1.1))

    def desliza(t0, d, v):
        """Pente correndo no cabelo: chiado macio com dentinhos."""
        sopro(t0, d, v, 1200, 6500)
        for t in np.arange(t0 + .05, t0 + d - .05, .05):
            poe(m.clique(rng.uniform(2600, 4200)), t, v * .10)
    # A: glug do frasco, recuo, pancada
    glug(.0, TI, .085, .30)
    sopro(.98, .26, .45)
    poe(m.baque(150, .09, .6), TI, 1.1)
    poe(m.clique(1500), TI, .8)
    sopro(TI + .04, .5, .40, 300, 2600)
    glug(1.5, 2.2, .16, .10, 500, 900)
    # B
    desliza(TB, 1.75, .34)
    glug(TB + .1, TB + 2.0, .11, .06, 700, 1500)
    # C: conta-gotas enchendo (sobe de tom) e tampinha
    for i, t in enumerate(np.arange(TC, TC + 1.12, .07)):
        poe(m.gota(320 + 26 * i), t, .26)
    poe(m.clique(2300), TC + 1.42, 1.0)
    poe(m.baque(190, .05, .4), TC + 1.42, .5)
    # D: encosta e rola
    poe(m.baque(110, .08, .4), TD + .42, .8)
    desliza(TD + .55, 1.8, .24)
    glug(TD + .5, TE - .1, .10, .09, 600, 1300)
    # E
    desliza(TE, 1.05, .36)
    sopro(TE + 1.05, .6, .28)
    sopro(TE + 1.3, .4, .22, 300, 2000)
    glug(dur - .30, dur, .085, .28)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
