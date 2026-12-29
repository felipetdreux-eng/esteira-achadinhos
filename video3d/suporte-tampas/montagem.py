"""Monta o vídeo do suporte de tampas. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Abriu o armário", 0, 1.04, 0), ("e a tampa caiu?", 1.04, 1.92, 1), ("Nesse suporte", 2.0, 2.95, 0), ("cada tampa", 3.06, 3.74, 1), ("tem o seu lugar", 3.74, 4.66, 0),
       ("Escorre prato", 4.90, 5.78, 1), ("e segura", 5.78, 6.22, 0), ("até livro", 6.22, 7.05, 1), ("O link tá na bio", 7.28, 8.25, 1),
       ("Segue a página", 8.40, 9.10, 1), ("que todo dia", 9.10, 9.94, 0), ("tem achado novo", 9.94, 10.95, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Tampa de panela", 84, BR, caixa=PR), texto("caindo do armário?", 84, PR, caixa=AM)
G3, G4, G5 = (texto(x, 92, PR, caixa=AM) for x in ("6 vãos", "escorre em pé", "vai pra mesa"))
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TB, TC, TD, TE = 2.3, 4.9, 6.2, 7.5


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 2.2:
        cola(q, G1, W / 2, 215)
        cola(q, G2, W / 2, 365, 1 + .05 * max(0, 1 - t / .2))
    for g, a, b in ((G3, TB + .25, 3.25), (G4, TC + .1, TD - .05), (G5, TD + .1, TE - .05)):
        if a <= t < b:
            cola(q, g, W / 2, 300, pula(t - a), min(1, (b - t) / .12))
    if t >= 7.65:
        cola(q, C1, W / 2, 270, pula(t - 7.65) * (1 + .025 * np.sin((t - 7.65) * 6)))
        cola(q, AV, W / 2, 1600, 1, min(1, (t - 7.65) / .4))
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
        n = int(.7 * SR)
        k = np.arange(n) / SR
        poe(sum(np.sin(2 * np.pi * f * h * k) * a * np.exp(-k * h / d) for h, a in ((1, 1), (2.76, .4), (5.4, .15))) * np.minimum(k / .002, 1), t, v)

    def encaixa(t, i, v, tipo):
        """i = vão: peça grande soa mais grave."""
        poe(m.baque(130 + 16 * i, .06, .4), t, .75 * v)
        poe(m.clique(1500 + 90 * i), t + .003, .6 * v)
        if tipo == "tampa":
            sino(t, 900 + 170 * i, .20 * v, .13)
        elif tipo == "prato":
            sino(t, 1900 + 210 * i, .13 * v, .07)

    for k in range(6):                              # tampas caindo do armário
        t = .45 + .31 * k
        if t > .6:
            sopro(t - .52, .30, .16, 500, 2600)
            sino(t - .50, 1300 - 90 * k, .07, .06)
        sopro(max(0, t - .28), .26, .22)
        encaixa(t, 5 - k, 1.0, "tampa")
    sopro(TB - .08, .26, .25)
    poe(m.baque(95, .12, .45), TB + .20, 1.1)
    sopro(TB + .25, .7, .15, 300, 1600)
    sopro(TB + .60, .45, .25)
    for i in range(6):
        encaixa(TB + 1.0 + .10 * i, i, .85, "tampa")
    sopro(TB + 1.72, .40, .32, 700, 4500)
    sino(TB + 1.74, 1500, .10, .12)
    sopro(TB + 2.18, .28, .28)
    encaixa(TB + 2.46, 3, 1.1, "tampa")
    n = int(1.15 * SR)                              # chuveirinho
    poe(m.ruido(1.15, 1800, 8000) * np.minimum(1, np.linspace(0, 12, n)) * np.linspace(1, .25, n), TC, .16)
    for _ in range(46):
        poe(m.gota(rng.uniform(600, 1500)), TC + 1.25 * rng.random(), rng.uniform(.04, .14))
    sopro(TD - .06, .22, .2)
    for i in range(6):                              # livros
        t = TD + .14 + .125 * i
        poe(m.baque(120 + 12 * i, .07, .55), t, .85)
        poe(m.clique(1100 + 60 * i), t + .004, .35)
    sopro(TE - .05, .25, .22)
    for n in range(2):
        poe(m.baque(100 + 20 * n, .10, .4), TE + .16 + .14 * n, .9)
        for i in range(6):
            encaixa(TE + .62 + .30 * n + .085 * i, i, .65, "tampa" if n else "prato")
            for tb in (2.0, 3.0):
                t = TE + tb + .09 * i + .16 * n
                poe(m.gota(420 + 60 * i), t, .10)
                encaixa(t + .40, i, .38, "tampa" if n else "prato")
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
