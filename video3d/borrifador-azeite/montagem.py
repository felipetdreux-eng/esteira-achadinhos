"""Monta o vídeo do borrifador de azeite. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Chega de", 0, .88, 0), ("encharcar", .88, 1.38, 1), ("a salada", 1.38, 1.90, 0), ("de azeite!", 1.90, 2.70, 1),
       ("Esse borrifador", 2.82, 3.56, 0), ("é 2 em 1", 3.56, 4.60, 1), ("Apertou,", 4.82, 5.34, 0), ("sai em névoa", 5.38, 6.10, 1),
       ("Abriu", 6.18, 6.48, 0), ("a tampinha,", 6.48, 7.12, 0), ("ele despeja", 7.20, 8.08, 1), ("E o pote", 8.12, 8.78, 0), ("é de vidro", 8.78, 9.52, 1),
       ("O link tá na bio", 9.64, 10.62, 1), ("Segue a página", 10.82, 11.34, 1), ("que todo dia", 11.34, 12.04, 0), ("tem achado novo", 12.04, 13.0, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Azeite em névoa", 88, BR, caixa=PR), texto("num aperto só", 84, PR, caixa=AM)
R = [(3.3, 5.0, texto("2 em 1", 92, PR, caixa=AM)), (5.0, 6.5, texto("1. Borrifa", 84, PR, caixa=AM)), (6.5, 8.5, texto("2. Despeja", 84, PR, caixa=AM))]
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))
JATOS = [(0, .16), (.80, .42), (1.80, .45), (5.14, .50), (5.88, .60), (10.45, .32), (10.90, .32), (11.35, .32), (11.80, .32), (12.25, .32), (12.70, .30), (13.15, .45)]


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 2.9:
        cola(q, G1, W / 2, 285)
        cola(q, G2, W / 2, 415, 1 + .05 * max(0, 1 - t / .2))
    for a, b, tx in R:
        if a <= t < b:
            cola(q, tx, W / 2, 290, pula(t - a))
    if t >= 10.05:
        cola(q, C1, W / 2, 262, pula(t - 10.05) * (1 + .025 * np.sin((t - 10.05) * 6)))
        cola(q, AV, W / 2, 1590, 1, min(1, (t - 10.05) / .4))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1490, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 2 * SR)

    def poe(s, t, v):
        i = int(t * SR)
        x[i:i + len(s)] += s * v

    def jato(t, d, v):
        """Clique da alavanca e o tssss da névoa."""
        if t > 0:
            poe(m.clique(1500), t - .05, .55)
        n = int((d + .25) * SR)
        k = np.arange(n) / SR
        e = np.minimum(k / .012, 1) * np.where(k < d, 1 - .35 * k / d, .65 * np.exp(-(k - d) / .06))
        poe(m.ruido(d + .25, 2600, 9500) * e, t, v)

    def baque(t, v, f=100):
        poe(m.baque(f, .10, .4), t, v)

    def fio(t, d, v, sobe=False):
        """Líquido caindo: ruído macio e borbulhas; o tom sobe quando o pote enche."""
        n = int(d * SR)
        poe(m.ruido(d, 250, 1300) * np.minimum(np.arange(n) / 2000, 1) * np.minimum((n - np.arange(n)) / 3000, 1), t, .35 * v)
        for i in range(int(d * 26)):
            u = rng.random()
            f = (260 + 420 * u if sobe else rng.uniform(260, 460)) * rng.uniform(.85, 1.15)
            poe(m.gota(f), t + u * d, rng.uniform(.12, .34) * v)
    for t, d in JATOS:
        jato(t, d, .34)
    for t in (1.10, 2.10):                      # salada pula
        for _ in range(9):
            poe(m.clique(rng.uniform(900, 2100)), t + .16 * rng.random(), rng.uniform(.08, .2))
    baque(3.22, 1.1)
    poe(m.clique(2500), 3.225, .5)
    poe(m.clique(1900), 6.60, .8)               # tampinha
    poe(m.clique(2600), 6.64, .5)
    fio(7.68, .85, .8)
    fio(8.5, .86, 1.0, True)
    baque(9.76, 1.1, 115)                       # cabeça encaixa
    poe(m.clique(2100), 9.765, 1.0)
    poe(m.clique(2700), 9.80, .6)
    baque(10.02, .8)
    baque(10.14, .8, 90)
    for _ in range(16):
        baque(10.3 + 3.0 * rng.random(), rng.uniform(.10, .24), rng.uniform(130, 190))
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
