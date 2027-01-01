"""Acha peça atravessando outra (BVH), quadro a quadro. Uso: python3 bate.py [de ate]. Nada impresso = sem batida."""
import importlib.util
import sys

import bpy
from mathutils.bvhtree import BVHTree

a = [int(x) for x in sys.argv[1:3]]
sys.argv = ["x"]
e = importlib.util.spec_from_file_location("c", "cena.py")
c = importlib.util.module_from_spec(e)
e.loader.exec_module(c)
F = c.Filme()
G = {"pia": [o for o in F.pia if not o.name.startswith("pingos")], "a1": F.a1.p, "a2": F.a2.p, "b0": F.br[0].p, "b1": F.br[1].p, "colar": [F.col.o], "pg": [F.col.pg]}
G.update({f"p{i}": [x.o if False else x.p[0]] for i, x in enumerate([F.pr] + F.outros)})
for f in range(*(a or (0, c.TOTAL))):
    F.pose(f)
    bpy.context.view_layer.update()
    T = {}
    for n, l in G.items():
        V, P = [], []
        for o in l:
            if not o.hide_render:
                b = len(V)
                V += [o.matrix_world @ v.co for v in o.data.vertices]
                P += [[b + i for i in p.vertices] for p in o.data.polygons]
        if V:
            T[n] = BVHTree.FromPolygons(V, P)
    k = list(T)
    r = [(x, y, len(T[x].overlap(T[y]))) for i, x in enumerate(k) for y in k[i + 1:]]
    r = [x for x in r if x[2]]
    if r:
        print(f, r)
