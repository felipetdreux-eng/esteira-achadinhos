"""Monta o vídeo do descascador. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import golpes as g  # noqa: E402

W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Ainda briga", 0, .82, 0), ("com o ralador?", .82, 1.45, 1), ("Esse descascador", 1.67, 2.45, 0), ("faz 2 trabalhos:", 2.45, 3.80, 1),
       ("tira a casca", 3.89, 4.64, 1), ("e faz tirinha!", 4.64, 5.50, 1), ("Cenoura,", 6.05, 6.49, 1), ("pepino,", 6.49, 6.98, 1), ("sai tudo", 7.02, 7.45, 0),
       ("fininho", 7.45, 8.05, 1), ("É de aço inox!", 8.13, 9.05, 1), ("Manda pra quem", 9.18, 9.73, 0), ("já ralou o dedo!", 9.73, 10.68, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Ainda briga", 92, BR, caixa=PR), texto("com o ralador?", 92, PR, caixa=AM)
F1, F2 = texto("lâmina de tirinha", 72, PR, caixa=AM), texto("lâmina de casca", 72, PR, caixa=AM)
G3 = texto("PÁ!", 150, AM, 14)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TI, TB, TC, TD, TE, TF, TG, TH, FIM = 1.14, 1.6, 3.0, 4.1, 5.0, 6.8, 8.4, 9.4, 11.0


def estrela(r):
    n = 2 * r
    y, x = np.mgrid[-r:r, -r:r] / r
    a = np.exp(-(np.abs(x) * np.abs(y)) * 160) * np.clip(1 - np.hypot(x, y), 0, 1) ** 1.6 + np.exp(-(x * x + y * y) * 90)
    q = np.full((n, n, 4), 255, np.uint8)
    q[..., 3] = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(q, "RGBA")


EST = estrela(130)


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < .80:                                   # sai antes de o descascador pular
        a = min(1, (.80 - t) / .08)
        cola(q, G1, W / 2, 262, 1, a)
        cola(q, G2, W / 2, 412, 1 + .05 * max(0, 1 - t / .2), a)
    if TI <= t < TI + .34:
        cola(q, G3, W / 2 - 250, 470, pula(t - TI) * 1.05, min(1, (TI + .34 - t) / .08))
    if TC + .06 <= t < TC + .48:
        cola(q, F1, W / 2, 330, pula(t - TC - .06), min(1, (TC + .48 - t) / .06))
    if TC + .58 <= t < TD:
        cola(q, F2, W / 2, 330, pula(t - TC - .58))
    for t0, x, y in BRILHO:
        u = (t - TG - t0) / .34
        if 0 < u < 1:
            cola(q, EST, x, y, 1.5 * np.sin(np.pi * u) ** .8)
    if t >= TH + .15:
        a = t - TH - .15
        cola(q, C1, W / 2, 262, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1700, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1585, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


BRILHO = [(.40, 560, 380), (.58, 890, 470), (.72, 500, 900)]


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def metal(t, v, f=620, d=.38):
        n = int(1.3 * SR)
        k = np.arange(n) / SR
        s = sum(a * np.sin(2 * np.pi * f * h * k + h) * np.exp(-k * (.6 + .4 * h) / d) for h, a in ((1, 1), (1.53, .7), (2.31, .6), (3.17, .45), (4.6, .3), (6.3, .18)))
        poe(s * np.minimum(k / .001, 1), t, .20 * v)
        poe(m.clique(2400), t, .7 * v)

    def passada(t, d, v, tirinha):
        """Chiado da lâmina correndo; tirinha tem os dentinhos."""
        n = int(d * SR)
        k = np.arange(n) / SR
        s = m.ruido(d, 1300 if tirinha else 800, 7000 if tirinha else 4500) * np.sin(np.linspace(0, np.pi, n)) ** .6
        s *= .55 + .45 * np.sign(np.sin(2 * np.pi * np.cumsum(np.linspace(50, 120, n)) / SR)) if tirinha else 1
        poe(s, t, .50 * v)
        poe(m.gota(620 if tirinha else 440), t + d, .32 * v)
        poe(m.clique(2600), t + d, .5 * v)
        for _ in range(9 if tirinha else 3):
            poe(m.baque(rng.uniform(170, 280), .04, .5), t + d + rng.uniform(.10, .5), rng.uniform(.05, .13) * v)
    # A: cenoura no ralador (2,9 idas por segundo)
    for i in range(7):
        t = i / 5.8
        if t < TI - .05:
            d = .15
            n = int(d * SR)
            poe(m.ruido(d, 700, 5200) * np.sin(np.linspace(0, np.pi, n)) * (.6 + .4 * np.sign(np.sin(np.arange(n) / SR * 2 * np.pi * 95))), t, .50 if i % 2 else .38)
            metal(t + .02, .18, 380, .08)
    metal(.74, .30, 1500, .3)
    sopro(.70, .28, .35)
    sopro(.94, .22, .50, 500, 5000)
    poe(m.baque(100, .10, .9), TI, 1.2)
    metal(TI, 1.5, 430, .45)
    metal(TI + .05, .7, 700, .3)
    sopro(TI + .05, .4, .35)
    # B, D, E, F: cada passada no tempo da simulação
    poe(m.baque(115, .08, .6), TB + .13, 1.0)
    metal(TB + .13, .12, 1900, .25)
    for gs, sim0, a, b in ((g.CEN, TB, 0, 1.4), (g.CEN, TD - 1.4, 1.4, 2.3), (g.CEN, TE - 2.3, 2.3, 4.1), (g.PEP, TF - .44, .44, 2.04)):
        for tp, t0, t1, *_ in gs:
            if a <= t0 < b:
                passada(sim0 + t0, t1 - t0, 1.0, tp)
                sopro(sim0 + t0 - .12, .12, .16)
    # C
    sopro(TC - .05, .25, .25)
    metal(TC + .10, .45, 1500, .35)
    sopro(TC + .44, .26, .42)
    metal(TC + .62, .55, 1250, .35)
    # G
    sopro(TG, .5, .42, 500, 5000)
    for t, f in ((.42, 1900), (.60, 2500), (.74, 3200)):
        metal(TG + t, .42, f, .45)
    # H
    for _ in range(46):
        poe(m.baque(rng.uniform(150, 260), .04, .5), TH + .55 * rng.random() ** 1.3, rng.uniform(.06, .18))
    sopro(TH + 1.00, .30, .42)
    sopro(TH + 1.14, .22, .30, 200, 1500)
    poe(m.baque(95, .10, .8), TH + 1.36, 1.1)
    metal(TH + 1.36, .9, 430, .35)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
