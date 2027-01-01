"""Monta o vídeo das presilhas de margarida. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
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
V = 1.06                                     # voz só um tiquinho mais rápida
LEG = [("Trança", 0, .58, 0), ("desmanchando?", .58, 1.46, 1), ("Prende com", 1.54, 2.06, 0), ("flor!", 2.06, 2.60, 1), ("Mini presilha", 2.64, 3.38, 0), ("de margarida,", 3.38, 4.02, 1),
       ("de várias cores.", 4.02, 5.06, 1), ("Abriu,", 5.36, 5.80, 0), ("mordeu,", 5.84, 6.32, 1), ("ficou.", 6.34, 6.92, 1), ("Na trança,", 6.98, 7.66, 0), ("no coque,", 7.68, 8.22, 0),
       ("onde você quiser.", 8.24, 9.30, 1), ("Manda pra quem", 9.50, 10.18, 0), ("ama trança!", 10.18, 11.35, 1)]
LEG = [(t, a / V, b / V, k) for t, a, b, k in LEG]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Sua trança", 84, BR, caixa=PR), texto("já desmanchou?", 80, PR, caixa=AM)
G3 = texto("NHAC!", 140, AM, 14)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 30, BR, caixa=(12, 20, 24, 170), pad=(16, 6), raio=14)
TB, TC, TF, TD, TE = 2.7, 5.1, 6.8, 7.6, 9.1
MORDE = (.98, 1.18, 1.38, 1.58, 1.78, 1.98, 2.16)


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.9:
        a = min(1, (1.9 - t) / .08)
        cola(q, G1, W / 2, 172, 1, a)
        cola(q, G2, W / 2, 312, 1 + .05 * max(0, 1 - t / .2), a)
    if TC + .76 <= t < TC + 1.40:
        cola(q, G3, W / 2, 420, pula(t - TC - .76))
    if t >= TE + .10:
        a = t - TE - .10
        cola(q, C1, W / 2, 190, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1850, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            y = 1740 if t < TB or t >= TE or TF <= t < TD else 1650 if TB <= t < TC else 1640
            cola(q, sp[(tx, k)], W / 2, y, .82 + .18 * pula(t - a - D))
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
        poe(m.baque(170, .06, .5), t, v)
        for k, f in enumerate((1700, 2500, 2100)):
            poe(m.clique(f), t + .007 * k, .7 * v)
    NOTAS = (1047, 1175, 1319, 1568, 1760, 2093, 2349, 2637, 3136, 3520, 4186)
    # A: fios escapam; as flores mordem subindo a escala
    for i, t in enumerate((.02, .14, .26, .40, .56)):
        boing(t, .20, 300 + 60 * i, .22)
    for i, t in enumerate(MORDE):
        sopro(t - .34, .32, .16, 700, 4500)
        mordida(t, .85)
        sino(t, NOTAS[i], .11)
    # B: chuva na bandeja
    for _ in range(95):
        t = TB + .02 + 1.75 * rng.beta(1.7, 1.9)
        poe(m.clique(rng.uniform(1900, 4200)), t, rng.uniform(.10, .38))
        if rng.random() < .35:
            sino(t, rng.choice(NOTAS[3:]), rng.uniform(.012, .035))
    # C: abre, morde, puxão
    poe(m.clique(1700), TC + .28, .5)
    boing(TC + .29, .22, 620, .22)
    sopro(TC + .46, .30, .35)
    mordida(TC + .76, 1.25)
    boing(TC + 1.18, .45, 240, .5)
    # F: passeio pela trança
    sopro(TF, .75, .30, 500, 4000)
    # D: coroa de flores
    for i in range(11):
        t = TD + .12 + .10 * i
        mordida(t, .55)
        sino(t, NOTAS[i], .09)
    # E: balanço e flores chegando
    sopro(TE, .6, .25, 400, 2600)
    for i in range(7):
        sopro(TE + .15 + .09 * i, .35, .10, 900, 5000)
        poe(m.clique(2200 + 120 * i), TE + .80 + .13 * i, .18)
    sino(TE + 1.5, 2093, .06)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", sys.argv[2], "-af", f"atempo={V}", "voz.wav"], check=True)
    m.voz = "voz.wav"
    m.main()
