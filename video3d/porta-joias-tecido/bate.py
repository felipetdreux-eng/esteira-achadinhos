"""Confere batida: nó x livro (A, E), folha x folha e joia em voo x folha. python3 bate.py de ate passo"""
import sys
de, ate, passo = (int(x) for x in sys.argv[1:4])
sys.argv = ["x"]
sys.path.insert(0, ".")
import numpy as np
import cena as c
from mathutils.bvhtree import BVHTree
F = c.Filme()
g = {}
for o in F.tudo:
    n = o.name.replace("agua_", "").split(".")[0]
    g[o] = n
pano = [f.pano for f in F.l.f]
soma = {}
for f in range(de, ate, passo):
    F.pose(f)
    c.bpy.context.view_layer.update()
    T = {}
    for o in F.tudo:
        if o.hide_render or g[o] in ("fplast", "pux", "sobe"):
            continue
        a = np.empty(len(o.data.vertices) * 3, "f4")
        o.data.vertices.foreach_get("co", a)
        A = (np.c_[a.reshape(-1, 3), np.ones(len(a) // 3)] @ np.array(o.matrix_world).T)[:, :3]
        T[o] = (A, A.min(0), A.max(0))
    arv, ns = {}, list(T)
    livro = set(F.l.fixas)
    for i, a in enumerate(ns):
        for b in ns[i + 1:]:
            no = a in F.no.o, b in F.no.o
            if all(no) or (a in livro and b in livro) or "joia" == g[a] == g[b]:
                continue
            if (T[a][1] > T[b][2]).any() or (T[b][1] > T[a][2]).any():
                continue
            for o in (a, b):
                if o not in arv:
                    arv[o] = BVHTree.FromPolygons(T[o][0].tolist(), [tuple(p.vertices) for p in o.data.polygons])
            q = arv[a].overlap(arv[b])
            if q:
                soma.setdefault((a.name, b.name), []).append(f"{f}:{len(q)}")
for k, v in soma.items():
    print(*k, " ".join(v))
