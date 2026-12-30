"""Monta o vídeo do organizador de gaveta. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Só achou", 0, .82, 0), ("um pé da meia?", .82, 1.94, 1), ("Nesse", 2.02, 2.38, 0), ("organizador", 2.38, 3.12, 0), ("cada par tem", 3.20, 4.12, 1),
       ("a sua divisória", 4.12, 4.92, 0), ("Cabe calcinha", 5.00, 5.96, 0), ("cueca", 6.04, 6.66, 1), ("e a tela", 6.78, 7.16, 0), ("mostra tudo", 7.16, 8.06, 1),
       ("Vazio", 8.26, 8.86, 0), ("ele dobra!", 8.94, 9.58, 1), ("Manda pra quem", 9.70, 10.40, 0), ("usa meia trocada!", 10.40, 11.62, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Só achou", 90, BR, caixa=PR), texto("um pé da meia?", 92, PR, caixa=AM)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TB, TC, TDD, TE, TF = 2.8, 5.2, 7.1, 8.5, 9.9


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.95:
        a = min(1, (1.95 - t) / .08)
        cola(q, G1, W / 2, 130, 1, a)
        cola(q, G2, W / 2, 275, 1 + .05 * max(0, 1 - t / .2), a)
    if t >= TF + .15:
        a = t - TF - .15
        cola(q, C1, W / 2, 200, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1690, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1575, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 2 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        n = int(d * SR)
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2, t, v)

    def fofo(t, v, f=170):
        """Rolinho de meia caindo no vão."""
        poe(m.baque(f, .05, .5), t, v)
        poe(m.gota(f * 2.1), t + .004, .55 * v)

    def madeira(t, v):
        poe(m.baque(85, .13, .8), t, v)
        poe(m.baque(170, .06, .5), t + .004, .6 * v)
        poe(m.clique(1100), t, .7 * v)

    def tapa(t, v):
        poe(m.baque(140, .07, 1.0), t, v)
        sopro(t - .02, .14, .5 * v, 900, 6000)
    # A
    madeira(.07, .9)
    sopro(0, .5, .45, 300, 2600)
    for _ in range(12):
        poe(m.baque(rng.uniform(120, 200), .05, .5), .05 + .5 * rng.random(), rng.uniform(.12, .3))
    poe(m.baque(90, .10, .4), .60, .9)
    sopro(.58, .40, .55)
    for t in (1.02, 1.12):
        sopro(t - .24, .24, .28)
        madeira(t, .85)
    for i in range(14):
        poe(m.gota(420 + 25 * i), .92 + .02 * i, .14)          # enrolando no ar
    for n in range(28):                                         # escadinha de plofs
        fofo(1.40 + .040 * n, .62 if n % 2 else .48, 135 + 6 * (n // 2))
    # B
    for i, t0 in enumerate((-.10, .66, 1.38)):
        b = TB + t0
        if i:
            sopro(b - .02, .18, .28)
            poe(m.baque(150, .05, .8), b + .14, .45)
        sopro(b + .24, .36, .38, 600, 4200)
        for k in (0, 1):
            sopro(b + .60 + .05 * k, .28, .22)
            fofo(b + .90 + .05 * k, .95, 165 + 25 * i + 25 * k)
    # C
    for i, t0 in enumerate((0, .92)):
        b = TC + t0
        if i:
            sopro(b - .16, .22, .35)
        for k in range(3):
            poe(m.ruido(.12, 900, 6500) * m.ev(int(.12 * SR), .004, .035), b + .27 + .133 * k, .45)
            poe(m.gota(360 + 110 * k), b + .30 + .133 * k, .28)
        sopro(b + .70, .22, .28)
        fofo(b + .90, 1.0, 150 + 30 * i)
    # D
    sopro(TDD, .5, .22, 300, 2000)
    for v in range(3):
        for k in (0, 1):
            fofo(TDD + .30 + .13 * v + .06 * k, .80, 165 + 22 * v + 14 * k)
    # E
    for i in range(3):
        poe(m.gota(300 + 80 * i), TE + .02 + .05 * i, .35)
    for i, t in enumerate((.62, .80, .98)):
        sopro(TE + t - .22, .22, .30)
        tapa(TE + t, 1.05)
        poe(m.gota(260 + 90 * i), TE + t + .01, .4)
    # F
    for n in range(4):
        fofo(TF + .10 + .05 * n, .6, 200 + 14 * n)
    sopro(TF + .60, .34, .45, 200, 1500)
    madeira(TF + .92, 1.35)
    for t, v in ((1.24, .55), (1.50, .85)):
        madeira(TF + t, v)
        madeira(TF + t + .11, .5 * v)
    sopro(dur - .50, .50, .55)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
