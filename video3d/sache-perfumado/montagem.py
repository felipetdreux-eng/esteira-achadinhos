"""Monta o vídeo do sachê de guarda-roupa (formato absurdo). Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Guardaram", .05, .95, 0), ("a camisa usada.", .95, 2.05, 1), ("As outras", 2.60, 3.38, 0), ("desmaiaram.", 3.38, 4.65, 1), ("O armário", 5.20, 5.87, 0), ("passou mal.", 5.87, 6.62, 1),
       ("Entra o", 7.45, 8.12, 0), ("sachê perfumado.", 8.12, 9.20, 1), ("A meia", 9.90, 10.62, 0), ("quer morar lá.", 10.72, 11.75, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("A camisa de ontem", 80, BR, caixa=PR), texto("voltou pro armário", 84, PR, caixa=AM)
VM = (178, 22, 30)
CAIU = [2.95, 3.55, 4.15]
N = [texto(f"desmaiadas: {k}", 88, PR if k < 3 else BR, caixa=AM if k < 3 else VM) for k in (1, 2, 3)]
TAM = [(5.50, 6.90, texto("enjoo: nível 10", 88, BR, caixa=VM)), (9.15, 10.2, texto("todo mundo acordou", 76, PR, caixa=AM))]
FI = texto("vaga negada", 88, BR, caixa=VM)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 2.5:
        k = min(1, (2.5 - t) / .12)
        cola(q, G1, W / 2, 290, 1, k)
        cola(q, G2, W / 2, 420, 1 + .05 * max(0, 1 - t / .2), k)
    for a, b, g in zip(CAIU, CAIU[1:] + [5.2], N):
        if a <= t < b:
            cola(q, g, W / 2, 235, pula(t - a) * (1 + .10 * max(0, 1 - (t - a) / .25)))
    for a, b, g in TAM:
        if a <= t < b:
            cola(q, g, W / 2, 300, pula(t - a))
    if t >= 12.34:
        cola(q, FI, W / 2, 300, pula(t - 12.34))
    if t >= 10.3:
        cola(q, C1, W / 2, 300 if t < 12.34 else 432, pula(t - 10.3))
        cola(q, AV, W / 2, 1735, 1, min(1, (t - 10.3) / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1625, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def tim(t, v, f=2100, d=.16):
        a = np.arange(int(.9 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * w * np.exp(-a * h / d) for h, w in ((1, 1), (2.32, .4), (3.9, .2))) * np.minimum(a / .001, 1), t, v)

    def ronco(t, d, v, f0, f1):                         # barriga roncando / ânsia
        n = int(d * SR)
        a = np.arange(n) / SR
        fr = np.linspace(f0, f1, n) * (1 + .12 * np.sin(2 * np.pi * 9 * a))
        fa = 2 * np.pi * np.cumsum(fr) / SR
        poe((np.sin(fa) + .5 * np.sin(2 * fa + 1) + .3 * np.sin(3.02 * fa)) * np.sin(np.pi * a / d) ** .7 * (.6 + .4 * np.sin(2 * np.pi * 17 * a)), t, v)

    def zumbe(t0, t1, v):                               # mosca
        n = int((t1 - t0) * SR)
        a = np.arange(n) / SR
        fa = 2 * np.pi * np.cumsum(196 + 16 * np.sin(2 * np.pi * 1.3 * a) + 7 * np.sin(2 * np.pi * 4.1 * a)) / SR
        poe(sum(np.sin(k * fa) / k for k in range(1, 7)) * (.55 + .45 * np.sin(2 * np.pi * .9 * a + 1)) * np.minimum(a / .1, 1) * np.minimum((t1 - t0 - a) / .1, 1), t0, v)
    # A: cabide voando, engata, as outras recuam
    sopro(0, .5, .30)
    tim(.46, .20, 1750, .18)
    poe(m.clique(1900), .46, .7)
    poe(m.baque(150, .06, .4), .47, .45)
    for k in range(3):
        poe(m.clique(1500 + 150 * k), .56 + .07 * k, .35)
        sopro(.55 + .07 * k, .30, .16, 600, 4000)
    zumbe(0, 5.15, .020)
    # B: cada desmaio = tecido no ar e tombo fofo
    for f in (2.92, 3.52, 4.12):
        poe(m.gota(420), f - .22, .16)
        sopro(f - .05, .55, .30, 350, 2800)
        poe(m.baque(84, .12, .9), f + .58, .60)
        tim(f + .05, .07, 1500, .2)
    # C: portas, enjoo, ânsias, explosão
    poe(m.baque(92, .14, .7), 5.34, .95)
    poe(m.clique(1100), 5.35, .7)
    ronco(5.62, .55, .10, 62, 48)
    ronco(5.82, .36, .17, 70, 112)
    ronco(6.26, .36, .20, 74, 128)
    sopro(6.60, .36, .34, 700, 5000)
    poe(m.baque(64, .26, 1.0), 6.95, 1.15)
    ronco(6.95, .55, .24, 120, 62)
    sopro(6.90, .78, .75, 180, 3200)
    for _ in range(14):
        sopro(6.98 + .5 * rng.random(), .14, .22, 500, 4500)
    # D: clac, clac, clac com sininho subindo
    for a, f in zip((.34, .62, .90), (1568, 1976, 2349)):
        sopro(7.6 + a - .30, .30, .22, 500, 4200)
        poe(m.clique(2300), 7.6 + a, .9)
        poe(m.baque(210, .05, .3), 7.6 + a, .45)
        tim(7.6 + a + .01, .13, f, .34)
    # E: as camisetas sobem e engatam
    for a, f in zip((.02, .15, .28), (1568, 1976, 2637)):
        sopro(8.9 + a, .42, .30, 500, 4200)
        poe(m.clique(2000), 8.9 + a + .42, .7)
        tim(8.9 + a + .43, .11, f, .3)
    for k in range(2):
        poe(m.baque(150, .07, .6), 9.45 + .13 * k, .35)
    for k in range(3):
        poe(m.baque(190, .05, .5), 9.40 + .11 * k, .22)
    # F: meia pula, mala bate, porta na cara
    for k in range(4):
        poe(m.gota(300 + 30 * k), 10.12 + .40 * k, .10)
        poe(m.baque(125, .07, .6), 10.42 + .40 * k, .42)
        poe(m.baque(210, .04, .8), 10.50 + .40 * k, .24)
    zumbe(10.15, 12.26, .016)
    poe(m.baque(78, .20, .8), 12.30, 1.25)
    poe(m.clique(1000), 12.305, .9)
    poe(m.ruido(.4, 120, 1500) * m.ev(int(.4 * SR), .002, .09), 12.30, .5)
    poe(m.baque(170, .06, .8), 12.62, .45)
    n = int(.55 * SR)                                   # murcha
    a = np.arange(n) / SR
    poe(np.sin(2 * np.pi * np.cumsum(np.linspace(520, 190, n)) / SR) * np.sin(np.pi * a / .55), 12.55, .10)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
