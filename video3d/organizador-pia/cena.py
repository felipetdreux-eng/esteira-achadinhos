"""Organizador de pia com bandeja inclinada em 3D. Reusa ../prateleira/cena.py (que traz alho, cereja e potes).
Tampo da bancada em z=0; chão do estúdio em z=PISO. Água = metaballs que caem da esponja, correm na bandeja e pingam na cuba."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

_e = importlib.util.spec_from_file_location("prat3d", Path(__file__).resolve().parents[1] / "prateleira" / "cena.py")
P = importlib.util.module_from_spec(_e)
_e.loader.exec_module(P)
H, B, K = P.H, P.B, P.K
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio

FPS = 30
TOTAL = 345
CORTES = [("A", 0.0), ("B", 2.6), ("F", 4.4), ("C", 6.2), ("D", 8.0), ("E", 9.4)]
PISO, RX = -1.3, -.30                 # chão; centro do organizador em x
WL = -.20                             # nível da água na cuba
BX, BY, CW, CD = -.05, -1.47, 3.3, 1.42
BASE = .712                           # onde as coisas apoiam dentro do cesto
YB, ZB = -1.04, .76                   # barra do pano
SLOT1, SLOT2 = -.40, .0               # x das esponjas no cesto
c_ = lambda r, z: (2 * r, 2 * r, r, z)
zt = lambda y: .045 + (y + .88) * .33  # superfície da bandeja


def bump(m, escala, forca, dist):
    return P.bump(m, escala, forca, dist)


def mat_esponja(nome, cor, fundo, esc):
    """Poros escuros; a entrada Value escurece quando molha."""
    m = mat(nome, cor, .9)
    nt = m.node_tree
    N, L, p = nt.nodes.new, nt.links.new, nt.nodes["Principled BSDF"]
    co, v1, v2, mi, rp, hs, bu = (N(x) for x in ("ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeTexVoronoi", "ShaderNodeMath", "ShaderNodeValToRGB", "ShaderNodeHueSaturation", "ShaderNodeBump"))
    v1.inputs["Scale"].default_value, v2.inputs["Scale"].default_value = esc, esc * 2.3
    mi.operation = "MINIMUM"
    for v in (v1, v2):
        L(co.outputs["Object"], v.inputs["Vector"])
    L(v1.outputs["Distance"], mi.inputs[0])
    L(v2.outputs["Distance"], mi.inputs[1])
    e = rp.color_ramp.elements
    e[0].position, e[1].position = .10, .26
    e[0].color, e[1].color = (*fundo, 1), (*cor, 1)
    L(mi.outputs[0], rp.inputs[0])
    L(rp.outputs[0], hs.inputs["Color"])
    L(hs.outputs[0], p.inputs["Base Color"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .7, .03
    L(rp.outputs[0], bu.inputs["Height"])
    L(bu.outputs[0], p.inputs["Normal"])
    m["hs"] = hs.name
    return m


def materiais():
    M = P.materiais()
    M["cromo"] = mat("cromo", (.56, .57, .60), .12, Metallic=.93)
    M["bandeja"] = mat("bandeja", (.42, .43, .46), .24, Metallic=.85)
    M["cuba"] = mat("cuba", (.46, .47, .49), .28, Metallic=.6, Coat_Weight=.3)
    M["pedra"] = bump(mat("pedra", (.80, .77, .72), .22, Coat_Weight=.5), 60, .05, .004)
    M["movel"] = mat("movel", (.060, .006, .014), .38, Coat_Weight=.3)
    M["esp"] = mat_esponja("esp", (.90, .56, .015), (.50, .24, .002), 13)
    M["esv"] = bump(mat_esponja("esv", (.02, .21, .06), (.008, .10, .03), 30), 70, .8, .02)
    M["palha"] = mat("palhaaco", (.50, .51, .53), .25, Metallic=.8)
    M["pau"] = M["madeira"]
    M["cerda"] = mat("cerda", (.80, .66, .42), .6)
    M["frasco"] = mat("frasco", (.012, .40, .42), .12, Coat_Weight=1.0, Coat_Roughness=.04)
    M["liso"] = mat("liso", (.86, .85, .82), .22, Coat_Weight=.6)
    M["agua"] = mat("agua", (.72, .93, 1.0), .0, True, Transmission_Weight=1.0, IOR=1.33)
    M["suja"] = mat("suja", (.17, .20, .12), .06, Coat_Weight=1.0, Coat_Roughness=.02, Specular_IOR_Level=.7)
    M["espuma"] = mat("espuma", (.88, .88, .84), .25, Coat_Weight=.6, Subsurface_Weight=.2, Subsurface_Scale=.03)
    m = bump(mat("pano", (.9, .9, .9), .95, Sheen_Weight=.3), 45, .5, .01)
    nt = m.node_tree
    a = nt.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "cor"
    nt.links.new(a.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    M["pano"] = m
    return M


def curva(pts, r, n=7, fecha=False):
    """Arame dobrado: cantos arredondados com raio r."""
    P_ = [Vector(p) for p in pts]
    N, out = len(P_), []
    for i, p in enumerate(P_):
        if not fecha and i in (0, N - 1):
            out.append(tuple(p))
            continue
        a, b = P_[i - 1] - p, P_[(i + 1) % N] - p
        ra = min(r, a.length * .49, b.length * .49)
        a, b = p + a.normalized() * ra, p + b.normalized() * ra
        out += [tuple(a * (1 - u) ** 2 + p * 2 * u * (1 - u) + b * u * u) for u in [k / n for k in range(n + 1)]]
    return out + out[:1] if fecha else out


def chanfra(o, w=.014, n=3):
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = w, n
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


class Suporte:
    L, D = 2.9, 1.10

    def __init__(s, M):
        s.r = vazio("suporte")
        s.r.location = (RX, 0, 0)
        m, L, D = M["cromo"], s.L, s.D
        e, z0, z1 = .034, 1.17, 1.35
        H.loft("aro", [(L, D, .13, z0), (L + .008, D + .008, .13, z0 + .012), (L + .008, D + .008, .13, z1 - .012), (L, D, .13, z1), (L - 2 * e, D - 2 * e, .11, z1), (L - 2 * e, D - 2 * e, .11, z0)], m, s.r, fecha=True, liso=40)
        for i in range(7):
            x = -1.23 + 2.46 * i / 6
            K.tubo("arame", curva([(x, -.488, 1.30), (x, -.488, .64), (x, .488, .64), (x, .488, 1.30)], .08), .026, m, s.r)
        for y in (-.29, 0, .29):
            K.tubo("arame", curva([(-1.39, y, 1.30), (-1.39, y, .686), (1.39, y, .686), (1.39, y, 1.30)], .08), .024, m, s.r)
        for l in (-1, 1):
            K.tubo("perna", curva([(l * 1.47, -.62, .034), (l * 1.47, -.62, .60), (l * 1.47, .62, .60), (l * 1.47, .62, .034)], .13, 9, True), .033, m, s.r)
        for y, z, r in ((-.62, .034, .030), (.62, .034, .030), (-.36, .588, .026), (.36, .588, .026)):
            K.tubo("barra", [(-1.47, y, z), (1.47, y, z)], r, m, s.r)
        # bandeja inclinada com beirada dos lados
        V, F, xs = [], [], [(-1.40, .06), (-1.385, .012), (-1.36, 0), (1.36, 0), (1.385, .012), (1.40, .06)]
        ys = [.56, .30, 0, -.30, -.60, -.84, -.88]
        for y in ys:
            V += [(x, y, zt(y) + h - (.035 if y == -.88 else 0)) for x, h in xs]
        n = len(xs)
        F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(ys) - 1) for j in range(n - 1)]
        o = obj("bandeja", V, F, M["bandeja"], 50)
        o.modifiers.new("s", "SOLIDIFY").thickness = .018
        o.parent = s.r
        # barra do pano: engancha no aro, desce e vem pra frente
        q = [(.95, -.45, 1.22), (.95, -.45, 1.39), (.95, -.595, 1.39), (.95, -.595, .84), (.95, YB, ZB)]
        K.tubo("barrapano", curva([(-x, y, z) for x, y, z in q] + q[::-1], .07), .028, m, s.r)
        s.p = [o for o in s.r.children_recursive if o.type == "MESH"]


class Esponja:
    """Em pé: espessura em x (.32), .72 em y, 1,0 em z. Origem no centro."""

    def __init__(s, M):
        s.r = vazio("esponja")
        a, g = -.16, .075
        s.p = [chanfra(H.caixas("amarela", [((a + g + .16) / 2, 0, 0, .32 - g, .72, 1.0)], M["esp"], s.r), .035, 4),
               chanfra(H.caixas("verde", [(a + g / 2, 0, 0, g, .72, 1.0)], M["esv"], s.r), .018)]


def palha_aco(M):
    it, rnd = P.Item("palha"), random.Random(8)
    pts, N = [], 3600
    for i in range(N):
        u = i / N
        a, f = u * math.tau * 31, math.acos(1 - 2 * ((u * 5) % 1))
        r = .215 + .035 * math.sin(i * .9) + rnd.uniform(-.02, .02)
        pts.append((r * 1.22 * math.sin(f) * math.cos(a) + .03 * math.cos(i * .9), r * 1.22 * math.sin(f) * math.sin(a), .245 + r * .95 * math.cos(f)))
    o = K.tubo("fios", pts, .0085, M["palha"], it.r)
    H.loft("miolo", [c_(.05, .06), c_(.17, .12), c_(.21, .24), c_(.17, .37), c_(.05, .43)], M["palha"], it.r, liso=180)
    z = min(v.co.z for v in o.data.vertices)
    for c in it.r.children:
        c.location.z = -z
    return it


def escova(M):
    it, rnd = P.Item("escova"), random.Random(3)
    H.loft("base", [c_(.10, .36), c_(.25, .37), c_(.275, .40), c_(.275, .46), c_(.24, .50), c_(.12, .53), c_(.10, .56), c_(.15, .60), c_(.19, .65), c_(.18, .71), c_(.10, .745), c_(.02, .75)], M["pau"], it.r, liso=50)
    for k in range(4):
        n = (6, 12, 18, 24)[k]
        for i in range(n):
            a, r = math.tau * i / n + k * .3, .055 + .058 * k
            q = 1.12 + rnd.uniform(-.05, .05)
            K.tubo("cerda", [(r * math.cos(a), r * math.sin(a), .38), (r * q * math.cos(a), r * q * math.sin(a), rnd.uniform(.0, .015))], .021, M["cerda"], it.r, .027)
    return it


def detergente(M):
    it = P.Item("detergente")
    H.loft("corpo", [c_(.25, 0), c_(.285, .02), c_(.29, .06), c_(.29, .66), c_(.27, .74), c_(.20, .81), c_(.11, .85), c_(.11, .90)], M["frasco"], it.r, liso=60)
    H.loft("rotulo", [c_(.294, .16), c_(.294, .54)], M["liso"], it.r, tampa0=False, tampa1=False, liso=60)
    H.loft("rosca", [c_(.125, .87), c_(.13, .88), c_(.13, .98), c_(.10, 1.0), c_(.045, 1.01), c_(.045, 1.16), c_(.09, 1.17), c_(.095, 1.25), c_(.07, 1.27), c_(.02, 1.275)], M["liso"], it.r, liso=45)
    K.tubo("bico", curva([(0, 0, 1.215), (0, -.27, 1.215), (0, -.33, 1.15)], .05), .034, M["liso"], it.r)
    return it


class Pano:
    """Pano que cai na barra e as abas balançam até ficar pendurado."""
    NS, NV, LF, LT, LA = 56, 30, .80, .42, .74

    def __init__(s, M):
        s.o = obj("aguapano", *s.malha(9), M["pano"], 180)
        at = s.o.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
        for i in range(s.NS + 1):
            q = -s.LT + (s.LT + s.LF) * i / s.NS
            lis = .54 < q < .59 or .63 < q < .71 or -.36 < q < -.31
            for j in range(s.NV + 1):
                at.data[i * (s.NV + 1) + j].color = (.80, .10, .07, 1) if lis else (.86, .85, .81, 1)
        md = s.o.modifiers.new("s", "SOLIDIFY")
        md.thickness, md.offset = .022, 0

    def malha(s, d):
        rb, V = .046, []
        cai = 1 - clamp((d + .34) / .34) ** 2 if d < 0 else 0

        def aba(q, comp, ini):
            e = d - .07 * q / comp
            if e < 0:
                return ini + .15 * math.sin(d * 20 + q * 3)
            return math.pi / 2 - (math.pi / 2 - ini) * math.exp(-4.2 * e) * abs(math.cos(8.5 * e))
        lados = {}
        for l, comp, ini in ((1, s.LF, .30), (-1, s.LT, 1.05)):
            y, z, ds, L = 0.0, 0.0, .004, [(0.0, 0.0)]
            for k in range(int(comp / ds) + 1):
                q = k * ds
                th = min(q / rb, aba(q, comp, ini))
                y, z = y + math.cos(th) * ds, z - math.sin(th) * ds
                L.append((y, z))
            lados[l] = L
        for i in range(s.NS + 1):
            q = -s.LT + (s.LT + s.LF) * i / s.NS
            l = 1 if q >= 0 else -1
            y, z = lados[l][min(len(lados[l]) - 1, int(abs(q) / .004))]
            fr = clamp((abs(q) - .06) / .5)
            for j in range(s.NV + 1):
                x = s.LA * (j / s.NV - .5)
                on = fr * (.030 * math.sin(x * 11 + 1 + q * .8) + .014 * math.sin(x * 23 + 2)) * (1 if l > 0 else .5)
                V.append((RX + .47 + x * (1 - .06 * fr), YB - l * y - on, ZB + rb + z + 2.6 * cai + .01 * math.sin(x * 6) * fr))
        n = s.NV + 1
        return V, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(s.NS) for j in range(s.NV)]

    def poe(s, d):
        V, _ = s.malha(d)
        s.o.data.vertices.foreach_set("co", [c for v in V for c in v])
        s.o.data.update()


class Cuba:
    """Água suja com ondas em volta de onde a esponja bate."""
    NX, NY = 120, 56

    def __init__(s, M):
        n = s.NX + 1
        F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(s.NY) for i in range(s.NX)]
        s.xy = [(BX + (CW - .10) * (i / s.NX - .5), BY + (CD - .10) * (j / s.NY - .5)) for j in range(s.NY + 1) for i in range(n)]
        s.o = obj("aguasuja", [(x, y, WL) for x, y in s.xy], F, M["suja"], 180)
        rnd = random.Random(12)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1)
        o = bpy.context.object
        bola = o.data
        bola.shade_smooth()
        bola.materials.append(M["espuma"])
        bpy.data.objects.remove(o)
        s.esp = []
        ilhas = [(-1.35, -1.05, .30), (-.95, -1.95, .28), (1.15, -1.75, .34), (.95, -1.0, .24), (.2, -2.0, .22), (-.35, -.95, .2)]
        for i in range(230):
            x, y, q = ilhas[i % 6]
            a, e = rnd.uniform(0, math.tau), abs(rnd.gauss(0, .55))
            r = rnd.uniform(.022, .062) * (1.25 - .5 * min(1, e))
            X, Y = x + q * 1.3 * e * math.cos(a), y + q * .8 * e * math.sin(a)
            X, Y = clamp(X, BX - CW / 2 + .12, BX + CW / 2 - .12), clamp(Y, BY - CD / 2 + .12, BY + CD / 2 - .12)
            s.esp.append((K.poe_malha("bolha", bola, None, None), X, Y, r, .035 * max(0, 1 - e)))

    @staticmethod
    def alt(x, y, t, ondas):
        z = .010 * math.sin(x * 5 + t * 5) + .009 * math.sin(y * 9 - t * 6 + x * 2)
        for t0, ox, oy, f in ondas:
            d = t - t0
            if d > 0:
                r = math.hypot(x - ox, y - oy)
                fr = clamp((d * 3.4 + .3 - r) / .3)
                z += f * fr * math.exp(-d * 2.1 - r * .8) * math.sin(r * 10 - d * 17)
        return z

    def poe(s, t, ondas):
        s.o.hide_render = False
        c = []
        for x, y in s.xy:
            c += [x, y, WL + s.alt(x, y, t, ondas)]
        s.o.data.vertices.foreach_set("co", c)
        s.o.data.update()
        for o, x, y, r, h in s.esp:
            o.hide_render = False
            dx = dy = 0
            for t0, ox, oy, f in ondas:      # a onda empurra a espuma
                if t > t0:
                    q = math.hypot(x - ox, y - oy) + .05
                    e = 1.3 * f * (1 - math.exp(-3 * (t - t0))) * math.exp(-q)
                    dx, dy = dx + e * (x - ox) / q, dy + e * (y - oy) / q
            X, Y = clamp(x + dx, BX - CW / 2 + .12, BX + CW / 2 - .12), clamp(y + dy, BY - CD / 2 + .12, BY + CD / 2 - .12)
            o.location, o.scale = (X, Y, WL + s.alt(X, Y, t, ondas) + r * .2 + h), (r, r, r)


def bancada(M):
    L = []
    zb, w0, y0, y1 = -.15, 2.08, -2.52, .95
    ax, bx, ay, by = BX - CW / 2, BX + CW / 2, BY - CD / 2, BY + CD / 2
    L.append(H.caixas("tampo", [((-w0 + ax) / 2, (y0 + y1) / 2, zb / 2, ax + w0, y1 - y0, -zb), ((w0 + bx) / 2, (y0 + y1) / 2, zb / 2, w0 - bx, y1 - y0, -zb),
                                ((ax + bx) / 2, (y0 + ay) / 2, zb / 2, CW, ay - y0, -zb), ((ax + bx) / 2, (by + y1) / 2, zb / 2, CW, y1 - by, -zb)], M["pedra"], None))
    w, zm, hm = w0 - .07, (PISO + .12 + zb) / 2, zb - PISO - .12   # oco, senão tapa a cuba
    L.append(chanfra(H.caixas("movel", [(0, y0 + .15, zm, 2 * w, .04, hm), (0, y1 - .05, zm, 2 * w, .04, hm), (w - .02, (y0 + y1) / 2 + .05, zm, .04, y1 - y0 - .16, hm), (.02 - w, (y0 + y1) / 2 + .05, zm, .04, y1 - y0 - .16, hm)], M["movel"], None), .02))
    L.append(H.caixas("rodape", [(0, (y0 + y1) / 2 + .12, PISO + .07, 2 * w - .1, y1 - y0 - .3, .14)], M["movel"], None))
    for l in (-1, 1):
        L.append(chanfra(H.caixas("porta", [(l * w / 2, y0 + .115, (PISO + .12 + zb) / 2 - .01, w - .06, .05, zb - PISO - .22)], M["movel"], None), .015))
        L.append(K.tubo("puxador", curva([(l * .14, y0 + .10, -.34), (l * .14, y0 + .02, -.34), (l * .14, y0 + .02, -.74), (l * .14, y0 + .10, -.74)], .04), .020, M["cromo"], None))
    q = lambda a, r, z: (CW + a, CD + a, r, z)
    c = H.loft("cuba", [q(.14, .20, .002), q(.13, .20, .022), q(.01, .15, .022), q(-.02, .14, -.04), q(-.06, .16, -.72), q(-.24, .12, -.80), q(-3, .01, -.82)][:-1] , M["cuba"], None, tampa0=False, liso=50)
    c.location = (BX, BY, 0)
    L.append(c)
    ralo = H.loft("ralo", [c_(.17, -.80), c_(.17, -.785), c_(.13, -.785), c_(.12, -.798)], M["cromo"], None, liso=40)
    ralo.location = (BX, BY, 0)
    L.append(ralo)
    x, y = 1.68, .40                      # torneira alta ao lado do organizador
    L.append(H.loft("torneira", [c_(.16, 0), c_(.16, .03), c_(.10, .05), c_(.095, .34), c_(.06, .36)], M["cromo"], None, liso=40))
    L[-1].location = (x, y, 0)
    R = .72
    L.append(K.tubo("bica", [(x, y, .2), (x, y, 1.35)] + [(x - .10 * (1 - math.cos(a)), y - R + R * math.cos(a), 1.35 + R * math.sin(a)) for a in [math.pi * k / 24 for k in range(1, 25)]] + [(x - .2, y - 2 * R, 1.12)], .060, M["cromo"], None))
    L.append(K.tubo("alavanca", [(x + .08, y, .22), (x + .20, y - .02, .26), (x + .24, y - .04, .50)], .028, M["cromo"], None))
    return L


def estudio():
    B.estudio()
    bpy.data.objects["fundo"].location.z = PISO
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.085, .004, .016, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .95, .93, 1), .55
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .30, .25), 380
    l["contra"].color, l["lado"].color = (1, .95, .88), (.95, .97, 1)
    l["chave"].energy, l["frente"].energy = 560, 330


# ---------------------------------------------------------------- filme
P0 = Vector((-.72, -1.62, WL + .85))         # esponja no quadro 0 (e no último)
TI, TJ, TL = .13, 1.42, 2.02                 # bate na água, salta, pousa no cesto
Q = lambda e, a: Quaternion(e, a)
DEITA = math.pi / 2


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.s, s.pia, s.agua = Suporte(M), bancada(M), Cuba(M)
        s.e1, s.e2 = Esponja(M), Esponja(M)
        s.det, s.pal, s.esc, s.pano = detergente(M), palha_aco(M), escova(M), Pano(M)
        s.itens = [(s.det, -1.05), (s.pal, .52), (s.esc, 1.07)]
        s.louca = [P.louca(M, "pratos", "rosa"), P.louca(M, "caneca", "azul")]
        for it, loc, q in ((s.louca[0], (1.08, -1.50, -.42), Q((0, 1, 0), -.62) @ Q((1, 0, 0), -.15)), (s.louca[1], (.28, -1.72, -.42), Q((0, 1, 0), -.45) @ Q((0, 0, 1), -.8))):
            it.r.location, it.r.rotation_quaternion, it.r.scale = loc, q, (1.15,) * 3
        s.gobj, s.mb = B.gotas_obj(M, 1300)
        s.mb.resolution = s.mb.render_resolution = .021
        rnd = random.Random(2)

        def respinga(n, t, x, y, f):
            return [dict(t=t + rnd.uniform(0, .05), x=x + .42 * math.cos(a) * rnd.uniform(.6, 1.1), y=y + .32 * math.sin(a), vx=math.cos(a) * rnd.uniform(.3, 1.9) * f, vy=math.sin(a) * rnd.uniform(.2, 1.1) * f,
                         vz=rnd.uniform(1.8, 5.6) * f, r=rnd.uniform(.035, .10)) for a in [rnd.uniform(0, math.tau) for _ in range(n)]]
        s.resp = respinga(110, TI, P0.x, P0.y, 1.0) + respinga(60, TJ + .05, P0.x, P0.y, .8)
        s.rastro = [dict(t=TJ + .10 + (TL - TJ) * rnd.random(), dx=rnd.uniform(-.4, .4), dy=rnd.uniform(-.25, .25), v=rnd.uniform(-.5, .5), r=rnd.uniform(.03, .075)) for _ in range(90)]
        # água que escorre: nasce debaixo da esponja (tempo contado do pouso)
        s.fio = []
        t = 0.0
        while t < 4.4:
            taxa = 135 + 230 * math.exp(-t * 3.2)
            for ta in s.APERTA:
                d = t - ta
                taxa += 420 * math.exp(-(d / .16) ** 2) if d > -.2 else 0
            t += rnd.expovariate(taxa)
            s.fio.append(dict(t=t, x=SLOT1 + rnd.uniform(-.15, .15), y=rnd.uniform(-.34, .32), via=rnd.choice((-.36, -.20, -.07, .06, .19, .34)), v=rnd.uniform(.85, 1.15), r=rnd.uniform(.055, .095), f=rnd.uniform(0, 6)))
        s.tudo = [o for o in bpy.data.objects if o.type in ("MESH", "META") and o.name != "fundo"]

    APERTA = (1.08, 1.88, 2.95, 3.65)                    # apertos da esponja, contados do pouso

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        s.liga(s.s.p + s.pia)
        s.molha(0)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def molha(s, k):
        for n in ("esp", "esv"):
            m = s.M[n]
            m.node_tree.nodes[m["hs"]].inputs["Value"].default_value = 1 - .34 * k
            m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .9 - .5 * k

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=2.2):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def gotas(s, L):
        s.gobj.hide_render = not L
        for i, e in enumerate(s.mb.elements):
            if i < len(L):
                (x, y, z), r, a, b = L[i]
                e.co, e.radius, e.size_x, e.size_y, e.size_z = (x, y, z), max(.012, r), 1, a, b
            else:
                e.co, e.radius = (0, 0, -30), .02

    # --- esponja
    def em_pe(s, e, x, am=1.0, pulo=0.0, vira=0.0):
        s.liga(e.p)
        e.r.location = (RX + x, 0, BASE + .5 * am + pulo)
        e.r.scale = (1 / am ** .8, 1 / am ** .45, am)
        e.r.rotation_quaternion = Q((0, 0, 1), vira)

    def voo(s, u):
        """0 = na água, 1 = no cesto. Devolve lugar e giro."""
        a, b = Vector((P0.x, P0.y, WL + .02)), Vector((RX + SLOT1, 0, BASE + .5))
        h = suave((u - .10) / .68)
        p = a.lerp(b, clamp(h))
        p.z = a.z + (b.z - a.z) * u + 4 * 1.95 * u * (1 - u)
        return p, (DEITA + math.tau) * (1 - suave(clamp(u / .84)))

    def nada(s, t):
        """Posição dentro d'água."""
        if t < TI:
            u = t / TI
            return Vector((P0.x, P0.y, P0.z + (WL + .12 - P0.z) * (.8 * u + .2 * u * u))), DEITA + .32 * (1 - u), .10 * (1 - u)
        d = t - TI
        ant = -.16 * math.sin(math.pi * clamp((t - TJ + .24) / .24)) if t < TJ else 0
        z = WL + .02 + (.10 * math.exp(-d * 9) - .34 * math.exp(-d * 3.6) * math.sin(d * 8)) + .025 * math.sin(d * 6) * clamp(d) + ant
        q = clamp((TJ - t) / .2)
        return Vector((P0.x, P0.y, z)), DEITA + .16 * math.exp(-d * 1.2) * math.sin(d * 9) * q, .13 * math.exp(-d * .8) * math.sin(d * 6.5) * q

    def poe_solta(s, e, p, gy, gx, am=1.0):
        s.liga(e.p)
        e.r.location, e.r.scale = p, (1, 1, 1)
        e.r.rotation_quaternion = Q((1, 0, 0), gx) @ Q((0, 1, 0), gy)

    # --- água
    def solta(s, L, t, lista, piso):
        for g in lista:
            d = t - g["t"]
            if d <= 0:
                continue
            x, y, z = g["x"] + g["vx"] * d, g["y"] + g["vy"] * d, WL + .05 + g["vz"] * d - 6.5 * d * d
            dentro = abs(x - BX) < CW / 2 - .1 and abs(y - BY) < CD / 2 - .08
            if z < (piso if dentro else .02):
                continue
            L.append(((x, y, z), g["r"], 1, 1.25))

    def escorre(s, L, t, fundo):
        """Cai da esponja, corre na bandeja e despenca na cuba. t = tempo desde o pouso."""
        for g in s.fio:
            d = t - g["t"]
            if d <= 0 or d > 2.2:
                continue
            y0, z0 = g["y"], BASE - .03
            q = math.sqrt(2 * (z0 - zt(y0)) / 13)
            if d < q:
                L.append(((RX + g["x"], y0, z0 - 6.5 * d * d), g["r"] * .85, 1, 1 + 2.2 * d / q))
                continue
            e, v0, a = d - q, .45 * g["v"], 1.9 * g["v"]
            y = y0 - v0 * e - a / 2 * e * e
            abre = clamp((y0 - y) / .55)
            x = g["x"] * (1 - .75 * suave(abre)) + (SLOT1 * .75 + g["via"]) * suave(abre) + .018 * math.sin(y * 11 + g["via"] * 20)
            if y > -.90:
                L.append(((RX + x, y, zt(y) + .018), g["r"] * (1 - .12 * abre), 1.7, .62))
                continue
            comp = y0 + .90
            eb = (-v0 + math.sqrt(v0 * v0 + 2 * a * comp)) / a
            w, vy = e - eb, min(1.0, v0 + a * eb)
            z = .02 - .4 * w - 6.5 * w * w
            if z > fundo:
                L.append(((RX + x, -.90 - vy * .45 * w, z), g["r"] * .92, 1, 1.9 + 3 * w))
            elif fundo < -.5:                  # bate no fundo: pocinha que corre pro ralo e respingo
                h = w - (-.4 + math.sqrt(.16 + 26 * (.02 - fundo))) / 13
                if h < .50:
                    q, yb = h / .50, -.90 - vy * .45 * (w - h)
                    X, Y = RX + x + (BX - RX - x) * .35 * q + .10 * math.sin(g["f"]) * q, yb + (BY - yb) * .6 * q
                    L.append(((X, Y, -.785), g["r"] * (1.5 - .7 * q), 1.3, .35))
                    zz = -.77 + 1.5 * h - 6.5 * h * h
                    if zz > -.77 and g["f"] > 3.4:
                        L.append(((X + .9 * h * math.cos(g["f"] * 7), yb + .8 * h * math.sin(g["f"] * 7), zz), .034, 1, 1.2))

    # --- tomadas
    CAMA = (-19, 28, 14.0, (-.02, -.72, .36))

    def tomadaA(s, t):
        """A esponja cai na água suja, boia e salta pro cesto, já escorrendo."""
        s.liga([o for i in s.louca for o in i.pecas()])
        s.agua.poe(t, [(TI, P0.x, P0.y, .17), (TJ + .05, P0.x, P0.y, .13)])
        s.molha(clamp((t - TI) / .25))
        L = []
        s.solta(L, t, s.resp, WL + .02)
        if t < TJ:
            s.poe_solta(s.e1, *s.nada(t))
        elif t < TL:
            p, g = s.voo((t - TJ) / (TL - TJ))
            s.poe_solta(s.e1, p, g, 0)
        else:
            d = t - TL
            s.em_pe(s.e1, SLOT1, 1 - .26 * math.exp(-d * 8) * math.cos(d * 27))
            s.escorre(L, d, WL)
        for g in s.rastro:
            d = t - g["t"]
            if d <= 0 or g["t"] > TL - .04:
                continue
            p, _ = s.voo((g["t"] - TJ) / (TL - TJ))
            x, y, z = p.x + g["dx"] * .8, p.y + g["dy"] + g["v"] * d, p.z - .15 + 1.0 * d - 6.5 * d * d
            if z > (WL if y < BY + CD / 2 else max(.03, zt(y) if y < .56 else 0) + .02):
                L.append(((x, y, z), g["r"], 1, 1.5))
        s.gotas(L)
        k, q = suave(t / 2.6), max(0, t - TL)
        az, el, di, al = s.CAMA
        tr = (.05 * math.exp(-(t - TI) * 9) * math.sin((t - TI) * 80) if t > TI else 0) + (.04 * math.exp(-q * 10) * math.sin(q * 85))
        s.mira(az + 9 * k, el - 4 * k, di - 1.9 * k, (al[0] - .10 * k, al[1] + .30 * k, al[2] + .10 * k + tr), 62, 0, 0)

    def aperta(s, d):
        am = 1
        for ta in s.APERTA:
            e = d - ta + .10
            if 0 < e < .30:
                am = 1 - .34 * math.sin(math.pi / 2 * clamp(e / .14)) * (1 if e < .20 else 1 - suave((e - .20) / .10))
            elif e >= .30:
                am = 1 + .12 * math.exp(-(e - .30) * 8) * math.sin((e - .30) * 26)
        return am

    def tomadaB(s, t):
        """De perto: a esponja se espreme e a água corre pela bandeja até cair na cuba."""
        d = t + dict(CORTES)["B"] - TL
        s.molha(1 - .5 * suave(t / 2.2))
        s.em_pe(s.e1, SLOT1, s.aperta(d))
        L = []
        s.escorre(L, d, -.80)
        s.gotas(L)
        k = suave(t / 2.4)
        s.mira(-34 + 22 * k, 13 + 5 * k, 8.6 - 1.0 * k, (RX + SLOT1 + .10 * k, -.40, .62 - .06 * k), 62, 2 - 2 * k, .35, 1.6)

    def tomadaF(s, t):
        """De frente: a água despenca da bandeja pra dentro da cuba."""
        d = t + dict(CORTES)["F"] - TL
        s.molha(.5 - .3 * suave(t / 1.8))
        s.em_pe(s.e1, SLOT1, s.aperta(d))
        L = []
        s.escorre(L, d, -.76)
        s.gotas(L)
        k = suave(t / 1.8)
        s.mira(26 - 16 * k, 27 - 3 * k, 7.6 - .5 * k, (RX + SLOT1 + .12, -.75, .30), 62, -2 + 2 * k, .1, 1.6)

    def cai(s, it, x, t, ti, h=3.0, g=30.0):
        """Coisa caindo no cesto com amasso e quique."""
        it.poe(t, ti, (RX + x, 0, BASE), 0, h, g)

    TC = dict(det=.42, e2=.76, pal=1.06, esc=1.38)

    def tomadaC(s, t):
        """O cesto enche no ritmo."""
        s.em_pe(s.e1, SLOT1, s.bate(t, 1.0))
        s.cai(s.det, -1.05, t, s.TC["det"])
        s.cai(s.esc, 1.07, t, s.TC["esc"])
        s.cai(s.pal, .52, t, s.TC["pal"])
        d = t - s.TC["e2"]
        if d > -.4:
            s.em_pe(s.e2, SLOT2, 1 - .2 * math.exp(-d * 10) * math.cos(d * 32) if d > 0 else 1.04, 2.6 * (1 - clamp((d + .4) / .4) ** 2))
        k = suave(t / 2.2)
        tr = sum(.022 * math.exp(-(t - x) * 11) * math.sin((t - x) * 85) for x in s.TC.values() if t > x)
        s.mira(24 - 34 * k, 24 - 5 * k, 11.9 - .6 * k, (RX, -.25, .84 + tr), 62, 0, .4)

    def bate(s, t, q):
        am = 1
        for x in s.TC.values():
            if t > x:
                am -= .05 * q * math.exp(-(t - x) * 9) * math.cos((t - x) * 30)
        return am

    def cheio(s, t=None):
        s.em_pe(s.e2, SLOT2)
        for it, x in s.itens:
            it.poe(9, 0, (RX + x, 0, BASE))

    TD = .50

    def tomadaD(s, t):
        """O pano cai na barra."""
        s.cheio()
        s.em_pe(s.e1, SLOT1)
        s.liga([s.pano.o])
        s.pano.poe(t - s.TD)
        k = suave(t / 1.8)
        s.mira(30 - 22 * k, 20 - 3 * k, 10.0 - .5 * k, (RX + .14, -.62, .62), 62, -2 + 2 * k, .5)

    def tomadaE(s, t):
        """Todo mundo pula; no fim a esponja se joga de volta na água (emenda com o quadro 0)."""
        dur = TOTAL / FPS - dict(CORTES)["E"]
        s.liga([o for i in s.louca for o in i.pecas()])
        s.agua.poe(t, [])
        s.liga([s.pano.o])
        s.pano.poe(3)
        tj = dur - .60
        for it, x in [(s.e1, SLOT1), (s.e2, SLOT2)] + s.itens:
            pulo, am = 0, 1
            for tb in (.18, .78):
                e = t - tb - .10 * (x + 1.1)
                if 0 < e < .30:
                    pulo = .20 * math.sin(math.pi * e / .30)
                elif e >= .30:
                    am = 1 - .12 * math.exp(-(e - .30) * 10) * math.cos((e - .30) * 32)
            if it is s.e1:
                if t < tj:
                    e = clamp((t - tj + .22) / .22)
                    s.em_pe(it, x, am - .20 * math.sin(math.pi * e), pulo)
                else:                         # salto de volta, passa por P0 no último quadro + 1
                    u = (t - tj) / .60
                    a = Vector((RX + SLOT1, 0, BASE + .5))
                    p = a.lerp(P0, clamp((u - .24) / .60) ** 1.2)
                    p.z = a.z + (P0.z - a.z) * u + 4 * 1.38 * u * (1 - u)
                    s.poe_solta(it, p, (DEITA + .32) * suave(clamp((u - .2) / .8)), .10 * u)
            elif it is s.e2:
                s.em_pe(it, x, am, pulo)
            else:
                it.poe(9, 0, (RX + x, 0, BASE + pulo))
                it.r.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)
        k = suave(t / dur)
        az, el, di, al = s.CAMA
        s.mira(az + 34 * (1 - k), el - 7 * (1 - k), di - 2.0 * (1 - k), (al[0] - .1 * (1 - k), al[1] + .3 * (1 - k), al[2] + .15 * (1 - k)), 62, 0, 0)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
