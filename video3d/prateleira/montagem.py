"""Monta o vídeo da prateleira de metal. A base entra com as cenas na ordem A, C, B, D (a voz fala da medida antes do metal). Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Como dobrar", 0, .90, 1), ("o espaço", .90, 1.30, 0), ("do seu armário", 1.30, 2.10, 1), ("rapidamente", 2.10, 3.16, 0),
       ("Ela é expansível", 3.20, 4.12, 1), ("e se ajusta", 4.12, 4.80, 0), ("perfeitamente", 4.80, 5.64, 1), ("ao tamanho", 5.64, 6.02, 0),
       ("que você precisa", 6.02, 6.90, 1), ("no seu armário", 6.90, 7.80, 0), ("O link tá na bio", 8.0, 8.90, 1), ("Segue a página", 9.16, 9.88, 1),
       ("que tem mais achado", 9.88, 10.86, 0), ("assim todo dia", 10.86, 11.9, 0)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Metade do teu armário", 72, BR, caixa=PR), texto("tá VAZIA", 100, PR, caixa=AM)
G3 = texto("+1 andar", 104, PR, caixa=AM)
G4 = texto("de 50 a 85 cm", 88, PR, caixa=AM)
G5 = texto("metal resistente", 88, PR, caixa=AM)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < .95:
        cola(q, G1, W / 2, 290)
        cola(q, G2, W / 2, 425)
    elif t < 3.4:
        cola(q, G3, W / 2, 380, pula(t - .95))
    if 3.55 <= t < 5.8:
        cola(q, G4, W / 2, 420, pula(t - 3.55), min(1, (5.8 - t) / .15))
    if 6.1 <= t < 7.8:
        cola(q, G5, W / 2, 420, pula(t - 6.1), min(1, (7.8 - t) / .15))
    if t >= 7.9:
        cola(q, C1, W / 2, 300, pula(t - 7.9) * (1 + .025 * np.sin((t - 7.9) * 6)))
        cola(q, AV, W / 2, 1590, 1, min(1, (t - 7.9) / .4))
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

    def metal(t, v):
        poe(m.baque(120, .09, .4), t, v)
        n = int(.6 * SR)
        k = np.arange(n) / SR
        for f_, q in ((890, .5), (1460, .35), (2310, .22), (3170, .12)):
            poe(np.sin(2 * np.pi * f_ * k) * m.ev(n, .002, .10), t, v * q * .28)

    def trilho(t, d, v):
        sopro(t, d, v, 1200, 5000)
        for i in range(int(d / .022)):
            poe(m.clique(2600), t + .022 * i, .16 * v)
        poe(m.clique(1500), t + d, v)
    metal(.62, 1.0)
    metal(.72, .3)
    for k in range(9):                                   # roupa: baque fofo
        poe(m.baque(150, .05, .05), 1.05 + .17 * k + (.10 if k > 4 else 0), .55)
        sopro(1.02 + .17 * k + (.10 if k > 4 else 0), .10, .10, 300, 1800)
    poe(m.baque(210, .06, .2), 2.75, .6)
    sopro(3.35, .30, .3)
    metal(6.04, 1.0)
    metal(6.19, .35)
    sopro(5.65, .3, .25)
    for a, d in ((3.62, .30), (4.35, .26), (4.85, .22), (5.30, .24)):
        trilho(a, d, .5)
    sopro(7.65, .3, .22)
    for k, f_ in enumerate((110, 240, 260, 330, 350, 340, 200)):
        t = 7.92 + .26 * k
        poe(m.baque(f_, .07, .3), t, .6)
        poe(m.gota(f_ * 3), t + .01, .25)
    sopro(10.5, .4, .22)
    metal(10.97, .8)
    for k in range(6):
        poe(m.gota(rng.uniform(500, 1100)), 11.02 + .02 * k, .2)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
