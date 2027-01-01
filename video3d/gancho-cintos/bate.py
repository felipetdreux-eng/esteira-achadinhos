"""Acha cinto atravessando cinto, móvel, roupa ou cabide (BVH). python3 bate.py [de] [ate] [passo]: quadro:faces cruzadas."""
import sys
de, ate, passo = (int(x) for x in (sys.argv[1:4] if len(sys.argv) > 3 else (0, 378, 3)))
sys.argv = ["x"]
sys.path.insert(0, ".")
import bpy
from mathutils.bvhtree import BVHTree
import cena as c
F = c.Filme()
gr = {f"c{i}": [x.o] for i, x in enumerate(F.c)} | {f"ex{i}": [x.o] for i, x in enumerate(F.ex)} | {f"fiv{i}": x.p[1:2] for i, x in enumerate(F.c)}
gr |= dict(ninho=[x.o for x in F.ninho + F.arcos], gaveta=F.gav, fixo=F.fix, roupa=F.rp, cabide=F.cab.p, mole=F.mole, gig=F.gig.p, tampo2=[F.tampo2], varao=[F.varao])
fora = {frozenset(x) for x in (("fixo", "roupa"), ("roupa", "varao"), ("fixo", "varao"), ("cabide", "varao"), ("fixo", "gaveta"), ("mole", "tampo2"), ("mole", "roupa"), ("mole", "varao"), ("mole", "cabide"))} | {frozenset((f"c{i}", f"fiv{i}")) for i in range(6)}
soma = {}
for f in range(de, ate, passo):
    F.pose(f)
    bpy.context.view_layer.update()
    A, CZ = {}, {}
    for g, l in gr.items():
        V, P = [], []
        for o in l:
            if o.hide_render:
                continue
            b = len(V)
            V += [tuple(o.matrix_world @ v.co) for v in o.data.vertices]
            P += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
        if P:
            CZ[g] = [sum(V[i][2] for i in p) / len(p) for p in P]
            A[g] = BVHTree.FromPolygons(V, P)
    n = list(A)
    for i, a in enumerate(n):
        for b in n[i + 1:]:
            if frozenset((a, b)) in fora or (a[:2] in ("ex",) and b == "ninho") or (a[0] == "c" and b == "ninho"):
                continue
            q = A[a].overlap(A[b])
            if a[0] in 'ce' and b[:2] != 'fi' and f < 237:      # raiz das cobras fica escondida na gaveta
                q = [x for x in q if CZ[a][x[0]] > .98]
            if q:
                soma.setdefault((a, b), []).append(f"{f}:{len(q)}")
for k, v in soma.items():
    print(*k, " ".join(v))
