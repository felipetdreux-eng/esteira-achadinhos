"""Peça atravessando peça, por quadro (BVH). python3 bate.py"""
import importlib.util, sys
sys.argv = ["x"]
import bpy
from mathutils.bvhtree import BVHTree
sp = importlib.util.spec_from_file_location("c", "cena.py"); c = importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
F = c.Filme()
G = dict(tab0=F.tab[0].p, tab1=F.tab[1].p, tab2=F.tab[2].p, velha=F.pv[:1], faca=F.pf, bet=F.bet.o, pep=F.pep.o, lar=F.lar.o, pote=F.ppote, var=F.pvar, gan=[g for _, g in F.gan], pia=F.pia)
def bvh(l):
    V, P = [], []
    for o in l:
        if o.hide_render: continue
        b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; P += [[b + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, P) if P else None
for f in range(c.TOTAL):
    F.pose(f); bpy.context.view_layer.update()
    T = {k: bvh(v) for k, v in G.items()}; n = list(T); r = []
    for i, a in enumerate(n):
        for b in n[i + 1:]:
            if T[a] and T[b] and {a, b} not in ({"var", "gan"},):
                q = len(T[a].overlap(T[b]))
                if q: r.append(f"{a}x{b}:{q}")
    if r: print("BATE", f, *r)
