"""Descascador 2 em 1 de inox em 3D: ralador perde a vez, casca vira fita e legume vira tirinha. Reusa ../tabua-metal/cena.py."""
import importlib.util
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import golpes as g  # noqa: E402

_e = importlib.util.spec_from_file_location("tabua", AQUI.parent / "tabua-metal" / "cena.py")
T_ = importlib.util.module_from_spec(_e)
_e.loader.exec_module(T_)
P, H, B, K = T_.P, T_.H, T_.B, T_.K
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio
QX, QY, QZ, rad, c_ = T_.QX, T_.QY, T_.QZ, math.radians, T_.c_

FPS = 30
TOTAL = 330
CORTES = [("A", 0.0), ("B", 1.6), ("C", 3.0), ("D", 4.1), ("E", 5.0), ("F", 6.8), ("G", 8.4), ("H", 9.4)]
LAR, CAS, VERDE = (.80, .165, .002), (.36, .085, .008), (.42, .56, .13)


def materiais():
    M = {}
    M["inox"] = mat("inox", (.60, .61, .64), .17, Metallic=.88)
    M["escovado"] = T_.escovado()
    M["dente"] = mat("dente", (.30, .31, .33), .25, Metallic=.8)
    M["ralador"] = mat("ralador", (.46, .47, .49), .33, Metallic=.80)
    M["furo"] = mat("furo", (.02, .02, .025), .6)
    M["preto"] = mat("preto", (.015, .015, .018), .35, Coat_Weight=.5)
    M["polpa"] = T_.por_cor("polpa", .30, Coat_Weight=.55, Coat_Roughness=.12, Subsurface_Weight=.12, Subsurface_Scale=.04)
    M["tira"] = T_.por_cor("tira", .28, Coat_Weight=.6, Coat_Roughness=.10, Subsurface_Weight=.18, Subsurface_Scale=.03)
    M["prato"] = mat("prato", (.86, .85, .82), .16, Coat_Weight=.8, Coat_Roughness=.05)
    M["borda"] = mat("bordap", (.80, .30, .34), .18, Coat_Weight=.8, Coat_Roughness=.05)
    M["talo"], M["rama"] = mat("talo", (.13, .30, .03), .45), mat("rama", (.035, .19, .018), .5)
    M["caneca"] = mat("canecad", (.86, .80, .66), .25, Coat_Weight=.7, Coat_Roughness=.08)
    return M


# ---------------------------------------------------------------- descascador
def faixa(nome, pts, larg, esp, m, pai):
    """Tira de chapa em pé: pts (x, y) no plano, largura em z."""
    p = [Vector(q) for q in pts]
    V, F, n = [], [], len(p)
    for i, q in enumerate(p):
        a = (p[i] - p[i - 1]).normalized() if i else (p[1] - p[0]).normalized()
        b = (p[i + 1] - p[i]).normalized() if i + 1 < n else a
        na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x))
        k = (na + nb).normalized()
        k = k / max(.3, k.dot(na)) * esp / 2
        V += [(q.x + s * k.x, q.y + s * k.y, z) for s, z in ((-1, -larg / 2), (1, -larg / 2), (1, larg / 2), (-1, larg / 2))]
    for i in range(n - 1):
        a, b = 4 * i, 4 * i + 4
        F += [(a + j, b + j, b + (j + 1) % 4, a + (j + 1) % 4) for j in range(4)]
    F += [(0, 1, 2, 3), (4 * n - 1, 4 * n - 2, 4 * n - 3, 4 * n - 4)]
    o = obj(nome, V, F, m, 35)
    o.parent = pai
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method = .005, 2, "ANGLE"
    return o


def redondo(pts, r, n=5):
    """Arredonda as quinas de um caminho 2D."""
    p, s = [Vector(q) for q in pts], [Vector(pts[0])]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, w = (a - b), (c - b)
        q = min(r, u.length * .45, w.length * .45)
        i, f = b + u.normalized() * q, b + w.normalized() * q
        s += [(1 - k / n) ** 2 * i + 2 * (1 - k / n) * k / n * b + (k / n) ** 2 * f for k in range(n + 1)]
    return s + [p[-1]]


