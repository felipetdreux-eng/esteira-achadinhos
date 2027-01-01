"""Monta o vídeo do cabide de ganchos (formato absurdo). Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Os cintos", .05, .76, 0), ("acordaram.", .76, 1.75, 1), ("Viraram um ninho.", 2.16, 3.75, 1), ("Um apertou", 4.10, 4.98, 0), ("o armário.", 4.98, 6.0, 1),
       ("Entra o cabide", 6.10, 7.12, 0), ("de ganchos.", 7.12, 8.15, 1), ("Um deles", 10.0, 10.95, 0), ("abanou o rabo.", 11.05, 12.25, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Plantão do armário:", 80, BR, caixa=PR), texto("os cintos acordaram", 80, PR, caixa=AM)
TAM = [(2.55, 4.2, texto("nível: NINHO", 92, PR, caixa=AM)), (4.45, 6.2, texto("nível: ANACONDA", 92, BR, caixa=(178, 22, 30)))]
FI = texto("nível: domados", 84, PR, caixa=AM)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)
CHEGA = [7.9 + x for x in (.42, .66, .88, 1.08, 1.26, 1.42)]


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.9:
        k = min(1, (1.9 - t) / .12)
        cola(q, G1, W / 2, 250, 1, k)
        cola(q, G2, W / 2, 388, 1 + .05 * max(0, 1 - t / .2), k)
    for a, b, g in TAM:
        if a <= t < b:
            cola(q, g, W / 2, 262, pula(t - a))
    if 10.12 <= t < 11.3:
        cola(q, FI, W / 2, 272, pula(t - 10.12))
    if t >= 11.3:
        cola(q, C1, W / 2, 272, pula(t - 11.3))
    if t >= 10.12:
        cola(q, AV, W / 2, 1712, 1, min(1, (t - 10.12) / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1582, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def sss(t, d, v):                                   # chiado de cobra
        n = int(d * SR)
        a = np.arange(n) / SR
        poe(m.ruido(d, 4200, 9500) * np.minimum(a / .05, 1) * np.minimum((d - a) / .18, 1).clip(0) * (1 + .25 * np.sin(2 * np.pi * 31 * a)), t, v)

    def tim(t, v, f=2100, d=.16):
        a = np.arange(int(.7 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * w * np.exp(-a * h / d) for h, w in ((1, 1), (2.32, .5), (3.9, .25))) * np.minimum(a / .001, 1), t, v)

    def boing(t, v, f0, f1, d=.30):
        a = np.arange(int(d * SR)) / SR
        f = f0 + (f1 - f0) * (1 - np.exp(-a * 14)) + 18 * np.sin(2 * np.pi * 17 * a)
        poe(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(a / .004, 1) * np.exp(-a / (d * .45)), t, v)

    def range_(t, d, v, f=95):                          # madeira e couro rangendo
        a = np.arange(int(d * SR)) / SR
        fr = f * (1 + .5 * a / d) + 14 * np.sin(2 * np.pi * 5 * a)
        s = np.sign(np.sin(2 * np.pi * np.cumsum(fr) / SR)) * np.sin(np.pi * a / d) ** .7
        poe(s * m.ruido(d, 300, 2200), t, v)
    # A
    poe(m.baque(110, .09, .4), .02, .5)
    sss(.10, .9, .16)
    for t, f in ((.34, 300), (.86, 360)):
        boing(t, .22, f, f * 1.9, .28)
        tim(t + .10, .07, 2600, .06)
    sss(1.35, .55, .30)
    sopro(1.45, .4, .3)
    # B
    sopro(2.36, .4, .35)
    for i in range(9):
        boing(2.40 + .055 * i, .13, 260 + 45 * i, 520 + 70 * i, .22)
        tim(2.48 + .055 * i, .05, 2100 + 160 * i, .06)
    sss(2.75, .6, .10)
    sss(3.45, .7, .34)
    # C
    sopro(4.18, .55, .45, 200, 2400)
    for k, t in enumerate((4.82, 5.22, 5.62)):
        range_(t - .10, .34, .42 + .05 * k, 88 + 14 * k)
        poe(m.baque(72, .16, .5), t, .55)
        boing(t + .02, .20, 220 + 50 * k, 620 + 90 * k, .30)
        poe(m.baque(150, .07, .6), t + .30, .35)       # tampo volta
        for _ in range(6):
            poe(m.gota(rng.uniform(350, 700)), t + .02 + .15 * rng.random(), .10)
    sss(5.5, .65, .28)
    # D: cabide corre no varão e estala
    n = int(.36 * SR)
    poe(m.ruido(.36, 2200, 7000) * np.linspace(.2, 1, n), 6.46, .22)
    poe(m.clique(1500), 6.82, .9)
    poe(m.baque(210, .06, .4), 6.82, .6)
    tim(6.82, .26, 1760, .30)
    boing(6.95, .20, 620, 240, .34)                    # as cobras murcham
    # E: fivelas
    for k, t in enumerate(CHEGA):
        sopro(t - .42, .38, .26, 500, 4200)
        tim(t, .34, (1568, 1760, 1976, 2093, 2349, 2637)[k], .24)
        poe(m.clique(2300), t, .75)
        poe(m.baque(170, .05, .5), t + .10, .28)
    # F: gaveta, silêncio, rabo
    sopro(9.72, .40, .28, 200, 1800)
    poe(m.baque(88, .12, .5), 10.12, .95)
    poe(m.clique(1300), 10.12, .6)
    for k in range(12):
        t = 10.90 + k / 6.2
        if t < dur - .1:
            sopro(t, .13, .26, 500, 3000)
            poe(m.baque(230, .03, .5), t + .07, .13)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
