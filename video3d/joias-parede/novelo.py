"""Faz (só na tua máquina) novelos de colares embolados sem conta atravessando conta. Saída novelo.npz: p/<nome>/<k> = pontos int16/8000, t/<nome>/<k> = tipo.
`python3 novelo.py`: 'no' = nozinho (contas grandes), 'giga' = novelo gigante. Raio 1."""
import numpy as np
from scipy.spatial import cKDTree

# tipo: (raio da conta, passo)
TIPOS = {"perola": (.046, .092), "perolinha": (.027, .056), "ouro": (.024, .060), "rosa": (.024, .050), "prata": (.022, .056), "ourobola": (.023, .048), "bronze": (.030, .062), "turquesa": (.027, .056)}
NOMES = list(TIPOS)


def caminho(rng, comp, passo, r0, curva, lo=.0, hi=.0):
    """Passeio liso sobre a esfera; `lo/hi` = quanto o raio varia."""
    n = int(comp / passo)
    p = rng.normal(size=3)
    p /= np.linalg.norm(p)
    d = np.cross(p, rng.normal(size=3))
    d /= np.linalg.norm(d)
    w, L = 0.0, []
    f = rng.uniform(0, 6, 3)
    for i in range(n):
        w = .93 * w + rng.normal() * curva * passo ** .5
        e = np.cross(p, d)
        d = d + e * w * passo
        p = p + d * passo / r0
        p /= np.linalg.norm(p)
        d = d - p * (d @ p)
        d /= np.linalg.norm(d)
        s = i * passo
        k = .5 + .25 * (np.sin(s * 1.7 + f[0]) + np.sin(s * .73 + f[1]))
        L.append(p * (r0 - lo + (lo + hi) * k))
    return np.array(L)


def alcas(rng, n, passo, alto, larg, ):
    """Laço que sai da superfície e volta."""
    L = []
    for _ in range(n):
        p = rng.normal(size=3)
        p /= np.linalg.norm(p)
        d = np.cross(p, rng.normal(size=3))
        d /= np.linalg.norm(d)
        q = np.cross(p, d)
        u = np.linspace(-.25, 1.25, 400)
        a = np.pi * u
        h, l = alto * rng.uniform(.6, 1.2), larg * rng.uniform(.7, 1.3)
        C = p * (.96 + h * np.sin(a))[:, None] - d * (l * np.cos(a) * (1 - .35 * np.sin(a)))[:, None] + q * (.10 * np.sin(2 * a))[:, None]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
        k = np.arange(0, s[-1], passo)
        L.append(np.c_[[np.interp(k, s, C[:, j]) for j in range(3)]].T)
    return L


def relaxa(L, R, S, it, nucleo):
    P = np.concatenate(L)
    r = np.concatenate([np.full(len(x), a) for x, a in zip(L, R)])
    sp = np.concatenate([np.full(len(x), a) for x, a in zip(L, S)])
    dono = np.concatenate([np.full(len(x), i) for i, x in enumerate(L)])
    idx = np.arange(len(P))
    viz = idx[:-1][dono[:-1] == dono[1:]]
    raio0 = np.linalg.norm(P, axis=1)
    for q in range(it):
        t = cKDTree(P)
        pr = t.query_pairs(2 * r.max(), output_type="ndarray")
        i, j = pr.T
        ok = (dono[i] != dono[j]) | (np.abs(i - j) > 3)
        i, j = i[ok], j[ok]
        D = P[i] - P[j]
        d = np.linalg.norm(D, axis=1) + 1e-9
        m = (r[i] + r[j]) * 1.02
        k = d < m
        i, j, D, d, m = i[k], j[k], D[k], d[k], m[k]
        F, c = np.zeros_like(P), np.full(len(P), .6)
        g = D / d[:, None] * ((m - d) / 2)[:, None]
        np.add.at(F, i, g), np.add.at(F, j, -g), np.add.at(c, i, .5), np.add.at(c, j, .5)
        P += F / c[:, None]
        for _ in range(3):
            for par in (0, 1):
                a = viz[viz % 2 == par]
                D = P[a + 1] - P[a]
                d = np.linalg.norm(D, axis=1) + 1e-9
                g = D * ((d - sp[a]) / d / 2)[:, None]
                P[a] += g
                P[a + 1] -= g
        ra = np.linalg.norm(P, axis=1)
        alvo = np.maximum(ra + .04 * (raio0 - ra), nucleo + r)
        P *= (alvo / ra)[:, None]
    t = cKDTree(P)
    i, j = t.query_pairs(2 * r.max(), output_type="ndarray").T
    ok = (dono[i] != dono[j]) | (np.abs(i - j) > 3)
    d = np.linalg.norm(P[i[ok]] - P[j[ok]], axis=1) / (r[i[ok]] + r[j[ok]])
    print("pontos", len(P), "contatos ruins (<.8):", int((d < .8).sum()), "raio", np.percentile(np.linalg.norm(P, axis=1), (5, 50, 95, 100)).round(2))
    c = np.cumsum([0] + [len(x) for x in L])
    return [P[a:b] for a, b in zip(c, c[1:])]


def faz(nome, sem, esc, ordem, comp, curva, camadas, nal, alto, larg, nucleo, it):
    rng = np.random.default_rng(sem)
    L, T = [], []
    for k, o in enumerate(ordem):
        r0, lo, hi = camadas[k % len(camadas)]
        L.append(caminho(rng, comp, TIPOS[o][1] * esc, r0, curva, lo, hi))
        T.append(o)
    for k in range(nal):
        o = NOMES[(k * 3 + 1) % len(NOMES)]
        L += alcas(rng, 1, TIPOS[o][1] * esc, alto, larg)
        T.append(o)
    L = relaxa(L, [TIPOS[o][0] * esc for o in T], [TIPOS[o][1] * esc for o in T], it, nucleo)
    S = {}
    for k, (p, o) in enumerate(zip(L, T)):
        S[f"p/{nome}/{k}"] = np.clip(p * 8000, -32767, 32767).astype(np.int16)
        S[f"t/{nome}/{k}"] = np.array(NOMES.index(o))
    return S


if __name__ == "__main__":
    S = faz("no", 3, 2.1, ["perola", "ouro", "rosa", "prata", "perolinha", "ourobola", "turquesa", "ouro"], 12, 2.2, [(.86, .25, .10), (.74, .2, .16)], 7, .42, .26, .42, 220)
    S |= faz("giga", 8, 1.0, ["perola", "ouro", "rosa", "prata", "perola", "ourobola", "perolinha", "bronze", "ouro", "turquesa", "perola", "prata"] * 2, 9.5, 1.5, [(.95, .05, .03), (.90, .05, .05), (1.0, .05, .04)], 16, .22, .16, .80, 160)
    np.savez_compressed("novelo.npz", **S)
