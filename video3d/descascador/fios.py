"""Simula casca e tirinhas saindo do descascador, caindo e se empilhando (corda com colisão). Só na tua máquina: numba.
Saída fios.npz: <sim>_p int16 [quadro, ponto, 3] / 4000; <sim>_d início de cada tira; <sim>_g golpe de cada tira."""
import math
import sys

import numpy as np
from numba import njit

import golpes as g

DS, SUB, IT = .062, 24, 5
RP = .022


@njit(cache=True)
def chao(r):
    if r < 1.08:
        return .085
    if r < 1.62:
        return .085 + .20 * ((r - 1.08) / .54) ** 1.6
    return 0.0


@njit(cache=True)
def passo(P, V, W, on, tira, E, L, K, raios, fac, h, grav, legume, tr):
    n = len(P)
    Q = P.copy()
    for i in range(n):
        if W[i] > 0:
            V[i, 2] -= grav * h
            for c in range(3):
                V[i, c] *= 1 - 1.1 * h
                P[i, c] += V[i, c] * h
    # vizinhos
    cel, nb = .06, 8192
    cab = np.full(nb, -1, np.int64)
    prox = np.full(n, -1, np.int64)
    ch = np.zeros((n, 3), np.int64)
    for i in range(n):
        if on[i]:
            for c in range(3):
                ch[i, c] = int(math.floor(P[i, c] / cel))
            k = (ch[i, 0] * 73856093 ^ ch[i, 1] * 19349663 ^ ch[i, 2] * 83492791) % nb
            prox[i] = cab[k]
            cab[k] = i
    pares = []
    for i in range(n):
        if not on[i] or W[i] == 0:
            continue
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                for dz in range(-1, 2):
                    k = ((ch[i, 0] + dx) * 73856093 ^ (ch[i, 1] + dy) * 19349663 ^ (ch[i, 2] + dz) * 83492791) % nb
                    j = cab[k]
                    while j >= 0:
                        if tira[i] != tira[j] and (i < j or W[j] == 0):
                            d = (P[i, 0] - P[j, 0]) ** 2 + (P[i, 1] - P[j, 1]) ** 2 + (P[i, 2] - P[j, 2]) ** 2
                            if d < .058 ** 2:
                                pares.append((i, j))
                        j = prox[j]
    for _ in range(IT):
        for e in range(len(E)):
            a, b = E[e, 0], E[e, 1]
            if not (on[a] and on[b]):
                continue
            w = W[a] + W[b]
            if w == 0:
                continue
            x, y, z = P[b, 0] - P[a, 0], P[b, 1] - P[a, 1], P[b, 2] - P[a, 2]
            d = math.sqrt(x * x + y * y + z * z) + 1e-9
            q = K[e] * (d - L[e]) / d / w
            for c, u in enumerate((x, y, z)):
                P[a, c] += W[a] * q * u
                P[b, c] -= W[b] * q * u
        for q in range(len(tr)):                   # casca quer enrolar pra fora
            i0, m, c = tr[q, 0], tr[q, 1], tr[q, 2]
            for i in range(1, m - 1):
                a, b, d_ = i0 + (i - 1) * c, i0 + i * c, i0 + (i + 1) * c
                if not on[d_] or W[d_] == 0 or W[a] == 0:
                    continue
                t0, t1, t2 = P[d_, 0] - P[a, 0], P[d_, 1] - P[a, 1], P[d_, 2] - P[a, 2]
                b0, b1, b2 = P[b + c - 1, 0] - P[b, 0], P[b + c - 1, 1] - P[b, 1], P[b + c - 1, 2] - P[b, 2]
                n0, n1, n2 = b1 * t2 - b2 * t1, b2 * t0 - b0 * t2, b0 * t1 - b1 * t0
                l = math.sqrt(n0 * n0 + n1 * n1 + n2 * n2) + 1e-9
                de = -DS * DS / (2 * (.20 + .16 * i / m)) / l
                for j in range(c):
                    for x, nx in enumerate((n0, n1, n2)):
                        u = .30 * ((P[a + j, x] + P[d_ + j, x]) / 2 + nx * de - P[b + j, x])
                        P[b + j, x] += u
                        P[a + j, x] -= u / 2
                        P[d_ + j, x] -= u / 2
        for i, j in pares:
            x, y, z = P[i, 0] - P[j, 0], P[i, 1] - P[j, 1], P[i, 2] - P[j, 2]
            d = math.sqrt(x * x + y * y + z * z) + 1e-9
            if d < 2 * RP:
                w = W[i] + W[j]
                if w == 0:
                    continue
                q = .6 * (2 * RP - d) / d / w
                for c, u in enumerate((x, y, z)):
                    P[i, c] += W[i] * q * u
                    P[j, c] -= W[j] * q * u
        for i in range(n):
            if W[i] == 0 or not on[i]:
                continue
            r = math.hypot(P[i, 0], P[i, 1])
            z0 = chao(r) + RP
            if P[i, 2] < z0:
                P[i, 2] = z0
                for c in range(2):                 # atrito
                    P[i, c] -= .35 * (P[i, c] - Q[i, c])
            if legume:
                hh = P[i, 2] - g_ZP
                if 0 <= hh < 3.0:
                    R = raios[min(len(raios) - 1, int(hh / .01))]
                    a = math.atan2(P[i, 1], P[i, 0])
                    rr = R
                    for k in range(len(fac)):
                        if hh < fac[k, 2]:
                            co = math.cos(a - fac[k, 0])
                            if co > .05:
                                rr = min(rr, (R - fac[k, 1]) / co)
                    rr += RP
                    if r < rr and r > 1e-6:
                        P[i, 0] *= rr / r
                        P[i, 1] *= rr / r
                        for c in range(3):
                            P[i, c] -= .12 * (P[i, c] - Q[i, c])
    for i in range(n):
        if W[i] > 0:
            m = 0.0
            for c in range(3):
                V[i, c] = (P[i, c] - Q[i, c]) / h
                m += V[i, c] ** 2
            m = math.sqrt(m)
            if m > 9:
                for c in range(3):
                    V[i, c] *= 9 / m


