"""Pano felpudo por conta (numpy): turbante vestido (capuz + rabo que torce e vira), toalha aberta e toalha enrolada."""
import math

import numpy as np

CAB, EIXOS = np.array((0, 0, 3.55)), np.array((1.0, 1.10, 1.18))
NP, NB, NH, NR = 220, 5, 64, 120          # em volta; beirada de dentro, capuz, rabo
LR = 2.86                                 # comprimento do rabo
PH = np.linspace(0, math.tau, NP, endpoint=False)     # 0 = nuca, pi = testa
SOBRA = np.array((.13, .13, .13))


def sv(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def onda(x, p=.6):
    """Gomos redondos com vinco fundo entre eles."""
    return np.abs(np.sin(x / 2)) ** p


def normais(P, fecha=True):
    if fecha:
        dv = np.roll(P, -1, 1) - np.roll(P, 1, 1)
    else:
        dv = np.gradient(P, axis=1)
    n = np.cross(dv, np.gradient(P, axis=0))
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)


def psi_barra():
    d = np.abs(PH - math.pi)
    return np.radians(104 + 14 * np.cos(PH) - 40 * np.exp(-d / .60))


def fora(p, off):
    ee = EIXOS + off[:, None]
    q = (p - CAB) / ee
    r = np.linalg.norm(q, axis=1, keepdims=True)
    return np.where(r < 1, CAB + q / np.maximum(r, 1e-6) * ee, p)


S_ = np.linspace(0, LR, NR + 1)[1:]
U_ = S_ / LR


def espinha(k, balanco=0.0, mole=0.0):
    """Linha do rabo. k 0 = pra cima, 1 = virado pra nuca (a ponta chega por último)."""
    kk = sv(np.clip(k * 1.55 - .55 * U_, 0, 1.0))
    th = np.interp(S_, (0, .30, 1.10, 2.0, LR), np.radians((0, 40, 122, 176, 184))) * kk
    th = th + mole * U_ ** 1.5
    ds = LR / NR
    T = np.c_[0 * th, -np.sin(th), np.cos(th)]
    c = np.array((0, .0, CAB[2] + (EIXOS[2] + SOBRA[2]) * math.cos(math.radians(32)))) + np.cumsum(T, 0) * ds
    c[:, 0] += balanco * U_ ** 2
    return c, th


def raio(tw):
    solto = np.interp(U_, (0, .15, .45, .8, 1), (.66, .70, .62, .50, .44))
    preso = np.interp(U_, (0, .12, .30, .55, .8, 1), (.64, .62, .54, .42, .30, .22))
    return solto * (1 - tw) + preso * tw


def vestido(tw=1.0, k=1.0, balanco=0.0, mole=0.0, gira=0.0, folga=0.0):
    """Devolve a grade (NB+NH+NR, NP, 3)."""
    pb, pt = psi_barra(), math.radians(32)
    sn, cs = np.sin(PH), np.cos(PH)
    h = np.linspace(0, 1, NH)[:, None]
    psi = pb * (1 - h) + pt * h
    off = SOBRA + .0
    ee = EIXOS + off + folga * (1 - .6 * h[..., None])
    C = CAB + np.stack([np.sin(psi) * sn, -np.sin(psi) * cs, np.cos(psi)], -1) * ee
    c, th = espinha(k, balanco, mole)
    r = raio(tw)
    fim = np.clip((LR - S_) / .20, 0, 1)
    r = r * np.sqrt(1 - (1 - fim) ** 2 + 1e-4)
    ach = 1 - .26 * tw * k * U_ ** .5
    c = fora(c, (r * .72 + .17) * np.clip(U_ * 4, 0, 1))
    N = np.c_[0 * th, np.cos(th), np.sin(th)]
    R = c[:, None] + (r[:, None] * sn)[..., None] * np.array((1.0, 0, 0)) - (r * ach)[:, None, None] * cs[None, :, None] * N[:, None]
    G = np.concatenate([C, R])
    # alisa a emenda capuz-rabo
    a, b = NH - 16, NH + 16
    for _ in range(30):
        G[a:b] = .5 * G[a:b] + .25 * (G[a - 1:b - 1] + G[a + 1:b + 1])
    n = normais(G)
    # dobras
    D = np.zeros(G.shape[:2])
    hh = np.concatenate([h[:, 0], np.ones(NR)])
    uu = np.concatenate([np.zeros(NH), U_])
    giro = tw * (1.25 * hh ** 2.2 + uu * math.tau * 1.55) + gira * uu
    q = PH[None] + giro[:, None]
    rr = np.concatenate([np.full(NH, .62), r])[:, None]
    am = np.concatenate([(np.linspace(0, 1, NH) ** 1.6), np.ones(NR)])[:, None]
    fim_ = np.concatenate([np.ones(NH), fim])[:, None]
    D += rr * am * fim_ * ((.10 + .26 * tw) * (onda(3 * q + .7) - .75) + (.05 + .07 * tw) * (onda(7 * q + 1.9 * np.sin(q) + 2) - .75) + .03 * (onda(13 * q + 2.3 * np.sin(2 * q)) - .75))
    # capuz: vincos leves puxando pro alto
    ca = np.clip(hh[:, None] * 5, 0, 1) * np.clip((1 - hh[:, None]) * 4, 0, 1)
    D += ca * .034 * (onda(9 * q + 1.6 * np.sin(2 * q + 1) + 3 * hh[:, None], .8) - .7)
    # testa: um lado passa por cima do outro
    lc = math.pi + .05 - .75 * hh - 1.0 * hh ** 3
    d = (PH[None] - lc[:, None]) % math.tau
    D += .13 * np.exp(-d / .85) * np.clip((1.02 - hh[:, None]) * 3.5, 0, 1)
    # barra dobrada
    v = np.arange(NH) / 5.5
    D[:NH] += (.050 * np.exp(-((v - .75) / .60) ** 2) - .016 * np.exp(-((v - 1.9) / .25) ** 2))[:, None]
    G = G + n * D[..., None]
    b0, n0 = G[0], n[0]
    sobe = G[3] - G[0]
    dentro = [b0 - n0 * x + sobe * y for x, y in ((.15, 1.0), (.14, .5), (.12, .12), (.075, -.06), (.03, -.05))]
    return np.concatenate([np.array(dentro), G])


