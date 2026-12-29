"""Luva de forno de silicone em 3D. Reusa ../alho/cena.py; a luva está em luva.py (malha em luva.npz, feita por molde.py)."""
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mats  # noqa: E402
from luva import Luva, ss  # noqa: E402

H, B = mats.H, mats.B
K, G = H.K, H.G
clamp, suave, sai, mat, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 336
CORTES = [("A", 0.0), ("B", 2.6), ("G", 4.0), ("C", 5.6), ("D", 6.8), ("E", 8.1), ("F", 9.3)]
c_ = lambda r, z: (2 * r, 2 * r, r, z)
UP = Vector((0, 0, 1))
QX, QY, QZ = (lambda g: Quaternion((1, 0, 0), math.radians(g))), (lambda g: Quaternion((0, 1, 0), math.radians(g))), (lambda g: Quaternion((0, 0, 1), math.radians(g)))


def malhas(r):
    return [o for o in r.children_recursive if o.type == "MESH"]


def molas(d, a=9, w=30):
    return math.exp(-d * a) * math.cos(d * w) if d > 0 else 0


def trilho(ch, t):
    """Chaves (t, vetor, para?) com Hermite: passa sem parar, salvo quando para=1."""
    if t <= ch[0][0]:
        return np.array(ch[0][1], float)
    if t >= ch[-1][0]:
        return np.array(ch[-1][1], float)
    i = max(k for k in range(len(ch) - 1) if ch[k][0] <= t)
    P = [np.array(c[1], float) for c in ch]

    def tg(k):
        if ch[k][2] or k in (0, len(ch) - 1):
            return P[k] * 0
        return (P[k + 1] - P[k - 1]) / (ch[k + 1][0] - ch[k - 1][0])
    h = ch[i + 1][0] - ch[i][0]
    u = (t - ch[i][0]) / h
    return P[i] * (2 * u ** 3 - 3 * u * u + 1) + tg(i) * h * (u ** 3 - 2 * u * u + u) + P[i + 1] * (3 * u * u - 2 * u ** 3) + tg(i + 1) * h * (u ** 3 - u * u)


class Fumaca:
    """Baforadas que sobem de um ponto; uma malha só."""

    def __init__(s, M, nome, n=26, sem=1):
        r = np.random.default_rng(sem)
        s.n, s.r = n, r.random((n, 8))
        s.o = bpy.data.objects.new("agua_fumo" + nome, bpy.data.meshes.new("agua_fumo" + nome))
        bpy.context.collection.objects.link(s.o)
        s.o.data.materials.append(M["fumo"])
        s.o.visible_shadow = False

    def poe(s, t, cam, fonte, abre=(.3, .3), forca=.5, sobe=1.5, vida=1.3, tam=1.0, desde=-9.0, ate=99.0):
        """fonte(t) -> ponto de onde a baforada nasceu."""
        q = cam.rotation_quaternion
        cx, cy = np.array(q @ Vector((1, 0, 0))), np.array(q @ Vector((0, 1, 0)))
        V, C = [], []
        for i in range(s.n):
            r = s.r[i]
            fase = (t / vida + i / s.n + r[7] * .02)
            a = (fase % 1) * vida
            nasc = t - a
            if nasc < desde or nasc > ate:
                continue
            ciclo = math.floor(fase)
            r = (r + ciclo * np.array((.37, .61, .23, .47, .11, .73, .29, 0))) % 1
            p = np.array(fonte(nasc)) + np.array(((r[0] - .5) * abre[0] * 2, (r[1] - .5) * abre[1] * 2, 0))
            p += np.array((.16 * math.sin(a * 3.2 + r[2] * 6) * a, .10 * math.sin(a * 2.7 + r[3] * 6) * a, sobe * (.75 + .5 * r[4]) * a * (1 - .22 * a / vida)))
            T = tam * (.22 + .85 * (a / vida) ** .8) * (.7 + .6 * r[5])
            al = forca * clamp(a / .14) * (1 - a / vida) ** 1.3
            an = r[6] * 6 + a * .7
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                e = (cx * (sx * math.cos(an) - sy * math.sin(an)) + cy * (sx * math.sin(an) + sy * math.cos(an))) * T / 2
                V.append(p + e)
                C.append(((sx + 1) / 2, (sy + 1) / 2, al, r[6]))
        me = s.o.data
        me.clear_geometry()
        s.o.hide_render = not V
        if not V:
            return
        me.from_pydata([tuple(v) for v in V], [], [tuple(range(k, k + 4)) for k in range(0, len(V), 4)])
        me.color_attributes.new("fu", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.array(C, "f4").ravel())


