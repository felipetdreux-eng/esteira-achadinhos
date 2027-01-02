"""Cabelo que vai da cara pra trás: cada fio anda por fórmula em volta do eixo das orelhas.
phi = graus a partir do alto (+ testa, - nuca). `cortina` cai no rosto, `preso` passa por baixo da tiara em gomos; `vira` leva de um pro outro por cima da cabeça."""
import math

import numpy as np

import tiara as T

GR = math.radians
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
nrm = T.nrm
K = 64


class Fios:
    def __init__(s, n, sem, cab, eix, tipo, fora, ombro):
        g = np.random.default_rng(sem)
        s.n, s.cab, s.eix, s.fora, s.ombro = n, np.asarray(cab, float), np.asarray(eix, float), fora, ombro
        if tipo == "frente":
            s.th = np.degrees(np.arcsin(g.uniform(-.90, .90, n)))
            s.p0 = 62.5 - 57 * g.random(n) ** 1.15 + g.normal(0, 1.7, n) + 1.5 * np.cos(GR(3) * s.th)
            comp = g.uniform(3.0, 3.35, n)
        else:
            a = g.random(n) < .42                              # lados, perto da orelha
            s.th = np.where(a, g.choice((-1, 1), n) * g.uniform(62, 88, n), np.degrees(np.arcsin(g.uniform(-.97, .97, n))))
            s.p0 = np.where(a, 62 - 110 * g.random(n), 9 - 80 * g.random(n))
            comp = np.where(np.abs(s.th) > 62, g.uniform(3.0, 3.6, n), g.uniform(3.2, 3.8, n))
        s.v, s.v2, s.v3 = g.random(n), g.random(n), g.random(n)
        # comprimento ao longo do fio: mais pontos perto da raiz
        j = np.linspace(0, 1, K)
        s.j = j
        s.s = comp[:, None] * (.55 * j + .45 * j ** 2)[None]
        s.c = np.cos(GR(1) * s.th)
        s.ro = R_ = 1.15 * np.maximum(s.c, .30)
        s.mec = ((s.th + 92) / 184 * 46).astype(int) + 46 * (s.v2 > .5)
        f = g.uniform(0, 6.3, (92, 4))
        s.f = f[s.mec]
        s.fa = g.uniform(0, 6.3, (n, 2))
        s.fm = f[((s.th + 92) / 184 * 90).astype(int)]
        s.solta = g.random(n) < .035                           # fio rebelde
        s.r = g.uniform(.0058, .0098, n)[:, None] * (1 - .7 * j[None] ** 6) * (.30 + .70 * sm(j / .07))[None]
        s.sg = np.sign(s.th)

    def _d(s, th, phi):
        t, p = GR(1) * th, GR(1) * phi
        return np.stack([np.sin(t) * np.ones_like(p), -np.cos(t) * np.sin(p), np.cos(t) * np.cos(p)], -1)

    # ------------------------------------------------ preso
    def preso(s, phb, mess=0.0, gomo=1.0, balanca=0.0, pulso=0.0):
        """phb: onde a tiara está. mess: bagunça do que ela ainda não passou."""
        phe = -80 + 62 * sm((np.abs(s.th) - 42) / 38)
        phe = np.minimum(phe, s.p0 - 4)
        se = GR(1) * (s.p0 - phe) * s.ro
        phi = s.p0[:, None] - np.degrees(np.minimum(s.s, se[:, None]) / s.ro[:, None])
        on = T.onda(s.th)[:, None]
        lado = np.abs(s.th)[:, None] > T.BORDA
        x = phi - (phb - np.degrees(T.ALT / T.R0) * on)          # graus na frente (+) ou atrás (-) da fita
        c = ((s.th + T.BORDA) / T.LARG) % 1
        meio = np.where(lado[:, 0], 0, (.5 - c) * T.LARG)
        perto = np.where(x > 0, np.exp(-(x / 13) ** 2), np.exp(-(x / 7) ** 2))
        th = s.th[:, None] + meio[:, None] * .46 * perto * gomo * .86
        nasce = sm((s.p0[:, None] - phi) / 14)                   # sai rente da raiz
        cheio = .40 + .60 * np.sqrt(s.v)[:, None]
        cresta = np.where(lado, .35, np.cos(math.pi * np.clip(np.abs(c - .5) * (1 - .46 * 1), 0, .5))[:, None] * (.25 + .75 * on))
        fr = (1 - np.exp(-np.maximum(x, 0) / 3.2)) * np.exp(-np.maximum(x, 0) / 19) * 1.45
        frente = .030 + .112 * (1 + pulso) * gomo * cresta * fr
        tr = 1 - np.exp(np.minimum(x, 0) / 7)
        tras = .030 + .130 * tr * (1 + .5 * pulso) + .035 * on * np.exp(np.minimum(x, 0) / 9) * tr
        tras = tras + .017 * tr * np.sin(s.fm[:, 2:3] * 3 + phi * .03)     # mechas no alto, senão brilha liso igual careca
        off = np.where(x > 0, frente, tras)
        if mess > 0:
            m = mess * sm((-x - 1.5) / 7)
            sobe = sm((s.p0[:, None] - phi) / 55)            # sobe devagar da raiz, senão vira argolinha
            th = th + m * (4.0 * np.sin(phi * .045 + s.fm[:, :1]) + 3.0 * np.sin(phi * .035 + s.f[:, 1:2]))
            off = off + sobe * m * (.055 * (1 + np.sin(phi * .05 + s.fm[:, 2:3])) + .07 * (1 + np.sin(phi * .04 + s.f[:, 2:3])) * s.v2[:, None])
            off = off + sobe * m * s.solta[:, None] * .12 * np.sin(np.clip((s.p0[:, None] - phi) / 70, 0, 1) * math.pi)
        off = .012 + (off * cheio) * nasce
        p = s._d(th, phi) * (s.eix + off[..., None])
        # queda livre
        e = np.maximum(0, s.s - se[:, None])[..., None]
        f = GR(1) * phe
        tg = np.stack([0 * f, np.cos(f), np.sin(f)], -1)[:, None]
        la = np.abs(s.th) > 58
        D = np.stack([s.sg * np.where(la, .07 + .05 * s.v2, .02), np.where(la, -.16 - .34 * s.v3, .03), -np.ones(s.n)], -1)[:, None]
        q = .30 * (1 - np.exp(-e / .30))
        p = p + tg * q + D * (e - q)
        am = .085 * sm(e[..., 0] / 1.3)
        z = p[..., 2]
        p[..., 0] += am * np.sin(z * 3.6 + s.f[:, :1]) + balanca * sm(e[..., 0] / 2)
        p[..., 1] += am * .7 * np.sin(z * 3.6 + s.f[:, 1:2])
        return s.corpo(p + s.cab, 0)

    def corpo(s, p, m):
        n = p.shape
        # nos ombros o fio só anda pra frente ou pra trás, nunca pro lado
        oc, oe = s.ombro
        k = 1 - ((p[..., 0] - oc[0]) / oe[0]) ** 2 - (np.maximum(p[..., 2] - oc[2], 0) / oe[2]) ** 2
        y = oe[1] * np.sqrt(np.clip(k, 0, 1)) + .03 + .13 * s.v[:, None]
        y = y * sm((2.25 - p[..., 2]) / .35)
        d = p[..., 1] - oc[1]
        fr = (s.sg * s.sg * (np.abs(s.th) > 58) * (s.v3 > .25))[:, None] > 0
        p[..., 1] = np.where(y > 1e-4, oc[1] + np.where(fr, np.minimum(d, -y), np.maximum(d, y)), p[..., 1])
        return p

    # ------------------------------------------------ na cara
    def cortina(s, sopro=0.0, x0=0.0, t=0.0, larg=.46, balanca=0.0):
        """Cai por cima do rosto; `sopro` (rad) levanta o meio."""
        phe = 66 + 7 * s.v
        phe = np.maximum(phe, s.p0 + 3)
        se = GR(1) * (phe - s.p0) * s.ro
        phi = s.p0[:, None] + np.degrees(np.minimum(s.s, se[:, None]) / s.ro[:, None])
        nasce = sm((phi - s.p0[:, None]) / 12)
        off = .012 + nasce * (.05 + .15 * s.v[:, None]) + nasce * .014 * np.sin(phi * .09 + s.fm[:, :1])
        th = s.th[:, None] * (1 - .05 * nasce)
        p = s._d(th, phi) * (s.eix + off[..., None])
        e = np.maximum(0, s.s * (.84 + .10 * np.sin(s.fm[:, :1] * 3)) - se[:, None])
        f = GR(1) * phe
        q = .34 * (1 - np.exp(-e / .34))
        x = p[:, -1, 0]
        w = np.exp(-np.abs((x - x0) / larg) ** 4) * (.72 + .28 * s.v2)
        b = sopro * w
        b = b + (sopro > .05) * .10 * np.sin(t * 31 + s.f[:, 0]) * w
        e = e * (1 - .30 * np.clip(b / 2, 0, 1) ** 2)[:, None]            # enrola um pouco no ar
        # direção muda com a distância: a ponta sobe mais
        g = np.linspace(0, 1, 9)
        y, z = np.zeros_like(e), np.zeros_like(e)
        for a, c in zip(g[:-1], g[1:]):
            m = (a + c) / 2
            an = b[:, None] * sm((e * m) / .50 + .12)
            y += np.sin(an) * e * (c - a)
            z += np.cos(an) * e * (c - a)
        k = (1 - np.clip(b, 0, 1))[:, None]
        p[..., 1] += -np.cos(f)[:, None] * q - y + .02 * e * k
        p[..., 2] += -np.sin(f)[:, None] * q - (z - q)
        am = .060 * sm(e / 1.1)
        p[..., 0] += (x[:, None] - x0) * .32 * sm(e / 1.4) * np.clip(b, 0, 1)[:, None]
        p[..., 0] += am * np.sin(p[..., 2] * 3.4 + s.f[:, :1]) + s.sg[:, None] * .05 * e + balanca * sm(e / 1.6)
        p[..., 1] += am * .6 * np.sin(p[..., 2] * 3.4 + s.f[:, 1:2])
        return p + s.cab

    # ------------------------------------------------ de um pro outro
    def vira(s, A, B, u, atraso=.55, incha=.22):
        """A cortina, B preso. A raiz vai antes, a ponta chicoteia depois, sempre por cima da cabeça."""
        def cil(P, frente):
            y, z = P[..., 1] - s.cab[1], P[..., 2] - s.cab[2]
            a = np.arctan2(-y, z)
            a = np.where(a < -math.pi / 2, a + math.tau, a) if frente else np.where(a > 1.9, a - math.tau, a)
            return P[..., 0], a, np.hypot(y, z)
        xa, aa, ra = cil(A, True)
        xb, ab, rb = cil(B, False)
        v = np.clip(u * (1 + atraso + .24) - atraso * s.j[None] - .24 * s.v3[:, None], 0, 1)
        v = sm(v)
        a = aa * (1 - v) + ab * v
        r = (ra * (1 - v) + rb * v) * (1 - .25 * np.sin(math.pi * v) * s.j[None]) + incha * np.sin(math.pi * v) * sm(s.j * 2)[None]
        x = (xa * (1 - v) + xb * v) * (1 - .22 * np.sin(math.pi * v) * s.j[None])
        P = np.stack([x, s.cab[1] - r * np.sin(a), s.cab[2] + r * np.cos(a)], -1)
        m = (v > 0) & (v < 1)
        q = P[m]
        P[m] = s.fora(q, np.broadcast_to((.03 + .12 * s.v)[:, None], m.shape)[m], s.cab, s.eix)
        return P