g_ZP = g.ZP


def arestas(tiras, tipos, larg):
    """tiras: lista de (início, comprimento, colunas)."""
    E, L, K = [], [], []

    def liga(a, b, l, k):
        E.append((a, b)), L.append(l), K.append(k)
    for (i0, n, c), tp in zip(tiras, tipos):
        w = larg / (c - 1) if c > 1 else 0
        for i in range(n):
            for j in range(c):
                a = i0 + i * c + j
                if i + 1 < n:
                    liga(a, a + c, DS, 1.0)
                if i + 2 < n:
                    liga(a, a + 2 * c, 2 * DS, .45 if tp else .10)
                if i + 4 < n and tp:
                    liga(a, a + 4 * c, 4 * DS * .993, .10)
                if j + 1 < c:
                    liga(a, a + 1, w, 1.0)
                    if i + 1 < n:
                        liga(a, a + c + 1, math.hypot(w, DS), .6)
                        liga(a + 1, a + c, math.hypot(w, DS), .6)
                if j + 2 < c:
                    liga(a, a + 2, 2 * w, .5)
    return np.array(E, np.int64), np.array(L), np.array(K)


def corta(nome):
    tab, gs, dur, H1 = g.SIMS[nome]
    rnd = np.random.default_rng(3)
    T, n = [], 0
    LG = .30
    for k, (tp, t0, t1, ang, prof, nf) in enumerate(gs):
        for j in range(nf):
            c = 1 if tp else 5
            w = (j - (nf - 1) / 2) * g.PASSO if tp else 0
            pontos = []
            for i in range(int((H1 - g.H0) / DS)):
                h = g.H0 + i * DS
                r = g.raio(tab, h)
                if tp and abs(w) > math.sqrt(max(0, r * r - (r - prof) ** 2)) + .01:
                    continue
                pontos.append(h)
            if len(pontos) < 8:
                continue
            T.append(dict(i0=n, n=len(pontos), c=c, k=k, w=w, h0=pontos[0], tp=tp, dv=rnd.normal(0, 1, 3), at=rnd.uniform(.9, 1.15)))
            n += len(pontos) * c
    E, L, K = arestas([(t["i0"], t["n"], t["c"]) for t in T], [t["tp"] for t in T], LG)
    P, V, W, on = np.zeros((n, 3)), np.zeros((n, 3)), np.zeros(n), np.zeros(n, bool)
    tira = np.zeros(n, np.int64)
    for q, t in enumerate(T):
        tira[t["i0"]:t["i0"] + t["n"] * t["c"]] = q
    raios = np.array([g.raio(tab, i * .01) for i in range(301)])
    nq = int(dur * 30) + 1
    S = np.zeros((nq, n, 3), np.float32)
    solto = np.zeros(n, bool)
    dt = 1 / 30 / SUB

    def emite(tt, primeira=False):
        for t in T:
            tp, t0, t1, ang, prof, _ = gs[t["k"]]
            fim = tt >= t1
            sh = g.H0 + (H1 - g.H0) * g.avanco((tt - t0) / (t1 - t0))
            p, tg, nn, bb = (np.array(x) for x in g.base(tab, ang, prof, sh))
            for i in range(t["n"]):
                a = t["i0"] + i * t["c"]
                if solto[a]:
                    continue
                d = sh - (t["h0"] + i * DS) if tt >= t0 else -1
                u = max(0.0, min(d, g.SAI + .05))
                # por dentro da cabeça: sobe a rampa e sai por trás
                th = min(u, .10)
                q = nn * (.52 * u + .012) - tg * (.80 * u)
                for j in range(t["c"]):
                    off = t["w"] if t["c"] == 1 else (j / (t["c"] - 1) - .5) * LG
                    x = p + q + bb * off
                    b = a + j
                    if d > 0:
                        if on[b]:
                            V[b] = (x - P[b]) / dt
                        on[b] = True
                    P[b] = x
                    if d > g.SAI or (fim and d > 0) or (fim and tt > t1 + .001):
                        on[b] = solto[b] = True
                        W[b] = 1
                        ve = V[b] if 0 < np.linalg.norm(V[b]) < 9 else nn * 2.0
                        V[b] = ve * (.50 if tp else .70) + nn * (.15 * t["at"]) + bb * (off * 3.2 + .18 * t["dv"][0]) + np.array([0, 0, .25 * t["dv"][1]])
    for f in range(nq):
        S[f] = P
        for s in range(SUB):
            tt = (f + s / SUB) / 30
            emite(tt)
            fac = np.array([(math.radians(a_ - 90), pr, g.H0 + (H1 - g.H0) * g.avanco((tt - t0) / (t1 - t0)) + .0) for _, t0, t1, a_, pr, _ in gs if tt > t0] or [(0., 0., -9.)])
            passo(P, V, W, on, tira, E, L, K, raios, fac, dt, 17.0, True, np.array([(t['i0'], t['n'], t['c']) for t in T if t['c'] > 1] or [(0, 0, 0)], np.int64))
        S[f] = P
    return S, T