class Pano:
    """Pano de prato: dobrado por cima do cabo (k=0) ou voando (k=1)."""
    NA, NB = 34, 60

    def __init__(s, M):
        s.a, s.b = np.meshgrid(np.linspace(-.5, .5, s.NA), np.linspace(-1, 1, s.NB), indexing="ij")
        s.a, s.b = s.a.ravel(), s.b.ravel()
        F = [(i * s.NB + j, i * s.NB + j + 1, (i + 1) * s.NB + j + 1, (i + 1) * s.NB + j) for i in range(s.NA - 1) for j in range(s.NB - 1)]
        s.r = vazio("rpano")
        s.o = obj("agua_pano", np.c_[s.a, s.b, s.a * 0].tolist(), F, M["pano"], 180)
        s.o.parent = s.r
        s.o.data.attributes.new("uvx", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.c_[s.b * 2.6, s.a * 2.2, s.a * 0].astype("f4").ravel())
        md = s.o.modifiers.new("s", "SOLIDIFY")
        md.thickness, md.offset = .035, 1

    def poe(s, k, t=0.0, solto=0.0):
        a, b, r = s.a, s.b, .155
        L = .92                                     # meia altura do pano
        q = np.abs(b) * L
        arco = r * math.pi / 2
        an = np.minimum(q / r, math.pi / 2)
        cai = np.maximum(q - arco, 0)
        sg = np.sign(b)
        cai_ = cai * (.62 + .10 * (sg > 0))
        ond = .055 * np.sin(a * 13 + 1.2 * sg) + .03 * np.sin(a * 23 + sg)
        amp = clamp(1) * np.minimum(cai / .5, 1)
        y = sg * (r * np.sin(an) + amp * (.07 + ond) + .10 * cai * (1 + solto))
        z = r * np.cos(an) - r - cai_ + .05 * np.sin(a * 8) * amp + .10
        x = a * .92 * (1 - .10 * amp)
        P0 = np.c_[x, y, z]
        P1 = np.c_[a * 1.1 + .06 * np.sin(b * 4 + t * 9), b * .86, .20 * np.sin(b * 3.6 - t * 15) + .13 * np.sin(a * 6 + t * 11 + b * 2) - .25 * b * b]
        s.o.data.vertices.foreach_set("co", (P0 * (1 - k) + P1 * k).astype("f4").ravel())
        s.o.data.update()


def frigideira(M):
    r = vazio("frig")
    H.loft("corpo", [c_(.80, 0), c_(.84, .012), c_(.88, .04), c_(1.0, .27), c_(1.012, .30), c_(1.0, .318), c_(.975, .312), c_(.955, .285), c_(.85, .075), c_(.80, .055), c_(.2, .052)], M["ferro"], r, liso=60)
    V, n = [], 0
    est = [(.93, .30, .10, .205), (1.05, .24, .10, .235), (1.25, .185, .095, .265), (1.6, .19, .10, .30), (2.0, .235, .105, .335), (2.35, .27, .105, .365), (2.50, .25, .10, .378), (2.58, .15, .08, .385)]
    for x, w, h, z in est:
        p = B.rr(w, h, h * .48, 8)
        n = len(p)
        V += [(x, y, z + q) for y, q in p]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(est) - 1) for j in range(n)] + [tuple(reversed(range(n))), tuple(range((len(est) - 1) * n, len(est) * n))]
    obj("cabo", V, F, M["ferroq"], 50).parent = r
    return r


def disco(nome, est, m, cores, on=.02, n=96):
    """Disco macio com cor por raio."""
    L, V, C = G.catmull(est, 5), [], []
    for r, z, _ in L:
        for i in range(n):
            a = math.tau * i / n
            k = r * (1 + on * math.sin(3 * a + 1) + on * .5 * math.sin(7 * a))
            V.append((k * math.cos(a), k * math.sin(a), z))
            C.append(cores(r, z, a))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(L) - 1) for j in range(n)] + [tuple(reversed(range(n))), tuple(range((len(L) - 1) * n, len(L) * n))]
    o = obj(nome, V, F, m, 180)
    o.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.array(C, "f4").ravel())
    return o


def panqueca(M):
    def cor(r, z, a):
        m = .5 + .5 * math.sin(9 * a + r * 17) * math.sin(r * 23 + 4 * a)
        q = clamp((r - .50 + .03 * math.sin(5 * a)) / .12)          # anel claro na beirada
        c0, c1 = np.array((.36, .125, .022)) * (.82 + .36 * m), np.array((.80, .50, .19))
        return (*(c0 * (1 - q) + c1 * q), 1)
    r = vazio("panq")
    disco("panq", [(.05, -.07, 0), (.50, -.07, 0), (.63, -.055, 0), (.685, 0, 0), (.63, .055, 0), (.50, .07, 0), (.05, .07, 0)], M["panq"], cor).parent = r
    return r


