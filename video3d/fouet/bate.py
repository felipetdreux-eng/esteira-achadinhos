"""Menor distância entre o fouet e o que voa (cenas B e C), e entre fouet e copo na E. Uso: python3 bate.py"""
import importlib.util, sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
e = importlib.util.spec_from_file_location("c", "cena.py"); C = importlib.util.module_from_spec(e); e.loader.exec_module(C)
f = C.Filme()
def bvh(os):
    V, P = [], []
    for o in os:
        b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; P += [[b + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, P)
for q in range(117, C.TOTAL):
    f.pose(q); bpy.context.view_layer.update()
    vis = lambda l: [o for o in l if not o.hide_render]
    fo, out = vis(f.f.pecas), []
    if fo and q < 210:
        b = bvh(fo)
        for n, l in [("grumo", [g["o"]]) for g in f.gr] + [(o["v"].name, o["p"]) for o in f.orb] + [("planeta", [f.planeta]), ("colher", [f.colm])]:
            l = vis(l)
            if l and b.overlap(bvh(l)): out.append(n)
    if fo:
        for n, l in (("copo", f.vid), ("potinho", f.vid2), ("grumo4", [f.gr[4]["o"]] if q > 270 else [])):
            l = vis(l)
            if l and bvh(fo).overlap(bvh(l)): out.append(n)
    if q < 210 and vis(f.vid):
        v = bvh(f.vid)
        for i, g in enumerate(f.gr):
            if not g["o"].hide_render and v.overlap(bvh([g["o"]])): out.append(f"vidro-grumo{i}")
        for o in f.orb:
            if vis(o["p"]) and v.overlap(bvh(o["p"])): out.append("vidro-" + o["v"].name)
        L = [(o["v"].name, bvh(o["p"])) for o in f.orb if vis(o["p"])]
        if not f.planeta.hide_render and L:
            p = bvh([f.planeta]); out += ["planeta-" + n for n, b in L if p.overlap(b)]
        out += [f"{L[i][0]}x{L[j][0]}" for i in range(len(L)) for j in range(i) if L[i][1].overlap(L[j][1])]
    if out: print(q, out)