def nuca(G, h=.13):
    """Ponto e normal do botão."""
    i = NB + int(h * NH)
    p = G[i, 0]
    n = np.cross(G[i, 4] - G[i, -4], G[i + 3, 0] - G[i - 3, 0])
    return p, n / np.linalg.norm(n)


def faces(nv, npp, fecha=True, tampa=True):
    a = np.arange(nv * npp).reshape(nv, npp)
    b = np.roll(a, -1, 1) if fecha else a[:, 1:]
    if not fecha:
        a = a[:, :-1]
    return np.stack([a[:-1], b[:-1], b[1:], a[1:]], -1).reshape(-1, 4)


# ------------------------------------------------------------ toalha aberta (como na foto)
AV, AU = 170, 61


def aberta(t=0.0, forca=1.0):
    """Duas folhas: a de trás (bico em cima, corpo e rabo) e o capuz da frente. Frente pra -y."""
    u = np.linspace(-1, 1, AU)
    z = np.linspace(1.70, -3.35, AV)

    def larg(z):
        cima = 1.22 * np.clip(1 - np.clip(z / 1.72, 0, 1) ** 1.25, 0, 1) ** .72
        q = sv(-z / 1.95)
        return np.where(z >= 0, cima, 1.22 * (1 - q) + .36 * q)
    w = larg(z)[:, None]
    q = np.clip((-z - 1.55) / 1.8, 0, 1)[:, None]
    vento = forca * (.05 * np.sin(2.1 * z[:, None] + 5 * t) + .12 * q * np.sin(4.2 * t + 1))
    cx = .50 * q ** 1.4 + .06 * q * np.sin(4 * t)
    tor = 1.9 * sv(q * 1.1)                       # o rabo dá uma torcida
    X = cx + u * w * np.cos(tor)
    Y = .10 + vento + u * w * np.sin(tor) * .75 + .34 * (1 - q) * (1 - u ** 2) * np.clip(.35 - z[:, None] * 1.5, 0, 1)
    Y = Y + .035 * np.cos(u * 9 + z[:, None] * 1.3) * (1 - u ** 4) + .05 * q * np.cos(u * 7)
    Y = Y + .05 * np.exp(-(u / .035) ** 2) * (1 - q)                 # costura do meio
    Z = np.repeat(z[:, None], AU, 1)
    T = np.stack([X + 0 * u, Y + 0 * u, Z], -1)
    zf = np.linspace(1.70, .0, 70)
    wf = larg(zf)[:, None]
    e = (1 - np.abs(u) ** 2.4)
    Xf = u * wf
    bar = np.clip((.13 - zf) / .04, 0, 1)[:, None]
    Yf = .08 - (.16 + .42 * (1 - zf[:, None] / 1.7) ** 1.5) * e * (wf / 1.22) ** .5 + .05 * np.sin(2.1 * zf[:, None] + 5 * t) * forca
    Yf = Yf + .025 * np.sin(u * 8 + zf[:, None] * 3) * e + .035 * np.exp(-(u / .035) ** 2) - .035 * bar
    F = np.stack([Xf, Yf, np.repeat(zf[:, None], AU, 1) - .10 * e * (1 - zf[:, None] / 1.7)], -1)
    return T, F


