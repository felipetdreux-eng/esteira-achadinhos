"""Acha peça atravessando peça (BVH), quadro a quadro. python3 bate.py [de] [ate]: imprime quadro, par e profundidade aproximada."""
import sys
de, ate = (int(x) for x in (sys.argv[1:3] if len(sys.argv) > 2 else (0, 78)))
sys.argv = ["x"]
sys.path.insert(0, ".")
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import cena as c
F = c.Filme()
G = {n: d["it"].pecas() for n, d in F.it.items()}
G["rack"], G["ilha"] = F.k.pecas(), F.ilha[:1]
G["pizza"] = F.pz.tab.pecas() + F.pz.mas.pecas()[:1]
G = {n: [o for o in l if o.name.split(".")[0] not in ("graos", "miolo", "dentro")] for n, l in G.items()}
L = {}
for l in G.values():
    for o in l:
        me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        a = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", a)
        L[o.name] = (np.c_[a.reshape(-1, 3), np.ones(len(me.vertices))], [tuple(p.vertices) for p in me.polygons])
soma = {}
for f in range(de, ate):
    F.pose(f)
    bpy.context.view_layer.update()
    T = {}
    for n, l in G.items():
        V, P = [], []
        for o in l:
            if o.hide_render:
                continue
            v, p = L[o.name]
            b = len(V)
            V += (v @ np.array(o.matrix_world).T)[:, :3].tolist()
            P += [tuple(b + i for i in q) for q in p]
        if V:
            A = np.array(V)
            T[n] = (BVHTree.FromPolygons(V, P), A.min(0), A.max(0), A)
    ns = list(T)
    for i, a in enumerate(ns):
        for b in ns[i + 1:]:
            if (T[a][1] > T[b][2] - .012).any() or (T[b][1] > T[a][2] - .012).any():
                continue
            o = T[a][0].overlap(T[b][0])
            if o:
                soma.setdefault((a, b), []).append((f, len(o)))
for k, v in soma.items():
    print(*k, " ".join(f"{f}:{n}" for f, n in v))
