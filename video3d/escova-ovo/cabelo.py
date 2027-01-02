"""Cabelão de costas com nós de verdade. Cada fio do nó dá voltas numa bola (ninho); `k` do nó vai a 0 e ele se desfaz.
`poe(nos, passou, ...)`: nos = [(z, força, dx)], passou = [(x, z até onde a escova já alisou)]."""
import math

import numpy as np

K = 112
NOS = [(-.04, 2.72, .36), (.66, 2.02, .27), (-.72, 1.92, .25)]        # x, altura, raio


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


class Cabelao:
    def __init__(s, S, catmull, m, n=17000):
        g = np.random.default_rng(8)
        s.S, s.n = S, n
        s.j = np.linspace(0, 1, K)
        L = s.L = s.penteado(S, g, n)
        s.ramp = sm((s.j - .20) / .35)[None]
        # bagunça: mechas que fogem do prumo e se cruzam (lisas, sem frizar)
        x0 = L[:, K // 2, 0]
        mec = np.clip(((x0 + 1.5) / 3 * 34).astype(int), 0, 33) + 34 * g.integers(0, 3, n)
        s.ma, s.mf, s.mc = g.normal(0, .085, 102)[mec][:, None], g.uniform(0, 6.3, 102)[mec][:, None], g.normal(0, .15, 102)[mec][:, None]
        s.fa, s.ff = g.normal(0, .030, (n, 1)), g.uniform(0, 6.3, (n, 1))
        s.mw = g.uniform(5, 8.5, 102)[mec][:, None]
        # rebeldes: arcos que saem pros lados
        s.reb = np.where(g.random(n) < .030)[0]
        r = len(s.reb)
        s.r0, s.rl = g.uniform(.28, .80, (r, 1)), g.uniform(.22, .55, (r, 1))
        sx = np.sign(L[s.reb, K // 2, 0] + g.normal(0, .5, r))
        s.rd = np.stack([sx * g.uniform(.5, 1, r), -g.uniform(.2, 1, r), g.uniform(-.2, .7, r)], -1)[:, None]
        s.rf = g.uniform(0, 6.3, (r, 1))
        # superfície de trás (menor y) numa grade x, z
        s.gz = np.linspace(.2, 4.7, 46)
        s.gx = np.linspace(-1.2, 1.2, 13)
        P = L.reshape(-1, 3)
        P = P[P[:, 1] < .1]
        s.sup = np.zeros((13, 46))
        ix, iz = np.round((P[:, 0] + 1.2) / .2).astype(int), np.round((P[:, 2] - .2) / .1).astype(int)
        for a in range(13):
            for b in range(46):
                q = P[(ix == a) & (iz == b), 1]
                s.sup[a, b] = np.percentile(q, 4) if len(q) > 20 else np.nan
            v = s.sup[a]
            ok = ~np.isnan(v)
            s.sup[a] = np.convolve(np.pad(np.interp(s.gz, s.gz[ok], v[ok]), 3, "edge"), np.ones(7) / 7, "valid")
        # fios de cada nó
        s.nos = []
        for x, z, R in NOS:
            i = np.abs(L[..., 2] - z).argmin(1)
            p = L[np.arange(n), i]
            perto = (np.abs(p[:, 0] - x) < R * 1.55) & (p[:, 1] < s.y(x, z) + .30) & (np.abs(p[:, 2] - z) < .1)
            I = np.where(perto & (g.random(n) < .85))[0]
            k = len(I)
            e1 = S.nrm(g.normal(0, 1, (k, 3)))
            e2 = S.nrm(np.cross(e1, g.normal(0, 1, (k, 3))))
            fora = g.random(k) < .10
            s.nos.append(dict(x=x, R=R, I=I, e1=e1, e2=e2, r=R * (.45 + .55 * g.random((k, 1)) ** .5) * np.where(fora, 1.35, 1)[:, None], f=g.uniform(0, 6.3, (k, 1)),
                              v=g.uniform(1.3, 2.8, (k, 1)) * g.choice((-1, 1), (k, 1)), c=g.normal(0, .16, (k, 3)) * R, w=g.uniform(.10, .15, (k, 1)), z=g.uniform(0, .15, (k, 1))))
        r = np.repeat(g.uniform(.0052, .0090, n)[:, None], K, 1) * (1 - .75 * s.j[None] ** 5)
        r[s.reb] *= .75
        s.o = S.fios("agua_cabelao", L, r, m)

    @staticmethod
    def penteado(S, g, n):
        """Da coroa o fio segue a curva da cabeça até a altura da orelha e dali cai reto nas costas."""
        C0 = np.array(S.COROA)
        t1 = S.nrm(np.cross(C0, (1, 0, 0)))
        t2 = np.cross(C0, t1)
        th0 = np.arccos(1 - g.random(n) ** .85 * (1 - math.cos(math.radians(92))))
        ph = g.uniform(0, math.tau, n)
        lado = np.cos(ph)[:, None] * t1 + np.sin(ph)[:, None] * t2
        f = g.random(n)
        mec = np.floor(ph / math.tau * 52).astype(int)
        gomo = g.uniform(-.018, .022, 60)[mec]
        solta = 3.50

        def pt(th, of):
            d = np.cos(th)[:, None] * C0 + np.sin(th)[:, None] * lado
            return S.CAB + d * (S.EIXOS + of[:, None])
        of1 = .035 + .125 * f + gomo
        # ângulo em que passa da orelha
        tr = th0.copy()
        for _ in range(140):
            tr = np.where(pt(tr, of1)[:, 2] > solta, tr + .02, tr)
        prel = pt(tr, of1)
        arco = np.maximum(tr - th0, 0) * 1.14
        fim = .42 + g.normal(0, .05, n) + .10 * g.random(60)[mec] + .10 * np.abs(prel[:, 0])
        comp = arco + prel[:, 2] - fim
        L = np.empty((n, K, 3))
        for i, u in enumerate(np.linspace(0, 1, K)):
            e = comp * u
            no = e < arco
            th = np.minimum(th0 + e / 1.14, tr)
            a = pt(th, .01 + (of1 - .01) * np.clip(e / .35, 0, 1))
            q = prel - np.array((0, 0, 1.0)) * (e - arco)[:, None]
            L[:, i] = np.where(no[:, None], a, q)
        x, y, z = L[..., 0].copy(), L[..., 1].copy(), L[..., 2]
        f, by = f[:, None], sm((3.50 - z) / 1.35)
        h = sm((3.3 - z) / 1.1)
        yl = -np.sqrt(np.clip(1 - (x / 1.5) ** 2, .05, 1)) * ((1.14 + .13 * f) * (1 - h) + (.88 + .32 * f) * h)
        L[..., 1] = y * (1 - by) + yl * by
        L[..., 0] = x * (1 + .05 * sm((2.6 - z) / 1.5))
        for _ in range(30):                                           # sem vinco onde solta da cabeça
            L[:, 1:-1] = .5 * L[:, 1:-1] + .25 * (L[:, 2:] + L[:, :-2])
        # pontinhas se juntam em mechas
        j = np.linspace(0, 1, K)[None]
        m2 = (mec * 3 + (f[:, 0] * 3).astype(int))
        c = np.bincount(m2, minlength=180)
        w = (np.clip((j - .55) / .45, 0, 1) ** 1.5 * .35)[..., None]
        cen = np.stack([[np.bincount(m2, L[:, i, k], 180) / np.maximum(c, 1) for k in range(2)] for i in range(K)])
        L[..., :2] = L[..., :2] * (1 - w) + cen.transpose(2, 0, 1)[m2] * w
        L += np.cumsum(g.normal(0, .0016, L.shape), 1)
        return L

    def y(s, x, z):
        a = np.clip((np.asarray(x, float) + 1.2) / .2, 0, 11.999)
        b = np.clip((np.asarray(z, float) - .2) / .1, 0, 44.999)
        i, j = a.astype(int), b.astype(int)
        a, b = a - i, b - j
        return (s.sup[i, j] * (1 - a) + s.sup[i + 1, j] * a) * (1 - b) + (s.sup[i, j + 1] * (1 - a) + s.sup[i + 1, j + 1] * a) * b

    def poe(s, t, nos, passou=(), baguncado=1.0, balanco=0.0, trilho=None, puxa=0.0):
        p = s.L.copy()
        X, Z = s.L[..., 0], s.L[..., 2]
        m = np.full(X.shape, float(baguncado))
        fr = sm((.35 - s.L[..., 1]) / .5)
        m2 = m.copy()
        for x, z in passou:
            m2 *= 1 - sm((Z - z + 1.0) / .35) * sm((.72 - np.abs(X - x)) / .15) * fr      # debaixo da escova nada espeta a casca
            m *= 1 - sm((Z - z) / .60 + .4) * sm((.66 - np.abs(X - x)) / .20) * fr
        d = s.j[None]
        r = s.ramp * m
        p[..., 0] += r * (s.ma * np.sin(s.mw * 2 * d + s.mf) + s.mc * (d - .3) + s.fa * np.sin(17 * d + s.ff))
        p[..., 1] -= s.ramp * np.minimum(m, m2) * fr * (.05 + np.abs(s.ma) * (1 + np.cos(s.mw * 2 * d + s.mf)) * .8)
        I = s.reb
        u = np.clip((d - s.r0) / (1 - s.r0), 0, 1)
        k = np.minimum(m, m2)[I] * sm(u * 3)
        p[I] += (s.rd * (s.rl * (u * 2.2 - 1.5 * u * u) * k)[..., None])
        p[I, :, 0] += .03 * np.sin(t * 7 + s.rf) * u * k
        for no, (z, f, dx) in zip(s.nos, nos):
            if f <= .01:
                continue
            I, R = no["I"], no["R"]
            P = p[I]
            i = np.abs(s.L[I][..., 2] - z).argmin(1)
            f_ = np.clip(f * 1.15 - no["z"], 0, 1)                    # uns fios soltam antes
            dd = d - s.j[i][:, None]
            ss = s.j[i][:, None] + dd * (1 - .90 * f_ * np.exp(-(dd / .17) ** 2))
            q = np.clip(ss, 0, 1) * (K - 1)
            a = np.minimum(q.astype(int), K - 2)
            w = (q - a)[..., None]
            lin = np.arange(len(I))[:, None]
            P = P[lin, a] * (1 - w) + P[lin, a + 1] * w
            c = np.array((no["x"] + dx, float(s.y(no["x"], z)) - .30 * R, z)) + no["c"]
            junta = (np.exp(-(dd / .26) ** 2) * .88 * f_)[..., None]   # afunila pro nó
            alvo = P.copy()
            alvo[..., 0], alvo[..., 1] = c[:, None, 0], c[:, None, 1]
            P = P * (1 - junta) + alvo * junta
            b = (sm(1.5 - np.abs(dd) / no["w"]) * f_)[..., None]
            th = no["f"] + math.tau * no["v"] * dd / no["w"] * .5
            bola = (np.cos(th)[..., None] * no["e1"][:, None] + np.sin(th)[..., None] * no["e2"][:, None]) * no["r"][:, None] * (1.05, .72, .92)
            bola = bola * (.55 + .45 * f_[..., None])
            P = P * (1 - b) + (c[:, None] + bola) * b
            p[I] = P
        if trilho:                                                    # os dentes deixam risquinhos por onde passaram
            x, z, k = trilho
            w = k * sm((Z - z + .5) / .15) * np.exp(-np.clip(Z - z, 0, 9) / .55) * sm((.52 - np.abs(X - x)) / .12) * fr
            pas = .085
            p[..., 0] -= w * .75 * pas / math.tau * np.sin((p[..., 0] - x) * math.tau / pas)
        if puxa:
            p[..., 1] -= puxa * s.ramp * fr * .5
        if balanco:
            p[..., 0] += balanco * np.clip((3.3 - Z) / 2.5, 0, 1.2) ** 1.5
        s.S.poe_fios(s.o, p)
        s.o.hide_render = False
