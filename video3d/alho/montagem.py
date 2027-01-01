"""Monta o vídeo do moedor de alho. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Moedor de alho", 0, .80, 1), ("manual", .80, 1.35, 0), ("pique", 1.46, 1.84, 0), ("em segundos", 1.84, 2.38, 1), ("sem cheiro", 2.38, 3.12, 1),
       ("Pica", 3.32, 3.90, 1), ("fatia", 3.94, 4.34, 1), ("ou mói o alho", 4.34, 5.14, 1), ("sem deixar cheiro", 5.14, 6.0, 0), ("na mão", 6.0, 6.60, 1),
       ("O link tá na bio", 6.82, 7.75, 1), ("Segue a página", 8.0, 8.76, 1), ("que tem mais achado", 8.76, 9.56, 0), ("assim todo dia", 9.56, 10.5, 0)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Alho picado", 88, BR, caixa=PR), texto("numa batida só", 84, PR, caixa=AM)
G3 = texto("TÁ!", 150, AM, 14)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
BATE = .62


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < BATE or .95 < t < 2.0:
        cola(q, G1, W / 2, 285)
        cola(q, G2, W / 2, 415, 1 + .05 * max(0, 1 - t / .2))
    if BATE <= t < .95:
        cola(q, G3, W / 2, 470, pula(t - BATE) * 1.05)
    if t >= 7.1:
        cola(q, C1, W / 2, 262, pula(t - 7.1) * (1 + .025 * np.sin((t - 7.1) * 6)))
        cola(q, AV, W / 2, 1590, 1, min(1, (t - 7.1) / .4))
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

    def crocante(t, d, n, v):
        for _ in range(n):
            poe(m.clique(rng.uniform(1300, 3600)), t + d * rng.random(), rng.uniform(.3, 1) * v)

    def tampa(t, v):
        poe(m.baque(105, .09, .5), t, v)
        poe(m.clique(1700), t + .004, .9 * v)
        poe(m.clique(2500), t + .03, .5 * v)
    sopro(.38, .30, .35)
    tampa(BATE, 1.1)
    crocante(BATE, .12, 14, .45)
    crocante(BATE + .15, .75, 60, .16)          # cubinho no vidro
    crocante(2.05, .62, 70, .22)                # atravessando a grade
    sopro(2.75, .55, .22, 300, 2000)
    crocante(2.85, .6, 26, .10)
    sopro(3.5, .4, .28)
    poe(m.gota(420), 3.78, .35)
    sopro(5.3, .45, .32)
    for i in range(16):
        poe(m.gota(rng.uniform(300, 620)), 5.42 + .35 * rng.random(), rng.uniform(.10, .24))
    crocante(5.95, .75, 60, .16)
    for _ in range(20):
        t = 7.15 + 1.75 * rng.beta(1.6, 1.8)
        poe(m.baque(rng.uniform(120, 190), .05, .3), t, rng.uniform(.12, .32))
    tampa(8.97, .7)
    tampa(9.57, .7)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