def monte(nq=100, seed=5):
    """Chuva de tirinhas laranja e verdes no prato."""
    rnd = np.random.default_rng(seed)
    nt, m = 330, 24
    n = nt * m
    P = np.zeros((n, 3))
    for q in range(nt):
        a, e, cu = rnd.uniform(0, 6.283), rnd.uniform(-.5, .5), rnd.normal(0, .8)
        rr, th = .55 * math.sqrt(rnd.random()), rnd.uniform(0, 6.283)
        x = np.zeros((m, 3))
        for i in range(1, m):
            aa = a + cu * i * DS
            x[i] = x[i - 1] + DS * np.array([math.cos(aa) * math.cos(e), math.sin(aa) * math.cos(e), math.sin(e)])
        x -= x.mean(0)
        P[q * m:(q + 1) * m] = x + np.array([rr * math.cos(th), rr * math.sin(th), 1.0 + 6.6 * q / nt + rnd.uniform(0, .3)])
    E, L, K = arestas([(q * m, m, 1) for q in range(nt)], [1] * nt, 0)
    V, W, on = np.zeros((n, 3)), np.ones(n), np.ones(n, bool)
    V[:, 2] = -3
    tira = np.repeat(np.arange(nt), m)
    S = np.zeros((nq, n, 3), np.float32)
    for f in range(nq):
        S[f] = P
        for s in range(SUB):
            passo(P, V, W, on, tira, E, L, K, np.ones(301), np.array([(0., 0., -9.)]), 1 / 30 / SUB, 9.0, False, np.zeros((1, 3), np.int64))
    return S, [dict(i0=q * m, n=m, c=1, k=0, w=0., tp=1) for q in range(nt)]


if __name__ == "__main__":
    so = sys.argv[1:] or ["cen", "pep", "monte"]
    try:
        R = dict(np.load("fios.npz"))
    except FileNotFoundError:
        R = {}
    for nome in so:
        S, T = monte() if nome == "monte" else corta(nome)
        R[nome + "_p"] = np.round(S * 4000).clip(-32767, 32767).astype(np.int16)
        R[nome + "_t"] = np.array([(t["i0"], t["n"], t["c"], t["k"], round(t["w"] * 1e4)) for t in T], np.int32)
        print(nome, S.shape, "min z", S[-1][:, 2].min(), "max r", np.hypot(S[-1][:, 0], S[-1][:, 1]).max(), "nan", np.isnan(S).any())
    np.savez_compressed("fios.npz", **R)