class Descascador:
    """Origem no meio da cabeça. +y vai pro cabo, x é a largura; lâmina de tirinha em -z, lâmina lisa em +z."""
    E = .115                                      # meia espessura da cabeça

    def __init__(s, M, nome="desc"):
        s.r, m = vazio(nome), M["inox"]
        s.cab, s.braco = vazio("cab", s.r), vazio("braco", s.r)
        for l in (-1, 1):
            z = lambda y: l * (s.E - .075 * (abs(y) / .17) ** 2.4)
            V, F = [], []

            def chapa(x0, x1, ys):
                for xa, xb in ((x0, x1),):
                    b, n = len(V), len(ys)
                    for y in ys:
                        V.extend([(xa, y, z(y)), (xb, y, z(y)), (xb, y, z(y) - l * .016), (xa, y, z(y) - l * .016)])
                    for i in range(n - 1):
                        a, c = b + 4 * i, b + 4 * i + 4
                        F.extend([(a + j, a + (j + 1) % 4, c + (j + 1) % 4, c + j) for j in range(4)])
                    F.extend([(b, b + 3, b + 2, b + 1), tuple(b + 4 * (n - 1) + j for j in range(4))])
            ys = [-.17, -.15, -.12, -.08, -.04, -.012]
            yf = [.050, .08, .11, .14, .17]
            chapa(-.52, .52, ys), chapa(-.52, .52, yf)
            for q in (-1, 1):
                chapa(*sorted((q * .52, q * .44)), [-.012, .02, .050])
            o = obj("lamina", V, F, m, 40)
            o.parent = s.cab
            if l < 0:                              # dentinhos da lâmina de tirinha
                V, F = [], []
                for i in range(27):
                    x, b = -.43 + .86 * i / 26, len(V)
                    V += [(x - .013, -.014, -s.E - .006), (x + .013, -.014, -s.E - .006), (x, .034, -s.E - .020), (x - .013, -.014, -s.E + .02), (x + .013, -.014, -s.E + .02), (x, .030, -s.E + .006)]
                    F += [(b, b + 2, b + 1), (b + 3, b + 4, b + 5), (b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4), (b + 2, b, b + 3, b + 5)]
                obj("dentes", V, F, M["dente"], 0).parent = s.cab
        for l in (-1, 1):                          # tampas do lado e parafusos
            v = vazio("tampa", s.cab)
            v.location, v.rotation_quaternion = (l * .52, 0, 0), QY(l * math.pi / 2)
            H.loft("tampa", [(.235, .36, .08, -.012), (.245, .37, .085, 0), (.235, .36, .08, .012)], m, v, liso=40)
            for y in (-.08, .08):
                H.loft("paraf", [c_(.036, .01), c_(.036, .030), c_(.022, .042)], M["escovado"], v, liso=40).location = (0, y, 0)
        arco = [(-.565, -.09), (-.565, .40), (-.27, .80), (.27, .80), (.565, .40), (.565, -.09)]
        faixa("aro", redondo(arco, .07), .17, .032, m, s.braco)
        faixa("aro2", redondo([(-.545, .22), (-.50, .30), (-.235, .60), (.235, .60), (.50, .30), (.545, .22)], .06), .14, .028, m, s.braco)
        for l in (-1, 1):                          # orelhinhas
            faixa("orelha", redondo([(l * .575, .34), (l * .62, .22), (l * .735, .20), (l * .70, .07), (l * .575, -.02)], .06), .10, .022, m, s.braco)
        cb = vazio("cabo", s.braco)
        cb.location, cb.rotation_quaternion = (0, .79, 0), QX(-math.pi / 2)
        cil = [(0, .11), (.012, .135), (.03, .15), (.10, .155), (1.0, .162), (1.86, .155), (1.92, .150), (1.945, .13), (1.95, .09)]
        n, V = 64, []
        for y, r in cil:
            V += [(r * math.cos(math.tau * i / n), .79 + y, r * math.sin(math.tau * i / n)) for i in range(n)]
        F = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(len(cil) - 1) for i in range(n)]
        F += [tuple(range(n)), tuple(reversed(range((len(cil) - 1) * n, len(cil) * n)))]
        obj("cabo", V, F, M["escovado"], 40).parent = s.braco
        K.tubo("alca", T_.O.curva([(-.085, 2.68, 0), (-.085, 3.02, 0), (.085, 3.02, 0), (.085, 2.68, 0)], .084, 9), .020, m, s.braco)
        for o in (s.r, s.cab, s.braco):
            o.rotation_mode = "QUATERNION"
        s.p = [o for o in s.r.children_recursive if o.type == "MESH"]

    def poe(s, loc, q, alfa=0.0, vira=0.0, esc=1.0):
        """alfa = inclinação do cabo pra +z; vira = gira a ferramenta no eixo do cabo (180 usa a lâmina lisa)."""
        for o in s.p:
            o.hide_render = False
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, q, (esc,) * 3
        s.cab.rotation_quaternion = QY(vira)
        s.braco.rotation_quaternion = QX(alfa) @ QY(vira)


