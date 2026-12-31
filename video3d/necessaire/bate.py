"""Acha peça atravessando peça, quadro a quadro. Uso: python3 bate.py [passo]"""
import importlib.util, sys
import bpy
from mathutils.bvhtree import BVHTree
e = importlib.util.spec_from_file_location("c", "cena.py"); C = importlib.util.module_from_spec(e); e.loader.exec_module(C)
f = C.Filme()
def bvh(os):
    V, P = [], []
    for o in os:
        b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; P += [[b + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, P)
G = {k: i.pecas for k, i in f.it.items()}
G.update(nec=f.n.pecas, bolsa=[f.t.fora.o, f.t.aro.o, *[a.o for a in f.t.alc]], sofa=f.sofa.pecas, lua=f.lua.pecas)
for q in range(0, C.TOTAL, int(sys.argv[1]) if len(sys.argv) > 1 else 1):
    f.pose(q); bpy.context.view_layer.update()
    b = {k: bvh(v) for k, v in ((k, [o for o in v if not o.hide_render]) for k, v in G.items()) if v}
    L = list(b); out = []
    for i in range(len(L)):
        for j in range(i):
            n = len(b[L[i]].overlap(b[L[j]]))
            if n: out.append(f"{L[j]}x{L[i]}:{n}")
    if out: print(q, *out, flush=True)
