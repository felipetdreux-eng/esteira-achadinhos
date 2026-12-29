"""Monta o vídeo do clipe de cintura. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
# tempos da voz (o atraso D é somado na hora de desenhar)
LEG = [("Calça larga", 0, .98, 1), ("na cintura?", .98, 1.75, 0), ("Esse clipe", 1.92, 2.62, 1), ("resolve", 2.62, 3.02, 0),
       ("sem costura", 3.02, 4.2, 1), ("Você dobra", 4.36, 5.08, 1), ("a sobra do tecido", 5.08, 5.76, 0), ("por dentro", 5.76, 6.45, 1),
       ("encaixa o clipe", 6.56, 7.48, 1), ("e a cintura", 7.48, 8.08, 0), ("fica justa", 8.08, 8.72, 1), ("na hora", 8.72, 9.5, 0),
       ("O link tá na bio", 9.66, 10.6, 1), ("Segue a página", 10.72, 11.44, 1), ("que todo dia", 11.44, 12.28, 0), ("tem achado novo", 12.28, 13.3, 1)]
sp = {(t, k): texto(t, 104 if k else 92, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Calça larga", 92, BR, caixa=PR), texto("na cintura?", 92, PR, caixa=AM)
G3 = texto("Sem costura", 100, AM, 14)
G4 = texto("JUSTA!", 150, AM, 14)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 200))


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 2.2:
        cola(q, G1, W / 2, 285)
        cola(q, G2, W / 2, 415, 1 + .05 * max(0, 1 - t / .2))
    if 3.34 <= t < 4.6:
        cola(q, G3, W / 2, 380, pula(t - 3.34))
    if 8.76 <= t < 9.9:
        cola(q, G4, W / 2, 380, pula(t - 8.76))
    if t >= 9.95:
        cola(q, C1, W / 2, 240, pula(t - 9.95) * (1 + .025 * np.sin((t - 9.95) * 6)))
        cola(q, AV, W / 2, 1590, 1, min(1, (t - 9.95) / .4))
    for tx, a, b, k in LEG:
        if a + D <= t < b + D:
            cola(q, sp[(tx, k)], W / 2, 1490, .82 + .18 * pula(t - a - D))
    return q.convert("RGB")


def efeitos(dur):
    x = np.zeros(int(dur * SR) + 2 * SR)

    def poe(s, t, v):
        i = int(t * SR)
        x[i:i + len(s)] += s * v

    def sopro(t, d, v, lo=400, hi=3500):
        n = int(d * SR)
        poe(m.ruido(d, lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2, t, v)

    def tic(t, v, fq=2200):
        poe(m.clique(fq), t, v)
        poe(m.clique(fq * 1.5), t + .02, .5 * v)
    # A: a calça escorrega
    for t0 in (.38, 1.22):
        sopro(t0, .22, .45, 200, 1600)
        poe(m.baque(95, .10, .4), t0 + .16, .8)
    # B: três clipes caem (2.2 + .12, .36, .60)
    sopro(2.12, .25, .25)
    for i, fq in enumerate((1900, 2300, 2700)):
        tic(2.28 + .22 * i, .9, fq)
        poe(m.baque(150, .06, .3), 2.28 + .22 * i, .5)
    # C: a sobra entra
    sopro(5.05, 1.15, .40, 150, 1200)
    poe(m.gota(360), 6.2, .35)
    # D: desce e trava (6.8 + .72)
    sopro(7.28, .28, .35, 700, 4500)
    poe(m.baque(110, .09, .5), 7.52, 1.0)
    tic(7.52, 1.1, 1700)
    tic(7.62, .6, 2600)
    # E: puxa pra cima (8.4 + .34)
    sopro(8.48, .3, .4)
    poe(m.baque(100, .10, .45), 8.74, .9)
    poe(m.gota(620), 8.77, .4)
    # F: o kit chega (9.9 + .10 + .085 i)
    for i in range(12):
        tic(10.06 + .085 * i, .5, 1600 + 110 * i)
    sopro(12.05, .9, .25, 800, 5000)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