# ---------------------------------------------------------------- legume cortado e tirinhas
class Legume:
    NZ, NS = 170, 288

    def __init__(s, M, tab, tipo, gs):
        s.tab, s.gs, s.tipo = tab, gs, tipo
        alto, nt = tab[-1][0], 14
        s.H1 = g.SIMS["cen" if tipo == "cenoura" else "pep"][3]
        k = np.linspace(.002, 1, nt)               # tampa de baixo, lado, tampa de cima
        h = np.concatenate([np.zeros(nt), np.linspace(0, alto, s.NZ - 2 * nt), np.full(nt, alto)])
        s.q = np.concatenate([k, np.ones(s.NZ - 2 * nt), k[::-1]])
        s.h, s.R = h, np.array([g.raio(tab, x) for x in h])
        s.a = np.linspace(0, math.tau, s.NS, endpoint=False)
        rnd = np.random.default_rng(2)
        A, Z = np.meshgrid(s.a, h)
        qq = s.q[:, None, None]
        ru = np.zeros_like(A)
        if tipo == "cenoura":
            for _ in range(46):                    # risquinhos em volta
                z0, a0, c, e = rnd.uniform(.1, 2.9), rnd.uniform(0, 6.283), rnd.uniform(.25, .9), rnd.uniform(.007, .014)
                d = np.abs((A - a0 + math.pi) % math.tau - math.pi)
                ru += np.exp(-((Z - z0) / e) ** 2) * np.clip(1 - d / c, 0, 1)
            s.dr = -.012 * np.clip(ru, 0, 1.3) + .006 * np.sin(A * 3 + Z * 2) + .004 * np.sin(A * 2 - Z * 5)
            m = np.clip(ru, 0, 1)[..., None]
            su = (.5 + .5 * np.sin(A * 5 + 3 * np.sin(Z * 1.7)))[..., None]
            s.pele = np.array(CAS) * (1 + .22 * su) * (1 - .55 * m)
        else:
            q = .5 + .5 * np.sin(A * 11 + .5 * np.sin(Z * 2))
            bo = np.zeros_like(A)
            for _ in range(90):
                z0, a0 = rnd.uniform(.1, 2.9), rnd.uniform(0, 6.283)
                d = np.abs((A - a0 + math.pi) % math.tau - math.pi)
                bo += np.exp(-((Z - z0) ** 2 + (d * .4) ** 2) / .022 ** 2)
            s.dr = .006 * q + .014 * np.clip(bo, 0, 1)
            s.pele = np.array((.018, .085, .007)) * (1 + 1.5 * q[..., None] ** 3) + .03 * np.clip(bo, 0, 1)[..., None]
        if tipo == "cenoura":
            tampa = np.array(LAR) * np.where(qq < .45, 1.12, .92)
            s.pele = np.where((qq < 1) & (Z[..., None] < 1), tampa, s.pele)
        else:
            se = (np.abs(s.q[:, None] - .42 - .05 * np.cos(3 * A)) < .10) & (np.abs((A * 21 / math.tau) % 1 - .5) < .24)
            tampa = np.where(qq > .90, np.array((.22, .38, .06)), np.where(qq > .56, np.array((.58, .68, .24)), np.array((.48, .60, .17))))
            s.pele = np.where(qq < 1, np.where(se[..., None], np.array((.82, .82, .48)), tampa), s.pele)
        V = np.zeros((s.NZ, s.NS, 3))
        F = [(i * s.NS + j, i * s.NS + (j + 1) % s.NS, (i + 1) * s.NS + (j + 1) % s.NS, (i + 1) * s.NS + j) for i in range(s.NZ - 1) for j in range(s.NS)]
        s.o = obj("agua_" + tipo, V.reshape(-1, 3).tolist(), [], M["polpa"], 0)
        me = s.o.data
        me.clear_geometry()
        me.from_pydata(s.pontos([])[0].tolist(), [], F)
        me.shade_smooth()
        me.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
        s.corta(-1)

    def pontos(s, fac):
        A, Z = np.meshgrid(s.a, s.h)
        R = s.R[:, None] + s.dr * np.clip(s.R[:, None] / .1, 0, 1)
        C = s.pele.copy()
        lado = s.q[:, None] >= 1
        r = R.copy()
        for ang, prof, hc, tp in fac:
            f = rad(ang - 90)
            co = np.cos(A - f)
            ok = (co > .2) & (Z < hc) & (Z > g.H0 - .02)
            x = (s.R[:, None] - prof) / np.maximum(co, .2)
            w = x * np.sin(A - f)
            if tp:
                x = x - .008 * np.abs(np.sin(math.pi * w / g.PASSO)) ** .6
            # entrada da lâmina: rampa curta
            x = x + np.clip((g.H0 + .14 - Z) / .14, 0, 1) * prof * 1.05
            pega = ok & (x < r)
            cobre = pega & lado
            r = np.where(pega, x, r)
            if s.tipo == "cenoura":
                cor = np.array(LAR) * (1 + .10 * np.sin(w * 90 + 2 * np.sin(Z * 3)))[..., None]
            else:
                k = np.clip(np.abs(w) / .26, 0, 1)[..., None]
                cor = np.array((.56, .66, .22)) * (1 - k ** 3) + np.array((.20, .36, .05)) * k ** 3
                if prof > .15:                     # sementinhas
                    se = (np.abs(((Z * 9 + np.sin(w * 30)) % 1) - .5) < .22) & (np.abs(np.abs(w) - .10) < .035)
                    cor = np.where(se[..., None], np.array((.74, .76, .42)), cor)
            C = np.where(cobre[..., None], cor, C)
        r = r * s.q[:, None]
        V = np.stack([r * np.cos(A), r * np.sin(A), Z + g.ZP], -1)
        return V.reshape(-1, 3), C.reshape(-1, 3)

    def corta(s, t):
        fac = [(a, p, g.H0 + (s.H1 - g.H0) * g.avanco((t - t0) / (t1 - t0)), tp) for tp, t0, t1, a, p, _ in s.gs if t > t0]
        V, C = s.pontos(fac)
        me = s.o.data
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.color_attributes["cor"].data.foreach_set("color", np.c_[C, np.ones(len(C))].astype(np.float32).ravel())
        me.update()