def fogao(M):
    r = vazio("fogao")
    H.loft("base", [(2.40, 2.40, .22, 0), (2.48, 2.48, .25, .03), (2.48, 2.48, .25, .20), (2.44, 2.44, .23, .235)], M["vidro"], r, liso=40)
    H.loft("boca", [c_(.46, .23), c_(.46, .30), c_(.40, .325), c_(.40, .36), c_(.36, .385), c_(.05, .39)], M["inox"], r, liso=40)
    for k in range(4):
        a = math.radians(-17) + math.pi / 2 * k
        d = Vector((math.cos(a), math.sin(a), 0))
        K.tubo("trempe", [tuple(d * 1.10 + UP * .22), tuple(d * 1.10 + UP * .50), tuple(d * 1.02 + UP * .56), tuple(d * .30 + UP * .56)], .040, M["grelha"], r)
    ch = []
    V, F, n = [], [], 10
    est = [(.0, .0), (.030, .03), (.042, .09), (.030, .17), (.010, .25), (0.001, .29)]
    for q, z in est:
        V += [(max(q, .002) * math.cos(math.tau * i / n), max(q, .002) * math.sin(math.tau * i / n), z) for i in range(n)]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(est) - 1) for j in range(n)]
    me = obj("ch", V, F, M["chama"], 180)
    d = me.data
    bpy.data.objects.remove(me)
    for k in range(26):
        o = poe_malha("chama", d, None, r)
        o.rotation_mode = "QUATERNION"
        a = math.tau * k / 26
        o.location = (.44 * math.cos(a), .44 * math.sin(a), .315)
        o.rotation_quaternion = Quaternion((-math.sin(a), math.cos(a), 0), .95)
        o.visible_shadow = False
        ch.append(o)
    return r, ch


def forno(M):
    r = vazio("forno")
    W, A, P = 4.3, 2.75, 2.5
    x0, x1, z0, z1, e = -W / 2 + .16, W / 2 - .86, .50, A - .22, .0
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    # carcaça: paredes em volta do vão
    H.caixas("casca", [(-W / 2 + .08, 0, A / 2 + .06, .16, P, A - .12), (W / 2 - .43, 0, A / 2 + .06, .86, P, A - .12), (cx, 0, .31, x1 - x0, P, .38), (cx, 0, A - .11, x1 - x0, P, .22), (cx, P / 2 - .05, cz, x1 - x0, .1, z1 - z0)], M["creme"], r)
    H.caixas("vao", [(x0 + .015, -.05, cz, .03, P - .12, z1 - z0), (x1 - .015, -.05, cz, .03, P - .12, z1 - z0), (cx, -.05, z0 + .015, x1 - x0, P - .12, .03), (cx, -.05, z1 - .015, x1 - x0, P - .12, .03), (cx, P / 2 - .12, cz, x1 - x0, .03, z1 - z0)], M["cavid"], r)
    for o in malhas(r):
        if o.name.startswith("casca"):
            b = o.modifiers.new("b", "BEVEL")
            b.width, b.segments = .03, 3
    for z, ys in ((z1 - .14, (-.45, .1, .65)), (z0 + .13, (-.2, .5))):
        for y in ys:
            K.tubo("resist", [(x0 + .05, y, z), (x1 - .05, y, z)], .032, M["resist"], r)
    for q in (-.40, -.05, .30, .65, 1.0):
        K.tubo("grade", [(x0 + .04, q, 1.42), (x1 - .04, q, 1.42)], .014, M["inox"], r)
    for x in (x0 + .05, x1 - .05):
        K.tubo('grade', [(x, -.42, 1.42), (x, 1.05, 1.42)], .014, M['inox'], r)
    for z in (2.18, 1.58, .98):
        k = H.loft("botao", [c_(.20, 0), c_(.21, .02), c_(.20, .16), c_(.17, .19), c_(.03, .195)], M["creme"], r, liso=40)
        k.location, k.rotation_euler = (W / 2 - .43, -P / 2, z), Euler((math.pi / 2, 0, 0)) if k.rotation_mode != "QUATERNION" else (0, 0, 0)
        H.caixas("risco", [(W / 2 - .43, -P / 2 - .197, z + .10, .03, .01, .13)], M["preto"], r)
    for x in (-1.8, 1.8):
        for y in (-.9, .9):
            H.loft("pe", [c_(.10, 0), c_(.12, .13)], M["preto"], r).location = (x, y, 0)
    # porta aberta, deitada
    L = z1 - z0
    H.caixas("porta", [(cx, -P / 2 - L / 2, .44, x1 - x0, L, .07)], M["preto"], r)
    H.caixas("vidroporta", [(cx, -P / 2 - L / 2, .478, x1 - x0 - .4, L - .4, .012)], M["vidro"], r)
    K.tubo("puxador", [(x0 + .4, -P / 2 - L + .1, .42), (x0 + .4, -P / 2 - L - .12, .40), (x1 - .4, -P / 2 - L - .12, .40), (x1 - .4, -P / 2 - L + .1, .42)], .04, M["creme"], r)
    l = bpy.data.lights.new("lforno", "AREA")
    l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", 2.6, 1.2, 90, (1, .42, .12)
    s = bpy.data.objects.new("lforno", l)
    bpy.context.collection.objects.link(s)
    s.parent, s.location = r, (cx, .2, z1 - .22)
    s.visible_camera = False
    return r, s, cx


