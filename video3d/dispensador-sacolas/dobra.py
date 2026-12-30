"""Simula sacola de plástico de verdade (pano com colisão) e guarda em sacolas.npz. Só roda na tua máquina: pip install numba.
Saída (int16, dividir por 6000): bola0..5 [v,3]; puxa0,1 [quadro,v,3]; mae [quadro,v,3]; mais uv e faces."""
import math
import sys

import numpy as np
from numba import njit

NA, NL = 76, 52                 # pontos em volta e fileiras
LARG, ALT, CORPO = 1.72, 2.45, .66      # largura, altura com alça, fração do corpo
MEIO = NA // 2


def malha():
    """Sacola de alça: frente e costas costuradas dos lados, embaixo e no topo das alças."""
    dx, dz = LARG / MEIO, ALT / (NL - 1)
    P, U = np.zeros((NL, NA, 3)), np.zeros((NL, NA, 2))
    for i in range(NL):
        for j in range(NA):
            fr = j <= MEIO
            x = -LARG / 2 + dx * (j if fr else NA - j)
            P[i, j] = (x, (-.03 if fr else .03) * (0 if j in (0, MEIO) else 1), dz * i)
            U[i, j] = (.5 + (x / LARG) * (1 if fr else -1), i / (NL - 1))
    vivo = np.ones((NL - 1, NA), bool)          # quadradinhos que existem
    ic = int(NL * CORPO)
    for i in range(ic, NL - 1):
        for j in range(NA):
            x = abs(-LARG / 2 + dx * ((j + .5) if j < MEIO else NA - j - .5))
            q = (i + .5 - ic) / 5
            lim = LARG * .27 * (1 if q > 1 else math.sqrt(max(0, 1 - (1 - q) ** 2)))
            vivo[i, j] = x > lim
    ind = lambda i, j: i * NA + j % NA
    F = [(ind(i, j), ind(i, j + 1), ind(i + 1, j + 1), ind(i + 1, j)) for i in range(NL - 1) for j in range(NA) if vivo[i, j]]
    usa = np.zeros(NL * NA, bool)
    usa[np.array(F).ravel()] = True
    E = {}

    def liga(a, b, k, l=None):
        if usa[a] and usa[b]:
            c = (min(a, b), max(a, b))
            E.setdefault(c, (k, np.linalg.norm(P.reshape(-1, 3)[a] - P.reshape(-1, 3)[b]) if l is None else l))
    for a, b, c, d in F:
        for p, q in ((a, b), (b, c), (c, d), (d, a)):
            liga(p, q, 1.0, dx if abs(p - q) not in (NA,) else dz)
        dg = math.hypot(dx, dz)
        liga(a, c, .5, dg)
        liga(b, d, .5, dg)
    viz = {tuple(sorted((a, c))) for a, b, c, d in F}
    for i in range(NL):                          # dobra: mola fraca pulando um ponto
        for j in range(NA):
            if i + 2 < NL and vivo[i, j - 1:j + 1].any() and vivo[i + 1, j - 1:j + 1].any():
                liga(ind(i, j), ind(i + 2, j), .035, 2 * dz)
            c = [vivo[max(0, i - 1), j % NA] or vivo[min(NL - 2, i), j % NA], vivo[max(0, i - 1), (j + 1) % NA] or vivo[min(NL - 2, i), (j + 1) % NA]]
            if all(c):
                liga(ind(i, j), ind(i, j + 2), .035, 2 * dx)
    for i in (0, NL - 1):                        # costura
        for j in range(1, MEIO):
            liga(ind(i, j), ind(i, NA - j), 1.0, .004)
    e = np.array(list(E.keys()), np.int64)
    kl = np.array(list(E.values()))
    return P.reshape(-1, 3), U.reshape(-1, 2), np.array(F, np.int64), usa, e, kl[:, 0], kl[:, 1]


@njit(cache=True, fastmath=True)
def molas(p, w, e, k, l, n):
    for _ in range(n):
        for c in range(len(e)):
            a, b = e[c, 0], e[c, 1]
            sw = w[a] + w[b]
            if sw == 0:
                continue
            dx, dy, dz = p[a, 0] - p[b, 0], p[a, 1] - p[b, 1], p[a, 2] - p[b, 2]
            d = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-9
            f = k[c] * (d - l[c]) / d / sw
            p[a, 0] -= w[a] * f * dx; p[a, 1] -= w[a] * f * dy; p[a, 2] -= w[a] * f * dz
            p[b, 0] += w[b] * f * dx; p[b, 1] += w[b] * f * dy; p[b, 2] += w[b] * f * dz