class Fios:
    """Desenha a simulação de fios.npz: fita larga (casca) e tirinhas de seção arredondada."""
    SEC = [(1, .35), (.55, 1), (-.55, 1), (-1, .35), (-1, -.35), (-.55, -1), (.55, -1), (1, -.35)]

    def __init__(s, M, D, nome, cor):
        s.p, s.t, s.gs = D[nome + "_p"], D[nome + "_t"], g.SIMS[nome][1] if nome in g.SIMS else None
        s.no = nome
        rnd = random.Random(4)
        s.tir = [t for t in s.t if t[2] == 1]
        s.fit = [t for t in s.t if t[2] > 1]
        V, F, C = 0, [], []
        s.v = []
        for q, (i0, n, c, k, w) in enumerate(s.tir):
            L = 2 * n - 1
            for i in range(L - 1):
                F += [(V + 8 * i + j, V + 8 * i + (j + 1) % 8, V + 8 * i + 8 + (j + 1) % 8, V + 8 * i + 8 + j) for j in range(8)]
            F += [tuple(reversed(range(V, V + 8))), tuple(range(V + 8 * L - 8, V + 8 * L))]
            base = np.array(cor(q, w / 1e4, rnd)) * rnd.uniform(.86, 1.12)
            C += [base] * (8 * L)
            s.v.append(V)
            V += 8 * L
        for i0, n, c, k, w in s.fit:
            L, m = 2 * n - 1, 2 * c
            for i in range(L - 1):
                F += [(V + m * i + j, V + m * i + (j + 1) % m, V + m * (i + 1) + (j + 1) % m, V + m * (i + 1) + j) for j in range(m)]
            F += [tuple(reversed(range(V, V + m))), tuple(range(V + m * L - m, V + m * L))]
            for i in range(L):
                ri = .5 + .5 * math.sin(i * 1.7 + math.sin(i * .6) * 3)
                C += [np.array(LAR) * 1.0] * c + [np.array(CAS) * (1.25 - .45 * ri)] * c
            s.v.append(V)
            V += m * L
        s.nv = V
        s.o = obj("agua_fios" + nome, [(0, 0, 0)] * 3, [], M["tira"], 0)
        me = s.o.data
        me.clear_geometry()
        me.from_pydata([(0, 0, 0)] * V, [], F)
        me.shade_smooth()
        me.color_attributes.new("cor", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[np.array(C), np.ones(V)].astype(np.float32).ravel())

    @staticmethod
    def dobra2(X):
        """Um ponto a mais entre cada par (cúbica)."""
        n = len(X)
        Y = np.zeros((2 * n - 1, *X.shape[1:]))
        Y[::2] = X
        a, d = np.concatenate([X[:1], X[:-2]]), np.concatenate([X[2:], X[-1:]])
        Y[1::2] = (-a + 9 * X[:-1] + 9 * X[1:] - d) / 16
        return Y

    def poe(s, t, loc=(0, 0, 0), esc=1.0):
        f = clamp(t * 30, 0, len(s.p) - 1)
        i = int(f)
        X = s.p[i] / 4000. * (1 - f + i) + s.p[min(i + 1, len(s.p) - 1)] / 4000. * (f - i)
        S = np.array(s.SEC)
        W = np.zeros((s.nv, 3), np.float32)
        for (i0, n, c, k, w), v in zip(s.tir, s.v):
            A = s.dobra2(X[i0:i0 + n])
            L = len(A)
            T = np.gradient(A, axis=0)
            m = np.linalg.norm(T, axis=1)
            vivo = m > 2e-3
            if vivo.sum() < 2:
                W[v:v + 8 * L] = A[0]
                continue
            ult = np.where(vivo)[0][-1]
            T[ult + 1:] = T[ult]
            T /= np.maximum(np.linalg.norm(T, axis=1), 1e-6)[:, None]
            a = rad(s.gs[k][3]) if s.gs else w * 7.0 + i0
            bb = np.array([math.cos(a), math.sin(a), .0 if s.gs else .4])
            N = np.zeros_like(A)
            b = bb - T[ult] * bb.dot(T[ult])
            b /= np.linalg.norm(b) + 1e-6
            for j in range(L - 1, -1, -1):
                b = b - T[j] * b.dot(T[j])
                b /= np.linalg.norm(b) + 1e-6
                N[j] = b
            U = np.cross(T, N)
            u = np.linspace(0, 1, L)
            af = np.clip(np.minimum(u, 1 - u) / .10, 0, 1)[:, None] ** .5 * .65 + .35     # ponta afinada
            W[v:v + 8 * L] = (A[:, None] + (N * af)[:, None] * (S[:, 0:1] * .0215)[None] + (U * af)[:, None] * (S[:, 1:2] * .0165)[None]).reshape(-1, 3)
        for (i0, n, c, k, w), v in zip(s.fit, s.v[len(s.tir):]):
            G = s.dobra2(X[i0:i0 + n * c].reshape(n, c, 3))
            T, Bb = np.gradient(G, axis=0), np.gradient(G, axis=1)
            N = np.cross(Bb, T)
            q = np.linalg.norm(N, axis=2)
            ult = max(1, (q.mean(1) > 1e-5).sum())
            N[ult:] = N[ult - 1]
            N /= np.maximum(np.linalg.norm(N, axis=2), 1e-7)[..., None]
            e = .011 * np.clip(np.linspace(0, 1, len(G)) * 20, .2, 1)[:, None, None]
            W[v:v + 2 * c * len(G)] = np.concatenate([G - N * e, (G + N * e)[:, ::-1]], 1).reshape(-1, 3)
        me = s.o.data
        me.vertices.foreach_set("co", W.ravel())
        me.update()
        s.o.hide_render = False
        s.o.location, s.o.scale = loc, (esc,) * 3


