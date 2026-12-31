"""Monta o vídeo da garra com strass. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("O elástico", 0, .74, 0), ("arrebentou", .74, 1.28, 1), ("de novo?", 1.28, 1.95, 0), ("Essa garra", 2.14, 2.76, 0), ("prende num", 2.76, 3.14, 0), ("movimento só.", 3.14, 4.10, 1),
       ("Abriu,", 4.24, 4.68, 0), ("mordeu,", 4.68, 5.16, 1), ("pronto!", 5.16, 5.80, 1), ("Tem dez", 6.08, 6.44, 0), ("centímetros,", 6.44, 7.12, 1), ("e strass", 7.12, 7.62, 0),
       ("de ponta a ponta.", 7.62, 8.84, 1), ("Manda pra quem", 8.98, 9.50, 0), ("estoura elástico!", 9.50, 10.70, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("O elástico", 84, BR, caixa=PR), texto("arrebentou de novo?", 72, PR, caixa=AM)
G3, G4, G5 = texto("NHAC!", 140, AM, 14), texto("10 cm", 150, AM, 14), texto("PLOFT!", 120, BR, 14)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 30, BR, caixa=(12, 20, 24, 170), pad=(16, 6), raio=14)
TB, TC, TD, TE, TF = 2.6, 4.4, 6.4, 7.7, 9.2


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.55:
        a = min(1, (1.55 - t) / .08)
        cola(q, G1, W / 2, 128, 1, a)
        cola(q, G2, W / 2, 262, 1 + .05 * max(0, 1 - t / .2), a)
    if TC + .62 <= t < TC + 1.35:
        cola(q, G3, W / 2, 420, pula(t - TC - .62))
    if TD + .62 <= t < TE:
        cola(q, G4, W / 2, 480, pula(t - TD - .62))
    if t >= TF + .10:
        a = t - TF - .10
        cola(q, C1, W / 2, 190, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1800, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1650 if t < TC or t >= TF else 1490, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def boing(t, v, f0, d=.34):
        a = np.arange(int(d * SR)) / SR
        poe(np.sin(2 * np.pi * (f0 * a + 5 * np.sin(2 * np.pi * 15 * a) * np.exp(-a * 6))) * np.exp(-a * 9) * np.minimum(a / .003, 1), t, v)

    def sino(t, f, v):
        a = np.arange(int(1.1 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * k * np.exp(-a * h * 3.5) for h, k in ((1, 1), (2.76, .4))) * np.minimum(a / .002, 1), t, v)

    def mordida(t, v):
        poe(m.baque(150, .07, .5), t, v)
        for k, f in enumerate((1500, 2300, 1900, 2700)):
            poe(m.clique(f), t + .008 * k, .7 * v)
    # A: elástico range, estala; cabelo cai; garra morde
    a = np.arange(int(.70 * SR)) / SR
    poe(np.sin(2 * np.pi * (230 * a + 260 * a * a)) * (np.sin(2 * np.pi * 23 * a) > .2) * np.linspace(.2, 1, len(a)), 0, .10)
    poe(m.clique(1200), .70, 1.2)
    poe(m.baque(260, .05, .9), .70, 1.0)
    boing(.71, .45, 420)
    sopro(.74, .62, .42, 300, 2400)
    sopro(1.02, .80, .30, 600, 4000)
    mordida(1.96, 1.15)
    # B: balança
    for t, v in ((2.7, .26), (3.1, .26), (3.55, .22), (4.0, .16)):
        sopro(t, .42, v, 400, 2600)
    sino(2.75, 2093, .06)
    sino(3.45, 2637, .06)
    # C: abre, morde, puxão
    poe(m.clique(1700), TC + .10, .5)
    boing(TC + .11, .22, 620, .22)
    sopro(TC + .38, .26, .35)
    mordida(TC + .62, 1.25)
    boing(TC + 1.08, .50, 240, .5)
    # D: cai, régua
    poe(m.baque(130, .08, .5), TD + .24, .9)
    poe(m.clique(1900), TD + .245, .6)
    poe(m.clique(1600), TD + .53, .25)
    sopro(TD + .28, .30, .35, 700, 5000)
    poe(m.baque(240, .05, .5), TD + .58, .5)
    # E: varredura e castanholas
    for i, f in enumerate((1319, 1568, 1760, 2093, 2349, 2637, 3136)):
        sino(TE + .06 + .12 * i, f, .085)
    sopro(TE + .86, .25, .35, 700, 5000)
    for t in (.92 + .20, .92 + .45):
        poe(m.clique(1800), TE + t, .7)
        poe(m.clique(2400), TE + t + .05, .6)
        poe(m.baque(190, .05, .4), TE + t, .4)
    # F: elástico bate e volta
    sopro(TF + .12, .50, .32, 500, 4000)
    boing(TF + .62, .60, 330, .42)
    poe(m.baque(210, .06, .4), TF + .62, .6)
    sino(TF + 1.15, 2637, .07)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
