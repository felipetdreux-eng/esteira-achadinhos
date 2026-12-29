"""Monta o vídeo das toucas elásticas. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Que tampa serve", 0, 1.20, 0), ("em meia", 1.20, 1.64, 0), ("melancia?", 1.64, 2.36, 1), ("Essa aqui!", 2.44, 3.24, 1), ("É uma touca", 3.24, 4.02, 0), ("elástica", 4.02, 4.74, 1),
       ("Estica", 4.82, 5.60, 1), ("abraça a borda", 5.70, 6.62, 1), ("e pronto!", 6.62, 7.36, 0), ("Serve", 7.52, 7.78, 0), ("na tigela", 7.78, 8.44, 1), ("no prato", 8.44, 8.94, 1), ("e na travessa", 8.94, 9.90, 1),
       ("Manda pra quem", 10.02, 10.64, 0), ("guarda melancia", 10.64, 11.28, 0), ("aberta!", 11.28, 12.0, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Cadê a tampa", 92, BR, caixa=PR), texto("dessa melancia?", 90, PR, caixa=AM)
SEL = [(texto(x, 88, PR, caixa=AM), a, b) for x, a, b in (("fica redonda", 3.76, 4.24), ("fica quadrada", 4.56, 5.04), ("fica oval", 5.08, 5.50))]
PLOC = texto("PLOC!", 150, AM, 14)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TB, TC, TD, TE, TS = 3.5, 5.9, 7.7, 10.3, 2.40
ESTALOS = (TS, TC + .78, TD + .70, TD + 1.30, TD + 1.90)


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.78:
        a = min(1, (1.78 - t) / .1)
        cola(q, G1, W / 2, 215, 1, a)
        cola(q, G2, W / 2, 368, 1 + .05 * max(0, 1 - t / .2), a)
    for g, a, b in SEL:
        if a <= t < b:
            cola(q, g, W / 2, 330, pula(t - a), min(1, (b - t) / .08))
    for i, e in enumerate(ESTALOS[:2]):
        fim = e + (.30, .55)[i]
        if e <= t < fim:
            cola(q, PLOC, W / 2, 340 if i == 0 else 380, pula(t - e), min(1, (fim - t) / .08))
    if t >= TE + .1:
        a = t - TE - .1
        cola(q, C1, W / 2, 265, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1680, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1590 if t < TB or t >= TE else 1500, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 2 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        n = int(d * SR)
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2, t, v)

    def sino(t, f, v, d=.10):
        n = int(.7 * SR)
        k = np.arange(n) / SR
        poe(sum(np.sin(2 * np.pi * f * h * k) * a * np.exp(-k * h / d) for h, a in ((1, 1), (2.76, .4), (5.4, .15))) * np.minimum(k / .002, 1), t, v)

    def plastico(t, d, n, v):
        for _ in range(n):
            poe(m.clique(rng.uniform(2600, 5600)), t + d * rng.random(), rng.uniform(.2, 1) * v)

    def elastico(t, d, f0, f1, v):
        """Borracha esticando: o tom sobe (ou desce) com um tremidinho."""
        n = int(d * SR)
        k = np.arange(n) / SR
        fr = f0 + (f1 - f0) * (k / d) ** 1.4 + 14 * np.sin(2 * np.pi * 22 * k)
        fa = 2 * np.pi * np.cumsum(fr) / SR
        poe((np.sin(fa) + .35 * np.sin(2 * fa)) * np.sin(np.pi * k / d) ** .6, t, v)

    def ploc(t, v=1.0):
        poe(m.baque(150, .07, .5), t, 1.2 * v)
        poe(m.gota(360), t, .8 * v)
        poe(m.clique(1500), t, .9 * v)
        n = int(.30 * SR)
        k = np.arange(n) / SR
        poe(np.sin(2 * np.pi * (210 * k + 5 * np.sin(2 * np.pi * 17 * k))) * np.exp(-k / .08), t + .01, .45 * v)
        plastico(t, .30, 26, .14 * v)
    # A: tampas batem e escorregam
    for t, f, v in ((.0, 900, .5), (.20, 1050, .4), (.55, 780, .3)):
        poe(m.baque(170, .06, .5), t, .8 * v * 2)
        sino(t, f, .30 * v * 2, .16)
    sopro(.22, .35, .22)
    sino(.80, 640, .30, .22)
    poe(m.baque(110, .07, .4), .80, .7)
    for t, v in ((.54, .9), (.72, .5), (1.22, .8), (1.02, .6), (1.14, .4)):
        poe(m.baque(230, .05, .5), t, v)
        poe(m.clique(1600), t, .5 * v)
    sopro(.72, .35, .2)
    sopro(1.53, .45, .38)
    poe(m.baque(240, .05, .5), 1.74, .7)
    elastico(1.97, .30, 180, 520, .22)
    plastico(1.97, .35, 40, .14)
    ploc(TS, 1.15)
    for t, v in ((2.93, .9), (3.24, .5)):
        poe(m.gota(300), t, .6 * v)
        poe(m.baque(210, .06, .4), t, .8 * v)
        plastico(t, .12, 10, .12)
    # B: estica e encolhe
    for a, d, f0, f1 in ((.20, .26, 170, 480), (.68, .24, 470, 190), (1.02, .26, 190, 430), (1.52, .26, 300, 620), (1.90, .28, 560, 360)):
        elastico(TB + a, d, f0, f1, .26)
        plastico(TB + a, .30, 26, .12)
        poe(m.gota(260 + f1 * .3), TB + a + d * .8, .40)
    # C
    elastico(TC + .14, .30, 170, 500, .2)
    plastico(TC + .14, .55, 40, .12)
    sopro(TC + .42, .36, .3)
    ploc(TC + .78, 1.1)
    # D
    for i, a in enumerate((.70, 1.30, 1.90)):
        sopro(TD + a - .5, .3, .24)
        elastico(TD + a - .33, .24, 180 + 30 * i, 480 + 60 * i, .18)
        ploc(TD + a, 1.0)
        sino(TD + a, 880 * 2 ** (i * 4 / 12), .10, .14)
    # E: toucas pousam, a de cima escapa
    for a in (.20, .33, .46):
        poe(m.baque(200, .05, .7), TE + a, .5)
        plastico(TE + a, .10, 12, .12)
    s = dur - .92
    elastico(s - .20, .20, 260, 560, .22)
    poe(m.gota(520), s, .9)
    poe(m.baque(170, .06, .5), s, .8)
    sopro(s, .45, .34)
    poe(m.baque(200, .05, .7), s + .62, .5)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