# ---------------------------------------------------------------- cenário
def rama(M, pai, z0):
    """Talos e folhinhas de cenoura saindo do topo."""
    rnd = random.Random(7)
    V, F = [], []
    for k in range(13):
        a, ab, c = k * 2.4, rnd.uniform(.05, .40), rnd.uniform(.75, 1.15)
        d = Vector((math.cos(a), math.sin(a), 0))
        pt = [d * (.09 * (k % 3) / 2 + ab * u ** 1.6) + Vector((0, 0, 2.93 + z0 + c * u)) for u in [i / 10 for i in range(11)]]
        K.tubo("talo", pt, .024, M["talo"], pai, .008)
        for i in range(3, 11):
            t = (pt[i] - pt[i - 1]).normalized()
            for l in range(4):
                g_ = Quaternion(t, l * 1.57 + i) @ t.orthogonal().normalized()
                e = (g_ + t * .8).normalized()
                w, L = e.cross(t).normalized(), .17 * (1.15 - .05 * i) * rnd.uniform(.8, 1.2)
                b = len(V)
                for u, q in ((0, .0), (.3, .30), (.45, .16), (.65, .28), (.8, .12), (1, 0)):
                    V.extend([tuple(pt[i] + e * L * u + w * L * q), tuple(pt[i] + e * L * u - w * L * q + t * .008)])
                F += [(b + 2 * j, b + 2 * j + 1, b + 2 * j + 3, b + 2 * j + 2) for j in range(5)]
    obj("folhinhas", V, F, M["rama"], 0).parent = pai


def prato(M):
    r = vazio("prato")
    H.loft("fundo", [c_(.80, 0), c_(.86, .01), c_(1.10, .045), c_(1.40, .135), c_(1.40, .150), c_(1.08, .085), c_(.80, .085)], M["prato"], r, liso=70)
    H.loft("aba", [c_(1.395, .134), c_(1.60, .235), c_(1.625, .255), c_(1.615, .270), c_(1.59, .268), c_(1.395, .1525)], M["borda"], r, liso=70, fecha=True)
    H.loft("fio", [c_(1.612, .245), c_(1.64, .262), c_(1.632, .280), c_(1.60, .276)], M["prato"], r, liso=70, fecha=True)
    return r, [o for o in r.children_recursive if o.type == "MESH"]


def ralador(M):
    """Ralador de 4 lados. Base em z=0."""
    r = vazio("ralador")
    h, b, t = 2.35, (1.30, .92), (.92, .60)
    q = lambda k, e=0: (b[0] + (t[0] - b[0]) * k - e, b[1] + (t[1] - b[1]) * k - e)
    H.loft("corpo", [(*q(0), .10, 0), (*q(1), .08, h), (*q(1, .05), .06, h), (*q(0, .05), .08, 0)], M["ralador"], r, fecha=True, liso=40)
    H.loft("saia", [(*q(0, -.04), .12, 0), (*q(.05, -.04), .12, .13), (*q(.05, -.005), .10, .14), (*q(0, -.005), .10, 0)], M["preto"], r, fecha=True, liso=40)
    H.loft("topo", [(*q(1, -.04), .10, h - .09), (*q(1, -.04), .10, h + .02), (*q(1, .03), .07, h + .03), (*q(1, .03), .07, h - .09)], M["preto"], r, fecha=True, liso=40)
    K.tubo("alca", T_.O.curva([(-.36, 0, h - .05), (-.36, 0, h + .36), (.36, 0, h + .36), (.36, 0, h - .05)], .15, 8), .055, M["preto"], r)
    V, F, VF, FF = [], [], [], []
    inc = math.atan2((b[1] - t[1]) / 2, h)
    for lado in range(4):
        gira = Matrix.Rotation(lado * math.pi / 2, 3, "Z")
        fr = lado % 2 == 0
        inc = math.atan2(((b[1] - t[1]) if fr else (b[0] - t[0])) / 2, h)
        for i in range(13):
            z = .28 + 1.80 * i / 12
            w = q(z / h)[0 if fr else 1]
            d = q(z / h)[1 if fr else 0] / 2
            nx = 7 if fr else 5
            for j in range(nx - i % 2):
                x = (j - (nx - 1 - i % 2) / 2) * (w * .80 / (nx - 1))
                ce, up = Vector((x, -d - .002, z)), Vector((0, math.sin(inc), math.cos(inc)))
                n_ = Vector((0, -math.cos(inc), math.sin(inc)))
                b0 = len(V)                       # meia-lua saltada, aberta em cima
                m = 9
                for k in range(m):
                    a = math.pi * k / (m - 1)
                    V.append(tuple(gira @ (ce + Vector((.047 * math.cos(a), 0, 0)) - up * (.060 * math.sin(a)))))
                for k in range(m):
                    a = math.pi * k / (m - 1)
                    V.append(tuple(gira @ (ce + Vector((.040 * math.cos(a), 0, 0)) - up * (.030 * math.sin(a)) + n_ * (.040 * math.sin(a) ** .5))))
                F += [(b0 + k, b0 + k + 1, b0 + m + k + 1, b0 + m + k) for k in range(m - 1)]
                b1 = len(VF)
                for k in range(12):
                    a = math.tau * k / 12
                    VF.append(tuple(gira @ (ce + n_ * .003 + Vector((.042 * math.cos(a), 0, 0)) + up * (.020 + .026 * math.sin(a)))))
                FF.append(tuple(range(b1, b1 + 12)))
    o = obj("dentes", V, F, M["ralador"], 60)
    o.modifiers.new("s", "SOLIDIFY").thickness = .008
    o.parent = r
    obj("furos", VF, FF, M["furo"], 0).parent = r
    return r, [o for o in r.children_recursive if o.type == "MESH"], inc


