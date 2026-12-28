"""Monta o vídeo da bolsa impermeável. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Praia sem medo", 0, 1.26, 1), ("de molhar", 1.26, 1.70, 0), ("o celular", 1.70, 2.40, 1), ("Essa bolsa é", 2.50, 3.04, 0), ("impermeável", 3.04, 4.0, 1),
       ("transparente", 4.04, 5.12, 1), ("e fica presa", 5.12, 5.94, 0), ("no corpo", 5.94, 6.30, 1), ("pela alça", 6.30, 6.95, 0), ("Cabe celular", 7.02, 7.85, 1),
       ("chave", 8.0, 8.40, 1), ("cartão", 8.40, 8.98, 1), ("tudo junto", 9.06, 9.80, 0), ("O link tá na bio", 9.92, 10.95, 1), ("Segue a página", 11.16, 11.80, 1),
       ("que todo dia", 11.80, 12.64, 0), ("tem achado novo", 12.64, 13.6, 0)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Celular na praia", 84, BR, caixa=PR), texto("sem medo", 100, PR, caixa=AM)
G3 = texto("TCHIBUM!", 120, AM, 14)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 210))


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < .55 or 1.15 < t < 2.6:
        cola(q, G1, W / 2, 285)
        cola(q, G2, W / 2, 417)
    elif t < 1.15:
        cola(q, G3, W / 2, 400, pula(t - .55))
    if t >= 10.2:
        cola(q, C1, W / 2, 200, pula(t - 10.2) * (1 + .025 * np.sin((t - 10.2) * 6)))
        cola(q, AV, W / 2, 1610, 1, min(1, (t - 10.2) / .4))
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

    def bolhas(t, d, n, v):
        for _ in range(n):
            poe(m.gota(rng.uniform(260, 900)), t + d * rng.random() ** 1.5, rng.uniform(.3, 1) * v)
    sopro(.25, .32, .3)
    poe(m.baque(70, .18, .3), .55, 1.0)
    n = int(1.4 * SR)
    poe(m.ruido(1.4, 300, 6500) * m.ev(n, .012, .28), .55, .75)
    bolhas(.65, 1.9, 60, .22)
    bolhas(2.6, 2.7, 34, .13)
    poe(m.ruido(2.8, 60, 420) * np.sin(np.linspace(0, np.pi, int(2.8 * SR))), 2.6, .22)
    sopro(5.35, .4, .35)
    for _ in range(16):
        poe(m.gota(rng.uniform(900, 1700)), 5.6 + 1.5 * rng.random(), rng.uniform(.08, .2))
    for t, f_ in ((7.75, 190), (8.40, 420), (8.82, 330)):
        sopro(t - .28, .26, .18)
        poe(m.baque(f_, .06, .3), t, .7)
    for k in range(9):
        poe(m.clique(1800 + 90 * k), 9.27 + .03 * k, .3)
    poe(m.baque(160, .07, .4), 9.55, .8)
    for k in range(8):
        poe(m.gota(420 * 2 ** (k / 8)), 10.16 + .10 * k, .4)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
