"""Chapéu de palha vazado estilo cowboy, trançado de verdade (fios em malha). Origem no centro da base da copa, z pra cima, frente pra -y."""
import math

import bpy
import numpy as np

A0, B0 = .465, .55                 # meia largura e meio comprimento do topo da copa
NTH = 360


def _lisa(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def tabela(aba=.52, enrola=2.05):
    """Superfície do chapéu numa grade: linha = do centro do topo até a borda da aba. Devolve pontos, comprimento e onde começa cada parte."""
    pk = np.array([(0, .80), (.25, .805), (.55, .815), (.80, .81), (.92, .775), (.985, .70), (1.02, .58), (1.09, .34), (1.16, .12), (1.20, .02)])
    u = np.linspace(0, 1, len(pk))
    uu = np.linspace(0, 1, 150)
    k, z = np.interp(uu, u, pk[:, 0]), np.interp(uu, u, pk[:, 1])
    for _ in range(12):
        k[1:-1], z[1:-1] = (k[:-2] + 2 * k[1:-1] + k[2:]) / 4, (z[:-2] + 2 * z[1:-1] + z[2:]) / 4
    th = np.arange(NTH + 1) * math.tau / NTH
    c, s = np.cos(th), np.sin(th)
    X, Y, Z = k[:, None] * A0 * c, k[:, None] * B0 * s, np.repeat(z[:, None], NTH + 1, 1)
    # vinco no meio e os dois beliscões da frente
    alto = _lisa(.30, .80, Z)
    fr = _lisa(.55, -.55, Y)
    X = X * (1 - .27 * alto * np.exp(-((Y + .47) / .24) ** 2))
    Z = Z - alto ** 2 * (.13 + .05 * fr) * np.exp(-(X / (.135 + .05 * (1 - fr))) ** 2) * _lisa(1.02, .75, k)[:, None] + .035 * alto * (1 - fr) * 0
    Z = Z + .05 * alto * _lisa(.1, -.5, Y) * _lisa(.08, .22, np.abs(X))
    # aba: sai na horizontal, os lados enrolam pra cima
    n = 70
    ba = np.stack((X[-1], Y[-1], Z[-1]), -1)
    nx, ny = c / A0, s / B0
    q = np.hypot(nx, ny)
    nx, ny = nx / q, ny / q
    lado = np.abs(c) ** 1.6
    ss = np.linspace(0, 1, n + 1)[1:]
    L = aba * (1 + .10 * np.abs(s) ** 2)
    P = [np.stack((X, Y, Z), -1)]
    p, r = ba.copy(), []
    for a in ss:
        fi = lado * (-.12 + enrola * a ** 1.35) - (1 - lado) * (.10 + .28 * a)
        fi = fi - .9 * max(0, .12 - a) / .12 * .5
        d = np.stack((nx * np.cos(fi), ny * np.cos(fi), np.sin(fi)), -1) * (L / n)[:, None]
        p = p + d
        r.append(p.copy())
    T = np.concatenate((P[0], np.stack(r)), 0)
    return T, len(P[0]) - 1


class Sup:
    def __init__(s):
        s.T, s.ib = tabela()
        du = np.gradient(s.T, axis=0)
        dv = np.empty_like(s.T)
        dv[:, 1:-1] = s.T[:, 2:] - s.T[:, :-2]
        dv[:, 0] = dv[:, -1] = s.T[:, 1] - s.T[:, -2]
        N = np.cross(dv, du)
        N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
        N[:3] = (0, 0, 1)
        if N[s.ib // 2, 0, 0] < 0 and N[s.ib // 3, 0, 2] < 0:
            N = -N
        s.N = N
        s.comp = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s.T, axis=0), axis=-1).mean(1))]
        s.cb, s.cf = s.comp[s.ib], s.comp[-1]     # comprimento na base da copa e na borda

    def em(s, l, th, off=0.0):
        """l = comprimento desde o centro do topo; th = ângulo. Devolve ponto e normal."""
        l, th, off = np.broadcast_arrays(np.asarray(l, float), np.asarray(th, float), np.asarray(off, float))
        i = np.interp(l, s.comp, np.arange(len(s.comp)))
        j = (th % math.tau) / math.tau * NTH
        i0, j0 = np.minimum(i.astype(int), len(s.comp) - 2), np.minimum(j.astype(int), NTH - 1)
        a, b = (i - i0)[..., None], (j - j0)[..., None]
        f = lambda M: (M[i0, j0] * (1 - a) + M[i0 + 1, j0] * a) * (1 - b) + (M[i0, j0 + 1] * (1 - a) + M[i0 + 1, j0 + 1] * a) * b
        n = f(s.N)
        n = n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9)
        return f(s.T) + n * off[..., None], n


