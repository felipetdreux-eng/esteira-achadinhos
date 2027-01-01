"""Simula (só na tua máquina, numba) colares de verdade embolados: `no` = bola de 7 colares + argolas que cai, assenta e é puxada por um colar só;
`cai` = corrente descendo pra dentro de um bolso fino. Saída nos.npz em int16/4000."""
import math

import numpy as np
from numba import njit

DS, SUB, IT = .05, 40, 8


@njit(cache=True)
def passo(P, V, W, R, dono, E, L, K, AN, NA, CX, h, g, piso, arr):
    """AN = início das argolas rígidas (NA nós cada). CX = caixa (x0,x1,y0,y1,z0,z1,x da boca 0,1) ou vazio."""
    n = len(P)
    Q = P.copy()
    for i in range(n):
        if W[i] > 0:
            V[i, 2] -= g * h
            for c in range(3):
                V[i, c] *= 1 - arr * h
                P[i, c] += V[i, c] * h
    cel, nb = .11, 4096
    cab, prox = np.full(nb, -1, np.int64), np.full(n, -1, np.int64)
    ch = np.zeros((n, 3), np.int64)
    for i in range(n):
        for c in range(3):
            ch[i, c] = int(math.floor(P[i, c] / cel))
        k = (ch[i, 0] * 73856093 ^ ch[i, 1] * 19349663 ^ ch[i, 2] * 83492791) % nb
        prox[i] = cab[k]
        cab[k] = i
    pares = []
    for i in range(n):
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                for dz in range(-1, 2):
                    k = ((ch[i, 0] + dx) * 73856093 ^ (ch[i, 1] + dy) * 19349663 ^ (ch[i, 2] + dz) * 83492791) % nb
                    j = cab[k]
                    while j >= 0:
                        if i < j and (dono[i] != dono[j] or j - i > 4):
                            d = (P[i, 0] - P[j, 0]) ** 2 + (P[i, 1] - P[j, 1]) ** 2 + (P[i, 2] - P[j, 2]) ** 2
                            if d < (R[i] + R[j] + .03) ** 2:
                                pares.append((i, j))
                        j = prox[j]
    for _ in range(IT):
        for e in range(len(E)):
            a, b = E[e, 0], E[e, 1]
            w = W[a] + W[b]
            if w == 0:
                continue
            x, y, z = P[b, 0] - P[a, 0], P[b, 1] - P[a, 1], P[b, 2] - P[a, 2]
            d = math.sqrt(x * x + y * y + z * z) + 1e-9
            if K[e] < 0 and d > L[e]:       # só impede de dobrar demais
                continue
            q = abs(K[e]) * (d - L[e]) / d / w
            for c, u in enumerate((x, y, z)):
                P[a, c] += W[a] * q * u
                P[b, c] -= W[b] * q * u
        for i, j in pares:
            x, y, z = P[i, 0] - P[j, 0], P[i, 1] - P[j, 1], P[i, 2] - P[j, 2]
            d = math.sqrt(x * x + y * y + z * z) + 1e-9
            m = R[i] + R[j]
            w = W[i] + W[j]
            if d < m and w > 0:
                q = .7 * (m - d) / d / w
                for c, u in enumerate((x, y, z)):
                    P[i, c] += W[i] * q * u
                    P[j, c] -= W[j] * q * u
                    # atrito entre fios
                    rel = (P[i, c] - Q[i, c]) - (P[j, c] - Q[j, c])
                    P[i, c] -= .10 * W[i] / w * rel
                    P[j, c] += .10 * W[j] / w * rel
        for q in range(len(AN)):             # argola: volta pro círculo
            i0, r = int(AN[q, 0]), AN[q, 1]
            c0 = np.zeros(3)
            for i in range(NA):
                c0 += P[i0 + i] / NA
            A, B = np.zeros(3), np.zeros(3)
            for i in range(NA):
                a = 2 * math.pi * i / NA
                A += (P[i0 + i] - c0) * math.cos(a)
                B += (P[i0 + i] - c0) * math.sin(a)
            A /= np.sqrt((A * A).sum()) + 1e-9
            B -= A * (A * B).sum()
            B /= np.sqrt((B * B).sum()) + 1e-9
            for i in range(NA):
                a = 2 * math.pi * i / NA
                P[i0 + i] += .9 * (c0 + r * (A * math.cos(a) + B * math.sin(a)) - P[i0 + i])
        for i in range(n):
            if W[i] == 0:
                continue
            if piso and P[i, 2] < R[i]:
                P[i, 2] = R[i]
                for c in range(2):
                    P[i, c] -= .30 * (P[i, c] - Q[i, c])
            if len(CX):
                if P[i, 2] < CX[5]:
                    for c in range(3):
                        lo, hi = CX[2 * c] + R[i], CX[2 * c + 1] - R[i]
                        if c == 2:
                            hi = 99.0
                        if c == 1 and lo > hi:
                            lo = hi = 0.0
                        if P[i, c] < lo or P[i, c] > hi:
                            P[i, c] = min(max(P[i, c], lo), hi)
                            for e in range(3):
                                if e != c:
                                    P[i, e] -= .06 * (P[i, e] - Q[i, e])
                elif P[i, 2] < CX[5] + .5:      # acima da boca: junta no meio
                    P[i, 0] = min(max(P[i, 0], CX[6]), CX[7])
                    P[i, 1] *= .9
    for i in range(n):
        if W[i] > 0:
            m = 0.0
            for c in range(3):
                V[i, c] = (P[i, c] - Q[i, c]) / h
                m += V[i, c] ** 2
            m = math.sqrt(m)
            if m > 14:
                for c in range(3):
                    V[i, c] *= 14 / m


