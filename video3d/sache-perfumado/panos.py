"""Camisetas como pano de verdade: penduradas no cabide, recuam, desmaiam e viram monte. Guarda em panos.npz.
Só na tua máquina (numba). Camisetas 0..2 limpas, 3 = a usada. Saída p [quadro, camiseta, ponto, 3] int16 / 3000."""
import math

import numpy as np

try:
    from numba import njit
except ImportError:                         # no GitHub só se usa cabide() e as medidas
    def njit(**k):
        return lambda f: f

H_ = .074
EP = 1.24                                   # tamanho da camiseta
VARAO, CAIDA = 4.22, .27                    # altura do varão; da curva do gancho até a gola
PISO, MX, MY = .66, 1.42, .70
YAW = -math.radians(33)
TPOUSA = .46
FALHA = [4.12, 3.52, 2.92]                  # instante do desmaio (a mais perto cai primeiro)
X0 = [-.98, -.36, .26]
X1 = [-1.10, -.75, -.40]
XU = 1.0
DUR = 5.5
sm = lambda x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, x)))


def contorno():
    """Costuras (ombro+manga, lateral) e bordas abertas do lado direito."""
    K = dict(N=(.20, 0), S=(.60, -.13), T=(.97, -.50), C=(.77, -.73), A=(.53, -.50), W=(.52, -1.1), H=(.56, -1.74))
    return {k: (x * EP, z * EP) for k, (x, z) in K.items()}


def _sub(a, b):
    a, b = np.array(a, float), np.array(b, float)
    n = max(1, round(np.linalg.norm(b - a) / H_))
    return [tuple(a + (b - a) * i / n) for i in range(n)]


def molde():
    """Devolve plano (n,2), lado (n,) 0 = costura, -1 frente, 1 costas, e triângulos."""
    import bpy  # noqa: F401
    from mathutils.geometry import delaunay_2d_cdt
    K = contorno()
    esp = lambda p: (-p[0], p[1])
    sup = _sub(K["N"], K["S"]) + _sub(K["S"], K["T"]) + [K["T"]]
    lat = _sub(K["C"], K["A"]) + _sub(K["A"], K["W"]) + _sub(K["W"], K["H"]) + [K["H"]]
    P, L, ix = [], [], {}

    def add(p, l):
        k = (round(p[0], 5), round(p[1], 5), l)
        if k not in ix:
            ix[k] = len(P)
            P.append(p), L.append(l)
        return ix[k]
    F = []
    for l, gola in ((-1, .20), (1, .06)):
        cur = [(.20 * EP * math.cos(a), -gola * EP * math.sin(a)) for a in np.linspace(0, math.pi, 12)][1:-1]          # da direita pra esquerda
        punho = _sub(K["T"], K["C"])[1:]
        barra = _sub(K["H"], esp(K["H"]))[1:]
        laço = [(p, 0) for p in sup] + [(p, l) for p in punho] + [(p, 0) for p in lat] + [(p, l) for p in barra]
        laço += [(esp(p), 0) for p in lat[::-1]] + [(esp(p), l) for p in punho[::-1]] + [(esp(p), 0) for p in sup[::-1]] + [(p, l) for p in cur[::-1]]
        pts = [p for p, _ in laço]
        n = len(pts)
        poly = np.array(pts)
        den = []
        for j in range(int(1.9 * EP / (H_ * .866))):
            for i in range(-18, 19):
                x, z = (i + .5 * (j % 2)) * H_, -j * H_ * .866 - .02
                a, b = poly, np.roll(poly, -1, 0)
                d = b - a
                t = np.clip(((np.array((x, z)) - a) * d).sum(1) / (d ** 2).sum(1), 0, 1)
                dist = np.linalg.norm(a + d * t[:, None] - (x, z), axis=1).min()
                c = ((a[:, 1] > z) != (b[:, 1] > z)) & (x < (b[:, 0] - a[:, 0]) * (z - a[:, 1]) / (b[:, 1] - a[:, 1] + 1e-12) + a[:, 0])
                if c.sum() % 2 and dist > H_ * .55:
                    den.append((x, z))
        from mathutils import Vector
        v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in pts + den], [], [list(range(n))], 1, 1e-6)
        assert len(v) == n + len(den), (len(v), n + len(den))
        idx = [add(p, m) for p, m in laço] + [add(p, l) for p in den]
        for t in f:
            t = [idx[i] for i in t]
            a, b, c = (np.array(P[i]) for i in t)
            s = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if (s > 0) != (l < 0):
                t = t[::-1]
            F.append(t)
    return np.array(P), np.array(L), np.array(F)


