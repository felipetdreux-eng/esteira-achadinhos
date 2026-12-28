"""Monta o vídeo do clipe de cintura. Uso: montagem.py base.mp4 voz.m4a saida.mp4 [quadros]. Reusa ../cereja/montagem.py."""
import importlib.util
from pathlib import Path

import numpy as np

_e = importlib.util.spec_from_file_location("mont", Path(__file__).resolve().parents[1] / "cereja" / "montagem.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)
W, SR, D, texto, cola, pula, rng = m.W, m.SR, m.D, m.texto, m.cola, m.pula, m.rng
AM, BR, PR = m.AMARELO, m.BRANCO, m.PRETO
LEG = [("Calça larga", 0, .98, 0), ("na cintura?", .98, 1.70, 1), ("Esse clipe", 1.92, 2.62, 0), ("resolve", 2.62, 3.02, 0), ("sem costura", 3.02, 4.10, 1),
       ("Você dobra", 4.36, 5.02, 0), ("a sobra do tecido", 5.02, 5.76, 1), ("por dentro", 5.76, 6.36, 0), ("encaixa o clipe", 6.56, 7.48, 1),
       ("e a cintura", 7.48, 8.08, 0), ("fica justa", 8.08, 8.72, 1), ("na hora", 8.72, 9.40, 1), ("O link tá na bio", 9.66, 10.6, 1),
       ("Segue a página", 10.72, 11.44, 1), ("que todo dia", 11.44, 12.28, 0), ("tem achado novo", 12.28, 13.3, 0)]
sp = {(t, k): texto(t, (104 if k else 92) if len(t) < 16 else 98, AM if k else BR, 10) for t, _, _, k in LEG}
G1, G2 = texto("Cintura sobrando?", 84, BR, caixa=PR), texto("Sem costura", 92, PR, caixa=AM)
AN, DE = texto("ANTES", 92, BR, caixa=PR), texto("DEPOIS", 104, PR, caixa=AM)
C1, AV = texto("Link na bio", 76, PR, caixa=AM), texto("animação 3D ilustrativa", 28, (255, 255, 255, 220))
FECHA = 8.60


def quadro(im, f):
    t = f / m.FPS
    q = im.convert("RGBA")
    if t < 2.1:
        cola(q, G1, W / 2, 262)
        cola(q, G2, W / 2, 392, 1 + .05 * max(0, 1 - t / .2))
    if 8.3 <= t < FECHA:
        cola(q, AN, W / 2, 330)
    if FECHA <= t < 9.9:
        cola(q, DE, W / 2, 330, pula(t - FECHA))
    if t >= 9.98:
        cola(q, C1, W / 2, 262, pula(t - 9.98) * (1 + .025 * np.sin((t - 9.98) * 6)))
        cola(q, AV, W / 2, 1600, 1, min(1, (t - 9.98) / .4))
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

    def tim(t, f, v, d=.22):
        k = np.arange(int(.9 * SR)) / SR
        poe(sum(np.sin(2 * np.pi * f * h * k) * a * np.exp(-k * h / d) for h, a in ((1, 1), (2.76, .5), (5.4, .25))) * np.minimum(k / .001, 1), t, .30 * v)
        poe(m.clique(2600), t, .5 * v)
    # A: pano puxado, solto e balançando
    sopro(.05, .55, .28, 300, 1800)
    poe(m.baque(110, .08, .6), 1.02, .7)
    for k in range(4):
        sopro(.98 + .21 * k, .22, .30 * .65 ** k, 300, 2200)
    # B: clipes caem e pulam
    for i, f in enumerate((1480, 1760, 1320)):
        tim(2.1 + (.20, .50, .80)[i], f, .9)
        tim(2.1 + (.50, .80, 1.10)[i], f, .35)
        sopro(2.1 + 1.42 + .17 * i, .40, .16, 800, 4000)
        tim(2.1 + 1.88 + .17 * i, f * 1.12, .8)
    # C: tecido dobrando
    sopro(4.75, 1.0, .36, 350, 2400)
    poe(m.baque(135, .07, .5), 5.88, .6)
    # D: clipe desliza e trava
    sopro(6.70, .35, .22)
    sopro(7.08, .48, .26, 1500, 6000)
    poe(m.clique(2100), 7.55, 1.1)
    poe(m.baque(140, .08, .5), 7.55, .9)
    tim(7.55, 1980, .9, .3)
    # E: fecha na hora, pula
    sopro(8.36, .26, .40)
    poe(m.clique(2100), FECHA, .9)
    poe(m.baque(105, .11, .5), FECHA, 1.0)
    sopro(9.08, .36, .20)
    poe(m.baque(85, .10, .4), 9.50, .8)
    # F: kit caindo no jeans e a ola
    for i in range(12):
        t, f = 9.9 + .16 + .085 * i, (1480, 1760, 1320)[i % 3]
        poe(m.baque(170, .05, .5), t, .40)
        tim(t, f * (1 + .04 * (i // 3)), .42, .14)
        for to in (1.65, 2.98):
            t2 = 9.9 + to + .11 * (i // 3) + .05 * (i % 3) + .52
            if t2 < dur - .1:
                poe(m.baque(170, .05, .5), t2, .25)
                tim(t2, f * (1 + .04 * (i // 3)), .26, .12)
    return x[:int(dur * SR)]


m.quadro, m.efeitos = quadro, efeitos
if __name__ == "__main__":
    m.main()
