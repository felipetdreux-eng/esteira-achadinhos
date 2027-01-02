"""Monta o vídeo da escova de ovo. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("O pente travou", 0, 1.05, 0), ("no nó", 1.05, 1.43, 0), ("e quebrou?", 1.43, 2.25, 1), ("Esse ovo,", 2.36, 3.01, 0), ("na verdade,", 3.01, 3.53, 0), ("é uma escova!", 3.53, 4.70, 1),
       ("Ela desce", 4.76, 5.61, 0), ("e o nó", 5.61, 5.91, 0), ("vai embora.", 5.91, 6.90, 1), ("Tem lilás,", 7.00, 8.0, 1), ("verde", 8.14, 8.62, 1), ("e rosa.", 8.66, 9.42, 1),
       ("Manda pra quem", 9.48, 10.35, 0), ("vive descabelada!", 10.35, 11.5, 1)]
AM2 = (255, 240, 130)
sp = {(t, k): texto(t, 104 if k else 92, AM2 if k else BR, 13) for t, _, _, k in LEG}
G1, G2 = texto("O pente quebrou", 78, BR, caixa=PR, pad=(30, 6)), texto("no nó de novo?", 82, PR, caixa=(255, 255, 255), pad=(30, 6))
G3, G4 = texto("CREC!", 140, BR, 16), texto("3 cores", 130, BR, 16)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=(255, 255, 255)), texto("animação 3D ilustrativa", 30, BR, caixa=(12, 20, 24, 170), pad=(16, 6), raio=14)
TQ, T1, T2, T3 = 1.20, 1.30, 1.84, 2.70
CB, CC, CD, CE = 2.8, 5.0, 7.3, 9.7
CAI = (.30, 1.28, 1.86)


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < TQ:
        cola(q, G1, W / 2, 300)
        cola(q, G2, W / 2, 428, 1 + .04 * max(0, 1 - t / .2))
    if TQ <= t < T2 + .5:
        cola(q, G3, W / 2, 350, pula(t - TQ), min(1, (T2 + .5 - t) / .12))
    if CD + CAI[2] <= t < CE:
        cola(q, G4, W / 2, 350, pula(t - CD - CAI[2]))
    if t >= CE + .10:
        a = t - CE - .10
        if t < CE + 1.72:
            cola(q, C1, W / 2, 330, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1780, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 420 if tx == "vai embora." else 1600, .82 + .18 * pula(t - a - D))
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

    def louca(t, v, f=1900):
        n = int(.5 * SR)
        a = np.arange(n) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * g * np.exp(-a * h * 14) for h, g in ((1, 1), (2.3, .5), (3.9, .25))) * np.minimum(a / .001, 1), t, v)

    def raspa(t, d, v, passo=.011):
        """Cerdas correndo no cabelo."""
        sopro(t, d, v, 1800, 7500)
        for k in np.arange(0, d, passo):
            poe(m.clique(rng.uniform(2600, 5200)), t + k, v * rng.uniform(.10, .28) * np.sin(np.pi * k / d))
    # A: puxões, quebra, pulo, escovada
    for t, v in ((.0, .22), (.24, .28), (.60, .34), (.88, .30)):
        raspa(t, .16, v, .016)
    poe(m.clique(1100), TQ, 1.0)
    poe(m.clique(2400), TQ + .012, .9)
    poe(m.baque(190, .05, .6), TQ, .75)
    for k in range(6):
        poe(m.clique(rng.uniform(2400, 4200)), TQ + .25 + .07 * k, .16)
    boing(T1, .30, 420)
    sopro(T1 + .05, .48, .32, 600, 4200)
    poe(m.baque(150, .05, .4), T2, .40)
    raspa(T2, T3 - T2, .42)
    # B: cai, tomba, onda nas cerdas
    poe(m.baque(120, .09, .4), CB + .24, .55)
    louca(CB + .24, .10, 1500)
    sopro(CB + .62, .40, .28)
    poe(m.baque(140, .06, .3), CB + 1.02, .30)
    for k in range(26):
        poe(m.clique(1900 + 90 * k), CB + 1.15 + .030 * k, .12)
    # C: encosta, segura, desmancha
    raspa(CC + .05, .48, .26)
    poe(m.baque(130, .06, .5), CC + .55, .40)
    raspa(CC + .58, .36, .34, .020)
    raspa(CC + .97, 1.25, .40, .009)
    # D: três quedas no cartucho
    for k, c in enumerate(CAI):
        poe(m.baque(125 + 25 * k, .08, .5), CD + c, .50)
        poe(m.clique(1500 + 300 * k), CD + c + .004, .40)
    # E: pousa no copinho, balança, PUF, o pente volta
    sopro(CE + .10, .32, .24, 500, 3500)
    louca(CE + .42, .26)
    poe(m.baque(170, .05, .3), CE + .42, .40)
    sopro(CE + .70, .45, .20, 500, 3000)
    for k in range(3):
        boing(CE + 1.70 + .05 * k, .20, 330 + 90 * k, .25)
    sopro(CE + 1.72, .36, .26, 600, 4000)
    poe(m.baque(170, .05, .5), CE + 2.10, .5)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
