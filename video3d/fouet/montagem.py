"""Monta o vídeo do mini fouet (formato absurdo). Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Sete da manhã.", 0, 1.36, 0), ("Alguém mexe o", 1.41, 2.28, 0), ("achocolatado", 2.28, 2.96, 1), ("com a colher.", 2.96, 3.60, 0), ("O grumo", 3.77, 4.20, 0), ("cresce.", 4.20, 4.92, 1),
       ("Ganha gravidade", 4.95, 5.66, 1), ("própria.", 5.66, 6.40, 0), ("Aí entra", 6.63, 7.09, 0), ("o mini fouet.", 7.09, 7.98, 1), ("Um grumo ainda", 8.16, 8.72, 0), ("tenta voltar.", 8.72, 9.95, 1), ("Melhor não.", 10.32, 11.35, 1)]
sp = {(t, k): texto(t, 100 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Tragédia às 7h:", 88, BR, caixa=PR), texto("o grumo reagiu", 88, PR, caixa=AM)
TAM = [(3.96, 4.32, texto("grumo: 3 cm", 84, BR, caixa=PR)), (4.32, 4.70, texto("grumo: 30 cm", 92, BR, caixa=PR)), (4.70, 5.0, texto("grumo: 2 METROS", 98, PR, caixa=AM)), (5.35, 6.30, texto("já tem até lua", 92, PR, caixa=AM))]
C1, AV = texto("Link na bio", 64, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)
TB, TC, TD, TE = 3.9, 5.0, 7.0, 9.2


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.9:
        cola(q, G1, W / 2, 215)
        cola(q, G2, W / 2, 353, 1 + .05 * max(0, 1 - t / .2))
    for a, b, g in TAM:
        if a <= t < b:
            cola(q, g, W / 2, 250, pula(t - a))
    if t >= TE + .1:
        a = t - TE - .1
        if not (9.86 <= t < 10.14 or 11.48 <= t < 11.86):   # o fouet passa por ali
            v = t - (11.86 if t >= 11.86 else 10.14 if t >= 10.14 else TE + .1)
            cola(q, C1, W / 2, 165, pula(v) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1690, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1560, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def tim(t, v, f=2100, d=.16):
        """Metal no vidro."""
        n = int(.5 * SR)
        a = np.arange(n) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * w * np.exp(-a * h / d) for h, w in ((1, 1), (2.32, .5), (3.9, .25))) * np.minimum(a / .001, 1), t, v)

    def ploft(t, v, f=300):
        poe(m.gota(f), t, v)
        poe(m.baque(150, .05, .3), t + .02, .5 * v)

    def boing(t, v, f0, f1, d=.32):
        n = int(d * SR)
        a = np.arange(n) / SR
        f = f0 + (f1 - f0) * (1 - np.exp(-a * 14)) + 18 * np.sin(2 * np.pi * 17 * a)
        poe(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(a / .004, 1) * np.exp(-a / (d * .45)), t, v)
    # A: colher batendo no copo, grumo brotando
    for i in range(8):
        tim(.12 + .52 * i, .10 + .03 * (i % 2), 2000 + 170 * (i % 3))
    for i, t in enumerate((0, .42, .85, 1.35, 2.12, 2.45, 2.78, 3.15)):
        ploft(t + .02, .55, 260 + 45 * i)
    # B: três socos
    for i, t in enumerate((.06, .42, .80)):
        boing(TB + t, .50 + .1 * i, 170 - 35 * i, 330 - 80 * i)
        poe(m.baque(92 - 14 * i, .12 + .03 * i, .4), TB + t, .8 + .25 * i)
    sopro(TB + .42, .40, .40, 900, 7000)
    tim(TB + .44, .22, 1700, .3)
    for i in range(7):
        poe(m.baque(rng.uniform(150, 210), .04, .4), TB + .86 + .035 * i, .22)
    # C: zumbido grave do planeta
    n = int(1.62 * SR)
    a = np.arange(n) / SR
    z = (np.sin(2 * np.pi * 52 * a) + .7 * np.sin(2 * np.pi * 78.5 * a) + .35 * np.sin(2 * np.pi * 157 * a + 2 * np.sin(2 * np.pi * 3 * a)))
    poe(z * np.minimum(a / .12, 1) * np.minimum((1.62 - a) / .06, 1), TC, .30)
    for t in (.05, .55, 1.0):
        sopro(TC + t, .55, .20, 300, 1800)
    for i in range(12):
        poe(m.gota(rng.uniform(500, 1000)), TC + .3 + .09 * i, .07)
    tim(TC + 1.28, .40, 2600, .35)
    sopro(TC + 1.28, .25, .30, 900, 6000)
    boing(TC + 1.58, .55, 420, 90, .40)
    ploft(TC + 1.95, .6, 260)
    # D: batendo
    sopro(TD, .2, .35)
    ploft(TD + .18, .9, 220)
    n = int(1.35 * SR)
    a = np.arange(n) / SR
    pul = .35 + .65 * np.abs(np.sin(np.pi * 3.1 * a)) ** 2
    poe(m.ruido(1.35, 500, 3200) * pul * np.sin(np.linspace(0, np.pi, n)) ** .4, TD + .2, .30)
    for i in range(9):
        tim(TD + .25 + .1613 * i * .92, .13, 2500 + 260 * (i % 2), .07)
    for i in range(8):
        ploft(TD + .30 + .115 * i, .30, 380 + 40 * i)
    sopro(TD + 1.55, .4, .28, 700, 5000)
    tim(TD + 1.80, .16, 3136, .5)
    for i in range(5):
        poe(m.gota(700 + 60 * i), TD + 1.82 + .07 * i, .12)
    # E
    ploft(TE + .12, .8, 330)
    sopro(TE + .66, .24, .40, 700, 5000)
    tim(TE + .70, .25, 2600, .3)
    for t in (1.00, 1.26):
        sopro(TE + t, .20, .32, 900, 6000)
        tim(TE + t + .06, .16, 2300, .12)
    boing(TE + 1.42, .30, 330, 120, .55)
    for k in range(4):
        poe(m.gota(260 - 25 * k), TE + 1.94 + .09 * k, .38)
    sopro(TE + 2.28, .30, .30, 700, 5000)
    tim(TE + 2.63, .35, 1800, .2)
    poe(m.baque(150, .06, .4), TE + 2.63, .6)
    sopro(TE + 2.72, .26, .30)
    ploft(TE + 2.98, .8, 230)
    tim(TE + 3.0, .25, 2000)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
