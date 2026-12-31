"""Piranha transparente vazada (armação de tubinhos), como na foto. Dobradiça na origem, dentes pra -z, 2 unidades de largura."""
import math

import numpy as np
from mathutils import Quaternion


def lado(x, z):
    return np.where(z < 0, .06 + .27 * np.sin(math.pi * .86 * np.clip(-z / .70, 0, 1) ** .8), .06 + .75 * np.maximum(z, 0))


class Presilha:
    def __init__(s, G, vazio, m, mola):
        s.r = vazio("presilha")
        s.r.rotation_mode = "QUATERNION"
        s.m, s.p = [], []
        for k in range(2):
            e = vazio("metade", s.r)
            e.rotation_mode = "QUATERNION"
            s.m.append(e)
            f = lambda q: [(x, float(lado(x, np.array(z))), z) for x, z in q]
            meio = G.catmull([(.22, .36), (.23, .22), (.17, .10), (.20, -.02), (.42, -.10), (.74, -.24), (.95, -.44), (1.0, -.58), (.93, -.66)], 7)
            arco = np.concatenate([meio[::-1] * [1, 1], meio * [-1, 1]])
            L = [G.tubo(f(arco), .050, 12), G.tubo(f([(x, -.66 + .05 * (1 - x * x)) for x in np.linspace(-.95, .95, 40)]), .055, 12),
                 G.tubo(f([(x, .20) for x in np.linspace(-.22, .22, 8)]), .05, 12), G.tubo(f([(x, .31) for x in np.linspace(-.22, .22, 8)]), .05, 12),
                 G.tubo(f([(x, -.50 + .10 * (1 - x * x)) for x in np.linspace(-.93, .93, 40)]), .026, 10)]
            for i in range(9):
                x = (i - 4) * .215 + .05
                if abs(x) > .93:
                    continue
                y = float(lado(x, np.array(-.64)))
                L.append(G.tubo(G.catmull([(x, y, -.64), (x, y * .6, -.77), (x, -.02, -.82), (x, -.10, -.80)], 5), .034, 10))
            o = G._obj("presilha", *G.junta(L), m)
            o.parent = e
            s.p.append(o)
        a = np.linspace(0, math.tau * 7, 150)
        o = G._obj("mola", *G.tubo(np.stack([np.linspace(-.15, .15, 150), .055 * np.cos(a), .055 * np.sin(a)], -1), .014, 8), mola)
        o.parent = s.r
        s.p.append(o)

    def poe(s, loc, q, esc, abre):
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, q, (esc,) * 3
        for k, e in enumerate(s.m):
            e.rotation_quaternion = Quaternion((0, 0, 1), math.pi * k) @ Quaternion((1, 0, 0), math.radians(abre))
        for o in s.p:
            o.hide_render = False