def grossa(P, e=.045):
    """Folha com espessura: casca fechada (frente e verso) numa grade periódica."""
    n = normais(P, False)
    u = np.linspace(-1, 1, P.shape[1])
    v = np.linspace(-1, 1, P.shape[0])
    perf = e * (1 + .9 * np.exp(-((np.abs(u) - .95) / .045) ** 2))
    q = perf[None] * np.sqrt(np.clip(1 - np.abs(v) ** 60, 0, 1))[:, None]
    A, B = P + n * q[..., None], P - n * q[..., None]
    return np.concatenate([A, B[:, ::-1]], 1)


# ------------------------------------------------------------ toalha enrolada
def rolo(R=.52, comp=2.3, voltas=3.6, m=170, nx=40):
    """Espiral com espessura, eixo x."""
    a = np.linspace(0, voltas * math.tau, m)
    passo = (R - .10) / voltas
    r = .10 + passo * a / math.tau
    x = np.linspace(-1, 1, nx)
    X = np.sign(x) * (1 - (1 - np.abs(x)) ** 1.35) * comp / 2
    fim = np.clip((a - a[-1] + .8) / .8, 0, 1) ** 1.5       # a ponta de fora afina e encosta
    r = r - passo * .55 * fim
    esp = passo * .43 * (1 - .75 * fim)
    def folha(d):
        rr = np.maximum(.02, r + d * esp)
        P = np.empty((m, nx, 3))
        P[..., 0] = X[None] * (1 + .012 * np.sin(a * 2.3))[:, None]
        borda = 1 - .10 * np.abs(x) ** 14
        P[..., 1] = (rr * np.cos(a))[:, None] * borda
        P[..., 2] = (rr * np.sin(a))[:, None] * borda
        return P
    P = np.concatenate([folha(1), folha(-1)[:, ::-1]], 1)
    P += .012 * np.sin(P[..., :1] * 7 + a[:, None, None] * 1.7)
    return P


# ------------------------------------------------------------ felpa
class Felpa:
    """Pelinhos sorteados numa grade; devolve raízes e pontas pra qualquer pose dela."""

    def __init__(s, forma, n, sem, comp=.050, fecha=True, i0=0):
        g = np.random.default_rng(sem)
        s.fecha = fecha
        nv, npp = forma
        s.i = g.uniform(i0, nv - 1.001, n)
        s.j = g.uniform(0, npp if fecha else npp - 1.001, n)
        s.t = g.normal(0, .55, (n, 3))
        s.c = comp * g.uniform(.45, 1.1, n)[:, None]
        s.sorte = g.random(n)

    def repeso(s, P):
        """Densidade igual por área: refaz o sorteio pela grade de referência."""
        g = np.random.default_rng(7)
        a = np.linalg.norm(np.cross(np.roll(P, -1, 1)[:-1] - P[:-1], P[1:] - P[:-1]), axis=-1)
        if not s.fecha:
            a = a[:, :-1]
        a[-1 if P.shape[0] == 170 and P.shape[1] == 80 else -4:] = 0        # barra lisa, sem felpa
        p = a.ravel() / a.sum()
        k = g.choice(len(p), len(s.i), p=p)
        s.i = k // a.shape[1] + g.random(len(k)) * .999
        s.j = k % a.shape[1] + g.random(len(k)) * .999
        return s

    def fios(s, P):
        n = normais(P, s.fecha)
        npp = P.shape[1]
        i, j = s.i.astype(int), s.j.astype(int)
        fi, fj = (s.i - i)[:, None], (s.j - j)[:, None]
        i1, j1 = np.minimum(i + 1, P.shape[0] - 1), (j + 1) % npp
        p = (P[i, j] * (1 - fj) + P[i, j1] * fj) * (1 - fi) + (P[i1, j] * (1 - fj) + P[i1, j1] * fj) * fi
        d = n[i, j] + s.t
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
        d = d + n[i, j] * .35
        return np.stack([p - n[i, j] * .008, p + d * s.c * .55, p + d * s.c + s.t * s.c * .25], 1)
