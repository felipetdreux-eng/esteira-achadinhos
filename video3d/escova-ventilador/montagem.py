"""Monta o vídeo da escova de frestas (formato absurdo). Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Ligaram", .0, .92, 0), ("o ventilador.", .92, 2.0, 1), ("A sala", 2.48, 3.06, 0), ("virou deserto.", 3.06, 4.5, 1), ("Apareceu", 4.80, 5.52, 0), ("um camelo.", 5.52, 6.7, 1),
       ("Entra a escova", 7.20, 8.44, 1), ("de frestas.", 8.44, 9.5, 0), ("O camelo", 10.50, 11.05, 0), ("pediu demissão.", 11.05, 12.55, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Previsão do tempo:", 80, BR, caixa=PR), texto("deserto na sala", 88, PR, caixa=AM)
TAM = [(2.95, 4.9, texto("umidade: 0%", 92, PR, caixa=AM)), (5.45, 7.2, texto("fauna: 1 CAMELO", 88, BR, caixa=(178, 22, 30)))]
FI = texto("camelo: sem emprego", 76, PR, caixa=AM)
PC = {k: texto(f"areia: {k}%", 92, PR if k == 0 else BR, caixa=AM if k == 0 else PR) for k in range(0, 101, 2)}
C1, AV = texto("Link? Toca no @ embaixo", 58, PR, caixa=AM), texto("animação 3D ilustrativa", 28, BR, caixa=(12, 20, 24, 150), pad=(18, 6), raio=16)


def prog(T):
    if T < 9.3:
        return float(np.interp(T, [8.5, 9.3], [0, .105]))
    u = min(1, (T - 9.3) / 1.02)
    return .105 + .895 * (u * u * (3 - 2 * u) * .75 + u * .25)


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 2.1:
        k = min(1, (2.1 - t) / .12)
        cola(q, G1, W / 2, 250, 1, k)
        cola(q, G2, W / 2, 392, 1 + .05 * max(0, 1 - t / .2), k)
    for a, b, g in TAM:
        if a <= t < b:
            cola(q, g, W / 2, 285, pula(t - a))
    if 9.3 <= t < 10.8:                     # só na volta inteira: some o deserto junto com o número
        k = int(round((1 - prog(t)) * 50)) * 2
        cola(q, PC[k], W / 2, 250, 1 if k else 1 + .12 * max(0, 1 - (t - 10.3) / .2))
    if 10.9 <= t < 12.2:
        cola(q, FI, W / 2, 285, pula(t - 10.9))
    if t >= 12.2:
        cola(q, C1, W / 2, 285, pula(t - 12.2))
    if t >= 10.9:
        cola(q, AV, W / 2, 1712, 1, min(1, (t - 10.9) / .3))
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

    def vento(t0, t1, v0, v1, lo, hi, bat=0):
        n = int((t1 - t0) * SR)
        a = np.arange(n) / SR
        e = np.linspace(v0, v1, n) * np.minimum(a / .08, 1) * np.minimum((t1 - t0 - a) / .12, 1)
        poe(m.ruido(t1 - t0, lo, hi) * e * (1 + bat * np.sin(2 * np.pi * 21 * a)), t0, 1)

    def cerdas(t, d, v):                                # cerda raspando arame: tec-tec rápido
        n = int(d * 55)
        for i in range(n):
            poe(m.clique(rng.uniform(1700, 2900)), t + d * i / n + rng.uniform(0, .004), v * rng.uniform(.5, 1))
        sopro(t - .03, d + .06, v * 1.6, 2200, 8000)

    def tim(t, v, f=2100, d=.16):
        a = np.arange(int(.9 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * a) * w * np.exp(-a * h / d) for h, w in ((1, 1), (2.32, .4), (3.9, .2))) * np.minimum(a / .001, 1), t, v)

    def casco(t, v, f=120):
        poe(m.baque(f, .05, .5), t, v)
    # A: ventilador ligando
    poe(m.clique(1500), .02, .7)
    vento(0, 2.6, .10, .26, 180, 1500, .35)
    sopro(1.95, .95, .55, 200, 3000)
    # B e C: vento no deserto, bola de mato quicando
    vento(2.6, 4.9, .16, .08, 250, 1100, .15)
    vento(4.9, 7.2, .06, .05, 250, 1000, .15)
    sopro(2.75, 1.0, .25, 90, 500)
    for t in (2.62 + k * np.pi / 4.4 for k in range(1, 4)):
        poe(m.baque(170, .04, .9), t, .22)
    for k in range(5):
        casco(5.0 + .25 * k, .28, 105 + 14 * (k % 2))
    for k in range(3):                                  # mastiga
        sopro(6.45 + .28 * k, .14, .20, 300, 1600)
    # D: a escova se arranca da areia, gira e encosta
    sopro(7.30, .30, .22, 300, 2500)
    poe(m.baque(85, .12, .8), 7.54, .6)
    sopro(7.56, .32, .5, 900, 6000)
    for k in range(3):
        sopro(7.68 + .16 * k, .15, .28, 500, 3500)
    poe(m.baque(180, .06, .5), 8.38, .5)
    tim(8.38, .10, 1500, .12)
    # E e F: varrida
    cerdas(8.52, .76, .16)
    cerdas(9.30, 1.02, .30)
    for _ in range(26):
        poe(m.baque(rng.uniform(150, 230), .03, .9), 9.0 + 1.55 * rng.beta(2, 1.5), rng.uniform(.05, .14))
    for t, f in ((10.32, 1568), (10.40, 2093), (10.48, 2637)):
        tim(t, .24, f, .30)
    # G: vento limpo, patas, mala
    vento(10.8, dur, .07, .07, 300, 2200, .2)
    for k in range(9):
        casco(10.9 + .29 * k, .26, 115 + 16 * (k % 2))
        if k % 2:
            poe(m.clique(1300), 10.98 + .29 * k, .10)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
