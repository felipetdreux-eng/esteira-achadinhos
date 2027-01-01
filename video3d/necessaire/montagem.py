"""Monta o vídeo da necessaire (formato absurdo). Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("A bolsa", 0, .59, 0), ("engoliu o batom.", .59, 1.80, 1), ("Depois,", 2.1, 2.54, 0), ("o sofá.", 2.54, 3.65, 1), ("Depois,", 3.95, 4.40, 0), ("a Lua.", 4.40, 5.60, 1),
       ("Entra a", 6.1, 6.80, 0), ("necessaire", 6.80, 7.43, 1), ("transparente.", 7.43, 8.50, 1), ("Acharam", 8.85, 9.35, 0), ("o batom.", 9.35, 10.05, 1), ("A Lua,", 10.40, 11.0, 0), ("não.", 11.36, 12.1, 1)]
sp = {(t, k): texto(t, 100 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Urgente: a bolsa", 80, BR, caixa=PR), texto("virou buraco negro", 80, PR, caixa=AM)
TB, TC, TD, TE, TF = 2.3, 4.1, 6.2, 8.9, 10.6
TAM = [(3.0, 3.98, texto("sumiu: 1 sofá", 88, BR, caixa=PR)), (4.62, 6.1, texto("sumiu: A LUA", 104, PR, caixa=AM)), (9.62, 10.55, texto("batom: ENCONTRADO", 82, PR, caixa=AM)), (11.0, 11.72, texto("Lua: em análise", 82, BR, caixa=PR))]
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.42:
        cola(q, G1, W / 2, 160)
        cola(q, G2, W / 2, 287, 1 + .05 * max(0, 1 - t / .2))
    for a, b, g in TAM:
        if a <= t < b:
            cola(q, g, W / 2, 235, pula(t - a))
    if t >= 11.80:
        cola(q, C1, W / 2, 240, pula(t - 11.80))
    if t >= TF:
        cola(q, AV, W / 2, 1735, 1, min(1, (t - TF) / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            lado = TB <= t < TD or t >= TF          # necessaire no canto direito: legenda à esquerda dela
            cola(q, sp[(tx, k)], 290 if lado else W / 2, 1600 if lado else 1640, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def tim(t, v, f=2100, d=.16):
        a = np.arange(int(.6 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * w * np.exp(-a * h / d) for h, w in ((1, 1), (2.32, .5), (3.9, .25))) * np.minimum(a / .001, 1), t, v)

    def desliza(t, v, f0, f1, d=.32, tr=17):
        a = np.arange(int(d * SR)) / SR
        f = f0 + (f1 - f0) * (a / d) ** .7 + 14 * np.sin(2 * np.pi * tr * a)
        poe(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(a / .006, 1) * np.minimum((d - a) / .04, 1), t, v)

    def gole(t, v, g=1.0):
        """Glup: assobio que desce, ploc e barriga."""
        desliza(t - .16, .30 * v, 720 * g, 210 * g, .20)
        poe(m.gota(250 * g), t + .03, .9 * v)
        poe(m.gota(190 * g), t + .13, .6 * v)
        poe(m.baque(100 * g, .10, .2), t + .02, .8 * v)

    def zumbe(t0, t1, v, f=54):
        a = np.arange(int((t1 - t0) * SR)) / SR
        d = t1 - t0
        z = np.sin(2 * np.pi * f * a) + .6 * np.sin(2 * np.pi * f * 1.5 * a + 2 * np.sin(2 * np.pi * 2.4 * a)) + .3 * np.sin(2 * np.pi * f * 3 * a + 3 * np.sin(2 * np.pi * 4 * a))
        e = np.minimum(a / .15, 1) * np.minimum((d - a) / .15, 1)
        poe(z * e, t0, v)
        poe(m.ruido(d, 250, 1900) * e * (.6 + .4 * np.sin(2 * np.pi * 3.1 * a)), t0, v * 1.3)
    # A
    zumbe(0, 2.15, .13)
    for i, t in enumerate((.34, .62, .95)):
        gole(t + .10, .55, 1.25 - .08 * i)
    gole(1.74, .75, 1.0)
    # B: sofá
    zumbe(TB, TB + 1.55, .20, 48)
    sopro(TB, .5, .30)
    desliza(TB + .55, .14, 520, 130, .66, 9)
    for k in range(5):
        poe(m.baque(170 - 12 * k, .05, .5), TB + .86 + .07 * k, .22)
    gole(TB + 1.24, .55, .75)
    poe(m.baque(62, .20, .3), TB + 1.26, .5)
    # C: Lua
    zumbe(TC, TC + 1.65, .28, 41)
    tim(TC + .10, .16, 1318, .5)
    tim(TC + .22, .12, 1760, .5)
    desliza(TC + .60, .16, 400, 80, .82, 7)
    sopro(TC + .7, .85, .35, 200, 1500)
    gole(TC + 1.46, .75, .58)
    poe(m.baque(48, .28, .3), TC + 1.48, .8)
    # D: pousa, soluço, encaixa
    sopro(TD, .34, .40, 500, 4000)
    poe(m.baque(110, .10, .4), TD + .34, 1.2)
    tim(TD + .36, .10, 2600, .1)
    for i, tb in enumerate((1.18, 1.50, 1.82)):
        desliza(TD + tb - .62, .38, 210 + 25 * i, 460 + 40 * i, .12, 25)
        poe(m.gota(420 + 50 * i), TD + tb - .55, .45)
        sopro(TD + tb - .36, .30, .16, 900, 5000)
        poe(m.baque(190 + 20 * i, .05, .5), TD + tb, .75)
        tim(TD + tb, .13, 1568 * (1, 1.122, 1.26)[i], .2)
    # E: batom e zíper
    t = TD + 3.22
    desliza(t - .68, .40, 230, 560, .13, 25)
    sopro(t - .40, .34, .20, 900, 5000)
    poe(m.baque(170, .06, .5), t, .9)
    for i, f in enumerate((1568, 1976, 2349)):
        tim(t + .02 + .07 * i, .17, f, .35)
    for i in range(34):
        poe(m.clique(2600 + 55 * i), TE + .73 + .40 * (i / 34) ** .85, .26)
    sopro(TE + .70, .46, .22, 2500, 9000)
    poe(m.clique(1900), TE + 1.15, .8)
    # F: a Lua espia e volta
    desliza(TF + .15, .16, 260, 520, .55, 6)
    tim(TF + .55, .14, 1760, .5)
    gole(TF + 1.32, .45, .62)
    poe(m.baque(55, .22, .3), TF + 1.34, .4)
    poe(m.baque(170, .05, .4), TF + 1.59, .5)
    zumbe(TF + 1.65, TF + 2.2, .10)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
