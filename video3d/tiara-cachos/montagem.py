"""Monta o vídeo da tiara de cachos. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py.
A voz original (10,88 s) é acelerada só 1,08 aqui dentro."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
V = 1.08
LEG = [("Acordou com", 0, .88, 0), ("juba de leão?", .88, 1.80, 1), ("Dorme com", 1.92, 2.42, 0), ("essa tiara", 2.42, 3.06, 1), ("e acorda", 3.06, 3.64, 0), ("cacheada!", 3.64, 4.50, 1),
       ("É só enrolar,", 4.66, 5.52, 1), ("prender com", 5.58, 5.98, 0), ("a xuxinha", 5.98, 6.42, 1), ("e soltar", 6.42, 7.02, 0), ("de manhã.", 7.02, 7.58, 1),
       ("Sem calor", 7.66, 8.40, 0), ("nenhum!", 8.40, 9.0, 1), ("Manda pra amiga", 9.26, 9.86, 0), ("descabelada!", 9.86, 10.8, 1)]
LEG = [(t, a / V, b / V, k) for t, a, b, k in LEG]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Acordou com", 84, BR, caixa=PR), texto("juba de leão?", 92, PR, caixa=AM)
G3, G4, G5 = texto("Zzz...", 120, BR, 12), texto("OLHA O CACHO!", 96, AM, 14), texto("SEM CALOR!", 110, AM, 14)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 30, BR, caixa=(12, 20, 24, 170), pad=(16, 6), raio=14)
TB, TC, TD, TE, TF = 3.1, 4.6, 6.3, 7.4, 8.8


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.05:
        a = min(1, (1.05 - t) / .08)
        cola(q, G1, W / 2, 128, 1, a)
        cola(q, G2, W / 2, 268, 1 + .05 * max(0, 1 - t / .2), a)
    if 1.76 <= t < 2.24:
        a = t - 1.76
        cola(q, G3, W / 2 + 210 + 18 * np.sin(a * 6), 265 - 60 * a, pula(a))
    if 2.62 <= t < TB:
        cola(q, G4, W / 2, 330, pula(t - 2.62))
    if TE + .12 <= t < TF:
        cola(q, G5, W / 2, 285, pula(t - TE - .12))
    if t >= TF + .12:
        a = t - TF - .12
        cola(q, C1, W / 2, 230, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1822, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1715 if t < TB or t >= TF else 1560, .82 + .18 * pula(t - a - D))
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

    def pof(t, v):
        poe(m.baque(120, .12, .6), t, v)
        n = int(.35 * SR)
        poe(m.ruido(.35, 700, 6000) * np.exp(-np.arange(n) / SR * 11), t, .5 * v)
    # A: descabelada, tiara pula, prende, noite, manhã
    pof(0, .7)
    for i in range(8):
        poe(m.clique(2600), .38 + .045 * i, .10)
    sopro(.74, .44, .55, 300, 3000)
    poe(m.baque(110, .10, .3), 1.18, 1.0)
    sopro(1.18, .45, .50, 600, 4500)
    poe(m.clique(1900), 1.41, .8)
    poe(m.baque(230, .05, .4), 1.54, .8)
    for i in range(3):
        sino(1.76 + .13 * i, 1047 * (1, .84, .667)[i], .11)
    sopro(2.24, .42, .50, 500, 4500)
    boing(2.54, .55, 320)
    for i, f in enumerate((1047, 1319, 1568, 2093)):
        sino(2.56 + .07 * i, f, .11)
    # B: cachos quicam
    boing(TB + .12, .45, 380)
    boing(TB + .62, .25, 440)
    # C: voltas na tiara e xuxinha
    for i in range(5):
        sopro(TC + .02 + .19 * i, .24, .34 + .03 * i, 600, 4200)
    poe(m.baque(210, .06, .4), TC + 1.20, 1.0)
    boing(TC + 1.20, .35, 520, .22)
    # D: solta
    poe(m.clique(1700), TD + .02, .6)
    sopro(TD + .06, .50, .50, 500, 4500)
    boing(TD + .42, .55, 330)
    # E: kit cai
    for t, f in ((.16, 120), (.36, 190), (.50, 210)):
        poe(m.baque(f, .07, .4), TE + t, .9)
    poe(m.clique(2100), TE + .66, .9)
    poe(m.clique(2500), TE + .72, .4)
    # F: POF de novo
    sopro(TF, .3, .3)
    boing(TF + .1, .25, 380)
    sopro(dur - .82, .22, .35, 300, 2000)
    pof(dur - .58, 1.1)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", sys.argv[2], "-af", f"atempo={V}", "voz.wav"], check=True)
    m.voz = "voz.wav"
    m.main()
