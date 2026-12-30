"""Monte de meias numa gaveta que abre num puxão (pano de verdade). Guarda em monte.npz. Só na tua máquina: pip install numba.
Cada meia é uma folha NL x NA (do dedo ao cano). Saída: p [quadro, meia, NL, NA, 3] em int16 / 4000."""
import math

import numpy as np
from numba import njit

NL, NA, NM = 15, 6, 28
COMP, LARG = 2.60, .94
GX, GY, Z0, GH = 1.80, 1.36, .75, 1.20      # gaveta por dentro: meia largura, meia fundura, piso, altura
FECHA = 3.10                                # quanto a gaveta anda
ABRE = 12                                   # quadros abrindo
PULO = 33                                   # quadro em que tudo salta (15 + 18)
N = 53


def gaveta(q):
    """Deslocamento em y da gaveta no quadro q (0 = fechada)."""
    u = min(1, max(0, q / ABRE))
    return FECHA * (1 - (1 - (1 - u) ** 2.2) ** 1.15)


def largura(s):
    """Largura da meia ao longo do comprimento (s 0 = dedo, 1 = cano)."""
    d = min(1, s / .13)
    return LARG * (.50 + .50 * math.sqrt(max(0, 1 - (1 - d) ** 2)))


def folha():
    """Meia aberta em L no plano xy."""
    P = np.zeros((NL, NA, 3))
    pe, cal = .92, .80
    r = cal / (math.pi / 2)
    for i in range(NL):
        s = COMP * i / (NL - 1)
        if s < pe:
            c, a = (s, 0), 0
        elif s < pe + cal:
            a = (s - pe) / r
            c = (pe + r * math.sin(a), r * (1 - math.cos(a)))
        else:
            a = math.pi / 2
            c = (pe + r, r + s - pe - cal)
        w = largura(i / (NL - 1))
        for j in range(NA):
            u = (j / (NA - 1) - .5) * w
            P[i, j] = (c[0] - math.sin(a) * u, c[1] + math.cos(a) * u, 0)
    return P - P.reshape(-1, 3).mean(0)


def liga(P):
    E, K, L = [], [], []
    ind = lambda i, j: i * NA + j
    for i in range(NL):
        for j in range(NA):
            for di, dj, k in ((1, 0, 1), (0, 1, 1), (1, 1, .5), (1, -1, .5), (2, 0, .06), (0, 2, .10)):
                a, b = i + di, j + dj
                if a < NL and 0 <= b < NA:
                    E.append((ind(i, j), ind(a, b)))
                    K.append(k)
                    L.append(max(.04, np.linalg.norm(P[i, j] - P[a, b])))
    return np.array(E), np.array(K), np.array(L)


