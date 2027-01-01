"""Monta o vídeo do porta-copos flor (formato absurdo). Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("O copo suou.", .05, 1.35, 1), ("Virou poça.", 1.70, 2.78, 1), ("Virou mar.", 3.0, 4.0, 1), ("Apareceu", 4.35, 4.97, 0), ("um tubarão.", 4.97, 5.90, 1),
       ("Entra o", 6.15, 6.72, 0), ("porta-copos.", 6.72, 7.95, 1), ("O tubarão", 9.75, 10.36, 0), ("voltou a pé.", 10.36, 11.75, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Tragédia na mesa:", 82, BR, caixa=PR), texto("o copo suou", 92, PR, caixa=AM)
TAM = [(2.05, 3.2, texto("nível: poça", 84, BR, caixa=PR)), (3.35, 4.5, texto("nível: OCEANO", 94, PR, caixa=AM)), (4.85, 6.3, texto("nível: TUBARÃO", 98, BR, caixa=(178, 22, 30))),
       (8.0, 8.8, texto("nível: seco", 88, PR, caixa=AM))]
FI = texto("pingou? fica na flor", 66, PR, caixa=AM)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.9:
        cola(q, G1, W / 2, 245)
        cola(q, G2, W / 2, 400, 1 + .05 * max(0, 1 - t / .2))
    for a, b, g in TAM:
        if a <= t < b:
            cola(q, g, W / 2, 300, pula(t - a))
    if 9.08 <= t < 9.9:
        cola(q, FI, W / 2, 1500, pula(t - 9.08))
    if t >= 11.1:
        cola(q, C1, W / 2, 300, pula(t - 11.1))
    if t >= 9.9:
        cola(q, AV, W / 2, 1735, 1, min(1, (t - 9.9) / .3))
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
        a = np.arange(int(.6 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * w * np.exp(-a * h / d) for h, w in ((1, 1), (2.32, .5), (3.9, .25))) * np.minimum(a / .001, 1), t, v)

    def boing(t, v, f0, f1, d=.30):
        a = np.arange(int(d * SR)) / SR
        f = f0 + (f1 - f0) * (1 - np.exp(-a * 14)) + 18 * np.sin(2 * np.pi * 17 * a)
        poe(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(a / .004, 1) * np.exp(-a / (d * .45)), t, v)

    def pingo(t, v, f=520):
        poe(m.gota(f), t, v)
        poe(m.gota(f * 1.5), t + .05, .45 * v)

    def plaft(t, v, f=120):
        poe(m.baque(f, .08, .5), t, v)
        n = int(.12 * SR)
        poe(m.ruido(.12, 700, 5000) * m.ev(n, .001, .03), t, .7 * v)

    def mar(t0, t1, v0, v1):
        n = int((t1 - t0) * SR)
        a = np.arange(n) / SR
        e = np.linspace(v0, v1, n) * (.65 + .35 * np.sin(2 * np.pi * .9 * a + 1)) * np.minimum(a / .1, 1) * np.minimum((a[-1] - a) / .08, 1)
        poe(m.ruido(t1 - t0, 180, 2200) * e, t0, 1)
    # A: três pingos, sustos da flor
    for t, f in ((.40, 540), (1.02, 470), (1.38, 420)):
        pingo(t, .85, f)
    boing(.49, .28, 260, 520)
    plaft(.83, .35, 170)
    boing(1.47, .22, 300, 560, .24)
    # B: água crescendo, flor fugindo aos pulos e caindo na água
    for i in range(22):
        pingo(1.95 + 1.2 * (i / 22) ** .8, rng.uniform(.10, .26), rng.uniform(330, 720))
    mar(1.95, 3.2, .04, .24)
    boing(1.91, .22, 280, 540, .24)
    boing(2.31, .24, 300, 600, .24)
    plaft(3.03, .55, 140)
    # C e D: mar bravo
    mar(3.2, 4.5, .26, .55)
    for t in (3.55, 4.05):
        sopro(t, .6, .45, 250, 2600)
    mar(4.5, 6.85, .40, .40)
    for t, v in ((4.55, .32), (5.95, .30)):            # gongo grave: chegou o bicho
        a = np.arange(int(1.1 * SR)) / SR
        poe((np.sin(2 * np.pi * 73 * a) + .6 * np.sin(2 * np.pi * 110 * a) + .3 * np.sin(2 * np.pi * 156 * a)) * np.minimum(a / .01, 1) * np.exp(-a / .35), t, v)
    sopro(5.0, .8, .35, 300, 2400)
    # E: voo, batida, mar despenca, copo pousa, controle, tubarão
    sopro(6.30, .50, .40, 500, 4500)
    boing(6.36, .24, 260, 760, .34)
    poe(m.baque(70, .20, .5), 6.92, .85)
    plaft(6.92, .6, 105)
    n = int(1.1 * SR)
    poe(m.ruido(1.1, 350, 5200) * m.ev(n, .006, .30), 6.90, .42)
    for i in range(34):
        pingo(7.1 + .75 * rng.random(), rng.uniform(.05, .16), rng.uniform(420, 1000))
    tim(7.28, .16, 1980, .22)
    plaft(7.285, .32, 150)
    poe(m.clique(1500), 7.64, .8)
    poe(m.baque(190, .05, .4), 7.64, .6)
    poe(m.clique(1900), 7.77, .4)
    plaft(7.86, .75, 92)
    plaft(8.01, .35, 120)
    for k in range(3):
        plaft(8.2 + .20 * k, .14 - .03 * k, 200)
    # F: pinga na flor
    for t, f in ((9.04, 600), (9.34, 680), (9.62, 760)):
        pingo(t, .75, f)
    # G: passinhos molhados
    for k, t in enumerate((0, .30, .60, .90, 1.87, 2.17, 2.47)):
        plaft(9.9 + t, .30, 210)
        boing(9.9 + t + .02, .15, 620 if k % 2 else 540, 760 if k % 2 else 660, .11)
    boing(10.98, .13, 420, 300, .30)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
