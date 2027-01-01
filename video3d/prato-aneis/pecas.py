"""Prato de cerâmica com inicial dourada (`Prato`), anel solitário (`Anel`), brinco de laço com pérola (`Brinco`), colar que escorre e se enrola (`Colar`)
e pia redonda de cerâmica com móvel canelado (`pia`). Tudo por parâmetro. Reusa ../porta-joias-tecido/livro.py (correntes, tubos)."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

AQUI = Path(__file__).resolve().parent
_e = importlib.util.spec_from_file_location("livro3d", AQUI.parent / "porta-joias-tecido" / "livro.py")
L = importlib.util.module_from_spec(_e)
_e.loader.exec_module(L)
H, B, K = L.H, L.B, L.K
clamp, suave, sai, mat, vazio, obj, junta, tubo, quad = L.clamp, L.suave, L.sai, L.mat, L.vazio, L.obj, L.junta, L.tubo, L.quad
Z = Vector((0, 0, 1))


def materiais():
    M = {}
    M["louca"] = mat("louca", (.68, .635, .56), .16, Coat_Weight=1.0, Coat_Roughness=.04, Subsurface_Weight=.08, Subsurface_Scale=.05)
    M["ouro"] = mat("ouro", (.86, .52, .17), .20, Metallic=1.0)
    M["letra"] = mat("letra", (.30, .125, .028), .34, Metallic=.40)
    M["borda"] = mat("borda", (.70, .38, .11), .20, Metallic=.95)
    M["rose"] = mat("rose", (.84, .44, .30), .20, Metallic=1.0)
    M["perola"] = mat("perola", (.86, .79, .72), .20, Coat_Weight=1.0, Coat_Roughness=.05)
    M["pedra"] = mat("pedra", (.70, .84, .96), .03, Metallic=.75, Coat_Weight=1.0, Emission_Color=(.75, .9, 1, 1), Emission_Strength=.12)
    M["rosa"] = mat("rosa", (.52, .140, .135), .20, Coat_Weight=.9, Coat_Roughness=.06)
    M["movel"] = mat("movel", (.30, .055, .055), .36, Coat_Weight=.3)
    M["fundo_ralo"] = mat("fundo_ralo", (.004, .002, .002), .9)
    M["agua"] = mat("agua", (.9, .97, 1.0), .02, Alpha=.30, Coat_Weight=1.0, Coat_Roughness=.02)
    M["faisca"] = mat("faisca", (0, 0, 0), 1.0, Emission_Color=(1, .95, .82, 1), Emission_Strength=5.0)
    return M


# ---------------------------------------------------------------- prato (raio 1)
def raio(a):
    """Contorno irregular, feito à mão."""
    return 1 + .030 * np.cos(2 * a + .7) + .020 * np.cos(3 * a - 1.1) + .016 * np.cos(5 * a + .4) + .006 * np.cos(9 * a)


def zs(q):
    """Altura da parte de cima do prato (q = 0 no meio, 1 na beira)."""
    u = np.clip((np.asarray(q, float) - .66) / .34, 0, 1)
    return .060 + .150 * u ** 1.8


POS_L, TAM_L = (.33, -.36), .46


class Prato:
    N = 180
    _m = {}

    def __init__(s, M, letra="A"):
        s.r = vazio("prato")
        s.r.rotation_mode = "QUATERNION"
        a = np.linspace(0, math.tau, s.N, endpoint=False)
        R = raio(a)
        per = [(.02, .030), (.46, .030), (.50, .0), (.57, .0), (.60, .030), (.72, .050), (.86, .100), (.965, .172), (.990, .196), (.992, .208), (.985, .214), (.972, .213)]
        per += [(q, float(zs(q)) + .001) for q in (.955, .92, .88, .83, .78, .73, .69, .64, .5, .3, .02)]
        V = np.concatenate([np.c_[q * R * np.cos(a), q * R * np.sin(a), np.full(s.N, z)] for q, z in per])
        F = [tuple(q) for q in quad(len(per), s.N)] + [tuple(range(s.N))[::-1], tuple(range((len(per) - 1) * s.N, len(per) * s.N))]
        s.o = obj("prato", V, F, M["louca"], s.r, 180)
        s.V = V
        b = obj("filete", *tubo(np.c_[.982 * R * np.cos(a), .982 * R * np.sin(a), np.full(s.N, .206)], .0165, 10, True), M["borda"], s.r, 180)
        d = np.load(AQUI / "letras.npz")
        v = d[letra + "v"].astype(float)
        g = math.radians(8)
        x, y = v[:, 0] * TAM_L, v[:, 1] * TAM_L
        X, Y = POS_L[0] + x * math.cos(g) - y * math.sin(g), POS_L[1] + x * math.sin(g) + y * math.cos(g)
        q = np.hypot(X, Y) / raio(np.arctan2(Y, X))
        l = obj("letra", np.c_[X, Y, zs(q) + v[:, 2] * TAM_L * .55 - .001], d[letra + "f"], M["letra"], s.r, 30)
        s.p = [s.o, b, l]

    def poe(s, loc, q=Quaternion(), esc=1.0):
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, q, (esc,) * 3
        for o in s.p:
            o.hide_render = False

    def apoia(s, q, esc):
        """Altura do centro pra encostar no chão com essa inclinação."""
        n = np.array(q.conjugated() @ Z)
        return -float((s.V @ n).min()) * esc

    def encosta(s, x, y1, beta, esc):
        """Encostado na parede y=y1, pé em z=0, inclinado beta graus."""
        q = Quaternion((1, 0, 0), math.radians(beta))
        V = s.V @ np.array(q.to_matrix()).T * esc
        return Vector((x, y1 - V[:, 1].max(), .006 - V[:, 2].min())), q


# ---------------------------------------------------------------- joias
def brilhante(r, n=8):
    """Brilhante lapidado: mesa, coroa, cintura e pavilhão; eixo z."""
    an = lambda k, m: [math.tau * (i + k) / m for i in range(m)]
    V = [(r * .56 * math.cos(a), r * .56 * math.sin(a), r * .34) for a in an(0, n)]
    V += [(r * .82 * math.cos(a), r * .82 * math.sin(a), r * .20) for a in an(.5, n)]
    V += [(r * math.cos(a), r * math.sin(a), r * .02) for a in an(0, 2 * n)]
    V += [(r * .5 * math.cos(a), r * .5 * math.sin(a), -r * .42) for a in an(.5, n)] + [(0, 0, -r * .82)]
    F = [tuple(range(n))]
    for i in range(n):
        j, b, c = (i + 1) % n, 2 * n, 4 * n
        F += [(i, n + i, j), (j, n + i, n + j), (n + i, b + 2 * i, b + 2 * i + 1), (n + i, b + 2 * i + 1, b + (2 * i + 2) % (2 * n)), (n + i, b + (2 * i + 2) % (2 * n), n + j)]
        F += [(b + 2 * i, c + i, b + 2 * i + 1), (b + 2 * i + 1, c + i, b + (2 * i + 2) % (2 * n)), (c + i, c + j, b + (2 * i + 2) % (2 * n)), (c + i, c + n, c + j)]
    return np.array(V), F


class Anel:
    """Solitário de raio 1 (no plano xy, pedra em +x)."""

    def __init__(s, M, metal="ouro", pedra=.44):
        s.r = vazio("anel")
        s.r.rotation_mode = "QUATERNION"
        n, m = 72, 14
        a, w = np.linspace(0, math.tau, n, endpoint=False), np.linspace(0, math.tau, m, endpoint=False)
        lg = .21 - .05 * np.exp(-(((a + math.pi) % math.tau - math.pi) / .45) ** 2)
        V = np.stack([np.c_[(1 - .05 + .105 * np.cos(w)) * np.cos(x), (1 - .05 + .105 * np.cos(w)) * np.sin(x), g * np.sin(w)] for x, g in zip(a, lg)]).reshape(-1, 3)
        P = [(V, [tuple(q) for q in quad(n, m, True)], "metal")]
        X = lambda v: np.c_[v[:, 2], v[:, 0], v[:, 1]]           # eixo z da pedra vira x
        gv, gf = brilhante(pedra)
        gv = X(gv) + np.array((1.02 + pedra * .82, 0, 0))
        for i in range(4):
            t = math.tau * (i + .5) / 4
            c = [(1.0, .10 * math.cos(t), .10 * math.sin(t)), (1.0 + pedra * .5, pedra * .72 * math.cos(t), pedra * .72 * math.sin(t)),
                 (1.02 + pedra * .84, pedra * 1.02 * math.cos(t), pedra * 1.02 * math.sin(t)), (1.02 + pedra * 1.02, pedra * .92 * math.cos(t), pedra * .92 * math.sin(t))]
            P.append((*tubo(c, .052, 8), "metal"))
        ma = {"metal": M[metal]}
        s.p = [junta("aro", P, ma, s.r, 50), obj("pedra", gv, gf, M["pedra"], s.r, 1)]
        s.V = np.concatenate([p[0] for p in P] + [gv])
        s.topo = Vector((1.02 + pedra * 1.16, 0, 0))

    def apoia(s, q, esc, n=Z):
        return -float((s.V @ np.array(q.conjugated() @ n)).min()) * esc

    def poe(s, loc, q=Quaternion(), esc=.2):
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, q, (esc,) * 3
        for o in s.p:
            o.hide_render = False

    def pedra_em(s):
        return s.r.location + s.r.rotation_quaternion @ (s.topo * s.r.scale[0])


DEITA = math.radians(11)     # inclinação final do anel deitado (apoia no aro e na pedra)


def moeda(u, fim, voltas=5.0, de=1.35):
    """Anel girando feito moeda até deitar: u 0→1; `fim` = pra onde a pedra aponta no fim."""
    u = clamp(u)
    al = DEITA + (de - DEITA) * (1 - u) ** .62 if u < 1 else DEITA
    ph = fim - math.tau * voltas * (1 - u) ** 1.0 * (1 - .45 * u)       # acelera conforme deita
    ps = -(1 - u) * (voltas * .55) * math.tau
    e = Vector((-math.sin(ph), math.cos(ph), 0))
    return Quaternion(e, -al) @ Quaternion(Z, fim + ps)


class Brinco:
    """Lacinho dourado com pérola pendurada, deitado no plano xy (laço em +y)."""

    def __init__(s, M):
        s.r = vazio("brinco")
        s.r.rotation_mode = "QUATERNION"
        P = []
        a = np.linspace(0, math.tau, 40, endpoint=False)
        for l in (-1, 1):
            for k, (c, e) in enumerate(((.095, 0), (.085, .035))):
                x = l * (c + c * np.cos(a)) + l * .012
                P.append((*tubo(np.c_[x, .10 + (.062 - .010 * k) * np.sin(a) * (1 + .55 * np.cos(a)), .045 + .010 * np.sin(2 * a) + e * .6], .016, 8, True), "ouro"))
            P.append((*tubo([(l * .01, .10, .04), (l * .05, .035, .035), (l * .085, -.02, .028)], .015, 8), "ouro"))
        P.append((*L.bolinha((0, .10, .05), .034, 14, (1, 1.2, 1)), "ouro"))
        P.append((*tubo([(0, .08, .05), (0, .02, .07)], .012, 8), "ouro"))
        P.append((*L.bolinha((0, -.055, .088), .088, 28), "perola"))
        s.p = [junta("brinco", P, M, s.r, 60)]
        s.V = np.concatenate([p[0] for p in P])

    def poe(s, loc, q=Quaternion(), esc=1.0):
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, q, (esc,) * 3
        for o in s.p:
            o.hide_render = False


class Colar:
    """Corrente que desce do alto e se enrola no prato. d = quanto já pousou (0 a COMP)."""
    COMP, N = 7.6, 210

    def __init__(s, M):
        s.c = L.Corrente(s.N, False, "elo", .0105)
        s.o = obj("colar", np.zeros((s.c.nv(), 3)) + np.arange(s.c.nv())[:, None] * 1e-5, s.c.faces(), M["ouro"], None, 180, viva=True)
        s.pg = junta("pingente", [(*L.estrela((0, -.10, 0), .135, .045, 5), "ouro"), (*L.aro((0, .045, 0), .032, .010, 18, 8), "ouro")], M, None, 30)
        # espiral no prato: voltas de raio variando, o centro passeia
        a = np.linspace(0, math.tau * 5.1, 1500)
        r = .215 + .075 * np.sin(a * .37 + .4) + .030 * np.sin(a * 1.7)
        x, y = 1.18 * r * np.cos(a) + .045 * np.sin(a * .31), r * np.sin(a) + .040 * np.cos(a * .43)
        z = .020 + .0155 * a / math.tau + .008 * np.sin(a * 2.3)
        P = np.c_[x, y, z] * np.array((1.35, 1.35, 1.0))
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        s.P, s.d = P, d
        s.COMP = float(d[-1])

    def em(s, q):
        return np.array([np.interp(q, s.d, s.P[:, k]) for k in range(3)])

    def poe(s, d, base, t=0.0):
        """base = ponto do prato (z da superfície) no centro da espiral."""
        s.o.hide_render = s.pg.hide_render = False
        u = np.linspace(0, s.COMP, 900)
        d = min(d, s.COMP)
        C = np.c_[[np.interp(np.minimum(u, max(d, 0)), s.d, s.P[:, k]) for k in range(3)]].T
        h = np.maximum(0, u - d)
        bal = np.minimum(h, 1.5)
        C[:, 2] += h
        # a parte no ar vem de um ponto fixo lá no alto: afasta do contato aos poucos
        k = (1 - np.exp(-h * 1.1))[:, None]
        alto = np.c_[.05 * np.sin(h * 2.2 - t * 9) * bal, .03 * np.cos(h * 1.9 - t * 7) * bal]
        C[:, :2] = C[:, :2] * (1 - k) + (alto * 1.0) * k
        V = s.c.v(C + np.array(base))
        s.o.data.vertices.foreach_set("co", V.ravel())
        s.o.data.update()
        # pingente na ponta que desce primeiro
        p, p2 = C[0] + np.array(base), C[6] + np.array(base)
        s.pg.location = p + np.array((0, 0, .045 * clamp(d / .3)))
        if d <= .0:
            q = Quaternion((1, 0, 0), math.pi / 2)
        else:
            u_ = suave(d / .30)
            q = Quaternion((1, 0, 0), math.pi / 2).slerp(Quaternion(Z, 2.0) @ Quaternion((1, 0, 0), .10), u_)
        s.pg.rotation_quaternion = q
        return V


# ---------------------------------------------------------------- pia
CX, CY, RC = 0.0, -.50, 1.20           # centro e raio da cuba
TX, Y0, Y1, TZ = 1.72, -1.86, 1.62, .34   # meio-tampo, frente, fundo, espessura
PAREDE = 1.50                          # frente do espelho de trás
FUNDO_C, RALO = -.72, .17


def zc(r):
    """Altura da cuba a partir do centro dela."""
    q = np.clip(np.asarray(r, float) / (RC - .03), 0, 1.0)
    return FUNDO_C + (-FUNDO_C - .055) * q ** 3.6


def normal_c(r):
    e = .002
    d = float(zc(r + e) - zc(r - e)) / (2 * e)
    n = Vector((-d, 0, 1))             # (radial, _, z)
    return n.normalized()


def pia(M):
    N = 360
    a = np.linspace(0, math.tau, N, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)

    def ret(rec, r0=.22):
        """Retângulo arredondado visto do centro da cuba (raio por ângulo)."""
        x0, x1, y0, y1 = -TX + rec, TX - rec, Y0 + rec, Y1 - rec
        r = max(.03, r0 - rec)
        out = []
        for c, s_ in zip(ca, sa):
            lo, hi = 0.0, 6.0
            for _ in range(30):
                m = (lo + hi) / 2
                x, y = CX + m * c, CY + m * s_
                qx, qy = max(x0 + r - x, x - x1 + r, 0), max(y0 + r - y, y - y1 + r, 0)
                d = x0 <= x <= x1 and y0 <= y <= y1 and math.hypot(qx, qy) <= r
                lo, hi = (m, hi) if d else (lo, m)
            out.append(lo)
        return np.array(out)
    A = [(ret(.10), -TZ), (ret(.03), -TZ + .012), (ret(0.0), -TZ + .05), (ret(0), -.06), (ret(.015), -.022), (ret(.05), -.003), (ret(.09), 0)]
    A += [(np.full(N, RC + .13), 0), (np.full(N, RC + .09), .012), (np.full(N, RC + .05), .016), (np.full(N, RC + .015), .004), (np.full(N, RC - .012), -.022), (np.full(N, RC - .03), -.055)]
    for r in np.r_[np.linspace(RC - .07, .30, 16), [.24, .20, RALO]]:
        A.append((np.full(N, r), float(zc(r))))
    A.append((np.full(N, RALO), -1.05))
    V = np.concatenate([np.c_[CX + r * ca, CY + r * sa, np.full(N, z)] for r, z in A])
    F = [tuple(q) for q in quad(len(A), N)]
    p = [obj("pia", V, F, M["rosa"], None, 50)]
    # ralo dourado
    z = float(zc(.2))
    pr = [(.235, z - .004), (.235, z + .012), (.215, z + .020), (.178, z + .016), (.165, z - .004), (.160, z - .10)]
    b = np.linspace(0, math.tau, 64, endpoint=False)
    V = np.concatenate([np.c_[CX + r * np.cos(b), CY + r * np.sin(b), np.full(64, h)] for r, h in pr])
    p.append(obj("ralo", V, [tuple(q) for q in quad(len(pr), 64)], M["ouro"], None, 50))
    V, F = np.c_[CX + .2 * np.cos(b), CY + .2 * np.sin(b), np.full(64, -1.0)], [tuple(range(64))]
    p.append(obj("escuro", V, F, M["fundo_ralo"], None, 0))
    # espelho de trás com topo arredondado
    c = [(x, z_) for x, z_ in B.rr(2 * TX - .10, 3.0, .30, 12)]
    V = np.array([(x, y, max(-.02, z_ - .18)) for y in (PAREDE, PAREDE + .10) for x, z_ in c])
    n = len(c)
    o = obj("espelho", V, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], M["rosa"], None, 30)
    o.data.validate()
    p.append(o)
    # móvel canelado
    per = B.rr(2 * TX - .34, Y1 - Y0 - .34, .30, 14)
    P = np.array([(x, y, 0) for x, y in per])
    Q = L.reparte(P, 900, True)
    s = np.arange(900) / 900
    t = np.roll(Q, -1, 0) - np.roll(Q, 1, 0)
    nn = np.c_[t[:, 1], -t[:, 0]] / np.linalg.norm(t[:, :2], axis=1)[:, None]
    bo = .055 * np.abs(np.sin(s * math.pi * 74)) ** .8
    q = Q[:, :2] + nn * bo[:, None]
    yc = (Y0 + Y1) / 2
    V = np.concatenate([np.c_[q[:, 0], q[:, 1] + yc, np.full(900, h)] for h in (-TZ + .01, -2.05)])
    p.append(obj("movel", V, [tuple(x) for x in quad(2, 900)], M["movel"], None, 60))
    p.append(H.loft("rodape", [(2 * TX - .5, Y1 - Y0 - .5, .25, -2.2), (2 * TX - .5, Y1 - Y0 - .5, .25, -2.04)], M["ouro"], None))
    p[-1].location = (0, yc, 0)
    # torneira dourada à direita
    c_ = lambda r, h: (2 * r, 2 * r, r, h)
    x, y = .98, 1.05
    p.append(H.loft("torneira", [c_(.17, 0), c_(.17, .03), c_(.10, .05), c_(.085, .07), c_(.085, .50), c_(.06, .54)], M["ouro"], None, liso=40))
    p[-1].location = (x, y, 0)
    d = Vector((CX + .28 - x, CY + .25 - y, 0)).normalized()
    R = .42
    C = [Vector((x, y, .2)), Vector((x, y, .6)), Vector((x, y, .95))] + [Vector((x, y, .95)) + d * (R - R * math.cos(w)) + Z * (R * math.sin(w)) for w in np.linspace(0, math.pi, 26)[1:]]
    C.append(C[-1] - Z * .10)
    p.append(obj("bica", *tubo([tuple(v) for v in C], .060, 18), M["ouro"], None, 60))
    p.append(H.loft("bico", [c_(.072, -.04), c_(.072, .06), c_(.06, .07)], M["ouro"], None, liso=40))
    p[-1].location = C[-1]
    p.append(obj("alavanca", *tubo([(x + .07, y, .30), (x + .22, y - .02, .34), (x + .30, y - .03, .40)], .032, 12), M["ouro"], None, 60))
    return p


def gotinhas(M, n=70, sem=3):
    """Pingos parados na cuba e no tampo."""
    rng = np.random.default_rng(sem)
    P = []
    for _ in range(n):
        a, r = rng.uniform(0, math.tau), rng.uniform(.35, 1.12)
        e = rng.uniform(.010, .030)
        nn = normal_c(r)
        N3 = Vector((nn.x * math.cos(a), nn.x * math.sin(a), nn.z))
        q = np.array(Z.rotation_difference(N3).to_matrix())
        v, f = L.bolinha((0, 0, 0), e, 12, (1, 1 + .5 * rng.random(), .5))
        P.append((v @ q.T + np.array((CX + r * math.cos(a), CY + r * math.sin(a), float(zc(r)))), f, "agua"))
    return [junta("pingos", P, M, None, 180)]


class Faisca:
    """Estrela de 4 pontas virada pra câmera."""

    def __init__(s, M):
        V, F = [], []
        for k in range(4):
            a = math.pi / 2 * k
            b = len(V)
            V += [(math.cos(a + d) * r, math.sin(a + d) * r, 0) for d, r in ((-math.pi / 4, .10), (0, 1.0), (math.pi / 4, .10))] + [(0, 0, 0)]
            F.append((b, b + 1, b + 2, b + 3))
        s.o = obj("agua_faisca", V, F, M["faisca"], None, 0)
        s.o.visible_shadow = s.o.visible_diffuse = s.o.visible_glossy = False

    def poe(s, loc, cam, tam, giro=0.0):
        if tam < .01:
            return
        s.o.hide_render = False
        d = (cam.location - Vector(loc)).normalized()
        s.o.location = Vector(loc) + d * (.05 + .8 * tam)
        s.o.rotation_quaternion = cam.rotation_quaternion @ Quaternion(Z, giro)
        s.o.scale = (tam,) * 3
