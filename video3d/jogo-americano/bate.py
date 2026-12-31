"""Acha peça atravessando peça (BVH) nas cenas A, B, C e E. python3 bate.py [de] [ate] [passo]: quadro e número de faces cruzadas por par."""
import sys
de, ate, passo = (int(x) for x in (sys.argv[1:4] if len(sys.argv) > 3 else (0, 336, 1)))
sys.argv = ["x"]
sys.path.insert(0, ".")
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
import cena as c
F = c.Filme()
soma, cache = {}, {}
for f in range(de, ate, passo):
    F.pose(f)
    bpy.context.view_layer.update()
    T = {}
    for o in F.tudo:
        if o.hide_render or o.name.startswith("pe"):
            continue
        me = o.data
        if me.name not in cache or o.name.startswith("agua"):
            a = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", a)
            cache[me.name] = (np.c_[a.reshape(-1, 3), np.ones(len(me.vertices))], [tuple(p.vertices) for p in me.polygons])
        v, p = cache[me.name]
        A = (v @ np.array(o.matrix_world).T)[:, :3]
        T[o.name] = (A, p, A.min(0), A.max(0))
    ns, arv = list(T), {}
    for i, a in enumerate(ns):
        for b in ns[i + 1:]:
            if (T[a][2] > T[b][3] - .012).any() or (T[b][2] > T[a][3] - .012).any():
                continue
            for n in (a, b):
                if n not in arv:
                    arv[n] = BVHTree.FromPolygons(T[n][0].tolist(), T[n][1])
            q = arv[a].overlap(arv[b])
            if q:
                soma.setdefault((a, b), []).append(f"{f}:{len(q)}")
for k, v in soma.items():
    print(*k, " ".join(v))
