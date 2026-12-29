"""A luva de forno: malha do .npz mais punho xadrez, viés e alça, com dobra de verdade (dedão e concha)."""
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

AQUI = Path(__file__).resolve().parent


def ss(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def gira(P, o, eixo, ang):
    """Rodrigues com ângulo por ponto."""
    e = np.array(eixo, float) / np.linalg.norm(eixo)
    V = P - o
    c, s = np.cos(ang)[:, None], np.sin(ang)[:, None]
    return o + V * c + np.cross(e, V) * s + e * (V @ e)[:, None] * (1 - c)


def _punho():
    """Punho de tecido: parede de fora, de dentro, viés na borda e alça. Devolve listas por peça."""
    n, nz = 144, 26
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)

    def anel(v, fora=0.0):
        w, h = .695 + .095 * v ** 1.3 + fora, .290 + .140 * v ** .9 + fora      # largura e espessura crescem até a boca
        e = .62 + .26 * v                                                     # cantos: de almofada a oval
        x, y = w * np.sign(ca) * np.abs(ca) ** e, h * np.sign(sa) * np.abs(sa) ** e
        zb = -.66 - .16 * (x + .75) / 1.5
        z = .07 + (zb - .07) * v
        on = .012 * np.sin(a * 9 + 2 * v) * math.sin(math.pi * min(1, v * 1.1)) + .010 * np.sin(a * 5 + 1) * v
        return np.c_[x * (1 + on), y * (1 + on * 1.6), z]
    vs = np.linspace(0, 1, nz)
    fora, dentro = np.array([anel(v) for v in vs]), np.array([anel(v, -.045) for v in vs])
    m = fora[nz // 2]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[m, m[:1]], axis=0), axis=1))]
    per = round(L[-1] / .165)
    j = np.arange(n + 1) % n
    Vf, uv = fora[:, j].reshape(-1, 3), np.array([(per * L[k] / L[-1], -fora[i, k % n, 2] / (L[-1] / per)) for i in range(nz) for k in range(n + 1)])
    Ff = [(i * (n + 1) + k, (i + 1) * (n + 1) + k, (i + 1) * (n + 1) + k + 1, i * (n + 1) + k + 1) for i in range(nz - 1) for k in range(n)]
    Vd = dentro.reshape(-1, 3)
    Fd = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(nz - 1) for k in range(n)]
    bo = (fora[-1] + dentro[-1]) / 2
    V, F = [], []
    for k in range(n):
        d = bo[(k + 1) % n] - bo[k - 1]
        d /= np.linalg.norm(d)
        e1 = np.cross(d, (0, 0, 1.0))
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(d, e1)
        V += [bo[k] + e1 * .044 * math.cos(q) + e2 * .062 * math.sin(q) for q in np.linspace(0, 2 * np.pi, 10, endpoint=False)]
    F = [(k * 10 + q, k * 10 + (q + 1) % 10, ((k + 1) % n) * 10 + (q + 1) % 10, ((k + 1) % n) * 10 + q) for k in range(n) for q in range(10)]
    # alça: fita em U saindo da borda de trás
    k0 = n // 4
    b = bo[k0]
    A, FA = [], []
    N = 30
    for i in range(N + 1):
        t = i / N
        an = math.pi * t
        p = np.array([b[0] - .085 * math.cos(an) * (1 + .5 * math.sin(an)), b[1] - .01, b[2] + .10 - .42 * math.sin(an) ** .75])
        tg = np.array([math.sin(an) + 1e-3, 0, -math.cos(an)])
        nn = np.array([tg[2], 0, -tg[0]]) / np.linalg.norm(tg)
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            A.append(p + nn * .013 * sx + np.array([0, .042 * sy, 0]))
    FA = [(i * 4 + q, i * 4 + (q + 1) % 4, (i + 1) * 4 + (q + 1) % 4, (i + 1) * 4 + q) for i in range(N) for q in range(4)] + [(3, 2, 1, 0), (N * 4, N * 4 + 1, N * 4 + 2, N * 4 + 3)]
    return (Vf, Ff, uv), (Vd, Fd), (np.array(V), F), (np.array(A), FA)