def ligas(P, L, F):
    E, op = {}, {}
    for t in F:
        for i in range(3):
            a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
            op.setdefault((min(a, b), max(a, b)), []).append(c)
    e = [k for k in op]
    b = [tuple(v) for v in op.values() if len(v) == 2 and v[0] != v[1]]
    d = lambda a, c: np.linalg.norm(P[a] - P[c])
    e2 = e + b
    k = [1.0] * len(e) + [.10] * len(b)
    l = [d(*x) for x in e] + [max(.02, d(*x)) for x in b]
    return np.array(e2), np.array(k), np.array(l)


@njit(cache=True, fastmath=True)
def passo(p, v, e, k, l, tri, nn, infla, pin, alvo0, alvo1, meta, metak, vento, sub, it, esp, g, viz, ar):
    n, T = len(p), 65536
    dt = 1 / 30 / sub
    q = np.empty_like(p)
    pr = np.empty(n, np.int64)
    ini = np.empty(T, np.int64)
    N = np.zeros_like(p)
    for s in range(sub):
        w = (s + 1) / sub
        N[:] = 0
        for c in range(len(tri)):
            a, b, d = tri[c, 0], tri[c, 1], tri[c, 2]
            ux, uy, uz = p[b, 0] - p[a, 0], p[b, 1] - p[a, 1], p[b, 2] - p[a, 2]
            wx, wy, wz = p[d, 0] - p[a, 0], p[d, 1] - p[a, 1], p[d, 2] - p[a, 2]
            x, y, z = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
            for h in (a, b, d):
                N[h, 0] += x; N[h, 1] += y; N[h, 2] += z
        for i in range(n):
            f = infla[i // nn] / .0095
            for c in range(3):
                v[i, c] += (N[i, c] * f + vento[i, c]) * dt
            v[i, 2] -= g * dt
            # arrasto do ar na direção da normal
            m = math.sqrt(N[i, 0] ** 2 + N[i, 1] ** 2 + N[i, 2] ** 2) + 1e-12
            vn = (v[i, 0] * N[i, 0] + v[i, 1] * N[i, 1] + v[i, 2] * N[i, 2]) / m
            for c in range(3):
                v[i, c] -= ar * vn * N[i, c] / m * dt
                q[i, c] = p[i, c]
                p[i, c] += v[i, c] * dt
        for r in range(it):
            for i in range(n):
                if pin[i] > 0:
                    for c in range(3):
                        p[i, c] = alvo0[i, c] + (alvo1[i, c] - alvo0[i, c]) * w
                elif metak[i] > 0:
                    for c in range(3):
                        p[i, c] += (meta[i, c] - p[i, c]) * metak[i]
            for c in range(len(e)):
                a, b = e[c, 0], e[c, 1]
                x, y, z = p[a, 0] - p[b, 0], p[a, 1] - p[b, 1], p[a, 2] - p[b, 2]
                d = math.sqrt(x * x + y * y + z * z) + 1e-9
                f = .5 * k[c] * (d - l[c]) / d
                p[a, 0] -= f * x; p[a, 1] -= f * y; p[a, 2] -= f * z
                p[b, 0] += f * x; p[b, 1] += f * y; p[b, 2] += f * z
            if r == it - 1:
                ini[:] = -1
                for i in range(n):
                    h = (int(math.floor(p[i, 0] / esp)) * 73856093 ^ int(math.floor(p[i, 1] / esp)) * 19349663 ^ int(math.floor(p[i, 2] / esp)) * 83492791) & (T - 1)
                    pr[i] = ini[h]
                    ini[h] = i
                for i in range(n):
                    cx, cy, cz = int(math.floor(p[i, 0] / esp)), int(math.floor(p[i, 1] / esp)), int(math.floor(p[i, 2] / esp))
                    for a in range(-1, 2):
                        for b in range(-1, 2):
                            for c in range(-1, 2):
                                j = ini[((cx + a) * 73856093 ^ (cy + b) * 19349663 ^ (cz + c) * 83492791) & (T - 1)]
                                while j >= 0:
                                    if j > i:
                                        ok = True
                                        if i // nn == j // nn:
                                            ok = viz[i % nn, j % nn] == 0
                                        if ok:
                                            x, y, z = p[i, 0] - p[j, 0], p[i, 1] - p[j, 1], p[i, 2] - p[j, 2]
                                            d = x * x + y * y + z * z
                                            if 1e-12 < d < esp * esp:
                                                d = math.sqrt(d)
                                                f = .45 * (esp - d) / d
                                                p[i, 0] += f * x; p[i, 1] += f * y; p[i, 2] += f * z
                                                p[j, 0] -= f * x; p[j, 1] -= f * y; p[j, 2] -= f * z
                                    j = pr[j]
            for i in range(n):
                if p[i, 1] > -.86 or p[i, 2] < 1.2:
                    if p[i, 1] > MY: p[i, 1] = MY
                    if q[i, 1] > -.80:
                        p[i, 0] = min(MX, max(-MX, p[i, 0]))
                    if p[i, 2] < PISO:
                        p[i, 2] = PISO
                        p[i, 0] = q[i, 0] + .25 * (p[i, 0] - q[i, 0])
                        p[i, 1] = q[i, 1] + .25 * (p[i, 1] - q[i, 1])
                    if p[i, 2] < 1.5 and p[i, 1] < -.78: p[i, 1] = -.78
        for i in range(n):
            for c in range(3):
                v[i, c] = (p[i, c] - q[i, c]) / dt * .9985


def cabide(i, t):
    """(posição do topo do gancho, giro z, tombo) do cabide i no tempo t."""
    if i == 3:
        u = (t + .16) / (TPOUSA + .16)
        if u < 1:
            u = max(0, u)
            x, y = 1.02 - .04 * u, -1.9 * (1 - u) ** 1.15
            return (x + XU - .98, y, VARAO + .30 * math.sin(math.pi * min(1, u * 1.02)) * (1 - u) ** .3 + .05), -YAW * u + .10 * (1 - u), .10 * (1 - u)
        d = t - TPOUSA
        return (XU + .17 * sm((t - 4.4) / .6), 0, VARAO + .05 * math.exp(-d * 9) * math.cos(d * 30)), -YAW, .16 * math.exp(-d * 2.4) * math.sin(d * 9)
    a = sm((t - TPOUSA - .05 - .06 * (2 - i)) / .30)
    x = X0[i] + (X1[i] - X0[i]) * a
    f = t - FALHA[i]
    tb = .20 * a * math.exp(-max(0, t - 1.0) * 1.2) + .035 * a * math.sin(t * 21 + i)
    if f > -.30:
        tb += -.42 * sm((f + .30) / .30) * math.exp(-max(0, f) * 1.5) * math.cos(max(0, f) * 8)
    return (x, 0, VARAO), -YAW + .10 * a, tb


def matriz(c):
    (x, y, z), g, tb = c
    Rz = np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0], [0, 0, 1]])
    Ry = np.array([[math.cos(tb), 0, math.sin(tb)], [0, 1, 0], [-math.sin(tb), 0, math.cos(tb)]])
    return Rz @ Ry, np.array((x, y, z))


