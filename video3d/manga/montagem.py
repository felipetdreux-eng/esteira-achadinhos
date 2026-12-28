"""Monta o vídeo da esponja manga. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
Depois de montar, cortar os 7 primeiros quadros (o título tapava a esponja na capa).
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
m.COR = ",eq=saturation=1.22:gamma=0.95"
LEG = [("Espalhe base", 0, .82, 0), ("perfeitamente", .82, 1.54, 1), ("com a esponja", 1.54, 2.18, 0), ("em formato", 2.18, 2.60, 0),
       ("de manga", 2.60, 3.30, 1), ("Esponja macia", 3.40, 4.28, 1), ("em formato", 4.28, 4.74, 0), ("de manga", 4.74, 5.12, 0),
       ("pra espalhar", 5.12, 5.60, 0), ("base", 5.60, 6.06, 1), ("corretivo", 6.06, 6.56, 1), ("e pó", 6.56, 7.20, 1),
       ("O link tá na bio", 7.46, 8.40, 1), ("Segue a página", 8.68, 9.42, 1), ("que tem mais achado", 9.42, 10.40, 0), ("assim todo dia", 10.40, 11.2, 0)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Isso NÃO é", 88, BR, caixa=PR), texto("uma manga", 96, PR, caixa=AM)
G3 = texto("PUF!", 130, AM, 14)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 190))


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 2.0:
        cola(q, G1, W / 2, 310)
        cola(q, G2, W / 2, 453, 1 + .07 * max(0, 1 - abs(t - .24) / .14))
    if 6.6 <= t < 7.6:
        cola(q, G3, W / 2, 290, pula(t - 6.6), min(1, (7.6 - t) / .2))
    if t >= 7.8:
        cola(q, C1, W / 2, 262, pula(t - 7.8) * (1 + .025 * np.sin((t - 7.8) * 6)))
        cola(q, AV, W / 2, 1590, 1, min(1, (t - 7.8) / .4))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1490, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def boing(f=170, d=.13):
    n = int(.4 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * (f * t + 1.6 * np.sin(t * 60) * np.exp(-t * 9))) * m.ev(n, .003, d)


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 2 * SR)

    def poe(s, t, v):
        i = int(t * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        n = int(d * SR)
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2, t, v)
    for t, v in ((.21, 1), (.82, .6), (1.24, .3)):
        poe(m.baque(85, .10, .12), t, v)
        poe(boing(), t + .05, .45 * v)
    sopro(1.8, .5, .3)
    for i in range(6):
        poe(m.gota(420 + 70 * i), 2.12 + .045 * i, .4)
    sopro(3.45, .4, .32)
    poe(m.baque(75, .09, .1), 4.22, .7)
    poe(m.gota(260), 4.24, .8)
    poe(m.gota(340), 4.33, .5)
    sopro(4.5, 1.1, .22, 250, 1800)
    poe(m.gota(480), 5.56, .5)
    sopro(6.2, .42, .3)
    poe(m.baque(62, .16, .2), 6.6, 1.1)
    n = int(1.1 * SR)
    poe(m.ruido(1.1, 500, 5000) * m.ev(n, .006, .24), 6.6, .55)
    poe(boing(130), 6.65, .4)
    poe(m.baque(95, .08, .12), 7.32, .4)
    for _ in range(26):
        t = 7.95 + 1.9 * rng.beta(1.6, 1.8)
        poe(m.baque(rng.uniform(100, 170), .06, .1), t, rng.uniform(.1, .32))
        poe(boing(rng.uniform(180, 330), .06), t + .03, rng.uniform(.05, .13))
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
