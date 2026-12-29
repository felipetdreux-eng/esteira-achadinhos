"""Monta o vídeo da luva de silicone. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Ainda pega", 0, .68, 0), ("panela quente", .68, 1.34, 1), ("com pano", 1.34, 1.76, 0), ("de prato?", 1.76, 2.26, 1), ("Veste", 2.32, 2.74, 0), ("essa luva!", 2.74, 3.60, 1),
       ("É silicone", 3.68, 4.04, 1), ("por fora", 4.04, 4.70, 0), ("com relevo", 4.70, 5.44, 1), ("pra não", 5.44, 5.78, 0), ("escorregar", 5.78, 6.40, 1), ("e punho", 6.40, 6.94, 0), ("comprido", 6.94, 7.62, 1),
       ("Usou", 7.72, 8.10, 0), ("pendurou!", 8.10, 8.88, 1), ("Manda pra turma", 8.98, 9.56, 0), ("do pano de prato!", 9.56, 10.7, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Pegando panela", 90, BR, caixa=PR), texto("com pano de prato?", 82, PR, caixa=AM)
PA = texto("PÁ!", 150, AM, 14)
SEL = [(texto(x, 82, PR, caixa=AM), a, b, y) for x, a, b, y in (("relevo na palma", 4.55, 5.55, 215), ("não sai do lugar", 5.98, 6.75, 330), ("punho comprido", 7.10, 8.05, 300))]
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TB, TG, TC, TD, TE, TF = 2.6, 4.0, 5.6, 6.8, 8.1, 9.3


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < .46 or .86 < t < 1.60:
        a = min(1, (1.60 - t) / .08)
        cola(q, G1, W / 2, 225, 1, a)
        cola(q, G2, W / 2, 375, 1 + .05 * max(0, 1 - t / .2), a)
    if .46 <= t < .86:
        cola(q, PA, W / 2, 330, pula(t - .46), min(1, (.86 - t) / .06))
    for g, a, b, y in SEL:
        if a <= t < b:
            cola(q, g, W / 2, y, pula(t - a), min(1, (b - t) / .08))
    if t >= TF + .15:
        a = t - TF - .15
        cola(q, C1, W / 2, 265, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1610, 1, min(1, a / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1610 if TG <= t < TC else 1500, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 2 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        n = int(d * SR)
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2, t, v)

    def sino(t, f, v, d=.10):
        k = np.arange(int(.7 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * k) * a * np.exp(-k * h / d) for h, a in ((1, 1), (2.76, .4), (5.4, .15))) * np.minimum(k / .002, 1), t, v)

    def chiado(t, d, v):
        """Fritura e pano queimando."""
        n = int(d * SR)
        e = np.minimum(np.linspace(0, d, n) / .05, 1) * np.minimum(np.linspace(d, 0, n) / .15, 1)
        poe(m.ruido(d, 2600, 9000) * e, t, v)
        for _ in range(int(d * 34)):
            poe(m.clique(rng.uniform(2800, 6000)), t + d * rng.random(), rng.uniform(.1, .6) * v)

    def fofo(t, v=1.0):
        poe(m.baque(120, .08, .5), t, 1.2 * v)
        poe(m.baque(210, .05, .8), t + .012, .6 * v)
    chiado(0, 2.55, .22)
    sopro(.20, .30, .50)
    fofo(.46, 1.3)
    poe(m.clique(1500), .46, 1.0)
    sopro(.48, .40, .35, 300, 2400)               # pano voando
    sopro(.74, .26, .25)
    fofo(1.02, 1.1)
    sino(1.02, 520, .22, .14)
    sopro(1.52, .40, .45, 500, 4200)              # panqueca sobe
    for a in (1.72, 1.92, 2.12):
        sopro(a, .16, .20, 700, 4000)
    fofo(2.36, 1.0)
    poe(m.gota(240), 2.36, .8)
    chiado(2.36, .24, .5)
    sopro(TB, .24, .45)
    fofo(TB + .20, 1.2)
    for a in (.77, 1.07):
        poe(m.gota(330 + 300 * (a - .7)), TB + a, .55)
    for t0, f0 in ((.10, 300), (.80, 380)):       # relevo brotando: escadinha de pops
        for i in range(16):
            poe(m.gota(f0 + 34 * i), TG + t0 + .05 + i * .036, .30)
            poe(m.clique(2200 + 90 * i), TG + t0 + .05 + i * .036, .16)
    sopro(TC - .02, .16, .3)
    fofo(TC + .12, 1.0)
    sino(TC + .12, 760, .28, .22)
    sopro(TC + .22, .30, .30)
    sopro(TC + .56, .34, .30)
    sopro(TD + .10, .62, .34, 250, 1800)
    for _ in range(14):
        poe(m.clique(rng.uniform(1500, 2600)), TD + .10 + .5 * rng.random(), rng.uniform(.05, .2))
    for i in range(8):
        poe(m.gota(300 + 45 * i), TD + .40 + .07 * (i // 2) + .03 * (i % 2), .50)
        poe(m.baque(190, .04, .5), TD + .66 + .07 * (i // 2) + .03 * (i % 2), .25)
    sopro(TE, .28, .45)
    sino(TE + .26, 1250, .40, .20)
    poe(m.clique(2100), TE + .26, .9)
    fofo(TE + .27, .5)
    for a, f in ((.36, 1700), (.50, 2050), (.74, 1850), (.98, 2050)):
        sino(TE + a, f, .07, .10)
    sopro(TF + .02, .42, .35, 300, 2400)
    fofo(TF + .42, .8)
    chiado(TF + .46, dur - TF - .50, .22)
    sopro(dur - .55, .50, .32)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
