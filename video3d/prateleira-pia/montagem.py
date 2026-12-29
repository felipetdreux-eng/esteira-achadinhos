"""Monta o vídeo da prateleira de pia. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("O cano atrapalha", 0, 1.04, 1), ("embaixo da pia?", 1.04, 1.95, 0), ("Essa prateleira", 2.04, 2.72, 0), ("estica", 2.72, 3.16, 1),
       ("e as placas saem", 3.16, 4.18, 1), ("pra desviar", 4.18, 4.82, 0), ("do cano", 4.82, 5.40, 1), ("São dois andares", 5.44, 6.40, 1),
       ("pra organizar", 6.40, 7.25, 0), ("O link tá na bio", 7.38, 8.35, 1), ("Segue a página", 8.50, 9.14, 1), ("que todo dia tem", 9.14, 10.02, 0), ("achado novo", 10.02, 10.95, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Cano da pia", 84, BR, caixa=PR), texto("no caminho?", 92, PR, caixa=AM)
G3, G4, G5 = (texto(x, 92, PR, caixa=AM) for x in ("ajusta a largura", "desvia do cano", "2 andares"))
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TB, TC, TD = 2.3, 3.7, 5.9


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 2.2:
        cola(q, G1, W / 2, 262)
        cola(q, G2, W / 2, 388, 1 + .05 * max(0, 1 - t / .2))
    for g, a, b in ((G3, TB + .1, TC - .05), (G4, 4.85, TD - .05), (G5, TD + .1, 7.55)):
        if a <= t < b:
            cola(q, g, W / 2, 330, pula(t - a), min(1, (b - t) / .12))
    if t >= 7.7:
        cola(q, C1, W / 2, 330, pula(t - 7.7) * (1 + .025 * np.sin((t - 7.7) * 6)))
        cola(q, AV, W / 2, 1600, 1, min(1, (t - 7.7) / .4))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1490, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 2 * SR)

    def poe(s, t, v):
        i = int(t * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        n = int(d * SR)
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2, t, v)

    def sino(t, f, v, d=.08):
        n = int(.6 * SR)
        k = np.arange(n) / SR
        poe(sum(np.sin(2 * np.pi * f * h * k) * a * np.exp(-k * h / d) for h, a in ((1, 1), (2.76, .4), (5.4, .15))) * np.minimum(k / .002, 1), t, v)

    def plac(t, v, f=230):                       # placa de plástico encaixando
        poe(m.baque(f, .045, .5), t, v)
        poe(m.clique(1900), t + .004, .7 * v)

    sopro(.05, .38, .3)
    for t, v in ((.42, 1.0), (1.22, 1.1)):       # bate no cano
        poe(m.baque(95, .12, .4), t, v)
        sino(t, 420, .30 * v, .16)
        for k in range(6):                       # louça pula e volta
            tt = t + .20 + .035 * (k % 3) + .015 * k
            sino(tt, rng.uniform(1500, 2900), .07 * v, .06)
            poe(m.baque(rng.uniform(180, 260), .04, .3), tt, .25 * v)
    sopro(.95, .27, .25)
    sopro(TB - .1, .25, .25)
    sopro(TB + .1, .40, .35, 1200, 5000)         # tubo correndo
    for i in range(14):
        poe(m.clique(2600), TB + .12 + .024 * i, .10)
    poe(m.clique(1500), TB + .50, .6)
    for k in range(6):
        plac(TB + .52 + .11 * k, .75, 200 + 18 * k)
    for n in range(6):                           # placas saltam
        t = TC + .10 + .055 * n
        poe(m.clique(1500 + 120 * n), t, .6)
        poe(m.gota(320 + 60 * n), t, .30)
    sopro(TC + .15, .5, .25)
    sopro(TC + .72, .36, .30, 300, 2000)
    poe(m.baque(105, .10, .4), TC + 1.10, .9)
    for k in range(4):                           # tubos fecham
        sino(TC + 1.34 + .07 * k, 1250 + 170 * k, .16, .10)
        poe(m.clique(2300), TC + 1.34 + .07 * k, .75)
    plac(TC + 1.78, .85, 210)
    plac(TC + 1.94, .85, 240)
    sopro(TD - .1, .25, .22)
    for n, (f, si) in enumerate(((110, 0), (150, 0), (115, 0), (240, 1700), (260, 2100), (270, 2300), (190, 0), (200, 0), (250, 1900), (185, 0), (195, 0), (330, 0))):
        t = TD + .34 + .185 * n
        poe(m.baque(f, .07, .3), t, .6)
        poe(m.gota(f * 2.4), t + .01, .18)
        if si:
            sino(t, si, .09, .07)
    for tb in (3.15, 4.35):
        for k in range(8):
            t = TD + tb + .26 + .10 * (.4 + .33 * k)
            poe(m.gota(420 + 70 * k), t, .16)
            poe(m.baque(190, .04, .3), t, .22)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
