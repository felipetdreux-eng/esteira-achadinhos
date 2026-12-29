"""Gera ninho.npz: 8 cabos embolados que quase não se atravessam. Roda uma vez, aqui; as máquinas só leem o arquivo."""
import math
from pathlib import Path

import numpy as np

N, R, NC = 300, .030, 8
rng = np.random.default_rng(12)


def reamostra(p, n):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    q = np.linspace(0, s[-1], n)
    return np.c_[[np.interp(q, s, p[:, k]) for k in range(3)]].T


def curva(k, comp):
    """Laços soltos dentro de uma bola, com a ponta da frente (fim) pendurada embaixo."""
    u = np.linspace(0, 1, 1500)
    p = np.zeros((1500, 3))
    for e in range(3):
        for f in range(1, 8):
            p[:, e] += rng.normal(0, 1) * np.sin(math.tau * f * u * .92 + rng.uniform(0, 6.28)) * (1 if 2 <= f <= 5 else .45)
    p /= np.sqrt((p ** 2).sum(1)).mean()
    r = np.linalg.norm(p, axis=1, keepdims=True)
    p = p / r * np.tanh(r * .95) * np.array([1.02, .86, .84])
    # corta no comprimento e solta a ponta pra baixo
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    p = p[s < comp - 1.0]
    a = math.tau * k / NC + .3
    fim = np.array([.62 * math.cos(a), .40 * math.sin(a), -1.05 - .16 * (k % 3)])
    d = p[-1] - p[-3]
    d /= np.linalg.norm(d)
    t = np.linspace(0, 1, 60)[1:, None]
    a0, a1, a2, a3 = p[-1], p[-1] + d * .45, fim + [0, 0, .65], fim
    p = np.r_[p, a0 * (1 - t) ** 3 + 3 * a1 * t * (1 - t) ** 2 + 3 * a2 * t * t * (1 - t) + a3 * t ** 3]
    return reamostra(p, N)


def relaxa(P, voltas=170):
    n = len(P)
    X = P.reshape(-1, 3).copy()
    dono = np.repeat(np.arange(n), N)
    pos = np.tile(np.arange(N), n)
    passo = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(1)
    longe = (dono[:, None] != dono[None]) | (np.abs(pos[:, None] - pos[None]) > 6)
    for v in range(voltas):
        D = X[:, None] - X[None]
        q = np.sqrt((D ** 2).sum(2)) + 1e-6
        pen = np.where(longe, np.clip(2.35 * R - q, 0, None), 0)
        if v % 40 == 0 or v == voltas - 1:
            print(v, "cruzando", int(((q < 1.8 * R) & longe).sum() / 2))
        X += (D / q[..., None] * (pen * .35)[..., None]).sum(1)
        Y = X.reshape(n, N, 3)
        for _ in range(4):
            d = np.diff(Y, axis=1)
            c = np.linalg.norm(d, axis=2, keepdims=True)
            m = d * (1 - passo[:, None, None] / c) * .5
            Y[:, :-1] += m * .9
            Y[:, 1:] -= m * .9
        Y[:, 1:-1] += .10 * ((Y[:, :-2] + Y[:, 2:]) / 2 - Y[:, 1:-1])
        X = Y.reshape(-1, 3)
    return X.reshape(n, N, 3)


if __name__ == "__main__":
    P = relaxa(np.array([curva(k, 11.0) for k in range(NC)]))
    np.savez_compressed(Path(__file__).with_name("ninho.npz"), p=P.astype(np.float32))
    print(P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0))
