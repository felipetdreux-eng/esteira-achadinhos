"""Monta o vídeo do suporte de papel toalha. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("O papel toalha", 0, 1.06, 0), ("saiu rolando", 1.06, 1.86, 1), ("de novo?", 1.86, 2.36, 0), ("Nesse suporte", 2.56, 3.58, 0), ("ele fica em pé", 3.60, 4.46, 1),
       ("e você puxa", 4.46, 5.28, 0), ("a folha", 5.28, 5.54, 1), ("com uma mão só", 5.54, 6.40, 1), ("No banheiro", 6.52, 7.26, 0), ("guarda papel", 7.36, 8.02, 0),
       ("higiênico", 8.02, 8.90, 1), ("Manda pra quem", 9.08, 9.62, 0), ("vive enrolado!", 9.62, 10.95, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("O papel toalha", 84, BR, caixa=PR), texto("fugiu de novo?", 92, PR, caixa=AM)
G3, G4, G5 = (texto(x, 88, PR, caixa=AM) for x in ("fica em pé", "puxou, saiu", "vai pro banheiro"))
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
TB, TC, TD, TE = 2.6, 4.6, 6.9, 9.3
BATE, CAI = .42, .42 + .52 + .433             # rolo na caneca; rolo no suporte


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < .70 or CAI + .04 <= t < 2.5:           # sai da frente do salto do rolo
        e = 1 if t < 1 else pula(t - CAI - .04)
        cola(q, G1, W / 2, 205, e)
        cola(q, G2, W / 2, 357, e * (1 + .05 * max(0, 1 - t / .2)))
    for g, a, b, y in ((G3, TB + 1.05, TC - .05, 290), (G4, TC + .45, TC + 1.5, 220), (G5, TD + .25, TE - .1, 290)):
        if a <= t < b:
            cola(q, g, W / 2, y, pula(t - a), min(1, (b - t) / .12))
    if t >= TE + .1:
        a = t - TE - .1
        cola(q, C1, W / 2, 270, pula(a) * (1 + .025 * np.sin(a * 6)))
        cola(q, AV, W / 2, 1600, 1, min(1, a / .4))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1580 if t < TB else 1490, .82 + .18 * pula(t - a - D))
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
        n = int(.7 * SR)
        k = np.arange(n) / SR
        poe(sum(np.sin(2 * np.pi * f * h * k) * a * np.exp(-k * h / d) for h, a in ((1, 1), (2.76, .4), (5.4, .15))) * np.minimum(k / .002, 1), t, v)

    def farfalha(t, d, v):
        """Papel mexendo."""
        sopro(t, d, .7 * v, 1800, 8000)
        for _ in range(int(60 * d)):
            poe(m.clique(rng.uniform(2600, 5200)), t + d * rng.random(), rng.uniform(.03, .14) * v)

    def rasga(t, v):
        n = int(.16 * SR)
        poe(m.ruido(.16, 1500, 9000) * np.linspace(.4, 1, n) * (.55 + .45 * np.sign(np.sin(np.arange(n) / SR * 2 * np.pi * 95))), t, v)

    def fofo(t, v, f=105):
        poe(m.baque(f, .10, .35), t, v)
    n = int(BATE * SR)                               # rolando
    poe(m.ruido(BATE, 90, 500) * (1 + .4 * np.sin(np.arange(n) / SR * 40)), 0, .30)
    farfalha(0, BATE, .7)
    fofo(BATE, .8)
    poe(m.clique(1500), BATE, .9)
    sino(BATE, 1250, .22, .12)
    poe(m.baque(170, .06, .5), BATE + .20, .8)
    sino(BATE + .20, 980, .18, .10)
    for _ in range(18):
        poe(m.gota(rng.uniform(350, 900)), BATE + .15 + .7 * rng.random(), rng.uniform(.06, .20))
    farfalha(BATE + .03, .48, 1.0)
    sopro(BATE + .02, .5, .30)
    sopro(CAI - .36, .36, .28)
    fofo(CAI, 1.2, 92)
    sino(CAI, 620, .22, .16)
    sopro(CAI + .02, .9, .10, 300, 1500)
    for ti, f, v in ((.10, 420, 1.0), (.36, 640, .8), (.60, 860, .7)):      # montagem
        sopro(TB + ti - .16, .18, .2)
        poe(m.baque(120 + f / 10, .07, .45), TB + ti, .9 * v)
        poe(m.clique(1500 + f), TB + ti, .5 * v)
        sino(TB + ti, f, .26 * v, .15)
    sopro(TB + .74, .30, .28)
    fofo(TB + 1.02, 1.2, 92)
    sino(TB + 1.02, 620, .18, .14)
    sopro(TB + 1.05, .8, .12, 300, 1500)
    farfalha(TC + .28, .74, 1.0)                     # puxa, rasga, cai
    rasga(TC + 1.02, .55)
    poe(m.clique(1900), TC + 1.09, .6)
    farfalha(TC + 1.15, .42, .6)
    fofo(TC + 1.56, .55, 130)
    n = int(.65 * SR)                                # bebe o suco
    poe(m.ruido(.65, 250, 1400) * np.linspace(1, 0, n) ** 1.5, TC + 1.58, .28)
    for k in range(9):
        poe(m.gota(320 + 55 * k), TC + 1.60 + .06 * k, .16)
    for i, ti in enumerate((.22, .62, 1.02)):        # rolos fofos
        sopro(TD + ti - .26, .26, .24)
        fofo(TD + ti, 1.1, 100 + 14 * i)
        sino(TD + ti, 520 + 130 * i, .10, .10)
    for i in range(3):
        sopro(TD + 1.45 + .12 * i, .55, .16, 500, 2500)
    for t0 in (-.12, .18, .48, .78, 1.10, 1.40, 1.70):
        farfalha(TE + max(0, t0), .30, .7)
        if TE + t0 + .5 < dur:
            rasga(TE + t0 + .28, .30)
            sopro(TE + t0 + .36, .40, .16)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