class Fios:
    """Junta milhares de fios (tubos achatados) numa malha só, com cor por fio."""

    def __init__(s, sem=1):
        s.V, s.F, s.C, s.n, s.r = [], [], [], 0, np.random.default_rng(sem)

    def poe(s, P, N, larg, alt, fecha=False, lados=6, tom=None):
        """P, N: (fios, pontos, 3)."""
        P, N = np.asarray(P, float), np.asarray(N, float)
        if P.ndim == 2:
            P, N = P[None], N[None]
        m, n = P.shape[:2]
        if fecha:
            T = np.roll(P, -1, 1) - np.roll(P, 1, 1)
        else:
            T = np.gradient(P, axis=1)
        T /= np.linalg.norm(T, axis=-1, keepdims=True) + 1e-9
        B = np.cross(T, N)
        B /= np.linalg.norm(B, axis=-1, keepdims=True) + 1e-9
        N = np.cross(B, T)
        a = np.arange(lados) * math.tau / lados
        V = P[:, :, None] + B[:, :, None] * (np.cos(a) * larg)[:, None] + N[:, :, None] * (np.sin(a) * alt)[:, None]
        s.V.append(V.reshape(-1, 3))
        ii = np.arange(n if fecha else n - 1)
        I, J, K = np.meshgrid(np.arange(m), ii, np.arange(lados), indexing="ij")
        id_ = lambda i, j, k: s.n + (i * n + j % n) * lados + k % lados
        s.F.append(np.stack((id_(I, J, K), id_(I, J, K + 1), id_(I, J + 1, K + 1), id_(I, J + 1, K)), -1).reshape(-1, 4))
        t = s.r.normal(0, 1, (m, 1)) * .55 + np.interp(np.arange(n), np.linspace(0, n, max(4, n // 7)), s.r.normal(0, 1, max(4, n // 7)))[None] * .6
        if tom is not None:
            t = t + tom
        s.C.append(np.repeat(t.reshape(-1), lados))
        s.n += m * n * lados

    def malha(s, nome, m, base, esc):
        V, F, t = np.concatenate(s.V), np.concatenate(s.F), np.concatenate(s.C)
        me = bpy.data.meshes.new(nome)
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.astype("f4").ravel())
        me.loops.add(F.size)
        me.loops.foreach_set("vertex_index", F.astype("i4").ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype="i4"))
        me.update()
        u = np.clip(.5 + .22 * t, 0, 1)[:, None]
        C = np.array(esc) * (1 - u) + np.array(base) * u
        me.color_attributes.new("cor", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[C, np.ones(len(C))].astype("f4").ravel())
        me.shade_smooth()
        me.materials.append(m)
        o = bpy.data.objects.new(nome, me)
        bpy.context.collection.objects.link(o)
        return o


def corda(S, l, raio, fio, voltas, off=0.0, n=2, fase=0.0):
    """Cordinha torcida dando a volta no chapéu na altura l."""
    k = max(300, voltas * 7)
    th = np.arange(k) * math.tau / k
    P, N = [], []
    for i in range(n):
        a = voltas * th + math.tau * i / n + fase
        p, no = S.em(l + raio * np.cos(a), th, off + raio * np.sin(a))
        P.append(p), N.append(no)
    return np.stack(P), np.stack(N)


CLARO, ESCURO = (.43, .200, .074), (.175, .070, .022)


def chapeu(mats, pai, claro=CLARO, escuro=ESCURO):
    """mats: palha (cor por vértice), miolo, cordao. Devolve lista de peças."""
    S = Sup()
    f = Fios(3)
    # topo fechado: voltas de crochê encostadas
    lado0 = S.cb - .60                                  # onde começa a parte vazada
    ls = np.arange(.03, lado0, .034)
    for i, l in enumerate(ls):
        raio = float(np.linalg.norm(S.em(l, np.linspace(0, 6.2, 60))[0][:, :2], axis=1).mean())
        P, N = corda(S, l, .013, .012, max(6, int(raio * math.tau / .062)), 0, 2, i * .9)
        f.poe(P, N, .0135, .012, True)
    # faixas vazadas: cruzinhas entre voltas fechadas
    nb = 5
    passo = .60 / nb
    M = 36
    for b in range(nb):
        l0 = lado0 + passo * b
        P, N = corda(S, l0, .013, .012, 58, 0, 2, b)
        f.poe(P, N, .015, .013, True)
        t = np.arange(M * 16) / 16
        for v in (0, 1):
            tri = np.abs(((t + .5 * v) % 1) * 2 - 1)
            tri = tri * tri * (3 - 2 * tri)
            for g in (-1, 1):                            # fio duplo
                l = l0 + .012 + (passo - .024) * tri
                th = (t + .5 * (b % 2) + g * .085) * math.tau / M
                p, n = S.em(l, th, .012 * np.sin(math.tau * (t + .25 * v)) * (1 if v else -1) + .004 * g)
                f.poe(p, n, .0092, .0085, True)
    for d in (0.0, .030):
        P, N = corda(S, S.cb + d, .013, .012, 58, 0, 2, d * 90)
        f.poe(P, N, .015, .013, True)
    # aba: trança em diagonal, fio duplo, um por cima do outro
    n, giro, L = 58, .78, S.cf - S.cb - .045
    q = np.linspace(0, 1, 44)
    for fam in (1, -1):
        P, N = [], []
        for i in range(n):
            for g in (-1, 1):
                th = math.tau * (i + g * .17) / n + fam * giro * q
                outro = (math.tau * i / n + fam * 2 * giro * q) * n / math.tau
                h = .0125 * np.cos(math.pi * outro) * (-1) ** i * fam
                p, no = S.em(S.cb + .04 + (L - .02) * q, th, h)
                P.append(p), N.append(no)
        f.poe(np.stack(P), np.stack(N), .0108, .0075)
    for d, r in ((.030, .013), (.012, .016)):
        P, N = corda(S, S.cf - d, r, .012, 120, 0, 2, d * 50)
        f.poe(P, N, .015, .014, True)
    # fiapos na beirada, como na foto
    r = np.random.default_rng(8)
    for _ in range(70):
        th, c = r.uniform(0, math.tau), r.uniform(.025, .06)
        k = np.linspace(0, 1, 6)
        p, no = S.em(np.full(6, S.cf - .012), th + r.uniform(-.05, .05) * k, 0)
        d = S.em(S.cf, th)[0] - S.em(S.cf - .05, th)[0]
        d = d / np.linalg.norm(d)
        p = p + d * (c * k)[:, None] + no * (r.uniform(-.03, .03) * k ** 2)[:, None]
        f.poe(p, no, .006, .005)
    pal = f.malha("palha", mats["palha"], claro, escuro)
    pal.parent = pai
    # forro fino só no topo fechado, pra não vazar luz entre as voltas
    k, th = np.linspace(.0, lado0 - .01, 40), np.linspace(0, math.tau, 121)[:-1]
    P, _ = S.em(k[:, None], th[None], -.012)
    nn = len(th)
    V = P.reshape(-1, 3)
    F = [(i * nn + j, i * nn + (j + 1) % nn, (i + 1) * nn + (j + 1) % nn, (i + 1) * nn + j) for i in range(len(k) - 1) for j in range(nn)]
    me = bpy.data.meshes.new("miolo")
    me.from_pydata(V.tolist(), [], F)
    me.shade_smooth()
    me.materials.append(mats["miolo"])
    o = bpy.data.objects.new("miolo", me)
    bpy.context.collection.objects.link(o)
    o.parent = pai
    # cordão duplo em volta da copa
    g = Fios(5)
    for d, of in ((-.055, .034), (-.098, .032)):
        P, N = corda(S, S.cb + d, .012, .012, 95, of, 3)
        g.poe(P, N, .013, .012, True)
    co = g.malha("cordao", mats["cordao"], (.30, .135, .018), (.17, .070, .008))
    co.parent = pai
    return [pal, o, co]


class Jugular:
    """Cordão que desce dos dois lados e se junta numa conta com franja. Muda de forma por quadro (nome começa com agua)."""

    def __init__(s, mats, pai):
        s.th = np.linspace(0, 1, 26)
        s.fr = np.random.default_rng(2).normal(0, 1, (26, 2))
        n, k = 26, 3
        s.lados = 6
        g = Fios(6)
        s.nl = (2, 3, n * 3)
        P, N = s.pontos(0, 0)
        g.poe(P, N, .0115, .0115)
        s.nc = g.n
        P, N = s.franja(0, 0)
        g.poe(P, N, .006, .006)
        s.o = g.malha("agua_jugular", mats["cordao"], (.30, .135, .018), (.17, .070, .008))
        s.o.parent = pai
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=.052)
        s.conta = bpy.context.object
        s.conta.name = "agua_conta"
        s.conta.data.shade_smooth()
        s.conta.data.materials.append(mats["conta"])
        s.conta.parent = pai
        s.poe()

    @staticmethod
    def fim(sx, sy):
        return np.array((.55 * sx, -.47 + .55 * sy, -.64 + .10 * (abs(sx) + abs(sy))))

    def pontos(s, sx, sy):
        u = np.linspace(0, 1, 78)
        P, f = [], s.fim(sx, sy)
        for l in (-1, 1):
            a = np.array((l * .575, -.10, .05))
            m = np.array((l * .60 + .16 * sx, -.42 + .16 * sy, -.30))
            c = a * (1 - u[:, None]) ** 2 + m * 2 * (u * (1 - u))[:, None] + f * u[:, None] ** 2
            T = np.gradient(c, axis=0)
            T /= np.linalg.norm(T, axis=1, keepdims=True)
            n1 = np.cross(T, (0, 1, 0))
            n1 /= np.linalg.norm(n1, axis=1, keepdims=True)
            n2 = np.cross(T, n1)
            for k in range(3):
                an = u * 95 + k * math.tau / 3
                P.append((c + (n1 * np.cos(an)[:, None] + n2 * np.sin(an)[:, None]) * .011, n1))
        return np.stack([p for p, _ in P]), np.stack([n for _, n in P])

    def franja(s, sx, sy):
        f = s.fim(sx, sy)
        u = np.linspace(0, 1, 8)
        P = [f + np.stack((.034 * a * u ** .6 + .10 * sx * u, .034 * b * u ** .6 + .10 * sy * u, -.03 - .16 * u + .01 * a * u), -1) for a, b in s.fr]
        P = np.stack(P)
        return P, np.broadcast_to((0, -1, 0), P.shape)

    def poe(s, sx=0.0, sy=0.0):
        """sx, sy = pra onde o cordão balança."""
        g = Fios(6)
        g.poe(*s.pontos(sx, sy), .0115, .0115)
        g.poe(*s.franja(sx, sy), .006, .006)
        s.o.data.vertices.foreach_set("co", np.concatenate(g.V).astype("f4").ravel())
        s.o.data.update()
        s.conta.location = s.fim(sx, sy)
