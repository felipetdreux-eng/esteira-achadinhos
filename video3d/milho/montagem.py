"""Monta o vídeo do debulhador de milho. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py.
A voz é a original sem o trecho "da espiga de uma só vez": ele tira uma faixa por passada."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Debulhador", 0, .86, 1), ("de milho", .86, 1.40, 1), ("em aço inox", 1.40, 2.18, 0), ("pra tirar grãos", 2.18, 2.90, 0), ("rápido", 2.90, 3.5, 1),
       ("Feito em aço inox", 3.64, 4.66, 0), ("resistente", 4.66, 5.42, 1), ("remove", 5.52, 5.76, 0), ("todos os grãos", 5.76, 6.70, 1), ("sem esforço", 6.70, 7.66, 1),
       ("O link tá na bio", 7.84, 8.70, 1), ("Segue a página", 8.90, 9.76, 1), ("que todo dia", 9.76, 10.52, 0), ("tem achado novo", 10.52, 11.4, 0)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Milho na faca?", 88, BR, caixa=PR), texto("Nunca mais", 96, PR, caixa=AM)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 2.6:
        cola(q, G1, W / 2, 285)
        cola(q, G2, W / 2, 418, 1 + .05 * max(0, 1 - t / .2))
    if t >= 8.0:
        cola(q, C1, W / 2, 262, pula(t - 8.0) * (1 + .025 * np.sin((t - 8.0) * 6)))
        cola(q, AV, W / 2, 1590, 1, min(1, (t - 8.0) / .4))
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

    def graos(t, d, n, v):
        for _ in range(n):
            u = t + d * rng.random()
            poe(m.gota(rng.uniform(420, 980)), u, rng.uniform(.3, 1) * v)
            poe(m.clique(rng.uniform(1100, 2600)), u + .01, rng.uniform(.3, 1) * v * .7)
    for a, b in ((0.02, .95), (1.45, 2.25), (2.75, 3.55)):
        graos(a, b - a, int(62 * (b - a)), .16)
        sopro(a, b - a, .16, 900, 5000)
        sopro(b + .1, .38, .18)
        graos(b, .35, 12, .08)
    sopro(3.65, .45, .32)
    for i, f_ in enumerate((2093, 2637, 3136)):
        n = int(.9 * SR)
        poe(np.sin(2 * np.pi * f_ * np.arange(n) / SR) * m.ev(n, .003, .22), 4.55 + .06 * i, .08)
    sopro(5.65, .35, .28)
    graos(5.76, 2.0, 70, .15)
    sopro(5.8, 1.9, .10, 900, 5000)
    graos(7.95, 1.95, 110, .10)
    sopro(9.55, .4, .25)
    poe(m.baque(110, .10, .4), 9.95, .9)
    poe(m.clique(2300), 9.96, .7)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
