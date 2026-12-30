"""Acha peça atravessando peça. python3 bate.py 0,40,88: quadro, par, nº de faces, profundidade aproximada."""
import sys
fs = [int(x) for x in sys.argv[1].split(",")]
sys.argv = ["x"]
sys.path.insert(0, ".")
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
import cena as c
F = c.Filme()
G = {f"{i}{d['it'].r.name}": F.pk[i] for i, d in enumerate(F.it)}
G |= {"c1": F.c1.pecas(), "c2": F.c2.pecas(), "cad": F.cadp, "canto": F.canto}
for f in fs:
    F.pose(f)
    bpy.context.view_layer.update()
    dg, T = bpy.context.evaluated_depsgraph_get(), {}
    for n, l in G.items():
        V, P = [], []
        for o in l:
            if o.hide_render or o.name.startswith("furos"):
                continue
            me, b = o.data, len(V)
            V += [tuple(o.matrix_world @ v.co) for v in me.vertices]
            P += [tuple(b + i for i in p.vertices) for p in me.polygons]
        if V:
            T[n] = (BVHTree.FromPolygons(V, P), np.array(V).min(0), np.array(V).max(0))
    ns = list(T)
    for i, a in enumerate(ns):
        for b in ns[i + 1:]:
            d = np.minimum(T[a][2], T[b][2]) - np.maximum(T[a][1], T[b][1])
            if (d > .003).all():
                o = T[a][0].overlap(T[b][0])
                if o:
                    print(f, a, b, len(o), "caixa", d.round(3))