def bandeja(M, nome, w, d, h, m, m2=None, r=.18, e=.035):
    v = vazio(nome)
    H.loft(nome, [(w * .88, d * .84, r * .8, 0), (w * .90, d * .86, r, .015), (w * .97, d * .96, r, h - .03), (w + .10, d + .10, r + .05, h - .02), (w + .12, d + .12, r + .06, h - .003), (w + .10, d + .10, r + .05, h + .012),
                  (w * .97 - 2 * e, d * .96 - 2 * e, r, h), (w * .90 - 2 * e, d * .86 - 2 * e, r * .9, e + .02), (w * .86 - 2 * e, d * .80 - 2 * e, r * .7, e)], m, v, liso=60)
    if m2:
        H.loft(nome + "d", [(w * .97 - 2 * e - .012, d * .96 - 2 * e - .012, r, h - .01), (w * .90 - 2 * e - .012, d * .86 - 2 * e - .012, r * .9, e + .03), (w * .86 - 2 * e - .012, d * .80 - 2 * e - .012, r * .7, e + .006)], m2, v, tampa0=False, liso=60)
    return v


def pao(M, sem):
    """Pão de queijo: bola achatada, com calombo, dourada em cima."""
    rnd = random.Random(sem)
    f = [rnd.uniform(0, 6) for _ in range(6)]
    V, F, C, n, L = [], [], [], 40, 26
    for i in range(L):
        th = math.pi * (i + .02) / (L - 1 + .04)
        for j in range(n):
            a = math.tau * j / n
            k = 1 + .045 * math.sin(3 * a + f[0]) * math.sin(2 * th + f[1]) + .035 * math.sin(5 * a + f[2] + 3 * th) + .025 * math.sin(9 * a + f[3]) * math.sin(6 * th + f[4])
            z = -math.cos(th)
            V.append((k * math.sin(th) * math.cos(a), k * math.sin(th) * math.sin(a), .80 * k * z if z > 0 else .62 * z))
            q = clamp(.55 + .55 * z + .35 * math.sin(4 * a + f[5]) * math.sin(5 * th + f[0]))
            c = np.array((.86, .56, .20)) * (1 - q) + np.array((.66, .27, .045)) * q
            C.append((*c, 1))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(L - 1) for j in range(n)] + [tuple(reversed(range(n))), tuple(range((L - 1) * n, L * n))]
    o = obj("pao", V, F, M["pao"], 180)
    o.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.array(C, "f4").ravel())
    me = o.data
    bpy.data.objects.remove(o)
    return me


def gancho(M, pai, x, z, m="inox"):
    """Gancho S pendurado no varão; a origem do vazio é o varão."""
    p = [(0, .085 * math.cos(a), .085 * math.sin(a)) for a in np.linspace(-.6, math.pi, 12)] + [(0, -.085, -.2)]
    p += [(0, -.085 - .11 + .11 * math.cos(a), -.30 + .11 * math.sin(a)) for a in np.linspace(0, -math.pi - .2, 14)]
    return K.tubo("gancho", p, .026, M[m], pai)


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = COR
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .90, .80, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .80, .50), 300
    l["contra"].color, l["lado"].color = (1, .92, .82), (.95, .97, 1)
    l["chave"].energy, l["frente"].energy = 600, 300


