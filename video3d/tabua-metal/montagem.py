"""Monta o vídeo da tábua de metal. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Olha o estado", 0, .78, 0), ("dessa tábua!", .78, 1.62, 1), ("Troca por uma", 1.87, 2.53, 0), ("de metal", 2.53, 3.22, 1), ("que serve", 3.33, 3.75, 0),
       ("pra legume", 3.75, 4.58, 1), ("e pra fruta", 4.65, 5.38, 1), ("Sujou,", 5.53, 6.08, 0), ("lava na torneira!", 6.20, 7.28, 1), ("É fina", 7.45, 8.11, 1),
       ("e pendura", 8.11, 8.71, 0), ("pelo furo", 8.71, 9.44, 1), ("Manda pro dono", 9.53, 10.44, 0), ("da tábua velha!", 10.44, 11.36, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Sua tábua", 90, BR, caixa=PR), texto("tá desse jeito?", 92, PR, caixa=AM)
F1 = texto("de lado, some!", 76, PR, caixa=AM)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TB, TC, TDD, TE, TF, FIM = 2.8, 4.9, 6.2, 7.8, 9.8, 11.7


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.62:
        a = min(1, (1.62 - t) / .08)
        cola(q, G1, W / 2, 140, 1, a)
        cola(q, G2, W / 2, 288, 1 + .05 * max(0, 1 - t / .2), a)
    if TE + .16 <= t < TE + .78:
        cola(q, F1, W / 2, 300, pula(t - TE - .16), min(1, (TE + .78 - t) / .08))
    if t >= TF + .15:
        a = t - TF - .15
        cola(q, C1, W / 2, 215, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1680, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1560, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        n = int(d * SR)
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2, t, v)

    def metal(t, v, f=620, d=.38):
        """Chapa fina de inox: parciais desafinados."""
        n = int(1.3 * SR)
        k = np.arange(n) / SR
        s = sum(a * np.sin(2 * np.pi * f * h * k + h) * np.exp(-k * (.6 + .4 * h) / d) for h, a in ((1, 1), (1.53, .7), (2.31, .6), (3.17, .45), (4.6, .3), (6.3, .18)))
        poe(s * np.minimum(k / .001, 1), t, .20 * v)
        poe(m.clique(2400), t, .7 * v)
        poe(m.baque(150, .05, .7), t, .6 * v)

    def corte(t, v, madeira=False):
        poe(m.ruido(.05, 1500, 7500) * m.ev(int(.05 * SR), .003, .014), t - .025, .55 * v)
        if madeira:
            poe(m.baque(150, .06, .7), t, 1.0 * v)
            poe(m.clique(900), t, .6 * v)
        else:
            poe(m.clique(2900), t, .75 * v)
            poe(m.baque(210, .035, .5), t, .6 * v)
            metal(t, .22 * v, 980, .10)
    # A
    for t in (.0, .30, .58, .86):
        corte(t, 1.0, True)
        for _ in range(5):
            poe(m.gota(rng.uniform(500, 1100)), t + rng.uniform(.03, .22), rng.uniform(.04, .10))
    sopro(1.0, .24, .25)
    sopro(1.20, .30, .55, 500, 5000)
    poe(m.baque(110, .08, .9), 1.32, 1.1)
    for _ in range(8):
        poe(m.baque(rng.uniform(140, 230), .05, .5), 1.33 + .25 * rng.random(), .25)
    metal(1.56, 1.5, 520, .55)
    metal(1.70, .5, 560, .3)
    sopro(2.06, .42, .35)
    metal(2.50, .55, 600, .25)
    poe(m.baque(120, .07, .6), 2.60, .9)
    metal(2.60, .35, 640, .2)
    # B e C
    for i in range(11):
        corte(TB + .20 + .135 * i, .85 + .02 * i)
        poe(m.gota(330 + 26 * i), TB + .34 + .135 * i, .16)
    sopro(TB + 1.62, .3, .25)
    sopro(TC, .22, .22)
    poe(m.baque(105, .09, .6), TC + .24, 1.0)
    metal(TC + .24, .35, 560, .2)
    for i in range(5):
        corte(TC + .46 + .10 * i, 1.0)
        poe(m.gota(420 + 50 * i), TC + .60 + .10 * i, .22)
        for _ in range(5):
            poe(m.gota(rng.uniform(700, 1500)), TC + .5 + .1 * i + rng.uniform(0, .3), rng.uniform(.04, .11))
    # D: água na chapa
    n = int(1.55 * SR)
    env = np.minimum(np.arange(n) / (.12 * SR), 1) * np.minimum((n - np.arange(n)) / (.10 * SR), 1)
    poe(m.ruido(1.55, 700, 6500) * env, TDD + .05, .30)
    poe(m.ruido(1.55, 180, 900) * env, TDD + .05, .28)
    metal(TDD + .22, .35, 480, .25)
    for _ in range(60):
        poe(m.gota(rng.uniform(380, 1200)), TDD + .25 + 1.25 * rng.random(), rng.uniform(.03, .10))
    # E
    sopro(TE, .35, .35, 700, 6000)
    metal(TE + .22, .35, 1500, .5)
    sopro(TE + .60, .34, .40)
    for i, (t, f) in enumerate(((.98, 560), (1.20, 720), (1.40, 900))):
        if i:
            sopro(TE + t - .26, .24, .28)
        metal(TE + t, 1.05, f, .45)
        metal(TE + t + .09, .35, f * 1.06, .2)
    # F
    sopro(FIM - 1.62, .25, .35, 200, 1500)
    poe(m.baque(85, .13, .8), FIM - 1.38, 1.3)
    poe(m.clique(900), FIM - 1.38, .7)
    metal(FIM - 1.30, .35, 560, .25)
    poe(m.baque(120, .08, .6), FIM - 1.02, 1.0)
    sopro(FIM - .84, .22, .25)
    for t in (.60, .30):
        corte(FIM - t, 1.0, True)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
