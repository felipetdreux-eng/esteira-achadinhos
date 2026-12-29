"""Peça atravessando peça (BVH) quadro a quadro: python3 bate.py de ate [passo]. Mostra quadro:profundidade máxima."""
import sys
de, ate, pa = [int(x) for x in sys.argv[1:4]] + [1] * (4 - len(sys.argv))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import cena as c
F = c.Filme()
m = c.malhas
G = dict(luva=[F.l.corpo, F.l.rel], punho=[F.l.punho, F.l.vies], manga=[F.l.manga], frig=m(F.fr), panq=m(F.pq), fogao=[o for o in m(F.fg) if "chama" not in o.name], pano=m(F.pano.r), trav=m(F.tr), forno=m(F.fo), forma=[o for o in m(F.bj) if "pao" not in o.name], paes=[o for o in m(F.bj) if "pao" in o.name], **{f'ut{i}': m(u) for i, u in enumerate(F.ut)})
FORA = {("luva", "punho"), ("punho", "manga"), ("luva", "manga"), ("frig", "pano"), ("frig", "fogao"), ("luva", "pano")}
soma = {}
for f in range(de, ate, pa):
    F.pose(f)
    bpy.context.view_layer.update()
    T = {}
    for n, l in G.items():
        V, P = [], []
        for o in l:
            if o.hide_render:
                continue
            a = np.empty(len(o.data.vertices) * 3, "f4")
            o.data.vertices.foreach_get("co", a)
            M = np.array(o.matrix_world)
            b = len(V)
            V += (a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).tolist()
            P += [tuple(b + i for i in q.vertices) for q in o.data.polygons]
        if V:
            A = np.array(V)
            T[n] = (BVHTree.FromPolygons(V, P), A.min(0), A.max(0), A)
            if A[:, 2].min() < -.03 and n not in ('luva', 'manga'):
                soma.setdefault((n, "chao"), []).append((f, round(float(-A[:, 2].min()), 2)))
    ns = list(T)
    for i, a in enumerate(ns):
        for b in ns[i + 1:]:
            if (a, b) in FORA or (T[a][1] > T[b][2]).any() or (T[b][1] > T[a][2]).any():
                continue
            if T[a][0].overlap(T[b][0]):
                q = 0                      # maior mergulho de um vértice de uma peça dentro da outra
                for x, y in ((a, b), (b, a)):
                    A = T[x][3]
                    A = A[((A > T[y][1]) & (A < T[y][2])).all(1)][::3]
                    for v in A:
                        l, nn, _, d = T[y][0].find_nearest(Vector(v))
                        if l and (Vector(v) - l).dot(nn) < 0 and d < .4:
                            q = max(q, d)
                soma.setdefault((a, b), []).append((f, round(q, 2)))
for k, v in soma.items():
    print(*k, " ".join(f"{f}:{n}" for f, n in v))