class Cena:
    def __init__(s):
        s.P, s.R, s.D, s.E, s.L, s.K, s.M = [], [], [], [], [], [], []
        s.fios, s.pend, s.arg = [], [], []

    def add(s, pts, r, m=1.0):
        i0 = len(s.P)
        s.P += [tuple(p) for p in pts]
        s.R += [r] * len(pts)
        s.D += [len(s.fios) + 100 * len(s.arg) + 10000 * len(s.pend)] * len(pts)
        s.M += [m] * len(pts)
        return i0

    def liga(s, a, b, l, k=1.0):
        s.E.append((a, b)), s.L.append(l), s.K.append(k)

    def fio(s, pts, fecha, r):
        n, i0 = len(pts), s.add(pts, r)
        for i in range(n if fecha else n - 1):
            s.liga(i0 + i, i0 + (i + 1) % n, DS)
        for i in range(n if fecha else n - 2):
            s.liga(i0 + i, i0 + (i + 2) % n, DS * 1.55, -.5)
        s.fios.append((i0, n, int(fecha)))
        return i0

    def pende(s, no, r, tipo):
        s.pend.append(None)
        p = np.array(s.P[no]) - [0, 0, r + .05]
        i = s.add([p], r, 2.0)
        s.liga(no, i, r + .045)
        s.pend[-1] = (no, i, tipo)

    def argola(s, c, r, eixo, tr, NA=18):
        e = np.array(eixo, float)
        e /= np.linalg.norm(e)
        a = np.cross(e, [.3, .5, .8])
        a /= np.linalg.norm(a)
        b = np.cross(e, a)
        s.arg.append(None)
        i0 = s.add([np.array(c) + r * (a * math.cos(math.tau * i / NA) + b * math.sin(math.tau * i / NA)) for i in range(NA)], tr, 1.2)
        s.arg[-1] = (i0, r, tr)

    def fecha(s):
        s.P, s.R = np.array(s.P, float), np.array(s.R)
        s.V, s.W = np.zeros_like(s.P), 1 / np.array(s.M)
        s.D, s.E, s.L, s.K = np.array(s.D), np.array(s.E), np.array(s.L), np.array(s.K)
        s.AN = np.array([(a[0], a[1]) for a in s.arg], float).reshape(-1, 2)

    def anda(s, tt, dt=1 / 30, sub=SUB, g=17., piso=True, caixa=(), arr=.5):
        for k in range(sub):
            passo(s.P, s.V, s.W, s.R, s.D, s.E, s.L, s.K, s.AN, 18, np.array(caixa, float), dt / sub, g, piso, arr)


def volta(rng, n, raio):
    """Laço fechado e torto dentro de uma bola, com n nós a DS."""
    u = np.linspace(0, 1, 800, endpoint=False)
    p = np.zeros((800, 3))
    for e in range(3):
        for f, a in ((1, 1), (2, .9), (3, .55)):
            p[:, e] += a * rng.normal() * np.sin(math.tau * f * u + rng.uniform(0, 6.3))
    q = np.r_[p, p[:1]]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    p = np.c_[[np.interp(np.linspace(0, s[-1], n, endpoint=False), s, q[:, k]) for k in range(3)]].T * (n * DS / s[-1])
    p -= p.mean(0)
    return p * min(1, raio / np.linalg.norm(p, axis=1).max())