@njit(cache=True, fastmath=True)
def separa(p, usa, gr, esp):
    """Colisão da sacola com ela mesma: pontos longe na malha não chegam a menos de esp."""
    n, T = len(p), 16384
    ini, pr = -np.ones(T, np.int64), -np.ones(n, np.int64)
    for i in range(n):
        if usa[i]:
            h = (int(math.floor(p[i, 0] / esp)) * 73856093 ^ int(math.floor(p[i, 1] / esp)) * 19349663 ^ int(math.floor(p[i, 2] / esp)) * 83492791) & (T - 1)
            pr[i] = ini[h]
            ini[h] = i
    for i in range(n):
        if not usa[i]:
            continue
        cx, cy, cz = int(math.floor(p[i, 0] / esp)), int(math.floor(p[i, 1] / esp)), int(math.floor(p[i, 2] / esp))
        for a in range(-1, 2):
            for b in range(-1, 2):
                for c in range(-1, 2):
                    j = ini[((cx + a) * 73856093 ^ (cy + b) * 19349663 ^ (cz + c) * 83492791) & (T - 1)]
                    while j >= 0:
                        if j > i:
                            di, dj = abs(i // gr - j // gr), abs(i % gr - j % gr)
                            if di + min(dj, gr - dj) > 2:
                                x, y, z = p[i, 0] - p[j, 0], p[i, 1] - p[j, 1], p[i, 2] - p[j, 2]
                                d = x * x + y * y + z * z
                                if 1e-12 < d < esp * esp:
                                    d = math.sqrt(d)
                                    f = .35 * (esp - d) / d
                                    p[i, 0] += f * x; p[i, 1] += f * y; p[i, 2] += f * z
                                    p[j, 0] -= f * x; p[j, 1] -= f * y; p[j, 2] -= f * z
                        j = pr[j]


def normais(p, F):
    a, b, c, d = (p[F[:, k]] for k in range(4))
    n = np.cross(c - a, d - b) / 8
    N = np.zeros_like(p)
    for k in range(4):
        np.add.at(N, F[:, k], n)
    return N


P0, UV, F, USA, E, KK, LL = malha()
ORD = np.random.default_rng(0).permutation(len(E))
E, KK, LL = E[ORD], KK[ORD], LL[ORD]
IU = np.where(USA)[0]


class Sim:
    def __init__(s, p, sem=0):
        s.p, s.v, s.w = p.copy(), np.zeros_like(p), USA.astype(float)
        s.g = np.random.default_rng(sem)
        s.sub, s.it = 10, 10

    def passo(s, forca=None, limite=None, grav=0.0, press=0.0, freio=.985, esp=.030, garra=None):
        """Um quadro (1/30 s). limite(p, frac) corrige p; press por ponto; garra = (índices, função frac->pos)."""
        dt = 1 / 30 / s.sub
        for k in range(s.sub):
            fr = (k + 1) / s.sub
            a = np.zeros_like(s.p)
            a[:, 2] -= grav
            if np.any(press):
                a += normais(s.p, F) * (np.asarray(press)[..., None] if np.ndim(press) else press)
            if forca is not None:
                a += forca(s.p)
            s.v = (s.v + a * dt) * freio
            q = s.p + s.v * dt
            q[~USA] = s.p[~USA]
            if garra:
                q[garra[0]] = garra[1](fr)
                w = s.w.copy()
                w[garra[0]] = 0
            else:
                w = s.w
            for _ in range(2):
                molas(q, w, E, KK, LL, s.it // 2)
                separa(q, USA, NA, esp)
                if limite:
                    limite(q, fr)
            s.v = (q - s.p) / dt
            m = np.linalg.norm(s.v, axis=1)
            s.v *= np.minimum(1, 22 / np.maximum(m, 1e-6))[:, None]
            s.p = q


def cilindro(R, z0, z1):
    def lim(p, _):
        r = np.hypot(p[:, 0], p[:, 1])
        f = np.where(r > R, R / np.maximum(r, 1e-6), 1)
        p[:, :2] *= f[:, None]
        np.clip(p[:, 2], z0, z1, out=p[:, 2])
    return lim


def esfera(R, sem):
    g = np.random.default_rng(sem + 50)
    k, f, a = g.normal(0, 5, (3, 3)), g.uniform(0, 6, 3), g.uniform(.04, .09, 3)
    def lim(p, _):
        r = np.linalg.norm(p, axis=1)
        Rr = R * (1 + (np.sin(p @ k.T + f) * a).sum(1))
        p *= np.where(r > Rr, Rr / np.maximum(r, 1e-6), 1)[:, None]
    return lim


def amassa(sem, R=.49, h=.50, n=70, bola=False):
    """Sacola aberta vira bolinho dentro do tubo."""
    g = np.random.default_rng(sem)
    p = P0 - P0[USA].mean(0)
    for _ in range(6):                             # ondas de acaso pra amassar diferente
        k, f, a = g.normal(0, 3.2, 3), g.uniform(0, 6), g.uniform(.03, .08)
        p = p + np.outer(np.sin(p @ k + f), g.normal(0, 1, 3)) * a
    ang = g.uniform(-.7, .7, 2)
    for (i, j), an in zip(((0, 2), (1, 2)), ang):
        c, s_ = math.cos(an), math.sin(an)
        q = p.copy()
        p[:, i], p[:, j] = c * q[:, i] - s_ * q[:, j], s_ * q[:, i] + c * q[:, j]
    S = Sim(p, sem)
    r0 = np.linalg.norm(p[USA], axis=1).max()
    for i in range(n):
        u = min(1, (i + 1) / (n - 15))
        u = u * u * (3 - 2 * u)
        Rr, zz = r0 + (R - r0) * u, r0 + (h / 2 - r0) * u
        S.passo(limite=esfera(r0 + (.45 - r0) * u, sem) if bola else cilindro(Rr, -zz, zz), freio=.95, esp=.034)
    return S.p


ZF, RF = -.34, .150                                # furo de baixo: altura e raio


def raio_tubo(z, rf=RF):
    """Perfil por dentro: tubo, funil de rede, elástico, e livre embaixo."""
    u = np.clip(-z / -ZF, 0, 1)
    r = .49 + (rf - .49) * u ** 1.25
    livre = np.clip((ZF - .05 - z) / .45, 0, 1)
    return np.where(z < ZF - .05, rf + livre * 1.6 + 0 * z, r)


def ideal():
    """Sacola cheia de ar, de pé, alças pra cima; fundo em z=0."""
    S = Sim(P0, 1)
    y = np.where(np.arange(len(P0)) % NA <= MEIO, -1, 1) * np.where(np.arange(len(P0)) % NA % MEIO == 0, 0, 1)
    for i in range(120):
        def f(p):
            a = np.zeros_like(p)
            a[:, 1] = y * 60 * np.clip(1.5 - np.abs(p[:, 1]) * 2.2, 0, 1)
            a[:, 2] = np.where(P0[:, 2] > ALT * .9, 25, 0)
            return a
        S.passo(forca=f, press=500, freio=.93, esp=.026, limite=lambda q, _: np.maximum(q[:, 2], 0, out=q[:, 2]))
    p = S.p.copy()
    p[:, :2] -= p[USA][:, :2].mean(0)
    p[:, 2] -= p[USA][:, 2].min()
    return p


def puxa(bola, sem, ID, nq=46):
    """Puxada por baixo: passa apertada no furo e abre inteira."""
    p = bola.copy()
    p[:, 2] += .26
    S = Sim(p, sem)
    # ponta = meio do fundo da sacola
    ponta = np.array([i * NA + j for i in range(0, 3) for j in list(range(MEIO // 2 - 2, MEIO // 2 + 3)) + [NA - x for x in range(MEIO // 2 - 2, MEIO // 2 + 3)]])
    # antes: leva a ponta até o furo
    alvo0 = p[ponta].copy()
    fecho = (P0[ponta] - P0[ponta].mean(0)) * .55
    def lim(q, _):
        r = np.hypot(q[:, 0], q[:, 1])
        R = raio_tubo(q[:, 2])
        q[:, :2] *= np.where(r > R, R / np.maximum(r, 1e-6), 1)[:, None]
        q[:, 2] = np.minimum(q[:, 2], 1.1)
    for i in range(30):
        u0, u1 = i / 30, (i + 1) / 30
        c = np.array([0, 0, ZF - .16])
        S.passo(limite=lim, freio=.95, esp=.026, garra=(ponta, lambda f: alvo0 + (c + fecho * .5 - alvo0) * (u0 + (u1 - u0) * f)))
    out = [S.p.copy()]
    Z = lambda t: ZF - .16 - 2.75 * (lambda x: x * x * (3 - 2 * x))(min(1, max(0, t) / .62)) + .16 * math.exp(-max(0, t - .62) * 5) * math.sin(max(0, t - .62) * 13)
    for i in range(nq):
        t = i / 30
        z = S.p[:, 2]
        fora = np.clip((ZF - .15 - z) / .5, 0, 1)
        press = fora * 2600 * min(1, max(0, (t - .16) / .3))
        ab = .55 + .45 * min(1, max(0, t - .4) / .35)
        ms = 1500 * min(1, max(0, (t - .30) / .20))
        def forma(p):
            alvo = ID + [0, 0, Z(t)]
            return (alvo - p) * (np.clip((ZF - .10 - p[:, 2]) / .4, 0, 1) * ms)[:, None]
        S.passo(limite=lim, forca=forma, grav=3.0, press=press, freio=.978 if t < .7 else .965, esp=.026 if t < .36 else .010,
                garra=(ponta, lambda f: np.array([0, 0, Z(t + f / 30)]) + (P0[ponta] - P0[ponta].mean(0)) * [ab, 1, 1]))
        out.append(S.p.copy())
        if not np.isfinite(S.p).all():
            raise SystemExit("explodiu")
    return np.array(out)


def mae(ID, sem=3, nq=46):
    """Sacola das sacolas: cheia de bolas, vai esvaziando e no fim vira bolinha."""
    g = np.random.default_rng(sem)
    esc = 1.18
    S = Sim(ID + [0, 0, .03], sem)
    S.p[:, 2] = np.maximum(S.p[:, 2], .03)
    c = np.array([(x * .33 + g.uniform(-.05, .05), y * .30 + g.uniform(-.04, .04), .33 + .38 * k + g.uniform(-.04, .04)) for k in range(3) for x, y in ((-1, .1), (.15, -1), (1, .1), (0, 1))])
    rb = g.uniform(.29, .35, len(c))
    c[:4, 2], rb[:4] = .46, .25
    c[:4, :2] *= .8
    def lim_(e, topo=9., Rm=9.):
        def lim(q, _):
            for ce, r in zip(c, rb * e):
                if r < .03:
                    continue
                d = q - ce
                m = np.linalg.norm(d, axis=1)
                k = m < r
                q[k] = ce + d[k] / np.maximum(m[k], 1e-6)[:, None] * r
            q[:, 2] = np.clip(q[:, 2], .015, topo)
            if Rm < 3:
                r = np.hypot(q[:, 0], q[:, 1])
                q[:, :2] *= np.where(r > Rm, Rm / np.maximum(r, 1e-6), 1)[:, None]
        return lim
    for i in range(60):
        S.passo(limite=lim_(min(1, (i + 1) / 40), Rm=1.0), forca=lambda p: (ID - p) * np.where(P0[:, 2] > .45, 60, 14)[:, None], grav=5.0, press=60, freio=.95, esp=.026)
    out = [S.p.copy()]
    for i in range(nq):
        t = i / 30
        e = 1 - min(1, max(0, (t - .15) / .75)) * .9
        u = min(1, max(0, (t - .90) / .55))
        u = u * u * (3 - 2 * u)
        S.passo(limite=lim_(e, 2.7 + (.52 - 2.7) * u if u else 9., 1.35 + (.48 - 1.35) * u if u else 9.), grav=5.0 + 5 * (1 - e), press=60 * e * e, forca=lambda p: (ID * [1, 1, .4 + .6 * e] - p) * np.where(P0[:, 2] > .45, 60, 14)[:, None] * e * (1 - u), freio=.965, esp=.030)
        out.append(S.p.copy())
    return np.array(out)


if __name__ == "__main__":
    q = sys.argv[1] if len(sys.argv) > 1 else "tudo"
    try:
        D = dict(np.load("sacolas.npz"))
    except FileNotFoundError:
        D = {}
    rem = -np.ones(len(P0), int)
    rem[IU] = np.arange(len(IU))
    cod = lambda x: np.round(x[..., IU, :] * 6000).astype(np.int16)
    D["uv"], D["f"] = UV[IU].astype(np.float32), rem[F].astype(np.int32)
    bolas = []
    for i in range(6):
        if q in ("tudo", "bola") or f"bola{i}" not in D:
            b = amassa(i + 1)
            D[f"bola{i}"] = cod(b)
            np.save(f"/tmp/fab/bola{i}.npy", b)
        bolas.append(np.load(f"/tmp/fab/bola{i}.npy"))
        print("bola", i, np.ptp(bolas[-1][USA], axis=0).round(2), flush=True)
    for i in range(4):
        if f"solta{i}" not in D or q == "tudo":
            D[f"solta{i}"] = cod(amassa(i + 21, bola=True))
    ID = ideal()
    D["ideal"] = cod(ID)
    print('ideal', ID[USA].min(0).round(2), ID[USA].max(0).round(2))
    if q in ("tudo", "puxa"):
        for i in (0, 1):
            x = puxa(bolas[i], i, ID)
            D[f"puxa{i}"] = cod(x)
            for k in (0, 6, 12, 18, 24, 34, 46):
                print(k, x[k][USA].min(0).round(2), x[k][USA].max(0).round(2))
    if q in ("tudo", "mae"):
        x = mae(ID)
        D["mae"] = cod(x)
        for k in (0, 10, 25, 35, 46):
            print(k, x[k][USA].min(0).round(2), x[k][USA].max(0).round(2))
    np.savez_compressed("sacolas.npz", **D)
