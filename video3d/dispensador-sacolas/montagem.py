"""Monta o vídeo do puxa-saco. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Aí também", 0, .74, 0), ("tem a sacola", .74, 1.56, 0), ("das sacolas?", 1.56, 2.36, 1), ("Troca por um", 2.46, 3.18, 0), ("puxa-saco!", 3.18, 4.10, 1),
       ("Puxou uma", 4.22, 5.02, 0), ("sai só uma", 5.08, 5.86, 1), ("E a tela", 5.86, 6.44, 0), ("mostra", 6.44, 6.72, 0), ("quanto tem", 6.72, 7.66, 1),
       ("Manda pro", 7.86, 8.42, 0), ("puxa-saco", 8.42, 9.00, 1), ("da turma!", 9.00, 10.1, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Tu também tem a", 84, BR, caixa=PR), texto("sacola das sacolas?", 80, PR, caixa=AM)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TB, TC, TDD, TE, TF = 2.7, 3.7, 4.5, 6.3, 8.1
PUXA_D, PUXA_E, PUXA_F = (.02, .56, 1.08), (.10, .52, .94, 1.30), (.0, .26, .52, .78)


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 2.25:
        a = min(1, (2.25 - t) / .08)
        cola(q, G1, W / 2, 175, 1, a)
        cola(q, G2, W / 2, 312, 1 + .05 * max(0, 1 - t / .2), a)
    if t >= TF + .35:
        a = t - TF - .35
        cola(q, C1, W / 2, 150, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1715, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1650 if t < TB else 1600, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 2 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        n = int(d * SR)
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2, t, v)

    def plastico(t, d, v):
        """Barulhinho de sacola: chiado agudo cheio de estalinhos."""
        n = int(d * SR)
        poe(m.ruido(d, 3000, 9000) * np.sin(np.linspace(0, np.pi, n)) ** .7 * (.4 + .6 * np.abs(np.sin(np.linspace(0, d * 60, n)))), t, .35 * v)
        for _ in range(int(d * 90)):
            poe(m.clique(rng.uniform(3000, 7000)), t + d * rng.random(), rng.uniform(.1, .6) * v)

    def puxada(t, s, v=1.0):
        plastico(t + .02, .34 * s, .40 * v)
        sopro(t + .05, .34 * s, .30 * v, 700, 5000)
        poe(m.gota(420), t + .40 * s, .75 * v)               # escapa do elástico
        poe(m.baque(150, .06, .7), t + .46 * s, .85 * v)     # abre inteira
        sopro(t + .44 * s, .22, .40 * v, 250, 2200)
    poe(m.baque(105, .10, .5), 0, .9)
    plastico(0, 1.5, .28)
    for i in range(16):                                      # engolindo: escadinha de pops
        t = .06 + .082 * i
        sopro(t, .20, .12, 600, 3800)
        poe(m.gota(250 + 24 * i), t + .50, .50)
        poe(m.baque(170, .04, .5), t + .51, .30)
    plastico(1.45, .5, .30)
    sopro(1.82, .44, .40)
    poe(m.gota(180), 2.28, 1.0)
    poe(m.baque(95, .11, .4), 2.29, 1.2)
    sopro(TB - .02, .30, .50)
    poe(m.clique(1900), TB + .26, 1.0)
    poe(m.baque(110, .09, .4), TB + .26, 1.0)
    for a in (.42, .80):
        sopro(TB + a, .30, .16, 300, 1800)
    for a in (.16, .46):
        sopro(TC + a - .18, .20, .30)
        poe(m.gota(230 + 200 * a), TC + a, .80)
        poe(m.baque(130, .07, .5), TC + a + .01, .7)
        plastico(TC + a, .16, .30)
    for a in PUXA_D:
        puxada(TDD + a, 1.0)
    for i, a in enumerate(PUXA_E):
        puxada(TE + a, .83, .62)
        poe(m.gota(520 - 70 * i), TE + a + .22, .45)
    for a in PUXA_F:
        puxada(TF + a, .83, .70)
        sopro(TF + a + .5, .5, .20, 300, 1800)
    sopro(dur - .42, .40, .45)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
