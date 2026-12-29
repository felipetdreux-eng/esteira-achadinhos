"""Monta o vídeo da caixa de cabos. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Puxou um cabo", 0, 1.12, 0), ("e veio o ninho", 1.12, 1.84, 1), ("todo?", 1.84, 2.42, 1), ("Nessa caixa", 2.70, 3.42, 0), ("cada cabo", 3.46, 4.20, 1),
       ("tem a sua", 4.20, 4.72, 0), ("divisória", 4.72, 5.44, 1), ("Cabe até", 5.58, 6.02, 0), ("carregador", 6.02, 6.86, 1), ("Precisou?", 7.20, 7.76, 0),
       ("Sai um só", 7.76, 8.66, 1), ("Manda pro dono", 8.94, 9.68, 0), ("dessa bagunça!", 9.68, 11.0, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Puxou um cabo e", 84, BR, caixa=PR), texto("veio o ninho todo?", 88, PR, caixa=AM)
G3, G4, G5 = (texto(x, 88, PR, caixa=AM) for x in ("22 divisórias", "cabe carregador", "puxou, saiu 1 só"))
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TB, TC, TD, TE = 2.9, 5.8, 7.3, 9.1


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 1.25:
        a = min(1, (1.25 - t) / .12)
        cola(q, G1, W / 2, 190, 1, a)
        cola(q, G2, W / 2, 338, 1 + .05 * max(0, 1 - t / .2), a)
    for g, a, b, y in ((G3, TB + 1.75, TC - .05, 270), (G4, TC + .55, TD - .05, 270), (G5, TD + .30, TE - .05, 270)):
        if a <= t < b:
            cola(q, g, W / 2, y, pula(t - a), min(1, (b - t) / .12))
    if t >= TE + .1:
        a = t - TE - .1
        cola(q, C1, W / 2, 270, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1640, 1, min(1, a / .4))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1590 if t < TB or TC <= t < TD else 1540, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 2 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        n = int(d * SR)
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2, t, v)

    def corre(t, d, v, f0=420, f1=1300):
        """Cabo deslizando: chiado que sobe de tom, com estalinhos."""
        n = int(d * SR)
        k = np.linspace(0, 1, n)
        fase = 2 * np.pi * np.cumsum(f0 + (f1 - f0) * k ** 1.5) / SR
        poe(np.sin(fase) * np.sin(np.pi * k) ** 1.5 * .35 + m.ruido(d, 1200, 6000) * np.sin(np.pi * k) ** 1.2 * .6, t, v)
        for _ in range(int(26 * d)):
            poe(m.clique(rng.uniform(2200, 4200)), t + d * rng.random(), rng.uniform(.05, .16) * v * 2)

    def toc(t, v, f=125):
        """Rolinho batendo no plástico."""
        poe(m.baque(f, .06, .45), t, v)
        poe(m.clique(1300 + 3 * f), t + .003, .45 * v)

    def plugues(t, v, k=5):
        for _ in range(k):
            poe(m.clique(rng.uniform(2800, 4800)), t + .12 * rng.random(), rng.uniform(.1, .4) * v)
    sopro(0, .30, .35)                                       # trancos no ninho
    for t in (.05, .55, .95):
        sopro(t, .22, .30)
        poe(m.baque(150, .05, .5), t + .05, .55)
        plugues(t + .05, .6, 8)
    for j in range(8):                                       # escorre pros vãos
        a = 1.05 + (.085 * (j - 1) if j else .60)
        corre(a + .10, .72, .17, 360 + 40 * j, 1000 + 90 * j)
        toc(a + .82, .75, 115 + 9 * j)
    for i in range(12):                                      # cascata, cada um num tom
        t = TB + .16 + .125 * i
        toc(t, .85, 108 + 7 * i)
        poe(m.gota(330 * 2 ** ((0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 26)[i] / 12)), t, .20)
    sopro(TB + 2.02, .35, .25)
    toc(TB + 2.42, 1.1, 90)
    plugues(TB + 2.46, .6, 10)
    for t, f in ((TC + .30, 88), (TC + .68, 96)):            # carregadores
        sopro(t - .25, .26, .28)
        toc(t, 1.25, f)
        plugues(t + .03, .5, 6)
    corre(TD + .12, 1.55, .34, 300, 1150)                    # puxa um só
    for t, f in ((TE + .18, 92), (TE + .38, 104)):
        toc(t, 1.0, f)
        plugues(t, .4, 6)
    for t0 in (.58, 1.36):                                   # onda
        for i in range(8):
            t = TE + t0 + .42 + .052 * i
            if t < dur - .1:
                toc(t, .28, 130 + 10 * i)
                poe(m.gota(420 + 60 * i), t - .3, .08)
    corre(TE + 1.40, .85, .30, 300, 1300)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
