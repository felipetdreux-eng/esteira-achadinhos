"""Prateleira elevada de bancada (dois andares, vão livre embaixo) em 3D. Reusa ../prateleira-pia/cena.py."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
from mathutils import Euler, Quaternion, Vector

_e = importlib.util.spec_from_file_location("pratpia", Path(__file__).resolve().parents[1] / "prateleira-pia" / "cena.py")
R = importlib.util.module_from_spec(_e)
_e.loader.exec_module(R)
P, H, B, K = R.P, R.H, R.B, R.K
clamp, suave, sai, mat, obj, vazio, Item, chanfra, batida = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, P.Item, R.chanfra, R.batida

FPS = 30
TOTAL = 321
CORTES = [("A", 0.0), ("B", 2.7), ("C", 5.1), ("D", 7.2), ("E", 9.0)]
TPZ, TD0 = 3.0, 2.9                               # na linha do tempo de `acao`: pizza, começo da cena D
LARG, PROF, Z1, Z2 = 2.96, 1.14, .92, 1.80      # topo de cada andar
NP = 6
ZC, YR = 1.72, .66                               # altura da bancada; centro da prateleira
c_ = lambda r, z: (2 * r, 2 * r, r, z)
QX, QZ = (lambda a: Quaternion((1, 0, 0), a)), (lambda a: Quaternion((0, 0, 1), a))
TR = .80                                         # prateleira bate na bancada


def materiais():
    M = R.materiais()
    M["placa"] = mat("placa", (.66, .66, .65), .28, Coat_Weight=.4, Coat_Roughness=.12)
    M["cromo"] = mat("cromo", (.52, .53, .55), .16, Metallic=.75, Coat_Weight=.6, Coat_Roughness=.08)
    M["barro"] = mat("barro", (.33, .066, .020), .42, Coat_Weight=.35, Coat_Roughness=.25)
    M["creme"] = mat("cremep", (.80, .66, .43), .26, Coat_Weight=.7, Coat_Roughness=.10)
    M["cobre"] = P.bump(mat("cobre", (.60, .24, .13), .20, Metallic=.80, Coat_Weight=.4, Coat_Roughness=.1), 16, .22, .02)
    M["cobredentro"] = mat("cobredentro", (.62, .55, .48), .3, Metallic=.5)
    M["latao"] = mat("latao", (.72, .45, .12), .25, Metallic=.6)
    M["azulp"] = mat("azulp", (.018, .16, .25), .16, Coat_Weight=.8, Coat_Roughness=.06)
    M["coral"] = mat("coral", (.80, .17, .11), .16, Coat_Weight=.8, Coat_Roughness=.06)
    M["louca"] = mat("loucab", (.86, .84, .80), .14, Coat_Weight=.8, Coat_Roughness=.06)
    M["mostarda"] = mat("mostardap", (.74, .36, .025), .16, Coat_Weight=.8, Coat_Roughness=.06)
    M["vidro"] = mat("vidro", (.95, .98, 1), .03, Alpha=.09, Coat_Weight=.7, Coat_Roughness=.02)
    M["pedra"] = P.bump(mat("pedra", (.70, .60, .48), .22, Coat_Weight=.5), 60, .04, .004)
    M["movel"] = mat("movel", (.30, .135, .050), .42, Coat_Weight=.25)
    M["porta"] = mat("porta", (.40, .19, .075), .40, Coat_Weight=.25)
    for n, c in dict(lentilha=(.62, .070, .008), milho=(.72, .30, .010), ervilha=(.085, .13, .008)).items():
        M[n] = mat(n, c, .5, Coat_Weight=.3)
    M["massa"] = P.bump(mat("massa", (.80, .52, .24), .75, Subsurface_Weight=.15, Subsurface_Scale=.05), 9, .25, .02)
    M["molho"] = mat("molho", (.55, .030, .008), .22, Coat_Weight=.6)
    M["queijo"] = mat("queijo", (.92, .68, .24), .4, Coat_Weight=.3)
    M["pepe"] = P.bump(mat("pepe", (.52, .050, .025), .35, Coat_Weight=.5), 22, .3, .01)
    M["manj"] = mat("manj", (.035, .20, .020), .35, Coat_Weight=.4)
    return M


class Rack:
    """Prateleira: base com painel lateral, tubos cromados, dois andares de placas."""

    def __init__(s, M):
        s.r = vazio("rack")
        s.baixo, s.alto = vazio("baixo", s.r), vazio("alto", s.r)
        for v in (s.baixo, s.alto):
            v.rotation_mode = "QUATERNION"
        px, py = LARG / 2 - .095, PROF / 2 - .085
        for lx in (-1, 1):
            for ly in (-1, 1):
                H.loft("pe", [c_(.064, 0), c_(.074, .012), c_(.074, .305), c_(.066, .318)], M["placa"], s.baixo, liso=40).location = (lx * px, ly * py, 0)
                H.loft("tubo", [c_(.047, .30), c_(.047, Z1 - .07)], M["cromo"], s.baixo, liso=60).location = (lx * px, ly * py, 0)
                H.loft("tubo", [c_(.047, Z1 - .06), c_(.047, Z2 - .07)], M["cromo"], s.alto, liso=60).location = (lx * px, ly * py, 0)
                H.loft("aro", [c_(.062, Z1 - .001), c_(.062, Z1 + .010), c_(.054, Z1 + .016)], M["placa"], s.baixo, liso=40).location = (lx * px, ly * py, 0)
                H.loft("botao", [c_(.040, Z2 - .001), c_(.040, Z2 + .003), c_(.034, Z2 + .006)], M["placa"], s.alto, liso=40).location = (lx * px, ly * py, 0)
            chanfra(H.caixas("painel", [(lx * px, 0, .145, .050, 2 * py - .06, .25)], M["placa"], s.baixo), .012)
        passo = LARG / NP
        s.pl = {}
        for a, (z, v) in enumerate(((Z1, s.baixo), (Z2, s.alto))):
            for i in range(NP):
                o = H.loft("placa", [(passo - .034, PROF - .022, .024, z - .082), (passo - .010, PROF, .034, z - .070), (passo - .010, PROF, .034, z - .010), (passo - .030, PROF - .020, .026, z)], M["placa"], v, liso=50)
                o.rotation_mode = "QUATERNION"
                o.location.x = (i - (NP - 1) / 2) * passo
                s.pl[a, i] = o
            for ly in (-1, 1):                     # trilho cromado e luva de ajuste
                K.tubo("trilho", [(-px, ly * (py - .03), z - .062), (px, ly * (py - .03), z - .062)], .022, M["cromo"], v)
            l = H.loft("luva", [c_(.038, 0), c_(.046, .008), c_(.046, .10), c_(.038, .108)], M["placa"], v, liso=40)
            l.rotation_euler = Euler((0, math.radians(90), 0))
            l.location = (-passo - .054, -(PROF / 2 - .012), z - .046)
        for v, n, k in ((s.baixo, "aro", 0), (s.alto, "botao", 1)):      # anéis andam junto com a placa da ponta
            for o in [o for o in v.children if o.name.split(".")[0] == n]:
                p = s.pl[k, 0 if o.location.x < 0 else NP - 1]
                o.location.x -= p.location.x
                o.parent = p
        s.p_ = [o for o in s.r.children_recursive if o.type == "MESH"]

    def zera(s):
        s.r.location, s.r.rotation_quaternion, s.r.scale = (0, 0, 0), Quaternion(), (1, 1, 1)
        s.baixo.location, s.alto.location = (0, 0, 0), (0, 0, 0)
        for o in s.pl.values():
            o.location.y = o.location.z = 0
            o.rotation_quaternion = Quaternion()

    def pecas(s):
        return s.p_


def alcas(m, r, raio, z, esc=.10):
    for l in (-1, 1):
        K.tubo("alca", [(l * (raio - .012 + esc * math.sin(math.pi * k / 12)), -.13 + .26 * k / 12, z) for k in range(13)], .023, m, r)


def terra(M):
    it = Item("terra")
    H.loft("corpo", [c_(.30, 0), c_(.36, .02), c_(.44, .12), c_(.465, .22), c_(.455, .32), c_(.42, .40), c_(.425, .435), c_(.41, .44), c_(.39, .40), c_(.30, .06)], M["barro"], it.r, liso=60)
    H.loft("tampa", [c_(.415, .438), c_(.42, .455), c_(.33, .50), c_(.18, .535), c_(.065, .55), c_(.055, .575), c_(.085, .605), c_(.08, .64), c_(.03, .655)], M["barro"], it.r, liso=60)
    alcas(M["barro"], it.r, .435, .37, .085)
    return it


def creme(M):
    it = Item("creme")
    H.loft("corpo", [c_(.40, 0), c_(.435, .015), c_(.45, .06), c_(.45, .44), c_(.462, .455), c_(.43, .462), c_(.42, .42), c_(.40, .06)], M["creme"], it.r, liso=50)
    H.loft("tampa", [c_(.455, .458), c_(.458, .475), c_(.38, .515), c_(.20, .545), c_(.03, .552)], M["creme"], it.r, liso=60)
    K.tubo("arco", [(-.10 * math.cos(a), 0, .54 + .12 * math.sin(a)) for a in [math.pi * k / 14 for k in range(15)]], .024, M["creme"], it.r)
    alcas(M["creme"], it.r, .445, .36)
    return it


def cobre(M):
    it = Item("cobre")
    H.loft("corpo", [c_(.42, 0), c_(.45, .02), c_(.462, .07), c_(.462, .44), c_(.474, .455), c_(.468, .465), c_(.452, .46)], M["cobre"], it.r, tampa1=False, liso=50)
    H.loft("dentro", [c_(.40, .03), c_(.445, .07), c_(.452, .46)], M["cobredentro"], it.r, tampa1=False, liso=50)
    alcas(M["latao"], it.r, .455, .38)
    return it


def lata(M):
    it = Item("lata")
    H.loft("corpo", [c_(.25, 0), c_(.275, .015), c_(.28, .05), c_(.28, .45), c_(.27, .465)], M["louca"], it.r, liso=50)
    H.loft("tampa", [c_(.292, .462), c_(.297, .475), c_(.297, .525), c_(.285, .54), c_(.10, .543)], M["coral"], it.r, liso=50)
    return it


def tigelas(M):
    it = Item("tig")
    p = [c_(.19, 0), c_(.21, .02), c_(.34, .13), c_(.40, .28), c_(.405, .305), c_(.385, .305), c_(.32, .15), c_(.18, .045)]
    H.loft("t1", p, M["azulp"], it.r, liso=60)
    H.loft("t2", [(w * .93, d * .93, r * .93, z + .085) for w, d, r, z in p], M["louca"], it.r, liso=60)
    return it


def prato(m):
    it = Item("prato")
    H.loft("prato", [c_(.21, 0), c_(.26, .010), c_(.40, .046), c_(.405, .056), c_(.39, .058), c_(.25, .022), c_(.18, .018)], m, it.r, liso=60)
    return it


def caneca(m):
    it = Item("caneca")
    H.loft("corpo", [c_(.13, 0), c_(.155, .012), c_(.165, .05), c_(.165, .32), c_(.158, .33), c_(.150, .32), c_(.150, .05), c_(.12, .03)], m, it.r, liso=50)
    K.tubo("asa", [(.155 + .10 * math.sin(math.pi * k / 12), 0, .07 + .19 * k / 12) for k in range(13)], .022, m, it.r)
    return it


def pote(M, grao, sem):
    """Pote de vidro com tampa de madeira e grãos de verdade."""
    it, rnd = Item("pote"), random.Random(sem)
    H.loft("vidro", [c_(.150, 0), c_(.165, .012), c_(.168, .04), c_(.168, .43), c_(.160, .45)], M["vidro"], it.r, liso=50)
    H.loft("tampa", [c_(.170, .445), c_(.176, .455), c_(.176, .515), c_(.166, .527)], M["madeira"], it.r, liso=40)
    H.loft("miolo", [c_(.135, .02), c_(.138, .30), c_(.06, .31)], M[grao], it.r, liso=50)
    V, F, r = [], [], .021
    oct_ = [(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    fo = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]
    pts = []
    nl = 9
    for l in range(nl):
        for i in range(24):
            a = math.tau * (i + .5 * (l % 2)) / 24 + rnd.uniform(-.06, .06)
            pts.append((.139 * math.cos(a), .139 * math.sin(a), .035 + l * .034 + rnd.uniform(-.006, .006)))
    for _ in range(90):
        a, q = rnd.uniform(0, math.tau), .135 * math.sqrt(rnd.random())
        pts.append((q * math.cos(a), q * math.sin(a), .322 + rnd.uniform(-.008, .012)))
    for p in pts:
        b, k, q = len(V), r * rnd.uniform(.9, 1.1), Euler([rnd.uniform(0, 6) for _ in range(3)]).to_quaternion()
        V += [tuple(Vector(p) + q @ Vector(o) * k) for o in oct_]
        F += [tuple(b + i for i in f) for f in fo]
    g = obj("graos", V, F, M[grao], 180)
    g.modifiers.new("s", "SUBSURF").render_levels = 1
    g.parent = it.r
    return it


def ilha(M):
    """Bancada solta: tampo de pedra e móvel com portas."""
    W, y0, y1 = 3.98, -1.52, 1.36
    L = [chanfra(H.caixas("tampo", [(0, (y0 + y1) / 2, ZC - .07, W, y1 - y0, .14)], M["pedra"], None), .022),
         chanfra(H.caixas("movel", [(0, (y0 + y1) / 2 + .02, (ZC - .14 + .16) / 2, W - .16, y1 - y0 - .20, ZC - .14 - .16)], M["movel"], None), .015),
         H.caixas("rodape", [(0, .08, .08, W - .36, y1 - y0 - .4, .16)], M["movel"], None)]
    w = (W - .16) / 3
    L.append(chanfra(H.caixas("portas", [((i - 1) * w, y0 + .105, (ZC + .02) / 2, w - .05, .04, ZC - .40) for i in range(3)], M["porta"], None), .012))
    for i in range(3):
        L.append(K.tubo("pux", [((i - 1) * w - .20, y0 + .035, ZC - .33), ((i - 1) * w + .20, y0 + .035, ZC - .33)], .018, M["latao"], None))
    return L


class Pizza:
    """Tábua, massa que faz ploft, molho que se espalha e cobertura chovendo."""

    def __init__(s, M):
        rnd = random.Random(8)
        s.tab = Item("tabua")
        H.loft("tab", [c_(.70, 0), c_(.72, .012), c_(.72, .05), c_(.70, .062)], M["madeira"], s.tab.r, liso=40)
        s.mas = Item("massa")
        n, V, F = 72, [], []
        perfil = [(0, 0), (.50, 0), (.575, .012), (.60, .045), (.585, .088), (.545, .100), (.50, .080), (.46, .055), (0, .05)]
        for r, z in perfil:
            for i in range(n):
                a = math.tau * i / n
                k = 1 + .018 * math.sin(3 * a + 1) + .012 * math.sin(7 * a) + (.012 * math.sin(17 * a) if r > .5 else 0)
                V.append((r * k * math.cos(a), r * k * math.sin(a), z * (1 + (.14 * math.sin(5 * a + 2) if z > .05 else 0))))
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(perfil) - 1) for j in range(n)]
        obj("massa", V, F, M["massa"], 180).parent = s.mas.r
        V = [(0, 0, .066)]
        for q in (.35, .7, .93, 1):
            for i in range(n):
                a = math.tau * i / n
                k = q * .485 * (1 + .03 * math.sin(6 * a) + .025 * math.sin(11 * a + 1))
                V.append((k * math.cos(a), k * math.sin(a), .068 if q < 1 else .055))
        F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n) for j in range(3) for i in range(n)]
        s.mol = obj("molho", V, F, M["molho"], 180)
        s.mol.parent = s.mas.r
        s.top = []
        V, F = [], []
        H.caixas("q", [(0, 0, 0, .13, .022, .018)], M["queijo"], None)
        q = bpy.context.scene.collection.all_objects["q"].data
        bpy.data.objects.remove(bpy.context.scene.collection.all_objects["q"])
        for i in range(120):
            a, r = rnd.uniform(0, math.tau), .43 * math.sqrt(rnd.random())
            s.top.append(dict(o=K.poe_malha("queijo", q, None, None), x=r * math.cos(a), y=r * math.sin(a), z=.078 + rnd.uniform(0, .016), q=Euler((rnd.uniform(-.15, .15), rnd.uniform(-.15, .15), rnd.uniform(0, 6))).to_quaternion(), t=.70 + .28 * rnd.random(), h=4.9))
        pp = H.loft("pp", [c_(.082, 0), c_(.092, .006), c_(.092, .016), c_(.084, .022), c_(.07, .018)], M["pepe"], None, liso=60)
        me = pp.data
        bpy.data.objects.remove(pp)
        lug = [(0, 0)] + [(.21 * math.cos(math.tau * i / 5 + .3), .21 * math.sin(math.tau * i / 5 + .3)) for i in range(5)] + [(.375 * math.cos(math.tau * i / 9), .375 * math.sin(math.tau * i / 9)) for i in range(9)]
        rnd.shuffle(lug)
        for i, (x, y) in enumerate(lug):
            s.top.append(dict(o=K.poe_malha("pepe", me, None, None), x=x, y=y, z=.096, q=Euler((rnd.uniform(-.08, .08), rnd.uniform(-.08, .08), 0)).to_quaternion(), t=.94 + .035 * i, h=5.0))
        V, nu = [], 10
        for i in range(nu + 1):
            u = i / nu
            w = .062 * math.sin(math.pi * u ** .8) ** .8 + .002
            V += [(u * .20 - .10, j * w, .020 * math.sin(math.pi * u) + .015 * abs(j)) for j in (-1, 0, 1)]
        f = obj("mj", V, [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(nu) for j in (0, 1)], M["manj"], 180)
        me = f.data
        bpy.data.objects.remove(f)
        for i, (x, y) in enumerate(((.05, .10), (-.03, .04), (.10, .02), (-.25, -.12), (.24, -.18), (-.12, .30), (.30, .16))):
            s.top.append(dict(o=K.poe_malha("manj", me, None, None), x=x, y=y, z=.122, q=QZ(i * 1.9), t=1.42 + .03 * i, h=4.8))
        for c in s.top:
            c["o"].rotation_mode = "QUATERNION"
            c["e"] = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()

    def pecas(s):
        return s.tab.pecas() + s.mas.pecas() + [c["o"] for c in s.top]

    def poe(s, t, loc):
        loc = Vector(loc)
        s.tab.poe(t, .16, loc, giro=.4, h=4.9, g=62)
        s.mas.poe(t, .44, loc + Vector((0, 0, .062)), h=4.9, g=62)
        d = t - .44
        am = 1
        if d > 0:                                  # ploft: achata, abre e treme
            am = 1 - .42 * math.exp(-d * 9) * math.cos(d * 30)
            s.mas.r.location.z = loc.z + .062
            s.mas.r.scale = (1 + .20 * (1 - am), 1 + .20 * (1 - am), am)
        k = suave((t - .56) / .22) * (1 + .06 * math.sin(clamp((t - .56) / .4) * math.pi))
        s.mol.hide_render = k <= .02
        s.mol.scale = (max(.02, k), max(.02, k), 1)
        for c in s.top:
            g = 62.0
            tq = math.sqrt(2 * c["h"] / g)
            e = t - c["t"]
            c["o"].hide_render = e < -tq
            z = c["h"] - g / 2 * (tq + e) ** 2 if e < 0 else (max(0, .9 * e - 14 * e * e) if e < .065 else 0)
            c["o"].location = loc + Vector((c["x"], c["y"], .062 + c["z"] + z))
            c["o"].rotation_quaternion = Quaternion(c["e"], 7 * min(0, e)) @ c["q"]


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.030, .050, .010, 1)
    nt["Roughness"].default_value = .5
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .95, .85, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .90, .45), 380
    l["contra"].color, l["lado"].color = (1, .93, .80), (1, .96, .90)
    l["chave"].energy, l["frente"].energy = 470, 300
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name != "halo":
            o.location.z += 1.0


def bez(a, b, c, d, u):
    v = 1 - u
    return a * v ** 3 + b * (3 * u * v * v) + c * (3 * u * u * v) + d * u ** 3


VOO = {"cobre": (0.803, 1.223, (-1.13, -0.163, 0.663), (-0.023, -2.258, 0.06)),
       "lata": (0.904, 1.543, (0.044, -1.649, 0.3), (1.359, -2.801, 0.308)),
       "tig": (0.850, 1.403, (-0.202, 0.272, 2.376), (-0.263, -2.007, 0.124)),
       "prato0": (0.840, 1.409, (-0.059, 0.22, 1.491), (0.136, -2.492, 0.146)),
       "prato1": (0.940, 1.586, (-0.137, -0.812, 0.461), (-0.469, -1.849, 0.111)),
       "prato2": (0.975, 1.630, (-0.009, -0.596, 1.168), (0.26, -2.077, 0.1)),
       "prato3": (0.994, 1.711, (-0.616, -0.201, 4.132), (-0.417, -1.704, 0.28)),
       "prato4": (1.074, 1.774, (-0.905, -1.307, 3.297), (-0.015, -1.588, 0.222)),
       "prato5": (1.133, 1.836, (-1.194, -0.032, 3.193), (-0.527, -1.713, 0.237)),
       "pote0": (0.935, 1.655, (-0.438, 0.147, 1.667), (0.401, -1.424, 0.283)),
       "pote1": (0.812, 1.769, (0.251, -0.217, 1.658), (0.063, -1.836, 0.185)),
       "pote2": (0.867, 2.032, (0.232, -0.457, 4.658), (-0.006, -2.16, 0.162)),
       "caneca0": (0.800, 1.812, (0.507, 0.124, 4.128), (0.262, -0.026, 2.542)),
       "caneca1": (0.800, 1.980, (0.0, -0.1, 3.6), (0.0, -0.05, 2.7)),
       "caneca2": (0.868, 1.516, (0.468, -0.782, 2.44), (-0.556, -1.4, 0.276)),
       "caneca3": (0.822, 1.695, (0.683, 0.071, 2.656), (0.97, -2.629, 0.228)),
       "terra": (0.874, 1.971, (-0.247, -0.824, 2.909), (0.055, -0.191, 2.212)),
       "creme": (0.816, 2.204, (0.468, -0.485, 6.059), (-0.137, -0.17, 3.64))}   # achado por afina_voo.py: sai, chega, puxão na saída e na chegada


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.k, s.ilha, s.pz = Rack(M), ilha(M), Pizza(M)
        V = Vector
        F = QX(math.pi)
        # nome: (peça, lugar na bagunça, giro, lugar na prateleira, giro, sai, chega, tipo, alturas)
        s.it = {}

        def poe(n, it, p0, q0, p1, q1, t0, t1, **k):
            tp, dz, dy = k.get("topo", 0), k["dz"], k.get("dy", -.1)
            t0, t1, a, b = VOO.get(n) or (t0, t1, (0, dy * (1 if tp else .6), dz), (0, -.05, dz - .9) if tp else (0, -2.1, .16))
            s.it[n] = dict(it=it, p0=V(p0), q0=q0, p1=V(p1) + V((0, YR, .003)), q1=q1, t0=t0, t1=t1, topo=tp, a=a, b=b)
        poe("cobre", cobre(M), (-1.16, -.62, .925), QZ(.9) @ F, (.02, .0, 0), QZ(.75), .80, 1.32, dz=1.5, dy=-1.5)
        poe("lata", lata(M), (1.52, -.50, 0), QZ(0), (-.93, .0, 0), QZ(0), .84, 1.44, dz=.7, dy=-1.9)
        poe("tig", tigelas(M), (.78, -.36, .145), QZ(0), (.92, .0, 0), QZ(0), .80, 1.52, dz=2.2, dy=-1.2)
        cp = ("louca", "coral", "louca", "coral", "louca", "coral")
        for i, c in enumerate(cp):
            j = len(cp) - 1 - i                    # a de cima sai primeiro e vira a de baixo
            poe(f"prato{i}", prato(M[c]), ((.47, -1.13, .040 * (2 - i)) if i < 3 else (.78, -.36, .040 * (5 - i))), QZ(0), (-.74, .0, Z1 + .040 * i), QZ(0), .84 + .035 * i, 1.52 + .055 * i, dz=1.5, dy=-.9)
        poe("pote0", pote(M, "lentilha", 1), (1.52, -.50, .545), QZ(0), (.27, -.06, Z1), QZ(0), .80, 1.62, dz=1.9, dy=-.5)
        poe("pote1", pote(M, "milho", 2), (1.30, -1.18, 0), QZ(0), (.68, -.06, Z1), QZ(0), .84, 1.76, dz=2.0, dy=-.5)
        poe("pote2", pote(M, "ervilha", 3), (-.54, -1.13, 0), QZ(0), (1.08, -.06, Z1), QZ(0), .82, 1.90, dz=2.4, dy=-.6)
        poe("caneca0", caneca(M["mostarda"]), (-1.12, -.70, .932), QZ(2.2), (-.17, -.16, Z2), QZ(-.6), .80, 1.86, dz=3.6, topo=1)
        poe("caneca1", caneca(M["azulp"]), (.78, -.38, .296), Quaternion((.3, 1, 0), .10), (.19, .14, Z2), QZ(-.4), .80, 1.98, dz=3.6, topo=1)
        poe("caneca2", caneca(M["coral"]), (-.22, -1.34, 0), QZ(-.5), (-.12, .20, Z1), QZ(1.4), .80, 1.58, dz=1.4, dy=-.4)
        poe("caneca3", caneca(M["louca"]), (.45, -1.13, .125), QZ(3.6), (-.12, -.22, Z1), QZ(-1.9), .80, 1.70, dz=1.9, dy=-.4)
        poe("terra", terra(M), (-1.16, -.62, 0), QZ(1.1), (-.92, .0, Z2), QZ(.2), .88, 2.04, dz=3.4, topo=1)
        poe("creme", creme(M), (-.20, -.56, 0), QZ(1.45), (.92, .0, Z2), QZ(-.25), .80, 2.18, dz=4.0, topo=1)
        s.tudo = [*s.k.pecas(), *s.ilha, *s.pz.pecas(), *[o for d in s.it.values() for o in d["it"].pecas()]]
        s.kits = []

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        s.k.zera()
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=2.0):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def solta(s, it, p, q, am=1.0, esc=1.0):
        s.liga(it.pecas())
        it.r.location = Vector(p) + Vector((0, 0, ZC))
        it.r.rotation_quaternion = q
        it.r.scale = (esc / math.sqrt(am), esc / math.sqrt(am), esc * am)

    HC, TP = 1.10, .32        # panela creme cai em TP e empurra todo mundo

    def bagunca(s, n, d, t):
        """Posição na bagunça antes do estouro (t < TR)."""
        p, q, am = d["p0"].copy(), d["q0"], 1
        e = t - s.TP
        if n == "creme":
            if e < 0:
                p.z += s.HC * (1 - (t / s.TP) ** 2)
                q = q @ Quaternion((0, 1, 0), .16 * (1 - (t / s.TP) ** 2))
            else:
                p.z += max(0, .9 * e - 13 * e * e) if e < .07 else 0
                am = batida(e, .10, 10, 32)
            return p, q, am
        # torre bamba da esquerda e pilha da direita
        torre = {"terra": 0, "cobre": 1, "caneca0": 2}.get(n)
        empurra = suave(e / .10) if e > 0 else 0
        if torre is not None:
            a = .035 * (1 - math.cos(t * 9)) / 2 * torre + (.05 * math.exp(-e * 5) * math.sin(e * 24) * torre if e > 0 else 0)
            p.x += -.09 * empurra - a * p.z
            q = Quaternion((0, 1, 0), -a) @ q
            if n == "caneca0" and e > 0:            # a caneca escorrega e cai na frente
                u = clamp(e / .40)
                fim = Vector((-.98, -1.30, .168))
                ini = p.copy()
                p = Vector((ini.x + (fim.x - ini.x) * u, ini.y + (fim.y - ini.y) * u ** .75, 0))
                p.z = ini.z + (fim.z - ini.z) * u ** 2.6 + .75 * u * (1 - u)
                if e > .40:
                    b = e - .40
                    p.z = fim.z + max(0, 1.0 * b - 8 * b * b)
                q = d["q0"].slerp(QZ(-1.2) @ QX(1.571) @ QZ(1.0), suave(u))
        else:
            k = {"lata": .10, "pote0": .10, "pote1": .07, "pote2": -.05, "caneca2": 0, "caneca3": .05, "prato0": .05, "prato1": .05, "prato2": .05}.get(n, .09)
            p.x += k * empurra
            h = {"tig": .05, "caneca1": .10, "pote0": .05}.get(n, .02)
            if 0 < e < .20:
                p.z += h * math.sin(math.pi * e / .20)
        return p, q, am

    def onde(s, n, c, t):
        """Lugar, giro e amasso da peça n no instante t: bagunça, voo em curva (VOO) e pouso."""
        t0, t1 = c["t0"], c["t1"]
        if t <= t0:
            p, q, am = s.bagunca(n, c, min(t, TR))
            if t > TR:                               # solavanco antes de decolar
                p.z += 1.2 * (t - TR)
            return p, q, am
        if t < t1:
            p0, q0, _ = s.bagunca(n, c, TR)
            p0.z += 1.2 * (t0 - TR)
            u = (t - t0) / (t1 - t0)
            v = u if c["topo"] else 1 - (1 - u) ** 1.45
            return bez(p0, p0 + Vector(c["a"]), c["p1"] + Vector(c["b"]), c["p1"], v), q0.slerp(c["q1"], suave(u * (1 if c["topo"] else 1.25))), 1.03
        e, p, q = t - t1, c["p1"], c["q1"]
        am = batida(e, .13 if c["topo"] else .07, 10, 32)
        if not c["topo"] and not n.startswith("prato"):
            q = QX(.07 * math.exp(-e * 9) * math.sin(e * 24)) @ q
            p = p + Vector((0, 0, .02 * math.exp(-e * 9) * abs(math.sin(e * 24))))
        return p, q, am

    def acao(s, t):
        """Bagunça, estouro, tudo no lugar. Serve pra ida (A), pra pizza (D) e pra volta (E)."""
        s.liga([*s.ilha, *s.k.pecas()])
        d = t - TR
        z = 1.40 * (1 - clamp(t / TR) ** 2.3) if d < 0 else max(0, 1.5 * d - 14 * d * d)
        tomba = .10 * (1 - clamp(t / TR) ** 2)
        s.k.r.location = (0, YR, ZC + z)
        s.k.r.rotation_quaternion = QX(-tomba) @ Quaternion((0, 1, 0), .6 * tomba)
        s.k.alto.location.z = .03 * math.exp(-d * 9) * abs(math.sin(d * 26)) if d > 0 else 0
        for n, c in s.it.items():
            s.solta(c["it"], *s.onde(n, c, t))
        tp = t - TPZ
        if tp > -.2:
            s.pz.poe(tp, (0, -.74, ZC))
        k = suave(t / 2.5)
        j = suave((t - 2.6) / 1.9)
        tr = 0
        for ti, a in ((s.TP, .035), (TR, .10)):
            if t > ti:
                tr += a * math.exp(-(t - ti) * 9) * math.sin((t - ti) * 80)
        s.mira(-11 + 18 * k + 5 * j, 10.5 + 2.5 * k + 9 * j, 14.6 - .8 * k - 2.5 * j, (0, -.10 * k, ZC + 1.50 - .12 * k - .42 * j + tr), 62)

    def tomadaA(s, t):
        s.acao(t)

    def tomadaB(s, t):
        """Só a prateleira: o andar de cima encaixa e as placas fazem onda."""
        s.liga(s.k.pecas())
        ti = 1.34
        d = t - ti
        s.liga(s.k.pecas())
        s.k.r.location.z = 1.5 * (1 - clamp(t / .20) ** 2) if t < .20 else max(0, 1.2 * (t - .2) - 14 * (t - .2) ** 2)
        if d < 0:                                  # andar de cima desce rodando e encaixa reto
            u = clamp((t - .80) / (ti - .80))
            z = 3.2 * (1 - u ** 2.0)
            s.k.alto.rotation_quaternion = QZ(.7 * clamp((z - 1.0) / 1.6))
            for o in s.k.alto.children_recursive:
                o.hide_render = t < .80
        else:
            z = max(0, .9 * d - 14 * d * d)
            s.k.alto.rotation_quaternion = Quaternion()
        s.k.alto.location = (0, 0, z)
        am = batida(d, .07, 9, 34) * batida(t - .20, .08, 9, 34)
        s.k.r.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)
        for (a, i), o in s.k.pl.items():           # as placas fazem onda, tipo tecla de piano
            for t0 in ((1.62,) if a else (.42, 1.72)):
                e = t - t0 - .055 * (i if a else NP - 1 - i)
                if 0 < e < .24:
                    o.location.z = .17 * math.sin(math.pi * e / .24)
                elif .24 <= e < .32:
                    o.location.z = max(0, .5 * (e - .24) - 12 * (e - .24) ** 2)
        k = suave(t / 2.0)
        s.k.r.rotation_quaternion = QZ(math.radians(-32 + 22 * t - 1.5 * t * t))
        tr = .05 * math.exp(-d * 9) * math.sin(d * 85) if d > 0 else 0
        s.mira(0, 22 - 6 * k, 10.9 - .5 * k, (0, 0, .66 + .20 * k + tr), 62, 0, .5, 1.8)

    # (peça, instante, como entra)
    ENTRA = [("terra", .28, "cai"), ("creme", .52, "cai"), ("caneca0", .72, "cai"), ("caneca1", .84, "cai"), *[(f"prato{i}", 1.10 + .07 * i, "desliza") for i in range(6)],
             ("caneca2", 1.02, "desliza"), ("caneca3", 1.20, "desliza"), ("pote0", 1.32, "desliza"), ("pote1", 1.42, "desliza"), ("pote2", 1.52, "desliza"), ("cobre", 1.58, "desliza"), ("lata", 1.70, "desliza"), ("tig", 1.82, "desliza")]

    def tomadaC(s, t):
        """De perto: enche de cima pra baixo, junto com a fala."""
        s.liga([*s.ilha, *s.k.pecas()])
        s.k.r.location = (0, YR, ZC)
        q_ = 0
        for n, ti, modo in s.ENTRA:
            c = s.it[n]
            d = t - ti
            dur = .32
            if d < -dur:
                continue
            p, q, am = c["p1"].copy(), c["q1"], 1
            if d < 0:
                r = -d / dur
                if modo == "cai":
                    p.z += 2.7 * (1 - (1 - r) ** 2)
                    q = QZ(.8 * r) @ q
                else:
                    p.y -= 3.6 * r ** 1.5
                    p.z += .05 * math.sin(math.pi * min(1, r * 2))
            else:
                am = batida(d, .14 if modo == "cai" else .08, 10, 32)
                if modo == "cai":
                    q_ += .02 * math.exp(-d * 10) * math.sin(d * 85)
                elif not n.startswith("prato"):
                    q = QX(.10 * math.exp(-d * 9) * math.sin(d * 24)) @ q
                    p.z += .02 * math.exp(-d * 9) * abs(math.sin(d * 24))
            s.solta(c["it"], p, q, am)
        k = suave((t - .25) / 1.7)
        s.mira(20 - 32 * suave(t / 2.2), 25 - 17 * k, 10.9 - .2 * k, (0, .3, ZC + 1.42 - .30 * k + q_), 62, 0, .5, 1.8)

    def tomadaD(s, t):
        s.acao(TD0 + t)

    def tomadaE(s, t):
        """Rebobina: a bancada volta pra bagunça e o vídeo emenda."""
        T0, dur = TD0 + dict(CORTES)["E"] - dict(CORTES)["D"], (TOTAL - 1) / FPS - dict(CORTES)["E"]
        u = clamp(t / dur)
        w = u * u * (3 - 2 * u)
        s.acao(max(0, T0 * (1 - (.55 * w + .45 * u ** 1.5))))


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
