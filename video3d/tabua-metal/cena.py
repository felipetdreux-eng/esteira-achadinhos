"""Tábua de corte de metal em 3D. Reusa ../organizador-pia/cena.py (pia, água, cromo) e, por ela, prateleira e alho."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("orgpia", Path(__file__).resolve().parents[1] / "organizador-pia" / "cena.py")
O = importlib.util.module_from_spec(_e)
_e.loader.exec_module(O)
P, H, B, K = O.P, O.H, O.B, O.K
clamp, suave, sai, mat, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 351
CORTES = [("A", 0.0), ("B", 2.8), ("C", 4.9), ("D", 6.2), ("E", 7.8), ("F", 9.8)]
DUR = dict(zip("ABCDEF", (2.8, 2.1, 1.3, 1.6, 2.0, 1.9)))
W, L, T = 2.0, 2.9, .032                       # tábua: largura, comprimento, espessura
YF = L / 2 - .25                               # centro do furo
FA, FC = .16, .66                              # altura e comprimento do furo
c_ = lambda r, z: (2 * r, 2 * r, r, z)
QX, QY, QZ = (lambda a: Quaternion((1, 0, 0), a)), (lambda a: Quaternion((0, 1, 0), a)), (lambda a: Quaternion((0, 0, 1), a))
rad = math.radians


# ---------------------------------------------------------------- materiais
def por_cor(nome, rough, **kw):
    m = mat(nome, (1, 1, 1), rough, **kw)
    nt = m.node_tree
    a = nt.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "cor"
    nt.links.new(a.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def escovado():
    """Inox escovado: riscos finos no comprimento mexem no brilho e no relevo."""
    m = mat("escovado", (.40, .41, .43), .30, Metallic=.92)
    nt = m.node_tree
    N, K_ = nt.nodes.new, nt.links.new
    p = nt.nodes["Principled BSDF"]
    co, mp, no, mr, bu, rp = (N(x) for x in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeBump", "ShaderNodeValToRGB"))
    mp.inputs["Scale"].default_value = (75, 1.6, 1)
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 1.0, 5
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = .24, .44
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .3, .7
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (.32, .33, .35, 1), (.50, .51, .53, 1)
    K_(co.outputs["Object"], mp.inputs[0])
    K_(mp.outputs[0], no.inputs["Vector"])
    K_(no.outputs[0], mr.inputs[0])
    K_(mr.outputs[0], p.inputs["Roughness"])
    K_(no.outputs[0], rp.inputs[0])
    K_(rp.outputs[0], p.inputs["Base Color"])
    K_(no.outputs[0], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .10, .004
    K_(bu.outputs[0], p.inputs["Normal"])
    return m


def madeira_velha():
    """Madeira com veio no comprimento, manchas de beterraba e um tom encardido."""
    m = mat("velha", (.5, .3, .15), .75)
    nt = m.node_tree
    N, K_ = nt.nodes.new, nt.links.new
    p, co = nt.nodes["Principled BSDF"], N("ShaderNodeTexCoord")

    def rampa(esc, det, p0, p1, c0, c1, sc=1.0, dist=0.0):
        mp, no, rp = N("ShaderNodeMapping"), N("ShaderNodeTexNoise"), N("ShaderNodeValToRGB")
        mp.inputs["Scale"].default_value = esc
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = sc, det, dist
        e = rp.color_ramp.elements
        e[0].position, e[1].position, e[0].color, e[1].color = p0, p1, (*c0, 1), (*c1, 1)
        K_(co.outputs["Object"], mp.inputs[0])
        K_(mp.outputs[0], no.inputs["Vector"])
        K_(no.outputs[0], rp.inputs[0])
        return rp.outputs[0]
    veio = rampa((1.3, 15, 15), 6, .32, .70, (.20, .095, .035), (.46, .27, .115))
    bet = rampa((1, 1, 1), 3, .515, .585, (0, 0, 0), (1, 1, 1), 2.1, .6)
    enc = rampa((1, 1, 1), 4, .50, .62, (0, 0, 0), (.75, .75, .75), 3.3, .3)

    def mistura(a, fac, cor):
        mx = N("ShaderNodeMix")
        mx.data_type = "RGBA"
        K_(fac, mx.inputs[0])
        K_(a, mx.inputs[6])
        mx.inputs[7].default_value = (*cor, 1)
        return mx.outputs[2]
    K_(mistura(mistura(veio, enc, (.050, .026, .013)), bet, (.16, .004, .040)), p.inputs["Base Color"])
    return m


def materiais():
    M = O.materiais()
    M["agua"] = mat("agua", (.90, .98, 1.0), .0, True, Transmission_Weight=1.0, IOR=1.33)
    M["metal"] = escovado()
    M["velha"] = madeira_velha()
    M["risco"] = mat("risco", (.030, .012, .008), .9)
    M["polpa"] = por_cor("polpa", .24, Coat_Weight=.7, Coat_Roughness=.10, Subsurface_Weight=.12, Subsurface_Scale=.04)
    M["pele"] = P.bump(por_cor("pele", .34, Coat_Weight=.45, Coat_Roughness=.14), 26, .18, .008)
    M["lamina"] = mat("lamina", (.58, .59, .61), .20, Metallic=.85)
    M["cabof"] = mat("cabof", (.016, .016, .019), .32, Coat_Weight=.5)
    M["g_bet"] = mat("g_bet", (.30, .002, .055), .08, Coat_Weight=.8)
    M["g_lar"] = mat("g_lar", (.86, .30, .006), .08, Coat_Weight=.8, Subsurface_Weight=.2, Subsurface_Scale=.03)
    M["suco"] = mat("suco", (.80, .30, .010), .08, Alpha=.55, Coat_Weight=1.0, Coat_Roughness=.03)
    M["sucob"] = mat("sucob", (.42, .50, .10), .08, Alpha=.50, Coat_Weight=1.0, Coat_Roughness=.03)
    M["bagaco"] = mat("bagaco", (.82, .24, .004), .3, Coat_Weight=.6)
    M["semente"] = mat("sementet", (.80, .70, .42), .35, Coat_Weight=.4)
    M["casquinha"] = mat("casquinha", (.03, .13, .012), .3, Coat_Weight=.4)
    M["pote"] = mat("pote", (.84, .80, .70), .25, Coat_Weight=.6)
    M["movel"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.66, .64, .58, 1)
    return M


# ---------------------------------------------------------------- peças
class Tabua:
    """Chapa fina com furo de alça. Origem no centro, comprimento em y, furo em +y."""

    def __init__(s, M):
        s.r = vazio("tabua")
        bm = bmesh.new()
        ed = []
        for pts in (B.rr(W, L, .17, 14), [(x, y + YF) for x, y in B.rr(FC, FA, FA / 2 - .002, 12)]):
            vs = [bm.verts.new((x, y, -T / 2)) for x, y in pts]
            ed += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
        bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=ed)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if sum(f.normal.z for f in bm.faces) > 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        ext = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces), use_keep_orig=True)
        for v in [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]:
            v.co.z = T / 2
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("chapa")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(M["metal"])
        o = bpy.data.objects.new("chapa", me)
        bpy.context.collection.objects.link(o)
        o.parent = s.r
        O.chanfra(o, .008, 2)
        s.p = [o]

    def poe(s, loc, q, esc=1.0):
        s.p[0].hide_render = False
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, q, (esc,) * 3


VW, VD, VH = 2.45, 1.32, .15


def tabua_velha(M):
    r = vazio("tvelha")
    o = O.chanfra(H.loft("tv", [(VW - .02, VD - .02, .14, 0), (VW, VD, .15, .02), (VW, VD, .15, VH - .02), (VW - .03, VD - .03, .14, VH)], M["velha"], r, liso=40), .01)
    rnd = random.Random(4)
    V, F = [], []
    for i in range(46):                          # cortes de faca antigos
        a = rnd.gauss(1.45, .22) if i % 5 else rnd.uniform(-.5, .5)
        x, y, c, e = rnd.uniform(-.95, .95), rnd.uniform(-.42, .42), rnd.uniform(.12, .42), rnd.uniform(.003, .008)
        d, n = Vector((math.cos(a), math.sin(a))), Vector((-math.sin(a), math.cos(a)))
        q = [Vector((x, y)) + d * c / 2 * u + n * e * v for u, v in ((-1, 0), (0, -1), (1, 0), (0, 1))]
        if max(abs(p.x) for p in q) > VW / 2 - .06 or max(abs(p.y) for p in q) > VD / 2 - .06:
            continue
        b = len(V)
        V += [(p.x, p.y, VH + .0015 + .00002 * i) for p in q]
        F.append((b, b + 1, b + 2, b + 3))
    ri = obj("riscos", V, F, M["risco"], 0)
    ri.parent = r
    return r, [o, ri]


def faca(M):
    """Origem no meio do fio; lâmina no plano yz, ponta em +y, cabo em -y."""
    r = vazio("faca")
    n, c, h = 24, 1.45, .34
    V, F = [], []
    for i in range(n + 1):
        u = i / n
        y = -c / 2 + c * u
        fio = .20 * max(0, (u - .55) / .45) ** 2.2
        costa = h - .11 * max(0, (u - .5) / .5) ** 1.8
        costa = max(costa, fio + .004)
        V += [(0, y, fio), (-.013, y, costa), (.013, y, costa)]
    for i in range(n):
        a, b = 3 * i, 3 * i + 3
        F += [(a, a + 1, b + 1, b), (a + 2, a, b, b + 2), (a + 1, a + 2, b + 2, b + 1)]
    F += [(0, 2, 1), (3 * n, 3 * n + 1, 3 * n + 2)]
    lam = obj("lamina", V, F, M["lamina"], 30)
    lam.parent = r
    co = vazio("cabo", r)
    co.location, co.rotation_quaternion = (0, -c / 2 + .02, h - .115), QX(math.pi / 2)
    H.loft("cabo", [(.075, .15, .035, 0), (.085, .17, .04, .03), (.085, .17, .04, .10), (.080, .15, .038, .35), (.090, .18, .042, .66), (.080, .16, .04, .74), (.03, .08, .012, .76)], M["cabof"], co, liso=60)
    return r, [o for o in r.children_recursive if o.type == "MESH"]


def pinta_pepino(q, a, s):
    if q > .95:
        return (.10, .26, .02)
    if q > .84:
        u = (q - .84) / .11
        return (.52 - .30 * u, .66 - .28 * u, .16 - .10 * u)
    c = (.60, .70, .24)
    lobo = .56 + .07 * math.cos(3 * a + s)
    if q < lobo:
        c = (.50, .62, .17)
        k = 21
        w = ((a * k / math.tau + s) % 1 - .5) * math.tau / k * max(q, .05)
        if (w / .034) ** 2 + ((q - .40 - .05 * math.cos(3 * a + s)) / .10) ** 2 < 1:
            c = (.84, .84, .50)
        if q < .10:
            c = (.66, .74, .34)
    return c


def pinta_laranja(q, a, s):
    if q > .955:
        return (.80, .22, .003)
    if q > .885:
        return (.90, .66, .30)
    if q < .075:
        return (.90, .70, .36)
    n = 10
    w = abs((a * n / math.tau + s) % 1 - .5)            # .5 = na membrana
    if (.5 - w) * math.tau / n * q < .013:
        return (.92, .62, .22)
    g = .5 + .5 * math.sin(a * 57 + 9 * math.sin(q * 7 + int(a * n / math.tau + s) * 2.1))
    return (.80 + .06 * g, .215 + .10 * g, .003 + .010 * g)


def pinta_beterraba(q, a, s):
    g = .5 + .5 * math.sin(q * 34 + .5 * math.sin(3 * a + s))
    if q > .96:
        return (.085, .008, .020)
    return (.20 + .19 * g, .002 + .012 * g, .045 + .055 * g)


def pele_pepino(x, a):
    g = clamp(.5 + .7 * math.sin(a * 9 + .8 * math.sin(x * 3)) + .2 * math.sin(a * 23 + x * 9))
    return (.022 + .075 * g ** 3, .098 + .13 * g ** 3, .008 + .012 * g)


class Fatiado:
    """Comida em rodelas encostadas (eixo x). Cada corte solta a rodela da direita, que deita na pilha."""

    def __init__(s, M, nome, perfil, comp, n, nc, pinta, pele, incl, seg=84, anel=16):
        """perfil(u) = raio com u de 0 a 1; nc = quantas rodelas serão cortadas; incl = ângulos finais."""
        s.t, s.n, s.nc, s.R = comp / n, n, nc, max(perfil(i / 40) for i in range(41))
        s.o, s.h = [], []
        t = s.t
        for k in range(n):                       # k = 0 é a da ponta direita
            u1, u0 = 1 - k / n, 1 - (k + 1) / n
            V, F, C = [], [], []
            sub = 6 if k in (0, n - 1) else 3
            for i in range(sub + 1):
                u = u0 + (u1 - u0) * i / sub
                if k == 0:
                    u = u0 + (u1 - u0) * math.sin(math.pi / 2 * i / sub)
                if k == n - 1:
                    u = u1 - (u1 - u0) * math.sin(math.pi / 2 * (1 - i / sub))
                r, x = perfil(u), (u - (u0 + u1) / 2) * comp
                for j in range(seg):
                    a = math.tau * j / seg
                    V.append((x, r * math.cos(a), r * math.sin(a)))
                    C.append(pele(u * comp, a))
            F += [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(sub) for j in range(seg)]
            ns = len(F)
            for lado, u, x in ((-1, u0, -t / 2), (1, u1, t / 2)):
                r, b = perfil(u), len(V)
                for i in range(anel + 1):
                    q = (i / anel) ** .8
                    for j in range(seg):
                        a = math.tau * j / seg
                        V.append((x, q * r * math.cos(a), q * r * math.sin(a)))
                        C.append(pinta(q, a, .35 + (0 if lado > 0 else .0)))
                for i in range(anel):
                    for j in range(seg):
                        f = (b + i * seg + j, b + (i + 1) * seg + j, b + (i + 1) * seg + (j + 1) % seg, b + i * seg + (j + 1) % seg)
                        F.append(f if lado > 0 else f[::-1])
            me = bpy.data.meshes.new(nome)
            me.from_pydata(V, [], F)
            me.materials.append(M["pele"])
            me.materials.append(M["polpa"])
            for i, p in enumerate(me.polygons):
                p.material_index = 0 if i < ns else 1
                p.use_smooth = i < ns
            at = me.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
            for i, c in enumerate(C):
                at.data[i].color = (*c, 1)
            o = bpy.data.objects.new(nome, me)
            bpy.context.collection.objects.link(o)
            o.rotation_mode = "QUATERNION"
            s.o.append(o)
            s.h.append(max(perfil(u0), perfil(u1), perfil((u0 + u1) / 2)))
        s.fi = [rad(incl[min(k, len(incl) - 1)]) for k in range(nc)]
        s.d = [t] + [s.encosta(k) for k in range(1, nc)]

    def ret(s, k, fi, px):
        """Cantos da rodela k no corte xz, com o canto de baixo à direita em (px, 0)."""
        t, r = s.t, s.h[k]
        cx, cz = px - t / 2 * math.cos(fi) + r * math.sin(fi), t / 2 * math.sin(fi) + r * math.cos(fi)
        ex, ez = (math.cos(fi), -math.sin(fi)), (math.sin(fi), math.cos(fi))
        return (cx, cz), (ex, ez), (t / 2, r)

    def bate(s, a, b):
        for ax in (*a[1], *b[1]):
            p = [sum(c * d for c, d in zip(q[0], ax)) for q in (a, b)]
            e = [sum(h * abs(sum(c * d for c, d in zip(v, ax))) for h, v in zip(q[2], q[1])) for q in (a, b)]
            if abs(p[0] - p[1]) >= e[0] + e[1]:
                return False
        return True

    def encosta(s, k):
        """Quanto a rodela k-1 fica à direita da k pra só encostar."""
        x = 4 * s.R
        b = s.ret(k, s.fi[k], 0)
        while x > 0 and not s.bate(s.ret(k - 1, s.fi[k - 1], x), b):
            x -= .003
        return x + .006

    def xcorte(s, x1, i):
        """Onde a faca desce no corte i."""
        return x1 - s.t * (i + 1)

    def poe(s, t, x1, y, z, tc, liga=True, dt=.15):
        """x1 = ponta direita; tc = instantes dos cortes. Devolve nada; posiciona tudo em coordenadas do mundo."""
        for k, o in enumerate(s.o):
            o.hide_render = not liga
            o.scale = (1, 1, 1)
            xc = x1 - s.t * (k + .5)
            if k >= s.nc or k >= len(tc) or t <= tc[k]:
                o.location, o.rotation_quaternion = (xc, y, z + s.R), Quaternion()
                continue
            u = clamp((t - tc[k]) / dt)
            fi = s.fi[k] * u * u
            px = xc + s.t / 2 + .012 + sum((s.d[i] - s.t) * suave((t - tc[i]) / .11) for i in range(k + 1, min(s.nc, len(tc))) if t > tc[i])
            (cx, cz), _, _ = s.ret(k, fi, px)
            quica = .02 * math.exp(-(t - tc[k] - dt) * 14) * abs(math.sin((t - tc[k] - dt) * 30)) if u >= 1 else 0
            o.location = (cx, y, z + cz + (s.R - s.h[k]) * (1 - u * u) + quica)
            o.rotation_quaternion = QY(fi)


def golpe(t, tc, alto):
    """Altura do fio da faca: 0 no instante de cada corte."""
    if not tc:
        return alto
    if t < tc[0]:
        return alto * (1 - clamp((t - tc[0] + .10) / .10) ** 2)
    for a, b in zip(tc, tc[1:]):
        if a <= t < b:
            u = (t - a) / (b - a)
            return alto * math.sin(math.pi * clamp(u ** .85)) ** .8 * min(1, (b - a) / .13)
    return alto * suave((t - tc[-1]) / .16)


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.0, .080, .058, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.92, 1, .97, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.35, 1, .70), 300
    l["contra"].color, l["lado"].color = (1, .95, .88), (.95, .98, 1)
    l["chave"].energy, l["frente"].energy = 560, 300


# ---------------------------------------------------------------- filme
YC = -.55                                        # centro das tábuas deitadas
TCA = [-.60, -.30, .0, .30, .58, .86]          # cortes da beterraba (tempo da cena A)
TH, DH = 1.22, .34                               # a de metal dá o carrinho; bate no chão em TH + DH
YS, AS = .52, rad(78)                            # em pé: pé da tábua e inclinação
GIRO = rad(-90)
TCB = [.20 + .135 * i for i in range(11)]
TCC = [.46 + .10 * i for i in range(5)]
XT, XB, YB, XL, YL = -.12, .16, -.02, .06, -1.02           # ponta direita do pepino e da laranja
AR = math.atan2(.782, 1.26)                      # tábua apoiada na borda da cuba
PE = Vector((O.BX, -2.02, -.745))
BATE_AGUA = 1.72                                 # onde a água bate, medido do pé
BICO = Vector((.10, 0, 1.42))


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.tab = [Tabua(M) for _ in range(3)]
        s.rv, s.pv = tabua_velha(M)
        s.rf, s.pf = faca(M)
        s.bet = Fatiado(M, "bet", lambda u: .42 * max(.02, 1 - abs(2 * u - 1.02) ** 2.6) ** .5, .92, 10, 6, pinta_beterraba, lambda x, a: (.105, .014, .026), (90, 72, 60, 54, 51, 50))
        s.pep = Fatiado(M, "pep", lambda u: .255 * (max(.0, 1 - max(0, 1 - u / .22) ** 2.2) ** .5 * .93 + .07 * u) * (1 if u < .97 else .97) + .004, 1.55, 18, 11, pinta_pepino, pele_pepino, (90, 72, 60, 53, 49, 47))
        s.lar = Fatiado(M, "lar", lambda u: .47 * max(.004, 1 - (2 * u - 1) ** 2) ** .5, .92, 8, 5, pinta_laranja, lambda x, a: (.80, .215, .003), (90, 70, 60, 54, 52), 120, 26)
        # pote com colheres atrás
        s.pote = vazio("pote")
        H.loft("pote", [c_(.30, 0), c_(.33, .02), c_(.35, .10), c_(.35, .95), c_(.37, .97), c_(.37, 1.02), c_(.33, 1.02), c_(.32, .2)], M["pote"], s.pote, liso=50)
        for x, y, a, b in ((-.12, .0, -.17, 1.40), (.10, .05, .15, 1.55), (.0, .12, .02, 1.25)):
            t_ = Vector((math.sin(a), .06, math.cos(a)))
            p0 = Vector((x, y, .15))
            K.tubo("colher", [tuple(p0 + t_ * q) for q in (0, b)], .035, M["madeira"], s.pote, .045)
            v = vazio("concha", s.pote)
            v.location, v.rotation_quaternion = p0 + t_ * (b + .15), QY(a)
            q = H.loft("concha", [c_(max(.012, .155 * math.sin(math.pi * k / 18) ** .5), -.22 + .43 * k / 18) for k in range(19)], M["madeira"], v, liso=80)
            q.scale = (1, .3, 1)
        s.ppote = [o for o in s.pote.children_recursive if o.type == "MESH"]
        # gotinhas
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=1)
        o = bpy.context.object
        bola = o.data
        bola.shade_smooth()
        bola.materials.append(M["g_bet"])
        bpy.data.objects.remove(o)
        rnd = random.Random(11)
        s.gb, s.gl = [], []

        def gota(m, t, p, v, r):
            g = poe_malha("gota", bola, m, None)
            return dict(o=g, t=t, p=Vector(p), v=Vector(v), r=r)
        for i, tc in enumerate(TCA):
            x = s.bet.xcorte(XT, i)
            for _ in range(20):
                a = rnd.uniform(0, math.tau)
                s.gb.append(gota(M["g_bet"], tc, (x, YC + rnd.uniform(-.25, .25), VH + rnd.uniform(.05, .5)), (rnd.uniform(-.4, 1.9), 1.1 * math.sin(a), rnd.uniform(1.0, 4.2)), rnd.uniform(.012, .034)))
        for i, tc in enumerate(TCC):
            x = s.lar.xcorte(XL, i)
            for _ in range(34):
                a = rnd.uniform(0, math.tau)
                s.gl.append(gota(M["g_lar"], tc, (x, YL + rnd.uniform(-.3, .3), T + rnd.uniform(.1, .7)), (rnd.uniform(-1.6, 2.4), 1.5 * math.sin(a), rnd.uniform(1.0, 5.0)), rnd.uniform(.010, .030)))
        s.voo = [(Vector((rnd.uniform(-7.5, -3), rnd.uniform(-15, -12), rnd.uniform(4, 8))), Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), rnd.uniform(6, 14)) for _ in range(10)]
        # sujeira na tábua (coordenadas da tábua: x, distância do pé)
        s.suj, s.poca = [], ([], [])
        s.pm = []
        for nome, m in (("sucoA", M["suco"]), ("sucoB", M["sucob"])):
            mb = bpy.data.metaballs.new(nome)
            mb.resolution = mb.render_resolution = .022
            mb.threshold = .35
            mb.materials.append(m)
            mo = bpy.data.objects.new(nome, mb)
            bpy.context.collection.objects.link(mo)
            mo.location, mo.rotation_mode, mo.rotation_quaternion = PE, "QUATERNION", QX(AR)
            for _ in range(60):
                mb.elements.new(type="ELLIPSOID")
            s.pm.append((mo, mb))
        for i in range(120):
            tipo = i % 6
            x, d = clamp(rnd.gauss(0, .30), -.62, .62), clamp(rnd.gauss(1.35, .42), .45, 2.15)
            if tipo < 3:
                s.poca[tipo == 2].append(dict(x=x, d=d, r=rnd.uniform(.10, .27), g=rnd.uniform(0, 6), v=rnd.uniform(.75, 1.2)))
                continue
                m, e = M["suco"] if tipo < 2 else M["sucob"], (rnd.uniform(.06, .20), rnd.uniform(.06, .17), .010 + .00006 * i)
            elif tipo == 3:
                m, e = M["bagaco"], (rnd.uniform(.02, .05), rnd.uniform(.015, .03), .018)
            elif tipo == 4:
                m, e = M["semente"], (.040, .020, .013)
            else:
                m, e = M["casquinha"], (rnd.uniform(.03, .06), .018, .010)
            s.suj.append(dict(o=poe_malha("suj", bola, m, None), x=x, d=d, e=e, g=rnd.uniform(0, 6), v=rnd.uniform(.75, 1.2)))
        for q in s.suj + s.gb + s.gl:
            q["o"].rotation_mode = "QUATERNION"
        # pia e torneira
        s.pia = [o for o in O.bancada(M) if o.name.split(".")[0] not in ("torneira", "bica", "alavanca")]
        by = PE.y + BATE_AGUA * math.cos(AR)
        s.bz = PE.z + BATE_AGUA * math.sin(AR)
        s.by = by
        s.pia += [H.loft("torn", [c_(.17, 0), c_(.17, .03), c_(.11, .05), c_(.105, .40), c_(.06, .42)], M["cromo"], None, liso=40),
                  K.tubo("bica", O.curva([(1.42, .62, .2), (1.42, .62, 1.95), (BICO.x, by, 1.95), (BICO.x, by, BICO.z)], .42, 14), .075, M["cromo"], None),
                  H.loft("ponta", [c_(.085, 0), c_(.10, .02), c_(.10, .20), c_(.08, .22)], M["cromo"], None, liso=40),
                  K.tubo("alav", [(1.50, .62, .24), (1.68, .60, .30), (1.74, .58, .58)], .034, M["cromo"], None)]
        s.pia[-4].location = (1.42, .62, 0)
        s.pia[-2].location = (BICO.x, by, BICO.z - .06)
        s.gobj, s.mb = B.gotas_obj(M, 1100)
        s.mb.resolution = s.mb.render_resolution = .021
        s.gobj.location, s.gobj.rotation_mode, s.gobj.rotation_quaternion = PE, "QUATERNION", QX(AR)      # malha alinhada com a tábua: água sem degrau
        s.fio, t = [], .10
        while t < 2.0:
            t += rnd.expovariate(560)
            s.fio.append(dict(t=t, a=rnd.uniform(0, math.tau), r=rnd.uniform(.055, .090), k=rnd.uniform(.30, .66), v=rnd.uniform(.8, 1.25), f=rnd.uniform(0, 6)))
        # varão e ganchos
        s.var = vazio("varao")
        s.pvar = [K.tubo("varao", [(-9, 0, 0), (9, 0, 0)], .055, M["cromo"], s.var)]
        s.gan = []
        for i in range(3):
            v = vazio("gv")
            p = [(0, .085 * math.cos(a), .085 * math.sin(a)) for a in [-.6 + (math.pi + .6) * k / 11 for k in range(12)]] + [(0, -.085, -.2)]
            p += [(0, -.085 - .11 + .11 * math.cos(a), -.30 + .11 * math.sin(a)) for a in [-(math.pi + .2) * k / 13 for k in range(14)]]
            s.gan.append((v, K.tubo("gancho", p, .026, M["cromo"], v)))
        s.tudo = [o for o in bpy.data.objects if o.type in ("MESH", "META") and o.name != "fundo"]
        s.fundo = bpy.data.objects["fundo"]

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        s.fundo.location.z = O.PISO if nome == "D" else 0
        k = {"A": suave((t - TH) / .5), "B": 1, "C": 1}.get(nome, 0)
        l = bpy.data.lights
        l["contra"].energy, l["topo"].energy = 420 - 300 * k, 260 - 110 * k
        l["frente"].energy = 300 - {"E": 120, "F": 150 * (1 - suave((t - 10.1) / 1.4))}.get(nome, 0)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=2.0):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def poe_faca(s, x, y, z, incl=0.0, giro=0.0, q=None):
        s.liga(s.pf)
        s.rf.location = (x, y, z)
        s.rf.rotation_quaternion = q if q else QZ(giro) @ QX(-incl)

    def pinga(s, l, t, piso, g=14.0, dentro=None):
        for e in l:
            d = t - e["t"]
            o = e["o"]
            if d <= 0:
                continue
            tq = (e["v"].z + math.sqrt(e["v"].z ** 2 + 2 * g * max(0, e["p"].z - piso))) / g
            q = min(d, tq)
            p = e["p"] + e["v"] * q - Vector((0, 0, g / 2 * q * q))
            if d > tq and dentro and not dentro(p):
                continue
            s.liga([o])
            a = clamp((d - tq) / .05)
            o.location, o.scale, o.rotation_quaternion = p, (e["r"] * (1 + .7 * a),) * 2 + (e["r"] * (1 - .8 * a),), Quaternion()

    # --- cena A (vale também com tempo negativo, no fim do vídeo)
    def velha(s, t):
        """Tábua velha com a beterraba sendo cortada. Tempo negativo: elas chegam."""
        if t < 0:
            d = t + 1.38
            z = 15 * clamp(-d, 0, 9) ** 2 if d < 0 else max(0, .9 * d - 13 * d * d)
            zb = 15 * max(0, -(t + 1.02)) ** 2 if t < -1.02 else max(0, 1.2 * (t + 1.02) - 13 * (t + 1.02) ** 2)
            s.rv.location, s.rv.rotation_quaternion = (0, YC, z), QZ(.25 * min(0, d))
        else:
            z = zb = 0
            s.rv.location, s.rv.rotation_quaternion = (0, YC, 0), Quaternion()
        s.liga(s.pv)
        s.bet.poe(t, XT, YC, VH + .003 + zb, TCA)
        s.pinga(s.gb, t, VH + .004, dentro=lambda p: abs(p.x) < VW / 2 - .03 and abs(p.y - YC) < VD / 2 - .03)
        tk = TH + .10                             # o pé da tábua de metal encosta
        if t > tk:
            d = t - tk
            p = Vector((-6.5, -11.5, 5.0)) * d + Vector((0, 0, -7 * d * d))
            s.rv.location = Vector((0, YC, 0)) + p
            s.rv.rotation_quaternion = QY(-3.5 * d) @ QX(-5.5 * d) @ QZ(-4 * d)
            for o, (v, e, w) in zip(s.bet.o, s.voo):
                o.location = o.location + v * d + Vector((0, 0, -9 * d * d))
                o.rotation_quaternion = Quaternion(e, w * d) @ o.rotation_quaternion
            for e in s.gb:
                e["o"].hide_render = True
            if d > .6:
                for o in s.pv + s.bet.o:
                    o.hide_render = True
        # faca
        i = min(len(TCA) - 1, max(0, sum(t > c + .12 for c in TCA)))
        x = s.bet.xcorte(XT, i)
        if i and t < TCA[i]:
            x = s.bet.xcorte(XT, i - 1) + (x - s.bet.xcorte(XT, i - 1)) * suave((t - TCA[i - 1] - .12) / .12)
        h = golpe(t, TCA, .95)
        sobe = 9 * max(0, t - .98) ** 1.6 * 2 + (9 * max(0, -.80 - t) ** 1.5 * 2 if t < 0 else 0)
        if sobe < 7:
            s.poe_faca(x, YC - .10, VH + .004 + h + sobe, .30 * min(1, h / .5))

    def em_pe(s, a=0.0, z=0.0):
        """Tábua de metal em pé encostada no pote."""
        q = AS + a
        s.tab[0].poe(Vector((0, YS + L / 2 * math.cos(q), z + L / 2 * math.sin(q))), QX(q))

    def tomadaA(s, t, dt=0.0):
        """Beterraba manchando a tábua velha; a de metal dá um carrinho e toma o lugar."""
        s.liga(s.ppote)
        s.pote.location = (0, 1.62, 0)
        s.velha(t)
        tb = TH + DH
        if t < TH:
            s.em_pe(-.10 * suave((t - .96) / .22) + .008 * math.sin(t * 40) * math.exp(-5 * min(abs(t - c) for c in TCA)))
        else:
            u = clamp((t - TH) / DH)
            d = t - tb
            q = (AS - .10) * (1 - u ** 2.0) if d < 0 else .07 * math.exp(-d * 8) * abs(math.sin(d * 20))
            y = YS + (YC - L / 2 - YS) * u ** 1.4
            g = GIRO * suave((t - 2.08) / .42)
            pulo = .35 * math.sin(math.pi * clamp((t - 2.08) / .40))
            s.tab[0].poe(QZ(g) @ Vector((0, L / 2 * math.cos(q) - L / 2, 0)) + Vector((0, y + L / 2, T / 2 + L / 2 * math.sin(q) + pulo)), QZ(g) @ QX(q))
        if t > 2.2:                               # o pepino cai
            d = t - 2.60
            z = T + (15 * d * d if d < 0 else max(0, 1.1 * d - 13 * d * d))
            s.pep.poe(-1, XB, YB, z + .003, [])
        k, q = suave(t / 1.3), suave((t - 1.35) / 1.4)
        tr = .07 * math.exp(-(t - tb) * 9) * math.sin((t - tb) * 80) if t > tb else 0
        s.mira(24 - 5 * k - 5 * q, 21 + 1 * k + 13 * q, 12.2 - .5 * k - 2.0 * q, (.0, -.30 - .1 * q, 1.12 - .74 * q + tr), 62, 0, .3, 3.0)

    def base_deitada(s, am=0.0):
        s.tab[0].poe((0, YC, T / 2 + am), QZ(GIRO))

    def tomadaB(s, t):
        """Faca no pepino: rodelas deitam em fila."""
        s.base_deitada()
        s.pep.poe(t, XB, YB, T + .003, TCB)
        i = min(len(TCB) - 1, sum(t > c + .05 for c in TCB))
        x = s.pep.xcorte(XB, i)
        if i and t < TCB[i]:
            x = s.pep.xcorte(XB, i - 1) - s.pep.t * suave((t - TCB[i - 1] - .05) / .06)
        h = golpe(t, TCB, .46 if t > TCB[0] else .9)
        s.poe_faca(x, YB - .08, T + .004 + h + 16 * max(0, t - TCB[-1] - .10) ** 2, .16 * min(1, h / .4))
        k = suave(t / 2.1)
        s.mira(33 - 11 * k, 25 + 5 * k, 8.3 + 1.7 * k, (.02 + .02 * k, -.12 - .28 * k, .24 - .10 * k), 62, 3 - 3 * k, .2, 2.4)

    def tomadaC(s, t):
        """Laranja cai, leva cinco cortes e abre em rodelas."""
        s.base_deitada()
        s.pep.poe(9, XB, YB, T + .003, TCB)
        d = t - .24
        z = 16 * d * d if d < 0 else max(0, 1.5 * d - 13 * d * d)
        s.lar.poe(t, XL, YL, T + .003 + z, TCC)
        s.pinga(s.gl, t, T + .004, dentro=lambda p: abs(p.x) < L / 2 - .05 and abs(p.y - YC) < W / 2 - .05)
        i = min(len(TCC) - 1, sum(t > c + .04 for c in TCC))
        x = s.lar.xcorte(XL, i)
        if i and t < TCC[i]:
            x = s.lar.xcorte(XL, i - 1) - s.lar.t * suave((t - TCC[i - 1] - .04) / .05)
        h = golpe(t, TCC, .75 if t > TCC[0] else 1.6)
        s.poe_faca(x, YL + .02, T + .004 + h + 16 * max(0, t - TCC[-1] - .10) ** 2, .15 * min(1, h / .5))
        k = suave(t / 1.3)
        s.mira(30 - 8 * k, 33 - 3 * k, 9.3 - .5 * k, (.05 + .06 * k, -.66, .22), 62, -2 + 2 * k, .3, 2.2)

    # --- água
    def agua(s, t):
        Lg = []
        n = QX(AR)
        ey, ez = n @ Vector((0, 1, 0)), n @ Vector((0, 0, 1))
        hit = PE + ey * BATE_AGUA + ez * T
        hit.x = BICO.x
        z0 = BICO.z - .06
        # jato
        cab = 1.6 * (t - .02) + 6.5 * max(0, t - .02) ** 2
        N = 46
        for i in range(N):
            q = (i + (t * 9) % 1) / N * (z0 - hit.z)
            if 0 < q < cab and t > .02:
                Lg.append((Vector((BICO.x + .008 * math.sin(q * 9 - t * 40), hit.y + .008 * math.cos(q * 11 - t * 37), z0 - q)), .088 - .018 * q, (1, 1, 1.5), None))
        for g in s.fio:
            e = t - g["t"] - .20
            if e <= 0 or e > 1.3:
                continue
            r = g["k"] * (1 - math.exp(-6.5 * e * g["v"]))
            x = r * math.cos(g["a"]) * (1 + .15 * e) + .02 * math.sin(7 * e + g["f"])
            y = r * math.sin(g["a"]) * .85 - (.25 * e + 2.3 * e * e) * g["v"]
            dist = BATE_AGUA + y
            if dist < .03:
                continue
            p = hit + Vector((x, 0, 0)) + ey * y + ez * .012
            Lg.append((p, g["r"] * (1.0 - .18 * clamp(e)), (1, 1.5 + e, .42), n))
            if g["f"] > 5.55 and e < .5:         # respingo
                w = Vector((1.5 * math.cos(g["a"]), 1.1 * math.sin(g["a"]) - .4, 2.2 * g["v"])) * e - Vector((0, 0, 6.5 * e * e))
                p = hit + w
                if (p - PE).dot(ez) > .05:
                    Lg.append((p, .036, (1, 1, 1.2), None))
        s.gobj.hide_render = not Lg
        inv = n.inverted()
        for i, el in enumerate(s.mb.elements):
            if i < len(Lg):
                p, r, (a, b, c), q = Lg[i]
                el.co, el.radius, el.size_x, el.size_y, el.size_z = inv @ (p - PE), r, a, b, c
                el.rotation = Quaternion() if q else inv
            else:
                el.co, el.radius = (0, 0, -20), .02

    def tomadaD(s, t):
        """Tábua suja na cuba: a água bate e leva tudo."""
        s.liga(s.pia)
        n = QX(AR)
        ey, ez = n @ Vector((0, 1, 0)), n @ Vector((0, 0, 1))
        s.tab[0].poe(PE + ey * (L / 2) + ez * (T / 2), n)
        def leva(q):
            d = q["d"] - BATE_AGUA
            rr = math.hypot(q["x"] - BICO.x, d)
            if d > -.35:
                ta = .30 + .22 * rr
            else:
                ta = .30 + (-.25 + math.sqrt(.0625 + 9.2 * max(0, -d - .30))) / 4.6
            ta += .25 * max(0, abs(q["x"] - BICO.x) - .3)
            e = max(0, t - ta)
            des = (.5 * e + 2.4 * e * e) * q["v"]
            y = q["d"] - des
            return e, y, 1 - clamp(e / .55)
        for (mo, mb), l in zip(s.pm, s.poca):
            mo.hide_render = True
            for i, el in enumerate(mb.elements):
                el.co, el.radius = (0, 0, -20), .02
                if i < len(l):
                    q = l[i]
                    e, y, k = leva(q)
                    if y > .10 and k > .12:
                        mo.hide_render = False
                        el.co = (q["x"], y, T - .004)
                        el.radius, el.size_x, el.size_y, el.size_z = q["r"] * k ** .5, 1.1, 1 + 1.2 * clamp(e * 3), .13
        for q in s.suj:
            e, y, k = leva(q)
            if y < .08 or k < .03:
                continue
            s.liga([q["o"]])
            q["o"].location = PE + Vector((q["x"] - (q["x"] - BICO.x) * .10 * clamp(e * 3), 0, 0)) + ey * y + ez * (T + .002)
            q["o"].rotation_quaternion = n @ QZ(q["g"] * (1 - clamp(e * 4)))
            q["o"].scale = (q["e"][0] * k, q["e"][1] * k * (1 + 2.0 * clamp(e * 4)), q["e"][2])
        s.agua(t)
        k = suave(t / 1.6)
        s.mira(-20 + 14 * k, 37 - 3 * k, 10.6 - 1.2 * k, (.12, -.62, .28), 62, -2 + 2 * k, .2, 3.0)

    # --- varão
    ZV = 3.45
    PEND = ((-1.10, .72, .98), (.27, .55, 1.20), (1.38, .43, 1.40))   # x, escala, instante

    def tomadaE(s, t):
        """De lado é uma linha; depois pendura pelo furo, e as outras vêm atrás."""
        s.liga(s.pvar)
        s.var.location = (0, 0, s.ZV)
        for i, ((x, e, tq), (v, g), tb) in enumerate(zip(s.PEND, s.gan, s.tab)):
            d = t - tq
            s.liga([g])
            ang = .30 * math.exp(-2.0 * d) * math.sin(8.5 * d) if d > 0 else 0
            v.location, v.rotation_quaternion = (x, 0, s.ZV), QX(ang)
            pe = QX(math.pi / 2)                  # em pé, furo em cima, frente pra câmera
            topo = (YF + FA / 2) * e              # do centro da tábua até a beira de cima do furo
            alvo = Vector((x, 0, s.ZV)) + QX(ang) @ Vector((0, -.195, -.384 - topo))
            if d >= 0:
                tb.poe(alvo, QX(ang) @ pe, e)
                continue
            if i == 0:
                # gira devagar mostrando a espessura e voa pro gancho
                u = suave((t - .56) / (tq - .56))
                giro = rad(30 + 57 * sai(t / .30, 2) + 7 * clamp((t - .30) / .30)) if t < .60 else rad(94 + 86 * suave((t - .60) / .26))
                giro += rad(-13) * (1 - u)
                p = Vector((.05, -1.6, 1.55 + .05 * math.sin(t * 5))).lerp(alvo + Vector((0, 0, .0)), u) + Vector((0, -.5 * math.sin(math.pi * u), .34 * math.sin(math.pi * clamp(u)) + .16 * math.sin(math.pi * clamp((u - .7) / .3))))
                tb.poe(p, QZ(giro - math.pi) @ pe, .92 + (e - .92) * u)
            else:
                u = clamp(1 + d / .36)
                if u <= 0:
                    continue
                p = alvo + Vector((3.2 * (1 - u) ** 1.5, -1.8 * (1 - u) ** 1.2, .5 * math.sin(math.pi * u) - .4 * (1 - u)))
                tb.poe(p, QZ(-2.2 * (1 - u)) @ pe, e)
        k = suave(t / 2.0)
        s.mira(-13 + 18 * k, 4 + 3 * k, 10.4 + 1.9 * k, (.06 * k, -.6 * (1 - k), 1.72 + .22 * k), 62, 0, .3 + 1.0 * (1 - k), 2.4)

    def tomadaF(s, t):
        """A tábua velha volta; o último quadro emenda no quadro 0."""
        a = t - DUR["F"]
        s.liga(s.ppote)
        s.pote.location = (0, 1.62, 0)
        s.velha(a)
        d = a + 1.38
        pulo = .22 * math.sin(math.pi * clamp(d / .26)) if d > 0 else 0
        s.em_pe(.0 + .008 * math.sin(a * 40) * math.exp(-5 * min(abs(a - c) for c in TCA)) - .05 * math.sin(math.pi * clamp(d / .26)), pulo)
        k = suave(t / DUR["F"])
        tr = .05 * math.exp(-d * 9) * math.sin(d * 80) if d > 0 else 0
        s.mira(24 - 26 * (1 - k), 21 - 5 * (1 - k), 12.2 - .9 * (1 - k), (.0, -.30, 1.12 + tr), 62, 0, .3, 3.0)


if __name__ == "__main__":
    if "--mede" in __import__("sys").argv:
        F = Filme()
        for n, c, x, tc in (("bet", F.bet, XT, TCA), ("pep", F.pep, XB, TCB), ("lar", F.lar, XL, TCC)):
            c.poe(9, x, 0, 0, tc)
            print(n, "vai de", round(c.o[-1].location.x - c.t / 2, 2), "a", round(c.o[0].location.x + c.h[0], 2))
        raise SystemExit
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
