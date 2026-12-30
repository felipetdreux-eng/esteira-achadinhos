"""Monta o vídeo da escova massageadora. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Shampoo", 0, .65, 0), ("só por cima", .65, 1.42, 1), ("do cabelo?", 1.42, 2.10, 0), ("Essa escova", 2.29, 2.94, 0), ("entra no meio", 2.94, 3.60, 1),
       ("dos fios,", 3.60, 4.22, 1), ("espalha", 4.42, 4.87, 0), ("a espuma", 4.87, 5.31, 1), ("e ainda", 5.31, 5.71, 0), ("massageia.", 5.71, 6.55, 1),
       ("Parece que", 6.73, 7.32, 0), ("espeta,", 7.32, 7.80, 1), ("mas é macia!", 7.82, 8.85, 1), ("Manda pra quem", 9.04, 9.63, 0), ("ama um cafuné!", 9.63, 10.75, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Shampoo só", 92, BR, caixa=PR), texto("por cima do cabelo?", 80, PR, caixa=AM)
G3, F1 = texto("OLHA A ESPUMA!", 96, AM, 14), texto("cerdas macias", 80, PR, caixa=AM)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TI, TB, TE, TC, TD = .86, 2.6, 4.7, 6.8, 9.1
BAL = [TC + .52]                                   # batidas do balão (mesma conta da cena)
v, tc = (2 * 17 * 2.6) ** .5 * .62, TC + .52
for _ in range(3):
    tc += .17 + 2 * v / 17
    BAL.append(tc)
    v *= .58


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < TI:
        a = min(1, (TI - t) / .08)
        cola(q, G1, W / 2, 240, 1, a)
        cola(q, G2, W / 2, 385, 1 + .05 * max(0, 1 - t / .2), a)
    if 1.35 <= t < TB:
        cola(q, G3, W / 2, 380, pula(t - 1.35))
    if BAL[0] + .5 <= t < TD:
        cola(q, F1, W / 2, 262, pula(t - BAL[0] - .5))
    if t >= TD + .15:
        a = t - TD - .15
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

    def esfrega(t0, t1, passo, v):
        """Escova rodando no cabelo com espuma: chiado que vai e vem + bolhinhas."""
        t, i = t0, 0
        while t < t1 - .05:
            sopro(t, passo * 1.1, v * (1 if i % 2 else .75), 900, 6500)
            t, i = t + passo, i + 1
        for _ in range(int((t1 - t0) * 26)):
            poe(m.gota(rng.uniform(700, 1700)), rng.uniform(t0, t1), rng.uniform(.02, .07))
    # A
    for i in range(9):
        poe(m.gota(rng.uniform(230, 420)), .02 + .07 * i, rng.uniform(.08, .16))
    sopro(.50, .36, .45)
    poe(m.baque(120, .08, .5), TI, 1.0)
    esfrega(TI + .06, TB, .187, .30)
    # B
    sopro(TB - .02, .30, .40)
    poe(m.baque(105, .09, .5), TB + .30, 1.0)
    esfrega(TB + .36, TE, .28, .34)
    # E
    esfrega(TE, TC, .187, .30)
    # C
    sopro(TC + .10, .42, .28, 200, 1500)
    for t, k in zip(BAL, (1, .6, .34, .18)):
        n = int(.35 * SR)
        a = np.arange(n) / SR
        poe(np.sin(2 * np.pi * (150 * a + 60 * a * a)) * np.exp(-a * 13) * np.minimum(a / .002, 1), t, .75 * k)
        poe(m.baque(95, .08, .4), t, .8 * k)
        for _ in range(8):
            poe(m.gota(rng.uniform(500, 900)), t + .10 * rng.random(), .06 * k)
    # D
    esfrega(TD, TD + .42, .187, .28)
    sopro(TD + .42, .5, .30)
    n = int(1.35 * SR)
    env = np.interp(np.arange(n) / SR, (0, .25, .85, 1.35), (0, 1, .8, 0))
    poe(m.ruido(1.35, 500, 7500) * env, TD + .38, .42)
    poe(m.ruido(1.35, 150, 900) * env, TD + .42, .35)
    for _ in range(50):
        poe(m.gota(rng.uniform(400, 1300)), TD + .6 + 1.2 * rng.random(), rng.uniform(.03, .10))
    for i in range(5):
        poe(m.gota(rng.uniform(230, 420)), TD + 2.05 + .07 * i, rng.uniform(.08, .16))
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