def no(semente=4, seg=6.0):
    rng = np.random.default_rng(semente)
    c = Cena()
    tam = [72, 62, 66, 56, 60, 52, 58, 50]
    for i, n in enumerate(tam):
        p = volta(rng, n, .62) + rng.normal(0, .05, 3)
        i0 = c.fio(p, True, .027 if i % 3 != 1 else .030)
        if i == 0:
            pega = i0 + int(np.argmax(p[:, 2]))
        else:
            c.pende(i0 + int(rng.integers(0, n)), (.085, .10, .09)[i % 3], i % 4)
    for i, r in enumerate((.25, .22, .16, .15, .27, .13)):
        d = rng.normal(0, 1, 3)
        c.argola(d / np.linalg.norm(d) * .28, r, rng.normal(0, 1, 3), (.030, .028, .034, .032, .028, .034)[i])
    c.fecha()
    # aperta em bola sem gravidade
    for f in range(70):
        m = c.P.mean(0)
        c.V -= (c.P - m) * 1.6
        c.V *= .9
        c.anda(0, g=0, piso=False, arr=2)
    c.P += np.array([0, 0, 5.3]) - c.P.mean(0)
    c.V *= 0
    c.V[:, 2] = -5.0
    c.W[pega] = 0
    c.P[pega] += [0, 0, .0]
    S, z = [], []
    ini = c.P[pega].copy()
    for f in range(round(seg * 30)):
        S.append(c.P.copy())
        for k in range(SUB):
            t = (f + k / SUB) / 30
            alvo = mao(t)
            c.P[pega] = [ini[0] * max(0, 1 - t / .5), ini[1] * max(0, 1 - t / .5), alvo] if t > 0 else ini
            passo(c.P, c.V, c.W, c.R, c.D, c.E, c.L, c.K, c.AN, 18, np.zeros(0), 1 / 30 / SUB, 34., True, .8)
    return c, np.array(S, np.float32), pega


CH = 19 / 30                 # tempo da simulação em que o vídeo começa (quadro 0)


def mao(t):
    """Altura da mão que segura o colar: desce junto com o nó, puxa pra cima e sacode três vezes."""
    if t < CH - .10:
        return max(1.15, 5.9 - 5.0 * t - 11.0 * t * t)
    d = t - (CH - .10)
    q = min(1, d / .72)
    z = 1.15 + 2.75 * q * q * (3 - 2 * q)
    for a, b in ((.86, .17), (1.17, .20), (1.48, .24), (1.80, .24)):
        u = (d - a) / .30
        if 0 < u < 1:
            z += b * math.sin(math.pi * u) ** 2
    return z


def cai(seg=3.0):
    c = Cena()
    n = 66
    z = np.arange(n) * DS
    p = np.c_[.05 * np.sin(z * 2.0), 0 * z, .72 + z]
    i0 = c.fio(p, False, .022)
    c.pende(i0, .034, 1)
    c.fecha()
    S = []
    for f in range(round(seg * 30)):
        S.append(c.P.copy())
        for k in range(SUB):
            t = (f + k / SUB) / 30
            topo = i0 + n - 1
            c.W[topo] = 0 if t < .95 else 1
            if t < .95:
                c.P[topo] = [.30 * math.sin(t * 7.5), 0, .72 + (n - 1) * DS - 3.1 * t ** 1.15]
            passo(c.P, c.V, c.W, c.R, c.D, c.E, c.L, c.K, c.AN, 18, np.array([-.60, .60, -.040, .040, .0, .60, -.45, .45]), 1 / 30 / SUB, 13., True, .6)
    return c, np.array(S, np.float32)


def emb(S):
    return np.round(S * 4000).clip(-32767, 32767).astype(np.int16)


if __name__ == "__main__":
    c, S, pega = no()
    print("no", S.shape, "nan", np.isnan(S).any())
    for f in range(0, len(S), 6):
        print(f, "z", S[f][:, 2].min().round(2), S[f][:, 2].max().round(2), "raio", np.abs(S[f][:, :2]).max().round(2), [round(float(S[f][a[0]:a[0] + 18, 2].mean()), 2) for a in c.arg])
    c2, S2 = cai()
    print("cai", S2.shape, [(f, S2[f][:, 2].max().round(2)) for f in range(0, len(S2), 8)], np.isnan(S2).any())
    np.savez_compressed("nos.npz", no=emb(S[:100]), no_f=np.array(c.fios), no_p=np.array(c.pend), no_a=np.array(c.arg), pega=pega, cai=emb(S2[:70]), cai_f=np.array(c2.fios), cai_p=np.array(c2.pend))
