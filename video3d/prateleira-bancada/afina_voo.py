"""Acha voos sem batida entre as peças (cilindros aproximados) e imprime o VOO de cena.py."""
import sys
sys.argv = ["x"]
sys.path.insert(0, ".")
import random
import numpy as np
import cena as c
c.VOO.clear()
F = c.Filme()
RH = dict(cobre=(.475, .465), lata=(.297, .543), tig=(.405, .39), terra=(.47, .60), creme=(.462, .60))
for n in F.it:
    if n.startswith("prato"): RH[n] = (.405, .036)
    if n.startswith("pote"): RH[n] = (.176, .527)
    if n.startswith("caneca"): RH[n] = (.18, .33)
def nuvem(r, h):
    P = [(0, 0, z) for z in np.linspace(0, h, 5)]
    for z in np.linspace(0, h, max(2, int(h / .08) + 1)):
        for q in (.5, 1):
            P += [(q * r * np.cos(a), q * r * np.sin(a), z) for a in np.linspace(0, 6.283, 17)[:-1]]
    return np.array(P)
N = {n: nuvem(*RH[n]) for n in F.it}
TS = np.arange(.72, 2.3, 1 / 45)
LIVRE = {frozenset(("cobre", "terra")), frozenset(("tig", "caneca1"))}
def pista(n):
    A, B = [], []
    for t in TS:
        p, q, _ = F.onde(n, F.it[n], t)
        m = np.array(q.to_matrix())
        A.append(m), B.append(np.array(p))
    return np.array(A), np.array(B)
caixas = [(0, c.YR, z - .04, c.LARG / 2, c.PROF / 2, .045) for z in (c.Z1, c.Z2)] + [(l * (c.LARG / 2 - .095), c.YR, .15, .075, c.PROF / 2, .16) for l in (-1, 1)]
caixas += [(l * (c.LARG / 2 - .095), c.YR + k * (c.PROF / 2 - .085), .9, .05, .05, .9) for l in (-1, 1) for k in (-1, 1)]
def custo(n, tr, outros):
    R, T = tr[n]
    W = np.einsum("tij,kj->tki", R, N[n]) + T[:, None]
    e = np.clip(.0 - W[..., 2], 0, None)
    e = np.where((abs(W[..., 0]) < 1.99) & (W[..., 1] > -1.52), e, 0).max(1).clip(.012) - .012
    tot = e.sum() * 3
    for x, y, z, a, b, h in caixas:
        d = np.minimum(np.minimum(a - abs(W[..., 0] - x), b - abs(W[..., 1] - y)), h - abs(W[..., 2] - z)).max(1)
        tot += 3 * (np.clip(d - .010, 0, None) * (TS > .82)).sum()
    for o in outros:
        if o == n: continue
        S, U = tr[o]
        for (Ra, Ta, m, Rb, Tb, k) in ((R, T, n, S, U, o), (S, U, o, R, T, n)):
            perto = np.linalg.norm(Ta - Tb, axis=1) < 1.3
            if not perto.any(): continue
            w = np.einsum("tij,kj->tki", Ra[perto], N[m]) + Ta[perto][:, None] - Tb[perto][:, None]
            l = np.einsum("tji,tkj->tki", Rb[perto], w)
            r, h = RH[k]
            d = np.minimum(np.minimum(r - np.hypot(l[..., 0], l[..., 1]), l[..., 2]), h - l[..., 2]).max(1)
            if frozenset((n, o)) in LIVRE:
                d = np.where(TS[perto] < 1.02, 0, d)
            tot += np.clip(d - .008, 0, None).sum()
    return tot
rnd = random.Random(3)
tr = {n: pista(n) for n in F.it}
ns = list(F.it)
nom = {n: (d["t0"], d["t1"], d["a"], d["b"]) for n, d in F.it.items()}
def prop(n, cur, fino):
    t0, t1, a, b = cur if fino else nom[n]
    s = .3 if fino else 1
    g = lambda k: rnd.gauss(0, k * s)
    topo = F.it[n]["topo"]
    T0 = min(1.25, max(.80, t0 + abs(g(.10)) if not fino else t0 + g(.10)))
    T1 = min(nom[n][1] + .22, max(T0 + .42, nom[n][1] - .15, t1 + g(.10)))
    T1 = min(T1, 2.28)
    A = (a[0] + g(.8), a[1] + g(.6), max(.3, a[2] + g(1.0)))
    B = (b[0] + g(.25), b[1] + g(.15), max(.8, b[2] + g(.7))) if topo else (b[0] + g(.5), min(-1.4, b[1] + g(.5)), max(.03, b[2] + g(.10)))
    return T0, T1, A, B
def poe(n, v):
    d = F.it[n]
    d["t0"], d["t1"], d["a"], d["b"] = v
import time
t00 = time.time()
ordem = sorted(ns, key=lambda n: -RH[n][0] * RH[n][1])
for volta in range(9):
    tot = 0
    for n in ordem:
        d = F.it[n]
        cur = (d["t0"], d["t1"], d["a"], d["b"])
        best = custo(n, tr, ns)
        for i in range(70 if best > .01 else 0):
            v = prop(n, cur, rnd.random() < .6)
            ant = tr[n]
            poe(n, v)
            tr[n] = pista(n)
            k = custo(n, tr, ns)
            if n.startswith("prato") and n != "prato0" and v[1] < F.it[f"prato{int(n[5])-1}"]["t1"] + .035: k += 9
            if n.startswith("prato") and n != "prato5" and v[1] > F.it[f"prato{int(n[5])+1}"]["t1"] - .035: k += 9
            if k < best:
                best, cur = k, v
            else:
                poe(n, cur)
                tr[n] = ant
            if best < .01: break
        tot += best
    print(volta, round(tot, 3), round(time.time() - t00), {n: round(custo(n, tr, ns), 2) for n in ns if custo(n, tr, ns) > .02}, flush=True)
    if tot < .05: break
R3 = lambda t: tuple(round(float(x), 3) for x in t)
print("VOO = {" + ",\n       ".join(f'"{n}": ({d["t0"]:.3f}, {d["t1"]:.3f}, {R3(d["a"])}, {R3(d["b"])})' for n, d in F.it.items()) + "}")
