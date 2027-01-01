"""Monta o vídeo do prato de anéis. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("O anel tá indo", .0, 1.02, 0), ("pro ralo!", 1.02, 1.95, 1), ("Com esse pratinho,", 2.16, 3.10, 1), ("ele tem", 3.12, 3.54, 0), ("onde ficar.", 3.54, 4.30, 1),
       ("Cabe anel,", 4.40, 5.16, 1), ("brinco", 5.28, 5.62, 1), ("e colar.", 5.62, 6.40, 1), ("E a inicial", 6.50, 7.04, 0), ("vem em dourado.", 7.04, 8.15, 1),
       ("Manda pra quem", 8.28, 9.02, 0), ("já perdeu um anel!", 9.02, 10.35, 1)]
sp = {(t, k): texto(t, 88 if len(t) > 16 else 100 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Seu anel quase", 78, BR, caixa=PR), texto("foi pro ralo?", 84, PR, caixa=AM)
R1, R2 = texto("salvo!", 84, PR, caixa=AM), texto("qual é a tua letra?", 72, PR, caixa=AM)
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)
CAI, PRA = (5.05, 5.64, 5.84), [7.06 + .115 * k for k in range(6)]


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < .95:
        cola(q, G1, W / 2, 222)
        cola(q, G2, W / 2, 356, 1 + .05 * max(0, 1 - t / .2))
    if 2.10 <= t < 4.5:
        cola(q, R1, W / 2, 330, pula(t - 2.10), min(1, (4.5 - t) / .15))
    if 7.45 <= t < 8.6:
        cola(q, R2, W / 2, 200, pula(t - 7.45))
    if t >= 8.9:
        cola(q, C1, W / 2, 300, pula(t - 8.9) * (1 + .025 * np.sin((t - 8.9) * 6)))
        cola(q, AV, W / 2, 1610, 1, min(1, (t - 8.9) / .3))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1490, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 3 * SR)

    def poe(s, t, v):
        i = int(max(0, t) * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 2, t, v)

    def tim(t, v, f=3200, d=.10):
        a = np.arange(int(1.0 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * w * np.exp(-a * h / d) for h, w in ((1, 1), (1.62, .5), (2.7, .3))) * np.minimum(a / .001, 1), t, v)

    def louca(t, v, f=1150):
        """Cerâmica batendo."""
        tim(t, .30 * v, f, .07)
        tim(t, .16 * v, f * 2.31, .04)
        poe(m.baque(170, .05, .6), t, .8 * v)

    def rola(t0, t1, r0, r1, v):
        """Anel rolando na louça: tiques cada vez mais juntos."""
        t = t0
        while t < t1:
            u = (t - t0) / (t1 - t0)
            tim(t, v * rng.uniform(.5, 1), rng.uniform(2500, 3100), .035)
            poe(m.clique(rng.uniform(2200, 3400)), t, v * .9)
            t += 1 / (r0 + (r1 - r0) * u)
    # A: rola rumo ao ralo, pula, prato chega, anel cai
    rola(0, 1.08, 11, 26, .07)
    sopro(0, 1.1, .12, 500, 2500)
    tim(1.10, .30, 2900, .22)
    sopro(1.03, .62, .42)
    louca(1.66, 1.1)
    tim(2.06, .42, 3136, .40)
    tim(2.10, .18, 4699, .30)
    rola(2.16, 2.6, 12, 18, .09)
    # B: moeda girando até deitar
    rola(2.6, 4.02, 9, 48, .10)
    tim(4.05, .26, 2637, .25)
    tim(4.14, .20, 3951, .45)
    # C: joias
    tim(CAI[0], .34, 2794, .25)
    rola(CAI[0] + .08, CAI[0] + .60, 12, 40, .07)
    for k, t in enumerate(CAI[1:]):
        tim(t, .26, (2093, 2349)[k], .12)
        poe(m.baque(210, .04, .5), t, .35)
    for _ in range(85):
        t = 5.90 + .86 * rng.random()
        tim(t, .10 * rng.uniform(.2, 1), rng.uniform(2800, 5600), rng.uniform(.02, .06))
    tim(6.76, .18, 3951, .30)
    # D: pratos batendo no ritmo e brilho subindo
    sopro(6.85, .5, .30)
    for k, t in enumerate(PRA):
        louca(t, .42, (980, 1100, 1175, 1318, 1480, 1568)[k])
        tim(7.90 + .07 * k, .09, (2093, 2349, 2637, 3136, 3520, 4186)[k], .25)
    # E: prato encosta, outro anel cai e rola
    sopro(8.58, .28, .12)
    louca(8.86, .32)
    tim(10.04, .20, 2900, .20)
    tim(10.60, .18, 2600, .10)
    rola(10.62, dur, 9, 11, .06)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
