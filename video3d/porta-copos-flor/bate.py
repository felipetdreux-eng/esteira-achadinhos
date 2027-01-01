"""Acha peça atravessando peça (BVH), por grupo. python3 bate.py [de] [ate] [passo]: quadro:faces cruzadas."""
import sys
de, ate, passo = (int(x) for x in (sys.argv[1:4] if len(sys.argv) > 3 else (0, 372, 2)))
sys.argv = ["x"]
sys.path.insert(0, ".")
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
import cena as c
F = c.Filme()
gr = dict(copo=[o for o in F.copo_p if o.name.split(".")[0] in ("vidro", "canudo")], flor=F.fl.p[:3], florb=F.fb.p[:3], caneca=F.can_p, ctl=F.ctl_p[:1], tuba=F.tub.p, mesa=F.mesa[:1])
soma = {}
for f in range(de, ate, passo):
    F.pose(f)
    bpy.context.view_layer.update()
    A = {}
    for g, l in gr.items():
        V, P = [], []
        for o in l:
            if o.hide_render:
                continue
            b = len(V)
            V += [tuple(o.matrix_world @ v.co) for v in o.data.vertices]
            P += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
        if P:
            A[g] = BVHTree.FromPolygons(V, P)
            lo = min(v[2] for v in V)
            if lo < -.012 and g != "mesa":
                soma.setdefault((g, "abaixo da mesa"), []).append(f"{f}:{lo:.2f}")
    n = list(A)
    for i, a in enumerate(n):
        for b in n[i + 1:]:
            q = A[a].overlap(A[b])
            if q:
                soma.setdefault((a, b), []).append(f"{f}:{len(q)}")
for k, v in soma.items():
    print(*k, " ".join(v))
