"""Tiara ondulada forrada de tecido, com dentes (medida na foto). Tudo nasce em (ângulo, t, n) e uma função põe na forma:
`na_cabeca(phi)` = arco de orelha a orelha inclinado phi graus; `solta(k)` = a peça de mola: k .3 quase reta, 1 arco, 1.8 coroa fechada.
t cresce pro lado dos dentes, n cresce pra fora."""
import math

import numpy as np

NA, LARG = 9, 16.0                 # arcos e graus por arco
BORDA, PONTA = NA * LARG / 2, 101.0
ALT = .125                         # altura do arco
R0 = 1.17
GR = math.radians


def onda(th):
    """0 na junção, 1 no alto do arco (fora dos arcos: 0)."""
    th = np.asarray(th, float)
    c = ((th + BORDA) / LARG) % 1
    return np.where(np.abs(th) < BORDA, np.sin(math.pi * c) ** .85, 0)


def nrm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def malha():
    """Devolve (P, F, qual): P = (graus, t, n); qual 0 tecido, 1 dente."""
    na = 56
    u = np.linspace(0, 1, 64, endpoint=False)
    th = np.r_[np.linspace(-PONTA, -BORDA, 60, endpoint=False), np.concatenate([-BORDA + LARG * (i + u) for i in range(NA)]), np.linspace(BORDA, PONTA, 61)]
    t = -ALT * onda(th)
    g = np.array((1, 2, 3, 2, 1)) / 9                # só tira a quina da junção
    t = np.convolve(np.pad(t, 2, "edge"), g, "valid")
    s = GR(1) * R0 * th
    tg = nrm(np.stack([np.gradient(s), np.gradient(t)], -1))
    tg = nrm(np.stack([np.convolve(np.pad(tg[:, k], 2, "edge"), g, "valid") for k in (0, 1)], -1))
    m = np.stack([-tg[:, 1], tg[:, 0]], -1)
    a = np.linspace(0, math.tau, na, endpoint=False)
    dentro = np.clip((BORDA + 2 - np.abs(th)) / 4, 0, 1)
    r = .046 + .020 * onda(th) + .004 * dentro
    p = np.clip((PONTA - np.abs(th)) / 2.6, 0, 1)
    r = r * np.sqrt(np.clip(1 - (1 - p) ** 2, .02, 1))
    # tira de tecido enrolada: cada volta cobre um pouco da outra
    d = np.r_[0, np.cumsum(np.hypot(np.diff(s), np.diff(t)))]
    x = d[:, None] / .19 + a[None] / math.tau
    f = x % 1
    volta = np.floor(x)
    jg = np.sin(volta * 12.9898) * .5
    dobra = np.minimum(f / .88, (1 - f) / .12)
    rr = r[:, None] * (1 + .27 * (dobra - .5) + .045 * np.sin(f * 21 + 5 * jg) * np.sin(f * math.pi) + .08 * jg * np.sin(f * math.pi))
    V = np.stack([(s[:, None] + rr * np.cos(a) * m[:, :1]) / (GR(1) * R0), t[:, None] + rr * np.cos(a) * m[:, 1:], rr * np.sin(a) * .88], -1).reshape(-1, 3)
    n = len(th)
    F = [(i * na + j, (i + 1) * na + j, (i + 1) * na + (j + 1) % na, i * na + (j + 1) % na) for i in range(n - 1) for j in range(na)]
    F += [tuple(range(na)), tuple(reversed(range((n - 1) * na, n * na)))]
    q = [0] * len(F)
    V = [V]
    b = n * na
    # dentes: leque em cima, fino embaixo, com chanfro
    tt = np.r_[np.linspace(-.055, .10, 9), np.linspace(.14, .43, 9), .448, .457]
    for i in range(NA + 1):
        c = -BORDA + LARG * i
        L = []
        for k, y in enumerate(tt):
            w = .030 + .078 * math.exp(-max(0, y + .01) / .10)
            e = .024 - .010 * max(0, y) / .45
            if k >= len(tt) - 2:
                w, e = w * (.80, .42)[k - len(tt) + 2], e * (.8, .45)[k - len(tt) + 2]
            z = -.008
            for sx, sz in ((-1, -.35), (-1, .35), (-.72, 1), (.72, 1), (1, .35), (1, -.35), (.72, -1), (-.72, -1)):
                L.append((c + sx * w / (GR(1) * R0), y, z + sz * e))
        V.append(np.array(L))
        for k in range(len(tt) - 1):
            F += [(b + k * 8 + j, b + k * 8 + (j + 1) % 8, b + k * 8 + 8 + (j + 1) % 8, b + k * 8 + 8 + j) for j in range(8)]
        F += [tuple(b + j for j in reversed(range(8))), tuple(b + (len(tt) - 1) * 8 + j for j in range(8))]
        q += [1] * ((len(tt) - 1) * 8 + 2)
        b += len(L)
    return np.concatenate(V), F, q


class Tiara:
    _m = None

    def __init__(s, obj, tecido, dente, nome):
        if Tiara._m is None:
            Tiara._m = malha()
        s.P, F, q = Tiara._m
        s.o = obj("agua_tiara_" + nome, s.P.tolist(), F, tecido, 50)
        s.o.data.materials.append(dente)
        s.o.data.polygons.foreach_set("material_index", np.array(q, "i4"))

    def _poe(s, V):
        s.o.data.vertices.foreach_set("co", V.astype("f4").ravel())
        s.o.data.update()
        s.o.hide_render = False

    def na_cabeca(s, cab, eix, phi, off=.135, sobe=(0, 0, 0), abre=0.0, afunda=.105):
        """Inclinada phi graus pra frente a partir do alto; `abre` afasta as pontas."""
        th, t, n = GR(1) * s.P[:, 0], s.P[:, 1], s.P[:, 2]
        f = GR(phi)
        d = np.stack([np.sin(th), -np.cos(th) * math.sin(f), np.cos(th) * math.cos(f)], -1)
        W = np.array((0, -math.cos(f), -math.sin(f)))
        n = n - afunda * (1 - np.exp(-np.clip(t, 0, 1) / .07)) - .10 * np.clip(t, 0, 1) ** 2
        V = np.asarray(cab) + d * (np.asarray(eix) + off + n[:, None]) + W * t[:, None]
        V[:, 0] += np.sign(th) * abre * np.abs(th / 1.75) ** 2
        s._poe(V + np.asarray(sobe))

    def solta(s, k, loc, M, esc=1.0, passo=0.0, dentes=.06):
        """Arco no plano xy com os dentes pra -z (coroa em pé), girado por M (3x3). passo = hélice."""
        th, t, n = GR(1) * s.P[:, 0], s.P[:, 1], s.P[:, 2]
        k = k if abs(k) > .02 else .02
        R = R0 / k
        a = th * k
        r = R + n - dentes * np.clip(t, 0, 1)
        V = np.stack([r * np.sin(a), -r * np.cos(a) + R * (1 - min(1, k)), -t + passo * th], -1)
        s._poe(np.asarray(loc) + esc * V @ np.asarray(M).T)
