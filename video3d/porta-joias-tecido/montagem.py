"""Monta o vídeo do porta-joias de tecido. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Puxou um colar", .04, .96, 0), ("e veio o nó", .96, 1.48, 0), ("inteiro?", 1.48, 2.12, 1), ("Nesse livrinho", 2.66, 3.48, 0), ("de tecido", 3.48, 4.2, 1),
       ("cada joia tem", 4.28, 5.14, 0), ("o seu bolso", 5.14, 5.95, 1), ("Folheia", 6.14, 6.76, 1), ("acha", 6.86, 7.06, 1), ("e fecha", 7.06, 7.58, 0), ("no zíper", 7.58, 8.2, 1),
       ("Manda pra quem", 8.36, 9.0, 0), ("embola tudo", 9.0, 9.9, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Puxou UM colar", 78, BR, caixa=PR), texto("e veio TODOS", 82, PR, caixa=AM)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)
CAI = [2.1 + t for t in (.16, .46, .78, 1.08, 1.40, 1.72)]


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 2.1:
        cola(q, G1, W / 2, 262)
        cola(q, G2, W / 2, 398, 1 + .05 * max(0, 1 - t / .2))
    if t >= 8.95:
        cola(q, C1, W / 2 - 70, 300, pula(t - 8.95) * (1 + .025 * np.sin((t - 8.95) * 6)))
        cola(q, AV, W / 2, 1740, 1, min(1, (t - 8.95) / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1610, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def tim(t, v, f=3200, d=.10):
        a = np.arange(int(.4 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * w * np.exp(-a * h / d) for h, w in ((1, 1), (1.62, .5), (2.7, .3))) * np.minimum(a / .001, 1), t, v)

    def chacoalha(t, d, n, v):
        """Corrente de metal mexendo."""
        for _ in range(n):
            q = t + d * rng.random()
            tim(q, v * rng.uniform(.2, 1), rng.uniform(2600, 5600), rng.uniform(.02, .07))
            poe(m.clique(rng.uniform(3000, 5200)), q, .6 * v * rng.uniform(.3, 1))

    def ziper(t, d, v):
        """Dentes passando rápido, agudo subindo."""
        n = int(70 * d)
        for i in range(n):
            u = (i + .5) / n
            poe(m.clique(1700 + 1500 * u), t + d * (.5 - .5 * np.cos(np.pi * u)), v * rng.uniform(.6, 1))
        sopro(t, d, .8 * v, 1500, 6000)

    def pagina(t, v):
        sopro(t, .30, v, 500, 5000)
        poe(m.baque(150, .05, .7), t + .36, .8 * v)
    # A: nó sobe e sacode
    chacoalha(0, .75, 42, .16)
    sopro(.05, .6, .20)
    for a in (.70, 1.01, 1.32, 1.64):
        chacoalha(a + .14, .22, 22, .22)
    # B: joias caindo nos bolsos, zíper em cada um
    sopro(1.98, .30, .30)
    for k, t in enumerate(CAI):
        poe(m.baque(175, .05, .5), t, .55)
        tim(t, .20, (2350, 2640, 2960, 3140, 3520, 3950)[k], .16)
        ziper(t + .08, .30, .12)
    # C: corrente escorrendo no bolso e zíper fechando
    chacoalha(4.6, 1.05, 90, .13)
    ziper(5.72, .36, .34)
    poe(m.clique(2100), 6.08, .6)
    # D: folhas
    for i in range(4):
        pagina(6.32 + .15 * i, .30)
    tim(7.14, .22, 3136, .25)
    tim(7.22, .18, 3951, .25)
    # F: capa fecha e o zíper dá a volta
    sopro(7.42, .36, .40)
    poe(m.baque(85, .11, .6), 7.76, 1.1)
    ziper(7.84, .70, .34)
    poe(m.clique(1900), 8.52, .8)
    # E: pula de pé; o nó cai de novo
    sopro(8.56, .34, .35)
    poe(m.baque(110, .09, .5), 8.90, .9)
    chacoalha(8.95, .35, 8, .10)
    sopro(10.0, .45, .25)
    chacoalha(10.45, .15, 26, .26)
    poe(m.baque(130, .07, .5), 10.50, .5)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