COR = (.175, .060, .004, 1)


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = mats.cozinha(mats.materiais())
        estudio()
        s.cam = B.camera()
        s.l = Luva(M)
        s.fg, s.chamas = fogao(M)
        s.fg.location = s.FC
        s.fr, s.pq = frigideira(M), panqueca(M)
        s.pano = Pano(M)
        s.fu = [Fumaca(M, str(i), n, i) for i, n in enumerate((30, 22, 26))]
        s.tr = bandeja(M, "trav", 2.05, 1.40, .42, M["traves"], M["travesd"], .30, .05)
        s.fo, s.luzf, s.cx = forno(M)
        s.fo.location = (-s.cx - .1, 1.6, 0)
        s.bj = bandeja(M, "form", 2.45, 1.55, .20, M["forma"], None, .16, .03)
        mp = [pao(M, i) for i in range(4)]
        s.paes = []
        for i in range(4):
            for j in range(2):
                o = poe_malha("pao", mp[(i * 3 + j) % 4], None, s.bj)
                o.rotation_mode = "QUATERNION"
                o.location = (-.84 + .56 * i, -.10 + .52 * j, .17)
                o.rotation_quaternion = QZ(97 * i + 41 * j)
                s.paes.append(o)
        # varão com utensílios
        s.var = vazio("varao")
        K.tubo("varao", [(-9, 0, 0), (9, 0, 0)], .055, M["inox"], s.var)
        s.gan = [vazio("g", s.var) for _ in range(5)]
        for g, x in zip(s.gan, (0, -1.70, 1.72, -2.9, 2.9)):
            g.location = (x, 0, 0)
            gancho(M, g, 0, 0)
        s.ut = []
        for k in range(4):
            u = vazio("ut", s.gan[k + 1])
            u.location = (0, -.195, -.385)
            K.tubo("aro", [(0, .07 * math.sin(a), -.03 + .07 * math.cos(a)) for a in np.linspace(0, math.tau, 20)], .016, M["inox"], u)
            K.tubo("cabo", [(0, 0, -.10), (0, 0, -1.05)], .055, M["pau"], u)
            K.tubo("haste", [(0, 0, -1.0), (0, 0, -1.75)], .028, M["inox"], u)
            if k == 0:                                # concha
                o = H.loft("concha", [c_(.03, -.24), c_(.17, -.20), c_(.27, -.10), c_(.31, .03), c_(.30, .03), c_(.255, -.09), c_(.16, -.18), c_(.03, -.215)], M["inox"], u, liso=60)
                o.location = (0, -.10, -1.88)
                o.rotation_euler = (math.radians(35), 0, 0)
            elif k == 1:                              # espátula
                H.caixas("esp", [((i - 2.5) * .10, 0, -2.10, .055, .03, .62) for i in range(6)] + [(0, 0, -1.78, .555, .03, .10), (0, 0, -2.42, .555, .03, .10)], M["inox"], u)
            else:                                     # batedor
                for q in range(6):
                    a = math.pi * q / 6
                    K.tubo("fio", [(math.cos(a) * .22 * math.sin(math.pi * v) ** .8 * (1 if v < .5 else -1) * (1 if True else 0) * abs(math.cos(math.pi * v)) ** .25, math.sin(a) * .22 * math.sin(math.pi * v) ** .8 * (1 if v < .5 else -1) * abs(math.cos(math.pi * v)) ** .25, -1.7 - .75 * math.sin(math.pi * v)) for v in np.linspace(0, 1, 41)], .013, M["inox"], u)
            s.ut.append(u)
        s.grupos = [malhas(x) for x in (s.fg, s.fr, s.pq, s.pano.r, s.tr, s.fo, s.bj, s.var)]
        s.tudo = [o for g in s.grupos for o in g] + s.l.pecas() + [f.o for f in s.fu]

    def pose(s, f):
        bpy.context.scene.cycles.transparent_max_bounces = 128
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        s.luzf.hide_render = nome != "D"
        s.l.r.scale = (1, 1, 1)
        s.brasa(0)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, *rs):
        for r in rs:
            for o in (r if isinstance(r, list) else malhas(r)):
                o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=2.2):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def brasa(s, v):
        s.M["ferroq"].node_tree.nodes["brasa"].outputs[0].default_value = v

    def queima(s, v):
        s.M["pano"].node_tree.nodes["queima"].outputs[0].default_value = v

    # ------------------------------------------------ fogão
    FC, AZF = Vector((-.25, .45, 0)), -62
    ZF = .605

    def base_frig(s, z=0.0, pitch=0.0, dx=0.0):
        """Matriz da frigideira: empina em volta do pulso."""
        q = QZ(s.AZF)
        p = Vector((3.1, 0, .35))
        r = QY(pitch)
        return Matrix.Translation(s.FC + UP * (s.ZF + z)) @ q.to_matrix().to_4x4() @ Matrix.Translation(Vector((dx, 0, 0)) + p) @ r.to_matrix().to_4x4() @ Matrix.Translation(-p)

    def bota(s, o, m):
        o.location, o.rotation_quaternion, _ = m.decompose()

    def pega_cabo(s, m, sobe=0.0):
        """Luva por cima do cabo, dedão do lado da câmera: matriz da luva."""
        dz = Vector((-1, 0, -.095)).normalized()
        y = Vector((0, 0, -1))
        y = (y - dz * y.dot(dz)).normalized()
        x = y.cross(dz)
        R = Matrix((x, y, dz)).transposed().to_4x4()
        return m @ Matrix.Translation(Vector((3.36, -.13, .425 + .43 + sobe))) @ R

    def chama(s, t):
        rnd = random.Random(int(t * FPS + .5))
        for k, o in enumerate(s.chamas):
            q = 1 + .22 * math.sin(t * 31 + k * 2.4) + .14 * math.sin(t * 53 + k * 1.1)
            o.scale = (1.15, 1.15, 1.25 * q)

    P0 = dict(loc=(1.50, -1.45, 1.62), z=(-.46, .20, .86), y=(-.80, .35, -.45))

    @staticmethod
    def mq(loc, z, y):
        z, y = Vector(z).normalized(), Vector(y)
        y = (y - z * y.dot(z)).normalized()
        return Matrix.Translation(Vector(loc)) @ Matrix((y.cross(z), y, z)).transposed().to_4x4()

    def luva_por(s, ch, t):
        """ch = [(t, matriz, para?)]: posição e giro lisos entre chaves."""
        L, Q, ant = [], [], None
        for tt, m, p in ch:
            l, q, _ = m.decompose()
            if ant and q.dot(ant) < 0:
                q = -q
            ant = q
            L.append((tt, tuple(l), p))
            Q.append((tt, tuple(q), p))
        s.l.r.location = trilho(L, t)
        s.l.r.rotation_quaternion = Quaternion(trilho(Q, t)).normalized()

    TAPA, PEGA = .46, 1.02
    PULOS = ((1.62, 2.36), (2.62, 3.28))

    def frig_em(s, t):
        z = trilho([(1.10, (0, 0), 1), (1.40, (.55, 5), 1), (1.52, (.40, 7), 0), (1.62, (.85, -13), 0), (1.80, (1.02, -8), 1), (2.20, (.78, 1), 0), (2.36, (.70, 1), 0), (2.44, (.58, 1), 1),
                    (2.52, (.50, 5), 0), (2.62, (.90, -12), 0), (2.80, (1.02, -8), 1), (3.12, (.76, 0), 0), (3.28, (.70, 0), 0), (3.36, (.60, 0), 1), (3.6, (.68, 0), 1)], t)
        return s.base_frig(z[0], z[1])

    def tomadaA(s, t):
        """Cabo em brasa queimando o pano; a luva dá um tapa no pano, pega o cabo e vira a panqueca."""
        s.liga(s.fg, s.fr, s.pq, s.pano.r, s.l.pecas())
        s.chama(t)
        m = s.frig_em(t)
        s.bota(s.fr, m)
        s.brasa(2.3 * (1 - .75 * suave((t - 1.0) / 1.2)))
        # panqueca
        P = lambda q: s.frig_em(q) @ Vector((0, 0, .135))
        s.pq.location, s.pq.rotation_quaternion = P(t), m.to_quaternion()
        am = 1
        for i, (a, b) in enumerate(s.PULOS):
            if a <= t < b:
                u = (t - a) / (b - a)
                g = 23.0
                p = P(a).lerp(P(b), u)
                p.z += g / 2 * (t - a) * (b - t)
                s.pq.location = p
                eixo = QZ(s.AZF) @ Vector((0, 1, 0))
                s.pq.rotation_quaternion = Quaternion(eixo, -math.pi * (3 if i == 0 else 3) * u) @ s.frig_em(a).to_quaternion().slerp(s.frig_em(b).to_quaternion(), u)
                am = 1 + .10 * math.sin(math.pi * u)
            elif t >= b:
                am = 1 - .35 * molas(t - b, 10, 30) if t - b < .5 else am
        s.pq.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)
        # pano
        s.queima(.66 + .34 * clamp(t / .5))
        base = s.base_frig() @ Matrix.Translation((1.72, 0, .385))
        d = t - s.TAPA
        if d < 0:
            s.pano.poe(0)
            s.bota(s.pano.r, base)
        else:
            s.pano.poe(suave(d / .16), d)
            l, q, _ = base.decompose()
            s.pano.r.location = l + Vector((-6.4 * d, -.6 * d, 5.0 * d - 6 * d * d + .15 * clamp(d / .1)))
            s.pano.r.rotation_quaternion = Quaternion(Vector((.3, 1, .2)).normalized(), -7.5 * d) @ q
            if d > .9:
                for o in malhas(s.pano.r):
                    o.hide_render = True
        # luva
        C0 = s.mq(**s.P0)
        tapa = s.mq((1.62, -1.75, 1.35), (-.80, .30, .10), (-.55, .10, -.60))
        passa = s.mq((.85, -2.05, 1.80), (-.86, .52, .25), (-.5, -.1, -.80))
        cima = s.pega_cabo(s.base_frig(), .85)
        ped = s.pega_cabo(m if t >= s.PEGA else s.base_frig())
        if t < s.PEGA:
            s.luva_por([(-.25, s.mq((2.2, -1.8, 1.85), (-.42, .20, .88), s.P0["y"]), 0), (0, C0, 0), (.20, s.mq((1.72, -1.60, 1.95), (-.35, .15, .92), (-.8, .35, -.3)), 1), (s.TAPA, tapa, 0), (.60, passa, 0), (.82, cima, 1), (s.PEGA, ped, 0)], t)
        else:
            s.bota(s.l.r, ped)
        g = suave((t - s.PEGA + .10) / .22)
        s.l.dobra(1.45 * g, .95 * g, .06 * (1 - g), 1)
        ap = 1 - .05 * molas(t - s.PEGA, 9, 30) if t > s.PEGA else 1
        s.l.r.scale = (ap, ap, 1)
        s.camA(t)
        s.fumo_fogao(t, ate=s.TAPA)

    def camA(s, t):
        k = suave(t / 2.7)
        tr = .05 * molas(t - s.TAPA, 9, 70) + .06 * molas(t - s.PEGA, 9, 70) + .05 * molas(t - 2.36, 9, 60) + .05 * molas(t - 3.28, 9, 60)
        s.mira(-10 + 20 * k, 27 - 5 * k, 12.4 - .3 * k, (.40, -.35, 1.12 + .42 * suave((t - 1.1) / .8) + tr), 62)

    def fumo_fogao(s, t, desde=-9.0, ate=99.0):
        p = s.base_frig() @ Vector((1.72, 0, .55))
        s.fu[0].poe(t, s.cam, lambda q: p, (.32, .32), .85, 1.7, 1.15, 1.25, desde, ate)
        s.fu[1].poe(t, s.cam, lambda q: s.frig_em(q) @ Vector((0, 0, .25)) if CORTES[0][1] <= t < CORTES[1][1] and s.modo == "A" else s.base_frig() @ Vector((0, 0, .25)), (.6, .6), .30, 1.2, 1.3, 1.2)

    modo = "A"

    # ------------------------------------------------ luva em pé
    def em_pe(s, t, giro=0.0):
        s.liga(s.l.pecas(False))
        ti = .20
        d = t - ti
        z = 3.2 * (1 - clamp(t / ti) ** 2) if d < 0 else 0
        am = 1 - .16 * molas(d, 8, 26) if d > 0 else 1.05
        s.l.r.rotation_quaternion = QZ(giro) @ QY(-6.1)
        s.l.r.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)
        s.l.r.location = (-.05, 0, .82 * am + z)
        return d

    def tomadaB(s, t):
        """Cai rodopiando e para em pé, inteira."""
        d = s.em_pe(t, -20 + 30 * suave(t / 1.4) - 360 * (1 - clamp(t / .34)) ** 2 * (t < .34))
        s.l.dobra((.22 * abs(molas(d, 5, 14)) if d > 0 else 0) + .75 * math.sin(math.pi * clamp((t - .62) / .60) * 2) ** 2 * (t > .62), 0, .10 * molas(d, 6, 18) if d > 0 else 0, 1, lambda m: np.full(len(m), .9))
        k = suave(t / 1.4)
        s.mira(-14 + 14 * k, 10 - 2 * k, 11.6 - 1.4 * k, (.05, 0, 1.55 + .05 * molas(d, 9, 70)), 62, -2 + 2 * k)

    def tomadaG(s, t):
        """De perto: o relevo afunda e brota em onda pela palma, duas vezes."""
        s.em_pe(9, 10 - 20 * suave(t / 1.6))
        s.l.r.location.z = .82

        def onda(m):
            r = np.ones(len(m))
            for t0 in (.10, .80):
                u = (t - t0) - (m - .1) * .30
                r = np.where(u < 0, r, 1 + 2.8 * np.exp(-u.clip(0) * 6) * np.sin(np.minimum(u.clip(0) * 12, math.pi)))
            return np.where((t - .10) - (m - .1) * .30 < 0, -.35, r)
        ap = 1 + .10 * math.sin(math.pi * clamp((t - .72) / .25))
        s.l.dobra(0, 0, .03 * math.sin(t * 5), 1, onda, ap)
        k = suave(t / 1.6)
        s.mira(-26 + 44 * k, 4 + 6 * k, 6.9 - .5 * k, (.10, 0, 1.90 + .22 * k), 62, 5 - 8 * k, .5, 2.8)

    def tomadaC(s, t):
        """Travessa lisa na palma, inclinada: não sai do lugar."""
        s.liga(s.tr, s.l.pecas())
        inc = trilho([(0, (0,), 1), (.14, (0,), 1), (.50, (36,), 1), (.88, (-28,), 1), (1.25, (0,), 1)], t)[0]
        ti = .12
        d = t - ti
        h = 1.6 * (1 - clamp((t + .10) / (ti + .10)) ** 2) if d < 0 else 0
        m = Matrix.Translation((0, 0, 1.75 - .10 * (molas(d, 9, 26) if d > 0 else 0))) @ QZ(-18).to_matrix().to_4x4() @ QX(inc).to_matrix().to_4x4()
        s.bota(s.l.r, m @ Matrix.Translation((1.15, .05, 0)) @ s.mq((0, 0, 0), (-1, 0, 0), (0, 0, 1)))
        s.l.dobra(0, 0, 0, 1)
        s.bota(s.tr, m @ Matrix.Translation((-.28, 0, .340 + h)))
        k = suave(t / 1.2)
        s.mira(14 - 22 * k, 13, 11.6 - .5 * k, (.25, 0, 1.80), 62)

    # ------------------------------------------------ forno
    def tomadaD(s, t):
        """Puxa a forma do forno; os pães de queijo estufam em onda."""
        s.liga(s.fo, s.bj, s.l.pecas())
        y = trilho([(0, (1.15,), 1), (.06, (1.15,), 1), (.70, (-1.50,), 1), (2, (-1.68,), 1)], t)[0]
        z = trilho([(0, (1.45,), 1), (.06, (1.45,), 1), (.16, (1.53,), 0), (.70, (1.72,), 1), (2, (1.76,), 1)], t)[0]
        m = Matrix.Translation((-.1, y, z)) @ QX(4 * molas(t - .70, 5, 16) if t > .70 else 0).to_matrix().to_4x4()
        s.bota(s.bj, m)
        s.bota(s.l.r, m @ s.mq((.25, -2.44, -.35), (-.10, 1, 0), (0, 0, 1)))
        s.l.dobra(2.6, 0, 0, 1)
        for i, o in enumerate(s.paes):
            tb = .40 + .035 * (i // 2) * 2 + .03 * (i % 2)
            u = B.mola(max(0, t - tb) * 1.6, 5, 1.3)
            r = .165 + .085 * u
            pulo = .30 * math.sin(math.pi * clamp((t - tb) / .26)) if t > tb else 0
            am = 1 - .16 * molas(t - tb - .26, 10, 30) if t > tb + .26 else 1
            o.scale = (r / math.sqrt(am), r / math.sqrt(am), r * am)
            o.location.z = .035 + .60 * r * am + pulo
        k = suave(t / 1.3)
        s.mira(-26 + 14 * k, 23 + 3 * k, 14.8 - 1.8 * k, (.12, -.35 - .8 * k, 1.50), 62)
        s.fu[2].poe(t + 2, s.cam, lambda q: (-.1, trilho([(2, (1.15,), 1), (2.06, (1.15,), 1), (2.70, (-1.50,), 1), (4, (-1.68,), 1)], q)[0], 1.75), (.9, .5), .42, 1.5, 1.1, 1.3)

    # ------------------------------------------------ varão
    def tomadaE(s, t):
        """Voa pro gancho e fica balançando."""
        s.liga(s.var, s.l.pecas(False))
        s.var.location = (0, 0, 3.75)
        ti = .26
        d = t - ti
        alvo = Vector((0, -.195, 3.75 - .385))         # fundo do gancho
        if d < 0:
            u = clamp(t / ti)
            p, a = Vector((.75 * (1 - u), -3.0 * (1 - u), -1.9 * (1 - u) + .75 * math.sin(math.pi * u))), -40 * (1 - u) + 13 * u
        else:
            p, a = Vector((0, 0, 0)), 13 * math.exp(-d * 1.1) * math.cos(d * 7.2)
        q = QY(a) @ QZ(14 * math.exp(-max(d, 0) * 1.2) * math.cos(max(d, 0) * 4)) @ QX(180)
        s.l.dobra(.10 * molas(d, 3, 9) if d > 0 else 0, 0, .10 * molas(d, 4, 12) if d > 0 else .1, 1)
        s.l.r.rotation_quaternion = q
        s.l.r.location = alvo + p - q @ Vector((0, s.ALCA[1], s.ALCA[2]))
        for k, (u, w, am) in enumerate(zip(s.ut, (6.4, 6.9, 6.0, 6.6), (-5, -5, -6, -6))):
            u.rotation_quaternion = QY(am * math.exp(-max(0, d - .05) * 1.3) * math.sin((d - .05) * w) if d > .05 else 0)
        k = suave(t / 1.6)
        s.mira(-12 + 17 * k, 5, 12.4 - .5 * k, (.0, 0, 2.05 + .04 * molas(d, 9, 70)), 62)

    ALCA = (0, .42, -1.03)

    # ------------------------------------------------ volta ao começo
    def tomadaF(s, t):
        """Lá vem o pano de prato de novo: cai no cabo, começa a queimar e a luva chega (= quadro 0)."""
        s.liga(s.fg, s.fr, s.pq, s.pano.r)
        fim = (TOTAL / FPS) - dict(CORTES)["F"]
        r = t - fim                                    # tempo antes do quadro 0
        s.chama(r)
        s.bota(s.fr, s.base_frig())
        s.brasa(2.3)
        s.pq.location, s.pq.rotation_quaternion, s.pq.scale = s.base_frig() @ Vector((0, 0, .135)), QZ(s.AZF), (1, 1, 1)
        s.queima(.66 * clamp((t - .55) / (fim - .55)) - .12 * (1 - clamp((t - .55) / .6)))
        base = s.base_frig() @ Matrix.Translation((1.72, 0, .385))
        l, q, _ = base.decompose()
        ti = .42
        u = clamp(t / ti)
        s.pano.poe(1 - suave((t - .26) / .20), t)
        s.pano.r.location = l + Vector((-1.6 * (1 - u), .4 * (1 - u), 3.6 * (1 - u * u)))
        s.pano.r.rotation_quaternion = Quaternion((.2, .9, .3), 2.2 * (1 - u) ** 1.2) @ q
        tl = -.62
        if r > tl:
            s.liga(s.l.pecas())
            a = s.mq((4.6, -2.6, 3.1), (-.30, .20, .92), (-.8, .35, -.35))
            s.luva_por([(tl, a, 0), (-.25, s.mq((2.2, -1.8, 1.85), (-.42, .20, .88), s.P0["y"]), 0), (0, s.mq(**s.P0), 0), (.20, s.mq((1.72, -1.60, 1.95), (-.35, .15, .92), (-.8, .35, -.3)), 1)], r)
        s.l.dobra(0, 0, .06, 1)
        k = suave(t / fim)
        s.mira(-26 + 16 * k, 21 + 6 * k, 11.2 + 1.2 * k, (.30 * k + .10, -.35, 1.12 + .05 * molas(t - ti, 9, 60)), 62)
        s.modo = "F"
        s.fumo_fogao(r, desde=.6 - fim)
        s.modo = "A"


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