@njit(cache=True, fastmath=True)
def passo(p, v, e, k, l, nn, sub, it, y0, y1, teto, esp, g):
    n, T = len(p), 16384
    dt = 1 / 30 / sub
    q = np.empty_like(p)
    pr = np.empty(n, np.int64)
    ini = np.empty(T, np.int64)
    for s in range(sub):
        yy = y0 + (y1 - y0) * (s + 1) / sub
        for i in range(n):
            v[i, 2] -= g * dt
            for c in range(3):
                q[i, c] = p[i, c]
                p[i, c] += v[i, c] * dt
        for r in range(it):
            for c in range(len(e)):
                a, b = e[c, 0], e[c, 1]
                x, y, z = p[a, 0] - p[b, 0], p[a, 1] - p[b, 1], p[a, 2] - p[b, 2]
                d = math.sqrt(x * x + y * y + z * z) + 1e-9
                f = .5 * k[c] * (d - l[c]) / d
                p[a, 0] -= f * x; p[a, 1] -= f * y; p[a, 2] -= f * z
                p[b, 0] += f * x; p[b, 1] += f * y; p[b, 2] += f * z
            if r % 3 == 0:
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
                                            ii, jj = i % nn, j % nn
                                            ok = abs(ii // 6 - jj // 6) > 1 or abs(ii % 6 - jj % 6) > 1
                                        if ok:
                                            x, y, z = p[i, 0] - p[j, 0], p[i, 1] - p[j, 1], p[i, 2] - p[j, 2]
                                            d = x * x + y * y + z * z
                                            if 1e-12 < d < esp * esp:
                                                d = math.sqrt(d)
                                                f = .40 * (esp - d) / d
                                                p[i, 0] += f * x; p[i, 1] += f * y; p[i, 2] += f * z
                                                p[j, 0] -= f * x; p[j, 1] -= f * y; p[j, 2] -= f * z
                                    j = pr[j]
            m = .05
            for i in range(n):
                z = p[i, 2]
                if z < 1.95:                 # dentro da gaveta
                    dentro = abs(q[i, 0]) < 1.90 and abs(q[i, 1] - yy) < 1.50
                    if dentro:
                        p[i, 0] = min(1.80 - m, max(-1.80 + m, p[i, 0]))
                        p[i, 1] = min(yy + 1.36 - m, max(yy - 1.36 + m, p[i, 1]))
                        if z < .75 + m:
                            p[i, 2] = .75 + m
                            p[i, 0] = q[i, 0] + .4 * (p[i, 0] - q[i, 0])
                    else:
                        p[i, 2] = 1.95 if z > 1.75 else z
                if teto and p[i, 1] > 1.50 and p[i, 2] > 1.93:
                    p[i, 2] = 1.93
                if not teto or p[i, 2] > 2.0:
                    p[i, 1] = min(1.42, p[i, 1]) if yy < 1.0 else p[i, 1]
                p[i, 1] = max(-2.1, p[i, 1])
                p[i, 0] = min(2.0, max(-2.0, p[i, 0]))
        for i in range(n):
            for c in range(3):
                v[i, c] = (p[i, c] - q[i, c]) / dt * .996


def main():
    g = np.random.default_rng(11)
    B = folha()
    e, k, l = liga(B)
    nn = NL * NA
    E = np.concatenate([e + nn * m for m in range(NM)])
    K, L = np.tile(k, NM), np.tile(l, NM)
    o = g.permutation(len(E))
    E, K, L = E[o], K[o], L[o]
    P = []
    ordem = g.permutation(NM)
    for m in range(NM):
        a = g.uniform(0, 6.28)
        R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        q = (B * (.72, .72, 1)).reshape(-1, 3) @ R.T
        q[:, 2] += .35 * np.sin(q[:, 0] * 3.1 + m) * np.cos(q[:, 1] * 2.7 + 2 * m) + g.normal(0, .02, nn)
        q += (g.uniform(-.8, .8), g.uniform(-.35, .35), 1.15 + .30 * ordem[m])
        P.append(q)
    p = np.concatenate(P)
    p[:, 0] = np.clip(p[:, 0], -1.7, 1.7)
    p[:, 1] = np.clip(p[:, 1], -1.25, 1.25)
    v = np.zeros_like(p)
    # assenta aberta e sem teto, com parede alta (as meias caem uma em cima da outra)
    for q in range(110):
        passo(p, v, E, K, L, nn, 8, 10, 0., 0., False, .13, 20.)
        v *= .97
        p[:, 0] = np.clip(p[:, 0], -1.74, 1.74)
        p[:, 1] = np.clip(p[:, 1], -1.30, 1.30)
    print("altura do monte", p[:, 2].max(), p[:, 2].mean())
    # aperta o que sobrou pra caber fechada
    for q in range(60):
        t = max(1.93, p[:, 2].max() - .06)
        passo(p, v, E, K, L, nn, 8, 10, 0., 0., False, .115, 20.)
        p[:, 2] = np.minimum(p[:, 2], t)
        p[:, 0] = np.clip(p[:, 0], -1.74, 1.74)
        p[:, 1] = np.clip(p[:, 1], -1.30, 1.30)
        v *= .9
    print("fechada", p[:, 2].max())
    p[:, 1] += FECHA
    v[:] = 0
    S = [p.copy()]
    for q in range(N):
        if q in (6, 8, 10):                    # molas: as de cima pulam conforme a gaveta sai
            for m in range(NM):
                c = p[m * nn:(m + 1) * nn].mean(0)
                if c[2] > 1.25 and c[1] < 1.4 and g.random() < .6:
                    v[m * nn:(m + 1) * nn] += (-.6 * c[0], g.uniform(0, 1.5), g.uniform(2.5, 6.8))
        if q == PULO:                           # tudo salta
            for m in range(NM):
                i = slice(m * nn, (m + 1) * nn)
                c = p[i].mean(0)
                v[i] = .15 * v[i] + (-.9 * c[0], -1.4 * (c[1] - .1), g.uniform(15.5, 17.0) - 3.0 * (c[2] - 1.3))
                w = g.normal(0, 2.2, 3)
                v[i] += np.cross(w, p[i] - c)
        passo(p, v, E, K, L, nn, 12, 10, gaveta(q), gaveta(q + 1), True, .13, 26.)
        if q < PULO:                            # nenhuma sobe demais
            for m in range(NM):
                i = slice(m * nn, (m + 1) * nn)
                v[i, 2] -= max(0, v[i, 2].mean() - 7.0)
        S.append(p.copy())
        print(q + 1, round(gaveta(q + 1), 2), "z", p[:, 2].min().round(2), p[:, 2].max().round(2), "y", p[:, 1].min().round(2), p[:, 1].max().round(2), "vmax", np.abs(v).max().round(1))
    S = np.array(S).reshape(len(S), NM, NL, NA, 3)
    np.savez_compressed("monte.npz", p=np.round(S * 4000).astype(np.int16), plano=B.astype(np.float32))


if __name__ == "__main__":
    main()