def caneca(M):
    r = vazio("caneca")
    H.loft("corpo", [c_(.30, 0), c_(.34, .02), c_(.36, .08), c_(.37, .92), c_(.36, .945), c_(.335, .93), c_(.33, .10), c_(.28, .06)], M["caneca"], r, liso=50)
    H.loft("faixa", [c_(.369, .60), c_(.3745, .605), c_(.3755, .74), c_(.370, .745)], M["borda"], r, tampa0=False, tampa1=False, liso=50)
    return r, [o for o in r.children_recursive if o.type == "MESH"]


class Raspa:
    """Migalhas de cenoura caindo do ralador: uma malha só, balística com quique."""
    N = 420

    def __init__(s, M):
        rnd = np.random.default_rng(8)
        s.u = rnd.random((s.N, 9))
        s.o = obj("agua_raspa", [(0, 0, 0)] * 3, [], M["tira"], 0)
        me = s.o.data
        me.clear_geometry()
        F = [tuple(8 * i + q for q in f) for i in range(s.N) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
        me.from_pydata([(0, 0, 0)] * (8 * s.N), [], F)
        c = np.array(LAR)[None] * (.75 + .4 * s.u[:, :1])
        me.color_attributes.new("cor", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.repeat(np.c_[c, np.ones(s.N)], 8, 0).astype(np.float32).ravel())
        s.cubo = np.array([(i, j, k) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], float)

    def poe(s, t, fonte, n, fim):
        """fonte(t) = ponto onde rala; n = normal da face; fim = quando para de sair."""
        W = np.zeros((s.N, 8, 3))
        lado = np.array((-n[1], n[0], 0))
        for i, u in enumerate(s.u):
            tn = -.45 + (fim + .45) * i / s.N
            d = t - tn
            if d < 0:
                W[i] = (0, 0, -5)
                continue
            p0 = np.array(fonte(tn)) + lado * (u[1] - .5) * .50 + np.array((0, 0, -.10 * u[2]))
            v = np.array(n) * (.25 + 1.3 * u[3] ** 2) + lado * (u[4] - .5) * .9 + np.array((0, 0, -.3 + .9 * u[5]))
            gr, z0 = 11.0, .018 + .05 * u[8] * clamp((i - 60) / 200)
            tq = (v[2] + math.sqrt(v[2] ** 2 + 2 * gr * max(0, p0[2] - z0))) / gr
            e = min(d, tq)
            p = p0 + v * e - np.array((0, 0, gr / 2 * e * e))
            if d > tq:
                q = min(d - tq, .16)
                p = p + v * np.array((.5, .5, 0)) * q
                p[2] = z0 + max(0, .9 * q - gr / 2 * q * q)
            R = np.array((QZ(u[6] * 6.3 + 7 * e * (u[1] - .5)) @ QX((u[7] - .5) * (1.2 if d > tq else 6 * e + 1))).to_matrix())
            W[i] = p + (s.cubo * np.array((.062 + .035 * u[2], .014, .009))) @ R.T
        s.o.data.vertices.foreach_set("co", W.astype(np.float32).ravel())
        s.o.data.update()
        s.o.hide_render = False


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.042, .034, .200, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.93, .94, 1, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.62, .55, 1), 330
    l["contra"].color, l["lado"].color = (1, .93, .84), (.95, .97, 1)
    l["chave"].energy, l["frente"].energy = 560, 280


# ---------------------------------------------------------------- filme
CAN = Vector((1.03, -.10, 0))                    # caneca
RAL, GR = Vector((-.72, .10, 0)), rad(14)        # ralador e giro
TV, TI = .74, 1.14                               # descascador sai da caneca; bate no ralador
VX, VC = Quaternion(Matrix(((-1, 0, 0), (0, 0, -1), (0, -1, 0))).to_quaternion()), Quaternion(Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0))).to_quaternion())


