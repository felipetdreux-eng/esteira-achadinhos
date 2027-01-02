"""Monta o vídeo do aromatizador. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Abriu a sapateira", 0, 1.40, 0), ("e quase desmaiou?", 1.40, 2.56, 1), ("Gruda esse disco", 2.66, 3.74, 1), ("lá dentro!", 3.74, 4.58, 0),
       ("O perfume sai", 4.76, 5.46, 0), ("pelos furinhos.", 5.46, 6.46, 1), ("Vai no armário,", 6.62, 7.56, 1), ("na gaveta", 7.60, 8.37, 1),
       ("e no banheiro.", 8.38, 9.38, 1), ("Manda pra quem", 9.54, 10.42, 0), ("tem chulé!", 10.42, 11.48, 1)]
sp = {(t, k): texto(t, 88 if len(t) > 16 else 100 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Abriu a sapateira", 80, BR, caixa=PR), texto("e quase desmaiou?", 80, PR, caixa=AM)
R1 = texto("virou jardim!", 84, PR, caixa=AM)
LUG = [(6.8, 7.9, texto("no armário", 80, PR, caixa=AM)), (7.9, 8.7, texto("na gaveta", 80, PR, caixa=AM)), (8.7, 9.7, texto("no banheiro", 80, PR, caixa=AM))]
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)
TI = 1.5
GRUDA = [2.6 + .42, 2.6 + .86]
DEP = [6.8 + .20, 6.8 + .42, 6.8 + .64]
GAV, VASO, SUSTO = 7.9 + .40, 8.7 + .36, 9.7 + .95


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.52:
        cola(q, G1, W / 2, 312)
        cola(q, G2, W / 2, 440, 1 + .05 * max(0, 1 - t / .2))
    if 3.3 <= t < 4.9:
        cola(q, R1, W / 2, 330, pula(t - 3.3))
    for a, b, im_ in LUG:
        if a <= t < b:
            cola(q, im_, W / 2, 215, pula(t - a + .06))
    if t >= 9.9:
        cola(q, C1, W / 2, 330, pula(t - 9.9) * (1 + .025 * np.sin((t - 9.9) * 6)))
    if t >= 9.7:
        cola(q, AV, W / 2, 1745, 1, min(1, (t - 9.7) / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1640 if t < 2.6 or t >= 9.7 else 1560 if t >= 7.9 else 1490, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def sino(t, v, f, d=.30):
        a = np.arange(int(1.0 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * w * np.exp(-a * h / d) for h, w in ((1, 1), (2.76, .35), (5.4, .12))) * np.minimum(a / .002, 1), t, v)

    def ploc(t, v, f=520):
        poe(m.baque(150, .07, .6), t, .9 * v)
        poe(m.clique(1300), t, .7 * v)
        poe(m.gota(f), t + .02, .6 * v)

    def bolha(t, v, f0, f1, d=.16):
        a = np.arange(int(d * SR)) / SR
        f = f0 + (f1 - f0) * a / d
        poe(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * a / d) ** .7, t, v)
    # A: nuvem borbulhando e moscas
    a = np.arange(int(1.9 * SR)) / SR
    mo = np.sin(2 * np.pi * np.cumsum(205 + 22 * np.sin(2 * np.pi * 1.7 * a) + 8 * np.sin(2 * np.pi * 9 * a)) / SR)
    mo = np.sign(mo) * np.abs(mo) ** .6 * (.5 + .5 * np.sin(2 * np.pi * 1.1 * a) ** 2) * np.clip((1.9 - a) / .35, 0, 1)
    poe(mo, 0, .045)
    for _ in range(11):
        t = 1.4 * rng.random()
        bolha(t, .09, rng.uniform(90, 150), rng.uniform(190, 300), rng.uniform(.10, .2))
    sopro(.78, .36, .14, 300, 1800)
    sopro(1.14, .38, .24, 500, 4500)
    ploc(TI, .78, 480)
    n = int(.9 * SR)
    poe(m.ruido(.9, 350, 5200) * np.minimum(np.arange(n) / (.03 * SR), 1) * np.exp(-np.arange(n) / SR / .28), TI + .03, .42)
    for k, f in enumerate((1047, 1319, 1568, 2093, 2637)):
        sino(TI + .22 + .075 * k, .12, f)
    # B: mais dois grudam, flores brotam
    for t, f in zip(GRUDA, (560, 660)):
        sopro(t - .32, .34, .22)
        ploc(t, .70, f)
    for i in range(13):
        t = 2.6 + (.55 if i < 7 else 1.0) + .07 * ((i * 3) % 7)
        bolha(t, .10, 420 + 40 * i, 800 + 60 * i, .09)
    for k, f in enumerate((1319, 1568, 2093)):
        sino(3.95 + .09 * k, .08, f)
    # C: três sopradas
    for a_ in (.16, .72, 1.28):
        sopro(4.9 + a_ - .05, .52, .26, 700, 6000)
        sino(4.9 + a_ + .05, .05, rng.choice((1568, 1976, 2349)))
    # D, E, F
    for k, t in enumerate(DEP):
        ploc(t, .38 if k == 0 else .5, (560, 660, 784)[k])
    n = int(.26 * SR)
    poe(m.ruido(.26, 180, 1500) * np.linspace(.4, 1, n), 7.9, .36)
    poe(m.baque(95, .08, .5), 8.16, .45)
    poe(m.baque(85, .09, .5), GAV, .65)
    sopro(GAV, .25, .22, 250, 1600)
    sopro(VASO - .32, .32, .24)
    ploc(VASO, .8, 880)
    sino(VASO + .01, .09, 1175, .12)
    # G: o chulé espia e foge
    bolha(9.98, .20, 130, 420, .26)
    bolha(SUSTO - .10, .13, 500, 900, .10)
    sopro(SUSTO - .04, .75, .42, 500, 5000)
    bolha(SUSTO + .05, .12, 800, 260, .40)
    for k, f in enumerate((1568, 2093, 2637)):
        sino(SUSTO + .30 + .08 * k, .07, f)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