class Luva:
    """Dedos em +z, dedão em -x, boca do punho em -z. lado=+1/-1: pra que lado de y a mão fecha."""
    A = np.array((-.2815, 0, 1.19))
    BB = np.array((-.74, 0, .40))

    def __init__(s, M, nome="luva", manga=True):
        s.r = bpy.data.objects.new(nome, None)
        bpy.context.collection.objects.link(s.r)
        s.r.rotation_mode = "QUATERNION"
        d = np.load(AQUI / "luva.npz")
        s.V, s.RV, s.RN, s.RM = (d[k].astype(np.float64) for k in ("V", "RV", "RN", "RM"))
        s.corpo = s.faz("agua_corpo", s.V, d["F"].tolist(), M["silic"])
        s.rel = s.faz("agua_rel", s.RV + s.RN, d["RF4"].tolist() + d["RF7"].tolist(), M["silic2"])
        (Vf, Ff, uv), (Vd, Fd), (Vv, Fv), (Va, Fa) = _punho()
        s.punho = s.faz("punho", Vf, Ff, M["xadrez"])
        at = s.punho.data.attributes.new("uvx", "FLOAT_VECTOR", "POINT")
        at.data.foreach_set("vector", np.c_[uv, np.zeros(len(uv))].astype("f4").ravel())
        s.forro = s.faz("forro", Vd, Fd, M["forro"])
        s.vies = s.faz("vies", Vv, Fv, M["vies"])
        s.alca = s.faz("alca", Va, Fa, M["vies"], 30)
        s.fixas = [s.corpo, s.rel, s.punho, s.forro, s.vies, s.alca]
        s.manga = None
        if manga:
            n, V = 64, []
            zs = np.linspace(-.30, -9, 90)
            for z in zs:
                k = 1 + .02 * math.sin(z * 9) + .02 * math.sin(z * 4.3 + 1)
                for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
                    g = .010 * math.sin(3 * a + z * 6) + .008 * math.sin(2 * a - z * 11)
                    V.append(((.43 * k + g + .012 * max(0, -z - 1)) * math.cos(a), (.30 * k + g + .014 * max(0, -z - 1)) * math.sin(a), z))
            F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(zs) - 1) for k in range(n)] + [tuple(range(n))]
            s.manga = s.faz("manga", V, F, M["manga"])
        s.ult = None
        s.dobra()

    def faz(s, nome, V, F, m, quina=180):
        me = bpy.data.meshes.new(nome)
        me.from_pydata([tuple(map(float, v)) for v in V], [], F)
        me.materials.append(m)
        me.shade_smooth()
        if quina < 180:
            me.set_sharp_from_angle(angle=math.radians(quina))
        o = bpy.data.objects.new(nome, me)
        bpy.context.collection.objects.link(o)
        o.parent = s.r
        return o

    def deforma(s, P, dedao, concha, curva, lado, gordo=1.0):
        P = P.copy()
        if gordo != 1:
            P[:, 1] *= gordo
        if curva:                                   # dedos inteiros fecham em arco
            z0, L = .95, 1.15
            u = np.maximum(P[:, 2] - z0, 0)
            k = curva / L
            an = k * np.minimum(u, L)
            y = P[:, 1] * lado
            m = u > 0
            zc = z0 + np.sin(an) / k - y * np.sin(an)
            yc = (1 - np.cos(an)) / k + y * np.cos(an)
            P[:, 2], P[:, 1] = np.where(m, zc, P[:, 2]), np.where(m, yc, y) * lado
        if concha:                                  # borda de fora dobra em volta do cabo
            f = ss((P[:, 2] - .1) / .9)
            x0, L = .22, .62
            u = np.maximum(P[:, 0] - x0, 0)
            k = concha / L
            an = k * u * f + 1e-9
            y = P[:, 1] * lado
            R = u / an
            xc, yc = x0 + R * np.sin(an) - y * np.sin(an), R * (1 - np.cos(an)) + y * np.cos(an)
            m = u > 0
            P[:, 0], P[:, 1] = np.where(m, xc, P[:, 0]), np.where(m, yc, y) * lado
        if dedao:
            e = (s.A - s.BB) / np.linalg.norm(s.A - s.BB)
            nn = np.array((-e[2], 0, e[0]))          # pra fora, do lado do dedão
            d = (P - s.A) @ nn
            d = np.where(P[:, 2] > s.A[2], np.where(P[:, 0] < s.A[0], np.maximum(d, 0), -1), d)
            w = ss((d + .06) / .42)
            P = gira(P, s.BB + e * 0 + np.array((0, lado * (.10 * min(1, dedao) + .30 * max(0, min(1, dedao - 1.4))), 0)), e, -lado * dedao * w)
        return P

    def dobra(s, dedao=0.0, concha=0.0, curva=0.0, lado=1, onda=None, gordo=1.0):
        """onda(m) -> altura do relevo (1 = normal) conforme a posição de cada traço."""
        ch = (round(dedao, 4), round(concha, 4), round(curva, 4), lado, round(gordo, 4), None if onda is None else id(onda))
        if ch == s.ult and onda is None:
            return
        s.ult = ch
        a = (dedao, concha, curva, lado, gordo)
        k = 1.0 if onda is None else np.where(s.RM < -.5, 1.0, onda(s.RM))[:, None]
        for o, P in ((s.corpo, s.V), (s.rel, s.RV + s.RN * k)):
            o.data.vertices.foreach_set("co", s.deforma(P, *a).astype("f4").ravel())
            o.data.update()

    def pecas(s, manga=True):
        return s.fixas + ([s.manga] if manga and s.manga else [])

    def poe(s, loc, dedos, frente, esc=1.0):
        """dedos = direção das pontas; frente = direção do +y local (aproximada)."""
        z = Vector(dedos).normalized()
        y = Vector(frente)
        y = (y - z * y.dot(z)).normalized()
        x = y.cross(z)
        s.r.location = loc
        s.r.rotation_quaternion = Matrix((x, y, z)).transposed().to_quaternion()
        s.r.scale = (esc,) * 3