def chaves(t, L):
    """L = [(t, valor, forma)] com valores Vector, Quaternion ou número."""
    if t <= L[0][0]:
        return L[0][1]
    for (ta, a, _), (tb, b, fo) in zip(L, L[1:]):
        if t < tb:
            u = (t - ta) / (tb - ta)
            u = dict(s=suave(u), a=u * u, d=1 - (1 - u) ** 2, l=u)[fo]
            return a.slerp(b, u) if isinstance(a, Quaternion) else a + (b - a) * u
    return L[-1][1]


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        D = np.load(AQUI / "fios.npz")
        s.d = Descascador(M)
        s.cen, s.pep = Legume(M, g.CENOURA, "cenoura", g.CEN), Legume(M, g.PEPINO, "pepino", g.PEP)
        s.crua = Legume(M, g.CENOURA, "cenoura", [])
        s.crua.o.name = "cenoura_crua"
        me = s.crua.o.data                       # centro no meio pra girar; ponta gasta
        for v in me.vertices:
            v.co.z -= g.ZP
        rama(M, s.cen.o, g.ZP), rama(M, s.crua.o, 0)
        s.crua.o.rotation_mode = "QUATERNION"
        s.fc = Fios(M, D, "cen", lambda q, w, r: LAR)
        s.fp = Fios(M, D, "pep", lambda q, w, r: (.10, .22, .02) if abs(w) > .20 else VERDE)
        s.fm = Fios(M, D, "monte", lambda q, w, r: LAR if q % 5 not in (1, 3) else ((.12, .25, .025) if q % 10 == 3 else VERDE))
        s.pr, s.ppr = prato(M)
        s.ra, s.pra, s.inc = ralador(M)
        s.ca, s.pca = caneca(M)
        s.rs = Raspa(M)
        s.tudo = [*s.cen.o.children, *s.crua.o.children, *s.d.p, s.cen.o, s.pep.o, s.crua.o, s.fc.o, s.fp.o, s.fm.o, *s.ppr, *s.pra, *s.pca, s.rs.o]

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        s.pr.location, s.pr.scale = (0, 0, 0), (1, 1, 1)
        s.cen.o.location = s.pep.o.location = (0, 0, 0)
        s.cen.o.scale = s.pep.o.scale = (1, 1, 1)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, *l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.4, f=1.8):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    # ------------------------------------------------ ferramenta nas passadas
    ALFA = rad(30)

    def lugar(s, tab, gp, sh, fora=0.0):
        p, tg, nn, bb = (Vector(x) for x in g.base(tab, gp[3], gp[4], sh))
        q = Matrix((bb, tg, nn)).transposed().to_quaternion()
        return p + nn * (s.d.E + .004 + fora), q, (0.0 if gp[0] else math.pi)

    def usa(s, tab, gs, t, H1):
        """Posição do descascador no tempo da simulação."""
        for k, gp in enumerate(gs):
            if t <= gp[2]:
                if t >= gp[1]:
                    p, q, v = s.lugar(tab, gp, g.H0 + (H1 - g.H0) * g.avanco((t - gp[1]) / (gp[2] - gp[1])))
                else:
                    b = s.lugar(tab, gp, g.H0)
                    if k:
                        a, t0 = s.lugar(tab, gs[k - 1], H1), gs[k - 1][2]
                    else:
                        a, t0 = (b[0] + Vector((.5, -1.2, 2.6)), b[1], b[2]), gp[1] - .24
                    u = clamp((t - t0) / (gp[1] - t0))
                    e = suave(u)
                    n0, n1 = a[1] @ Vector((0, 0, 1)), b[1] @ Vector((0, 0, 1))
                    ab = (n0 + n1)
                    ab = ab.normalized() if ab.length > .1 else n1
                    p = a[0].lerp(b[0], e) + ab * (.85 * math.sin(math.pi * u) ** .8 * (1 if k else .3)) + Vector((0, 0, .35 * math.sin(math.pi * min(1, u * 1.6)) if k else 0))
                    q, v = a[1].slerp(b[1], e), a[2] + (b[2] - a[2]) * suave(u * 1.15)
                break
        else:
            p, q, v = s.lugar(tab, gs[-1], H1)
            e = t - gs[-1][2]
            p = p + (q @ Vector((0, 0, 1))) * 3 * e + Vector((0, 0, 4 * e))
        s.d.poe(p, q, s.ALFA, v)

    def corte(s, leg, fios, t):
        s.liga(leg.o, *leg.o.children, *s.ppr)
        leg.corta(t)
        fios.poe(t)
        s.usa(leg.tab, leg.gs, t, leg.H1)

    # ------------------------------------------------ cenas
    def rala(s, t):
        """Ponto de contato no ralador, normal da face e eixo da cenoura."""
        n = QZ(GR) @ Vector((0, -math.cos(s.inc), math.sin(s.inc)))
        z = 1.28 + .46 * math.sin(math.tau * 2.9 * t + .4)
        d = (.92 - .32 * z / 2.35) / 2 + .045
        return RAL + QZ(GR) @ Vector((0, -d, z)), n

    def cena_ralador(s, t, solta=None):
        """Cenoura esfregando no ralador."""
        p, n = s.rala(t)
        eixo = (n + Vector((.10, 0, .42))).normalized()          # da ponta gasta pra trás
        s.liga(s.crua.o, *s.crua.o.children)
        q = Vector((0, 0, 1)).rotation_difference(eixo)
        s.crua.o.scale = (.80,) * 3
        s.crua.o.rotation_quaternion = q
        s.crua.o.location = p - n * .03
        return p, q

    def tomadaA(s, t):
        s.liga(*s.pra, *s.pca)
        s.ca.location, s.ca.rotation_quaternion = CAN, Quaternion()
        am = .012 * math.sin(math.tau * 2.9 * t)
        s.ra.location, s.ra.rotation_quaternion = RAL, QZ(GR + am) @ QX(am)
        d = t - TI
        p, q = s.cena_ralador(min(t, TI))
        if d > 0:
            s.ra.location = RAL + Vector((-8.5 * d, .8 * d, 3.6 * d - 9 * d * d))
            s.ra.rotation_quaternion = Quaternion((0, 1, 0), -5.2 * d) @ QZ(GR + 3 * d)
            c0 = s.crua.o.location + q @ Vector((0, 0, 1.2))
            qq = Quaternion((.3, 1, .2), 0) @ (Quaternion(Vector((.2, .95, .1)).normalized(), 7 * d) @ q)
            c = c0 + Vector((.2 * d, -.6 * d, 7.6 * d - 8 * d * d))
            s.crua.o.rotation_quaternion = qq
            s.crua.o.location = c - qq @ Vector((0, 0, 1.2))
        s.rs.poe(t, lambda x: tuple(s.rala(x)[0]), tuple(s.rala(0)[1]), TI)
        s.na_caneca(t)
        k = suave(t / 1.6)
        tr = .06 * math.exp(-max(0, d) * 9) * math.sin(d * 85) if d > 0 else 0
        s.mira(-6 + 10 * k, 12, 13.6 - .9 * k, (.12, 0, 1.70 + tr), 62, 0, .3, 2.6)

    def na_caneca(s, t):
        pe = QY(rad(7)) @ VX
        c = CAN + Vector((0, 0, .09))
        rep = c + QY(rad(7)) @ Vector((0, 0, 3.02))
        if t < TV - .16:
            s.d.poe(rep + Vector((0, 0, .02 * abs(math.sin(t * 40)) * (t > .5))), pe)
            return
        L = [(TV - .16, rep, "s"), (TV, rep, "s"), (TV + .11, rep + QY(rad(7)) @ Vector((0, 0, 1.15)), "a"), (TV + .21, Vector((1.25, -.95, 4.75)), "d"), (TI, Vector((-.05, -.62, 1.75)), "a"), (TI + .30, Vector((-.75, -.7, 1.55)), "d"), (1.7, Vector((-.80, -.75, 1.7)), "s")]
        # bate de cabeça, girando no plano da tela
        G = [(TV + .10, 0, "s"), (TV + .21, .42, "a"), (TI, -1.45, "l"), (TI + .3, -2.3, "d")]
        s.d.poe(chaves(t, L), QY(chaves(t, G)) @ pe)

    def tomadaB(s, t):
        """Cenoura cai em pé no prato: uma passada tira a casca, a outra faz tirinha."""
        s.corte(s.cen, s.fc, t)
        z = 1.5 * (1 - clamp(t / .13) ** 2) if t < .13 else max(0, 1.5 * (t - .13) - 13 * (t - .13) ** 2) if t < .245 else 0
        s.cen.o.location.z = z
        k = suave(t / 1.4)
        tr = .05 * math.exp(-max(0, t - .13) * 10) * math.sin((t - .13) * 85) if t > .13 else 0
        s.mira(14 - 10 * k, 17 - 3 * k, 11.8 - 1.3 * k, (0, 0, 1.70 - .10 * k + tr), 62, 0, .5, 2.0)

    def tomadaC(s, t):
        """De perto: lâmina de tirinha, vira, lâmina lisa."""
        u = B.mola(max(0, t - .46) * 2.0, 5, .9) if t > .46 else 0
        q = QY(rad(-24) + .06 * math.sin(t * 3)) @ QX(rad(-14)) @ VC
        s.d.poe(Vector((-.18, 0, 2.55)), q, 0, math.pi * u)
        k = suave(t / 1.1)
        s.mira(-15 + 24 * k, 6 + 3 * k, 6.0 - .4 * k, (-.05, 0, 2.18), 62, 0, .1, 3.2)

    def tomadaD(s, t):
        s.corte(s.cen, s.fc, 1.4 + t)
        k = suave(t / .9)
        s.mira(22 - 26 * k, 14, 10.4 - .4 * k, (.0, 0, 1.62), 62, 0, .5, 1.8)

    def tomadaE(s, t):
        """Cascata de tirinhas."""
        s.corte(s.cen, s.fc, 2.3 + t)
        k = suave(t / 1.8)
        s.mira(-4 + 32 * k, 22 - 8 * k, 9.4 + .8 * k, (0, 0, 1.35), 62, 0, .5, 1.7)

    def tomadaF(s, t):
        s.corte(s.pep, s.fp, .44 + t)
        k = suave(t / 1.6)
        s.mira(34 - 34 * k, 13 + 6 * k, 10.4 - .8 * k, (0, 0, 1.45), 62, 0, .5, 1.8)

    def tomadaG(s, t):
        """Inox: gira e brilha."""
        a = math.tau * (1 - (1 - clamp(t / 1.0)) ** 3.2)
        q = QY(rad(22)) @ QZ(a) @ VX
        c = Vector((0, 0, 2.35))
        h = .9 * math.exp(-t * 9)
        s.d.poe(c + QY(rad(22)) @ Vector((0, 0, 1.32)) + Vector((0, 0, h)), q)
        s.mira(-4 + 8 * t, 5, 8.3 - .6 * t, (0, 0, 2.38), 62, 0, .1, 3.0)

    def tomadaH(s, t):
        """Prato cheio; no fim o ralador volta e emenda com o começo."""
        s.liga(*s.ppr, *s.pca)
        s.ca.location, s.ca.rotation_quaternion = CAN, Quaternion()
        x = -9 * clamp(t - .95, 0, 9) ** 1.5
        e, lo = .75, Vector((-.55 + x, -.32, 0))
        s.pr.location, s.pr.scale = lo, (e,) * 3
        s.fm.poe(.75 + t, lo, e)
        s.na_caneca(0)
        tq = 1.36
        if t > 1.08:
            s.liga(*s.pra)
            d = t - tq
            z = 13 * d * d + 0 if d < 0 else max(0, .8 * d - 11 * d * d)
            s.ra.location, s.ra.rotation_quaternion = RAL + Vector((0, 0, z if d > 0 else 4.6 * (1 - ((t - 1.08) / (tq - 1.08)) ** 2))), QZ(GR)
            s.cena_ralador(t - 1.6)
            s.crua.o.location += Vector((1.6, -.8, 3.2)) * (1 - suave((t - 1.16) / .36))
        k = suave(t / 1.6)
        s.mira(6 - 12 * k, 20 - 8 * k, 12.2 + 1.4 * k, (.10 + .02 * k, 0, 1.42 + .28 * k), 62, 0, .3, 2.6)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