def main():
    P, L, F = molde()
    nn = len(P)
    e, k, l = ligas(P, L, F)
    print("pontos", nn, "triângulos", len(F))
    viz = np.zeros((nn, nn), np.uint8)
    for a, b in e:
        viz[a, b] = viz[b, a] = 1
    viz = ((viz.astype(int) @ viz.astype(int) + viz + np.eye(nn, dtype=int)) > 0).astype(np.uint8)
    NM = 4
    rng = np.random.default_rng(3)
    base = np.c_[P[:, 0], L * .05, P[:, 1] - CAIDA]
    base += rng.normal(0, .002, base.shape)
    E = np.concatenate([e + nn * m for m in range(NM)])
    K, LL = np.tile(k, NM), np.tile(l, NM)
    o = rng.permutation(len(E))
    E, K, LL = E[o], K[o], LL[o]
    T3 = np.concatenate([F + nn * m for m in range(NM)])
    ombro = (L == 0) & (np.abs(P[:, 0]) < .50 * EP) & (P[:, 1] > -.16 * EP)
    ang = np.array([-.125 if 0 else 0])
    pv = base.copy()
    pv[:, 1] = 0
    pun = {s: np.where((P[:, 0] * s > .84 * EP) & (P[:, 1] < -.42 * EP))[0] for s in (-1, 1)}

    def alvos(t):
        A = np.zeros((NM * nn, 3))
        for m in range(NM):
            R, c = matriz(cabide(m, t))
            A[m * nn:(m + 1) * nn] = pv @ R.T + c
        return A
    p = np.concatenate([base @ matriz(cabide(m, -.2))[0].T + matriz(cabide(m, -.2))[1] for m in range(NM)])
    v = np.zeros_like(p)
    pin = np.tile(ombro, NM).astype(np.int64)
    z3 = np.zeros_like(p)
    infla = np.array([9., 9., 9., 9.])
    for q in range(50):
        a = alvos(-.2)
        passo(p, v, E, K, LL, T3, nn, infla, pin, a, a, z3, np.zeros(len(p)), z3, 10, 8, .052, 18., viz, 1.5)
        v *= .93
    S = []
    for q in range(-5, int(DUR * 30) + 1):
        t = q / 30
        if q >= 0:
            S.append(p.copy())
        meta, mk, ven = np.zeros_like(p), np.zeros(len(p)), np.zeros_like(p)
        pin = np.tile(ombro, NM).astype(np.int64)
        for m in range(NM):
            s = slice(m * nn, (m + 1) * nn)
            R, c = matriz(cabide(m, t))
            if m == 3:
                if t < TPOUSA:
                    v[s] *= .97
                continue
            f = t - FALHA[m]
            a = sm((t - TPOUSA - .08 - .06 * (2 - m)) / .25)
            if f < .10:
                # barra foge pra longe do fedor
                ven[s] += np.outer(np.clip(-P[:, 1] / 1.7, 0, 1), np.array((-9. * a - 2.5 * a * math.sin(t * 17 + m), 0, 0)))
                # mangas: na frente do "nariz"; no desmaio, as duas pra cima
                sobe = sm((f + .34) / .22)
                for l_ in (-1, 1):
                    al = np.array((l_ * .20 + (.10 if l_ > 0 else 0), -.42, -CAIDA - .10)) * (1 - sobe) + np.array((l_ * .95, -.12, .34 - CAIDA)) * sobe
                    if l_ < 0:
                        al = np.array((-1.1, -.3, -CAIDA - .26)) * (1 - sobe) + al * sobe
                    I = pun[l_]
                    cen = P[I].mean(0)
                    off = np.c_[(P[I] - cen)[:, 0] * .7, L[I] * .07, (P[I] - cen)[:, 1] * .7]
                    meta[m * nn + I] = (al + off) @ R.T + c
                    mk[m * nn + I] = (.030 * a if m == 2 else .030 * sobe) if l_ > 0 else (.030 if sobe > 0 else .012) * a
            if f > 0:
                pin[s] = 0
                infla[m] = 9 * max(0, 1 - f / .25)
                if f < .22:
                    ven[s] += np.outer(np.clip(1 + P[:, 1] / 1.0, 0, 1), np.array((-12. + 14 * (m == 0), -16., 0)))
        passo(p, v, E, K, LL, T3, nn, infla, pin, alvos(t), alvos(t + 1 / 30), meta, mk, ven, 14, 8, .052, 21., viz, 2.2)
        v = np.clip(v, -14, 14)
        if t > FALHA[0] + .9:
            v *= .9
    S = np.array(S).reshape(len(S), NM, nn, 3)
    # pose calma: as três deslizam soltas até o lugar final
    def cal(m, u):
        return (X0[m] + (X1[m] - X0[m]) * u, 0, VARAO), -YAW + .10 * u, 0
    calv = lambda u: np.concatenate([pv @ matriz(cal(m, u))[0].T + matriz(cal(m, u))[1] for m in range(3)] + [alvos(DUR)[3 * nn:]])
    p = np.concatenate([base @ matriz(cal(m, 0))[0].T + matriz(cal(m, 0))[1] for m in range(3)] + [S[-1, 3]])
    v, pin = np.zeros_like(p), np.tile(ombro, NM).astype(np.int64)
    for q in range(150):
        passo(p, v, E, K, LL, T3, nn, np.full(4, 9.), pin, calv(sm((q - 20) / 70)), calv(sm((q - 19) / 70)), z3, np.zeros(len(p)), z3, 10, 8, .052, 18., viz, 1.5)
        v *= .95
    calma = p.reshape(NM, nn, 3)
    print("quadros", len(S), "z", S[..., 2].min(), S[..., 2].max(), "y", S[..., 1].min())
    np.savez_compressed("panos.npz", calma=np.round(calma * 3000).astype(np.int16), p=np.round(S * 3000).astype(np.int16), plano=P.astype("f4"), lado=L.astype("i1"), tri=F.astype("i2"))


if __name__ == "__main__":
    main()
