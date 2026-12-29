"""Prateleira ajustável de dois andares pra debaixo da pia, em 3D. Reusa ../prateleira/cena.py (Item, louça) e ../alho/cena.py."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
from mathutils import Euler, Quaternion, Vector

_e = importlib.util.spec_from_file_location("prat3d", Path(__file__).resolve().parents[1] / "prateleira" / "cena.py")
P = importlib.util.module_from_spec(_e)
_e.loader.exec_module(P)
H, B, K = P.H, P.B, P.K
clamp, suave, sai, mat, obj, vazio, Item = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, P.Item

FPS = 30
TOTAL = 345
CORTES = [("A", 0.0), ("B", 2.3), ("C", 3.7), ("D", 5.9)]
LARG, PROF, Z1, Z2 = 3.1, 1.12, .90, 1.70    # largura aberta, fundo, topo de cada andar
PASSO, NP = .425, 7                           # placas
FORA = {(0, 4), (1, 2), (1, 3), (1, 4)}      # (andar, placa) que dão lugar ao cano
CHAO = .42                                    # piso do armário
c_ = lambda r, z: (2 * r, 2 * r, r, z)


def materiais():
    M = P.materiais()
    M["placa"] = mat("placa", (.80, .80, .79), .26, Coat_Weight=.4, Coat_Roughness=.1)
    M["junta"] = mat("junta", (.74, .74, .73), .34)
    M["tubo"] = mat("tubo", (.20, .21, .225), .22, Metallic=.45, Coat_Weight=.6, Coat_Roughness=.12)
    M["paraf"] = mat("interno", (.42, .43, .45), .2, Metallic=.45, Coat_Weight=.5)
    M["cano"] = mat("cano", (.24, .27, .31), .42)
    M["aco"] = mat("aco", (.50, .52, .54), .26, Metallic=.6, Coat_Weight=.3)
    M["arm"] = mat("arm", (.010, .085, .095), .45, Coat_Weight=.2)
    M["fundoarm"] = mat("fundoarm", (.016, .115, .125), .6)
    M["pedra"] = P.bump(mat("pedra", (.74, .72, .68), .25, Coat_Weight=.4), 60, .05, .004)
    for n, c in dict(menta=(.20, .62, .50), mostarda=(.72, .36, .03), rosa2=(.80, .16, .26), ceu=(.06, .30, .72), limao=(.34, .58, .04), lilas=(.36, .18, .62)).items():
        M["l_" + n] = mat("l_" + n, c, .16, Coat_Weight=.8, Coat_Roughness=.06)
    M["esp"] = P.bump(mat("esp", (.85, .52, .02), .95), 30, .8, .02)
    M["esv"] = P.bump(mat("esv", (.03, .22, .07), .95), 60, .8, .02)
    M["papel"] = P.bump(mat("papel", (.86, .85, .82), .95), 30, .4, .01)
    return M


def chanfra(o, w=.014, n=3):
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = w, n
    b.harden_normals = False
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


class Rack:
    """Duas metades + tubos que correm por dentro + placas soltas."""

    def __init__(s, M):
        s.r = vazio("rack")
        s.r.rotation_mode = "QUATERNION"
        s.meia = []
        zt = [Z1 - .108, Z2 - .108]
        for l in (-1, 1):
            v = vazio("meia", s.r)
            for y in (-1, 1):
                yy = y * (PROF / 2 - .06)
                K.tubo("perna", [(0, yy, .10), (0, yy, Z2 - .05)], .040, M["tubo"], v)
                for z0, z1 in ((0, .22), (Z1 - .19, Z1 + .035), (Z2 - .19, Z2 + .012)):
                    H.loft("junta", [(.105, .105, .03, z0), (.125, .125, .035, z0 + .012), (.125, .125, .035, z1 - .012), (.105, .105, .03, z1)], M["junta"], v, liso=40).location.y = yy
                for z in zt:
                    K.tubo("trilho", [(0, yy, z), (-l * .98, yy, z)], .036, M["tubo"], v)
                    a = H.loft("anel", [c_(.047, 0), c_(.054, .01), c_(.054, .11), c_(.047, .12)], M["junta"], v, liso=40)
                    a.rotation_euler = Euler((0, math.radians(90), 0))
                    a.location = (-l * .92 - .06, yy, z)
            chanfra(H.caixas("lateral", [(0, 0, .11, .035, PROF - .16, .15), (0, 0, Z1 - .07, .035, PROF - .16, .19), (0, 0, Z2 - .09, .035, PROF - .16, .17)], M["junta"], v), .008, 2)
            s.meia.append(v)
        # tubos internos: 4, cada um deslizando sozinho
        s.dentro = [K.tubo("interno", [(-.575, y * (PROF / 2 - .06), z), (.575, y * (PROF / 2 - .06), z)], .026, M["paraf"], s.r) for z in zt for y in (-1, 1)]
        s.pl = {}
        for a in (0, 1):
            for i in range(NP):
                o = chanfra(H.caixas("placa", [(0, 0, -.036, PASSO - .016, PROF, .072)], M["placa"], s.r), .016)
                o.rotation_mode = "QUATERNION"
                s.pl[a, i] = o
        s.monta(LARG)

    def monta(s, w, solta=(0, 0, 0, 0), sem=()):
        """w = largura; solta = quanto cada tubo interno está recolhido (1 = todo pra esquerda)."""
        s.meia[0].location.x, s.meia[1].location.x = -w / 2, w / 2
        for o, k in zip(s.dentro, solta):
            o.location.x = -k * (w / 2 - .575)
        for (a, i), o in s.pl.items():
            x = -w / 2 + .275 + PASSO * i if i < 3 else w / 2 - .275 - PASSO * (NP - 1 - i)
            if i == 3:
                x = 0
            o.location, o.rotation_quaternion = (x, 0, (Z1, Z2)[a]), Quaternion()
        return s

    def fixas(s):
        return [o for v in s.meia for o in v.children_recursive if o.type == "MESH"] + s.dentro

    def pecas(s):
        return s.fixas() + list(s.pl.values())


def frasco(M, cor, spray=False, tampa="branco"):
    it, m, t = Item("frasco"), M["l_" + cor], M["l_" + tampa]
    H.loft("corpo", [(.24, .17, .06, 0), (.28, .20, .08, .02), (.28, .20, .08, .30), (.25, .18, .08, .36), (.12, .11, .055, .42), (.10, .10, .05, .44)], m, it.r, liso=60)
    H.loft("rotulo", [(.284, .204, .08, .08), (.284, .204, .08, .24)], M["l_branco"], it.r, liso=60)
    if not spray:
        H.loft("tampa", [c_(.065, .43), c_(.068, .44), c_(.066, .51), c_(.03, .53), c_(.026, .58), c_(.018, .59)], t, it.r, liso=45)
    else:
        H.loft("rosca", [c_(.064, .43), c_(.066, .44), c_(.064, .49)], t, it.r, liso=45)
        chanfra(H.caixas("cabeca", [(-.03, 0, .545, .25, .085, .10)], t, it.r), .025)
        chanfra(H.caixas("bico", [(-.17, 0, .55, .05, .055, .055)], m, it.r), .01)
        K.tubo("gatilho", [(-.10, 0, .50), (-.125, 0, .45), (-.12, 0, .39), (-.14, 0, .35)], .018, m, it.r)
    return it


def esponja(M):
    it = Item("esponja")
    chanfra(H.caixas("e1", [(0, 0, .06, .34, .22, .12)], M["esp"], it.r), .025)
    chanfra(H.caixas("e2", [(0, 0, .135, .34, .22, .035)], M["esv"], it.r), .012)
    return it


def rolo(M):
    it = Item("rolo")
    H.loft("rolo", [c_(.05, .0), c_(.15, .0), c_(.158, .01), c_(.158, .47), c_(.15, .48), c_(.05, .48)], M["papel"], it.r, fecha=True, liso=45)
    return it


class Cano:
    """Sifão em S: desce da cuba, faz a curva e vai pro piso. A malha balança de verdade."""

    def __init__(s, M):
        z, r = CHAO, .16
        pts = [(-2 * r, z + 2.50), (-2 * r, z + 1.52)]
        pts += [(-r - r * math.cos(a), z + 1.52 - r * math.sin(a)) for a in [math.pi * k / 16 for k in range(1, 17)]]
        pts += [(0, z + 1.88)]
        pts += [(r - r * math.cos(a), z + 1.88 + r * math.sin(a)) for a in [math.pi * k / 16 for k in range(1, 17)]]
        pts += [(2 * r, z)]
        L, tot = [], 0
        for a, b in zip(pts, pts[1:]):
            d = math.dist(a, b)
            for k in range(max(1, int(d / .0125))):
                q = k * .0125 / d if d > .0125 else 0
                L.append((a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q, tot + q * d))
            tot += d
        L.append((*pts[-1], tot))
        n, V, F = 28, [], []
        for i, (x, zz, u) in enumerate(L):
            p, q = L[max(0, i - 3)], L[min(len(L) - 1, i + 3)]
            t = Vector((q[0] - p[0], q[1] - p[1])).normalized()
            sanf = clamp((u - .62) / .03) * clamp((2.55 - u) / .03)
            rr = .070 + .013 * sanf * math.sin(u * math.tau / .062)
            for j in range(n):
                g = math.tau * j / n
                V.append((x + rr * math.cos(g) * -t.y, rr * math.sin(g), zz + rr * math.cos(g) * t.x))
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(L) - 1) for j in range(n)]
        s.o = obj("aguacano", V, F, M["cano"], 180)
        s.o.modifiers.new("n", "WEIGHTED_NORMAL")
        s.co = [Vector(v.co) for v in s.o.data.vertices]
        s.porcas = [H.loft("porca", [c_(.09, 0), c_(.105, .012), c_(.105, .10), c_(.09, .112)], M["cano"], None, liso=40) for _ in range(3)]
        for o, (x, zz) in zip(s.porcas, ((-2 * r, z + 1.86), (-2 * r, z + 2.36), (2 * r, z))):
            o.location = (x, 0, zz)

    def balanca(s, a):
        c = []
        for v in s.co:
            h = clamp((v.z - CHAO) / 2.45)
            k = math.sin(math.pi * h)
            c += [v.x, v.y + a * k, v.z]
        s.o.data.vertices.foreach_set("co", c)
        s.o.data.update()
        s.porcas[0].location.y = a * math.sin(math.pi * 1.9 / 2.45)

    def pecas(s):
        return [s.o, *s.porcas]


def armario(M):
    W, A, D, e, z = 3.5, 2.95, 1.6, .12, CHAO
    L = [H.caixas("casco", [(-W / 2 - e / 2, 0, z + A / 2 - .06, e, D, A + .12), (W / 2 + e / 2, 0, z + A / 2 - .06, e, D, A + .12), (0, 0, z - e / 2, W, D, e)], M["arm"], None),
         H.caixas("costas", [(0, D / 2 - .02, z + A / 2, W, .04, A)], M["fundoarm"], None),
         H.caixas("rodape", [(0, .10, (z - e) / 2, W + 2 * e, D - .2, z - e)], M["cano"], None)]
    zt, cw, cd = z + A, 2.3, 1.15          # tampo com furo da cuba
    lx, ly = (4.0 - cw) / 2, (1.76 - cd) / 2
    L.append(H.caixas("tampo", [(-2.0 + lx / 2, 0, zt + .08, lx, 1.76, .16), (2.0 - lx / 2, 0, zt + .08, lx, 1.76, .16), (0, -.88 + ly / 2, zt + .08, cw, ly, .16), (0, .88 - ly / 2, zt + .08, cw, ly, .16)], M["pedra"], None))
    for o in (L[0], L[2]):
        chanfra(o, .015)
    L.append(H.loft("cuba", [(cw + .16, cd + .14, .16, zt + .165), (cw + .15, cd + .13, .16, zt + .185), (cw + .01, cd + .01, .13, zt + .185), (cw - .02, cd - .02, .13, zt + .12), (cw - .05, cd - .05, .16, zt - .36), (cw - .22, cd - .22, .12, zt - .45),
                             (cw - .20, cd - .20, .13, zt - .47), (cw - .02, cd - .02, .17, zt - .38), (cw + .005, cd + .005, .13, zt + .10)], M["aco"], None, tampa0=False, tampa1=False, liso=50))
    f = H.loft("fundocuba", [(cw - .21, cd - .21, .12, zt - .468), (cw - .21, cd - .21, .12, zt - .452)], M["aco"], None)
    ralo = H.loft("ralo", [c_(.13, zt - .52), c_(.15, zt - .50), c_(.15, zt - .46)], M["cano"], None, liso=40)
    ralo.location.x = -.32
    L += [f, ralo]
    # torneira
    b = zt + .16
    L.append(H.loft("base", [c_(.13, b), c_(.13, b + .03), c_(.08, b + .05), c_(.075, b + .20)], M["aco"], None, liso=40))
    arco = [(0, 0, b + .1), (0, 0, b + .30)] + [(0, -.24 + .24 * math.cos(a), b + .30 + .24 * math.sin(a)) for a in [math.pi * k / 16 for k in range(1, 17)]] + [(0, -.48, b + .23)]
    L.append(K.tubo("bica", arco, .05, M["aco"], None))
    L.append(K.tubo("alavanca", [(.05, 0, b + .14), (.25, 0, b + .22)], .028, M["aco"], None))
    for o in L[-3:]:
        o.location.y = .70
    return L


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.150, .020, .008, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .93, .86, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .62, .30), 380
    l["contra"].color, l["lado"].color = (1, .90, .78), (1, .95, .90)
    l["chave"].energy, l["frente"].energy = 520, 420


def batida(d, q=.12, a=9, w=32):
    return 1 - q * math.exp(-d * a) * math.cos(d * w) if d > 0 else 1


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.k, s.cano, s.arm = Rack(M), Cano(M), armario(M)
        a1, a2 = Z1, Z2
        l = lambda q, c: P.louca(M, q, c)
        # cena final: (coisa, lugar, giro, escala), na ordem em que entram
        s.fim = [(l("panela", "menta"), (-.95, .0, 0), .25, .98), (rolo(M), (-.10, -.12, 0), 0, 1.05), (l("panela", "mostarda"), (.98, .0, 0), -.3, .92),
                 (l("pratos", "ceu"), (-1.02, -.05, a1), 0, .95), (l("caneca", "rosa2"), (-.40, -.24, a1), -.5, 1.05), (l("caneca", "mostarda"), (.0, -.22, a1), -.7, 1.05),
                 (frasco(M, "limao"), (.86, -.12, a1), .1, .95), (frasco(M, "rosa2"), (1.24, -.10, a1), -.1, .95),
                 (l("tigelas", "menta"), (-1.12, -.05, a2), 0, 1.08), (frasco(M, "ceu", True, "mostarda"), (.84, -.10, a2), .35, 1.05), (frasco(M, "lilas", True), (1.24, -.05, a2), .25, 1.05), (esponja(M), (-.77, -.26, a2), 1.2, .95)]
        s.ini = [(l("panela", "menta"), (-.85, 0, a2), .3, .95), (l("caneca", "mostarda"), (.05, -.15, a2), -.6, 1.1), (l("tigelas", "ceu"), (.90, 0, a2), 0, 1.05),
                 (frasco(M, "rosa2"), (-1.0, -.1, a1), .1, .95), (frasco(M, "limao"), (-.55, -.1, a1), .0, .95), (l("pratos", "ceu"), (.85, 0, a1), 0, .95)]

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in [*s.k.pecas(), *s.cano.pecas(), *s.arm, *[o for i in s.fim + s.ini for o in i[0].pecas()]]:
            o.hide_render = True
        s.cano.balanca(0)
        s.k.monta(LARG)
        s.k.r.location, s.k.r.rotation_quaternion, s.k.r.scale = (0, 0, 0), Quaternion(), (1, 1, 1)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=2.0):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def poe_item(s, it, loc, giro, esc, pulo=0.0, am=1.0, tomba=0.0):
        it.r.location = loc
        it.r.location.z += pulo
        it.r.scale = (esc / math.sqrt(am), esc / math.sqrt(am), esc * am)
        it.r.rotation_quaternion = Quaternion((1, 0, 0), tomba) @ Quaternion((0, 0, 1), giro)

    HIT = (.42, 1.22)

    def tomadaA(s, t):
        """A prateleira tenta entrar e dá de cara no cano, duas vezes."""
        s.liga([*s.k.pecas(), *s.cano.pecas(), *s.arm])
        yh, (h1, h2) = -.650, s.HIT
        if t < h1:
            u = t / h1
            y = -2.25 + (yh + 2.25) * (.35 * u + .65 * u * u)
        elif t < h2:
            d, D = t - h1, h2 - h1
            y = yh - .52 * math.sin(math.pi * clamp(d / D) ** .62)
        else:
            y = yh - .34 * (1 - math.exp(-(t - h2) * 5))
        d = t - h1 if t < h2 else t - h2
        q = 1 if t < h2 else 1.15
        if t >= h1:
            s.cano.balanca(.11 * q * math.exp(-d * 4.2) * math.sin(d * 27))
        tomba = .035 * math.exp(-d * 6) * math.sin(d * 24) if t >= h1 else 0
        s.k.r.location, s.k.r.rotation_quaternion = (0, y, CHAO), Quaternion((1, 0, 0), -tomba)
        for n, (it, (x, yy, z), g, e) in enumerate(s.ini):
            s.liga(it.pecas())
            pulo = am = 0
            am = 1
            if t >= h1:
                T = .20 + .035 * (n % 3)
                e_ = d - .015 * n
                if 0 < e_ < T:
                    pulo = (.13 if z > 1 else .09) * q * math.sin(math.pi * e_ / T)
                am = batida(e_ - T, .10, 10, 36)
            s.poe_item(it, Vector((x, y + yy, CHAO + z)), g, e, pulo, am, -.25 * pulo)
        k = suave(t / 2.3)
        tr = .05 * math.exp(-d * 10) * math.sin(d * 85) if t >= h1 else 0
        s.mira(-17 + 13 * k, 12 - 3 * k, 14.9 - 1.6 * k, (.52 * (1 - k), 0, 1.98 - .06 * k + tr), 62)

    def largB(s, t):
        return 2.02 + (LARG - 2.02) * B.mola(max(0, t - .10) * 1.7, 5.5, 1.1)

    def tomadaB(s, t):
        """Estica e as placas que faltam batem no lugar, uma por uma."""
        w = min(3.18, s.largB(t))
        s.liga(s.k.pecas())
        s.k.monta(w)
        am = 1
        for a in (0, 1):
            for j, i in enumerate((2, 3, 4)):
                o, ti = s.k.pl[a, i], .52 + .11 * (j + 3 * a)
                x = -PASSO + PASSO * j
                d, z = t - ti, (Z1, Z2)[a]
                dur = .26
                if d < -dur:
                    o.hide_render = True
                    continue
                if d < 0:
                    u = 1 - clamp(-d / dur)
                    r = 1 - u * u
                    if a:
                        o.location, o.rotation_quaternion = (x, -.5 * r, z + 2.6 * r), Quaternion((1, 0, 0), .7 * r)
                    else:                       # andar de baixo entra pela frente
                        o.location, o.rotation_quaternion = (x, -3.2 * r, z + .16 * math.sin(math.pi * r)), Quaternion((1, 0, 0), .10 * r)
                else:
                    o.location = (x, 0, z + max(0, .8 * d - 13 * d * d))
                    am -= .025 * math.exp(-d * 12) * math.cos(d * 38)
        s.k.r.scale = (1, 1, am)
        s.k.r.rotation_quaternion = Quaternion((0, 0, 1), math.radians(-13 + 11 * suave(t / 1.4)))
        k = suave(t / 1.4)
        s.mira(-13 + 22 * k, 27 - 6 * k, 11.7 - .4 * k, (0, 0, .92), 62, 2 - 2 * k)

    def tomadaC(s, t):
        """Placas do meio pulam fora, a prateleira abraça o cano e os tubos fecham."""
        s.liga([*s.k.pecas(), *s.cano.pecas(), *s.arm])
        ini, fim, y0 = .72, 1.10, -1.35
        q = clamp((t - ini) / (fim - ini))
        y = y0 * (1 - q * q * (3 - 2 * q))
        rec = suave((t - .46) / .22)
        fecha = [suave((t - 1.22 - .07 * k) / .16) for k in range(4)]
        s.k.monta(LARG, [rec * (1 - e) for e in fecha])
        ordem = [(1, 4), (1, 3), (1, 2), (0, 4), (0, 3), (0, 2)]
        for n, c in enumerate(ordem):
            o, d = s.k.pl[c], t - .10 - .055 * n
            if d > 0:
                b = o.location.copy()
                lado = c[1] - 3
                if c[0]:
                    o.location = b + Vector((lado * 1.1 * d, -1.6 * d, 8.8 * d - 9 * d * d))
                    o.rotation_quaternion = Quaternion((1, .3 * lado, .2), -6.5 * d)
                else:
                    o.location = b + Vector((lado * 1.0 * d, -9.0 * d, 1.0 * d - 2 * d * d))
                    o.rotation_quaternion = Quaternion((1, 0, 0), .5 * d)
                if d > .60:
                    o.hide_render = True
        # duas de baixo voltam: só o vão do cano fica aberto
        for n, c in enumerate(((0, 2), (0, 3))):
            o, d = s.k.pl[c], t - 1.78 - .16 * n
            if d > -.28:
                r = 1 - clamp((d + .28) / .28) ** 2
                o.hide_render = False
                o.location = (PASSO * (c[1] - 3), -3.4 * r, Z1 + .12 * math.sin(math.pi * r) + (max(0, .7 * d - 13 * d * d) if d > 0 else 0))
                o.rotation_quaternion = Quaternion()
        d = t - fim
        s.k.r.location = (0, y, CHAO + (max(0, .8 * d - 13 * d * d) if d > 0 else .05 * math.sin(math.pi * q)))
        k = suave(t / 2.2)
        tr = .03 * math.exp(-max(0, d) * 10) * math.sin(d * 85) if d > 0 else 0
        s.mira(-24 + 42 * k, 17 - 3 * k, 13.5 - 2.7 * k, (.36 - .36 * k, 0, 1.75 - .03 * k + tr), 62, 0, .5)

    def tomadaD(s, t):
        """Tudo entra no ritmo e enche os dois andares."""
        s.liga([*s.k.pecas(), *s.cano.pecas(), *s.arm])
        for c in FORA:
            s.k.pl[c].hide_render = True
        s.k.r.location = (0, 0, CHAO)
        for n, (it, (x, y, z), g, e) in enumerate(s.fim):
            ti, dur = .34 + .185 * n, .34
            d = t - ti
            if d < -dur:
                continue
            s.liga(it.pecas())
            pulo, am, yy = 0, 1, y
            if d < 0:
                r = 1 - clamp((d + dur) / dur)
                r = r ** 1.5
                yy, pulo, am = y - 5.0 * r, .10 * math.sin(math.pi * min(1, r * 3)) if r < .34 else 0, 1.03
            else:
                am = batida(d, .16, 10, 32)
            for tb in (3.15, 4.35):                # onda: todo mundo dá um pulinho
                e_ = t - tb - .10 * (x + 1.5)
                if 0 < e_ < .26:
                    pulo = .075 * math.sin(math.pi * e_ / .26)
                elif e_ >= .26:
                    am = min(am, 1) * batida(e_ - .26, .09, 10, 34)
            s.poe_item(it, Vector((x, yy, CHAO + z + .002)), g + (.5 * clamp(-d / dur) if d < 0 else 0), e, pulo, am)
        k = sai(t / 5.6, 1.4)
        s.mira(20 - 34 * k, 12 - 3 * k, 14.0 - 1.5 * k, (0, 0, 2.0 - .1 * k), 62)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
