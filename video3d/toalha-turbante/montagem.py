"""Monta o vídeo da toalha turbante. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Cabelo", 0, .62, 0), ("pingando", .62, 1.24, 1), ("nas costas?", 1.24, 2.05, 0), ("Veste", 2.10, 2.56, 1), ("essa toalha,", 2.56, 3.40, 0),
       ("torce", 3.46, 3.86, 1), ("e prende", 3.86, 4.30, 0), ("no botão!", 4.30, 4.86, 1), ("É microfibra,", 4.88, 5.92, 1), ("que puxa", 5.92, 6.58, 0),
       ("a água,", 6.58, 6.90, 1), ("e você fica", 6.92, 7.54, 0), ("de mãos livres.", 7.54, 8.60, 1), ("Manda pra quem", 8.74, 9.36, 0), ("molha", 9.36, 9.62, 0), ("a casa toda!", 9.62, 10.88, 1)]
sp = {(t, k): texto(t, 100 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Cabelo pingando", 88, BR, caixa=PR), texto("nas costas?", 88, PR, caixa=AM)
G4 = texto("5 cores", 84, PR, caixa=AM)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)
TB, TC, TD, TE = 2.4, 5.2, 7.2, 9.0


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < .60:
        a = min(1, (.60 - t) / .08)
        cola(q, G1, W / 2, 222, 1, a)
        cola(q, G2, W / 2, 360, 1 + .05 * max(0, 1 - t / .2), a)
    if t >= TE + .10:
        a = t - TE - .10
        some = 1 if t < TE + 1.30 else max(0, 1 - (t - TE - 1.30) / .08)
        volta = t - TE - 1.86
        cola(q, C1, W / 2, 235, pula(a if volta < 0 else volta) * (1 + .025 * np.sin(a * 6)), some if volta < 0 else 1)
        cola(q, AV, W / 2, 1690, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1585, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def fofo(t, v):
        """Pano pesado caindo: baque surdo e abafado."""
        poe(m.baque(82, .10, .15), t, v)
        poe(m.ruido(.22, 200, 1400) * np.exp(-np.arange(int(.22 * SR)) / SR / .05), t, .5 * v)

    def torce(t, d, v):
        n = int(d * SR)
        a = np.arange(n) / SR
        poe(m.ruido(d, 300, 2200) * np.sin(np.linspace(0, np.pi, n)) * (.55 + .45 * np.sin(a * 95)), t, v)

    def tlec(t, v):
        poe(m.clique(1900), t, v)
        poe(m.clique(2700), t + .035, .7 * v)
        poe(m.baque(160, .05, .4), t, .6 * v)
    # A
    for i in range(9):
        poe(m.gota(rng.uniform(380, 820)), .02 + .065 * i, rng.uniform(.14, .26))
    sopro(.46, .42, .40)
    sopro(.52, .34, .30, 700, 5000)
    fofo(1.10, 1.2)
    for _ in range(18):
        poe(m.gota(rng.uniform(500, 1200)), 1.12 + .4 * rng.random(), rng.uniform(.05, .12))
    torce(1.22, .42, .40)
    sopro(1.60, .38, .40)
    tlec(2.00, .9)
    # B
    fofo(TB, 1.0)
    sopro(TB + .45, .8, .14, 250, 1500)
    torce(TB + 1.25, .62, .42)
    sopro(TB + 1.74, .50, .40)
    tlec(TB + 2.30, 1.1)
    # C: rola e chupa a água
    n = int(1.7 * SR)
    a = np.arange(n) / SR
    poe(m.ruido(1.7, 120, 900) * np.sin(np.linspace(0, np.pi, n)) ** .6 * (.8 + .2 * np.sin(a * 16)), TC + .08, .34)
    for i in range(34):
        poe(m.gota(rng.uniform(260, 620)), TC + .25 + 1.2 * rng.random(), rng.uniform(.05, .13))
    # D
    fofo(TD, .5)
    for t0 in (.10, .52):
        poe(m.gota(420), TD + t0, .35)
        tlec(TD + t0 + .06, .4)
    # E
    for i, t0 in enumerate((0, .24, .48, .72, .96, 1.18)):
        poe(m.gota(360 + 70 * i), TE + t0, .38)
        fofo(TE + t0, .55)
    sopro(TE + 1.28, .22, .35)
    sopro(TE + 1.48, .40, .45)
    sopro(TE + 1.72, .36, .28, 700, 5000)
    for i in range(6):
        poe(m.gota(rng.uniform(380, 820)), TE + 1.92 + .05 * i, rng.uniform(.12, .22))
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
