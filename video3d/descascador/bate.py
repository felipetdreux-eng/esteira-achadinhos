"""Peça atravessando peça (BVH), cenas A e H e o descascador no prato. python3 bate.py"""
import sys
sys.argv = ["x"]
import bpy
from mathutils.bvhtree import BVHTree
import cena as c
F = c.Filme()
G = dict(desc=F.d.p, ral=F.pra, can=F.pca, prato=F.ppr, crua=[F.crua.o], rama=list(F.crua.o.children), ramac=list(F.cen.o.children), cen=[F.cen.o], pep=[F.pep.o], monte=[F.fm.o])
OK = [{"crua", "rama"}, {"cen", "ramac"}, {"monte", "prato"}]
def bvh(l):
    V, P = [], []
    for o in l:
        if o.hide_render: continue
        b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; P += [[b + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, P) if P else None
for f in list(range(0, 90, 2)) + list(range(123, 252, 3)) + list(range(282, 330)):
    F.pose(f); bpy.context.view_layer.update()
    T = {k: bvh(v) for k, v in G.items()}; n = list(T); r = []
    for i, a in enumerate(n):
        for b in n[i + 1:]:
            if T[a] and T[b] and {a, b} not in OK:
                q = len(T[a].overlap(T[b]))
                if q: r.append(f"{a}x{b}:{q}")
    if r: print(f, *r)
