"""Jogo americano redondo de borda ondulada em 3D. Reusa ../alho/cena.py (que traz manga, cereja e potes)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector

_e = importlib.util.spec_from_file_location("alho3d", Path(__file__).resolve().parents[1] / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K, G = H.B, H.K, H.G
clamp, suave, sai, mat, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 336
CORTES = [("A", 0.0), ("B", 2.7), ("C", 5.4), ("D", 7.2), ("E", 9.3)]
R, ESP, LOBOS = 1.45, .045, 20
CORES = dict(verde=(.010, .078, .048), laranja=(.56, .115, .014), bege=(.42, .33, .22), azul=(.050, .175, .30), salvia=(.150, .200, .125),
             celeste=(.20, .29, .48), rosa=(.60, .225, .30), vermelho=(.25, .008, .016), marinho=(.014, .026, .105))
c_ = lambda r, z: (2 * r, 2 * r, r, z)
qz = lambda a: Quaternion((0, 0, 1), a)
qx = lambda a: Quaternion((1, 0, 0), a)


def tecido(nome, cor):
    """Linho: fios cruzados com variação de cor e relevo."""
    m = mat("t_" + nome, cor, .86, Sheen_Weight=.22, Specular_IOR_Level=.25)
    nt = m.node_tree
    N, L, p = nt.nodes.new, nt.links.new, nt.nodes["Principled BSDF"]
    co, so = N("ShaderNodeTexCoord"), N("ShaderNodeMath")
    for i, e in enumerate(((5, 74, 1), (74, 5, 1))):
        mp, no = N("ShaderNodeMapping"), N("ShaderNodeTexNoise")
        mp.inputs["Scale"].default_value = e
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 1.0, 2
        L(co.outputs["Object"], mp.inputs["Vector"])
        L(mp.outputs[0], no.inputs["Vector"])
        L(no.outputs[0], so.inputs[i])
    rp = N("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .32, .68
    rp.color_ramp.elements[0].color = (*[c * .60 for c in cor], 1)
    rp.color_ramp.elements[1].color = (*[min(1, c * 1.38 + .012) for c in cor], 1)
    md = N("ShaderNodeMath")
    md.operation, md.inputs[1].default_value = "MULTIPLY", .5
    L(so.outputs[0], md.inputs[0])
    L(md.outputs[0], rp.inputs[0])
    L(rp.outputs[0], p.inputs["Base Color"])
    bu = N("ShaderNodeBump")
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .55, .012
    L(md.outputs[0], bu.inputs["Height"])
    L(bu.outputs[0], p.inputs["Normal"])
    return m


def cristal():
    """Vidro fino sem refração: some de frente, brilha na borda."""
    m = bpy.data.materials.new("cristal")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    lw, tr, gl, mx, rp = N("ShaderNodeLayerWeight"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeBsdfGlossy"), N("ShaderNodeMixShader"), N("ShaderNodeMapRange")
    lw.inputs[0].default_value = .35
    tr.inputs[0].default_value, gl.inputs[0].default_value = (.95, .97, .97, 1), (.95, .97, 1, 1)
    gl.inputs["Roughness"].default_value = .04
    rp.inputs["To Min"].default_value, rp.inputs["To Max"].default_value = .05, .62
    L(lw.outputs["Facing"], rp.inputs[0])
    L(rp.outputs[0], mx.inputs[0])
    L(tr.outputs[0], mx.inputs[1])
    L(gl.outputs[0], mx.inputs[2])
    L(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m


def materiais():
    M = {"t_" + n: tecido(n, c) for n, c in CORES.items()}
    M["creme"] = mat("creme", (.80, .71, .53), .75, Sheen_Weight=.3)
    M["mesa"] = mat("mesa", (.50, .47, .43), .42, Coat_Weight=.15, Coat_Roughness=.25)
    M["pe"] = mat("pe", (.33, .30, .27), .5)
    M["louca"] = mat("louca", (.78, .77, .74), .12, Coat_Weight=.8, Coat_Roughness=.05)
    M["ouro"] = mat("ouro", (.78, .47, .16), .24, Metallic=.85)
    M["linho"] = mat("linho", (.66, .49, .34), .9, Sheen_Weight=.4)
    M["cristal"] = cristal()
    M["petala"] = mat("petala", (.86, .80, .70), .6, Subsurface_Weight=.2, Subsurface_Scale=.05)
    M["miolo"] = mat("miolo", (.70, .42, .10), .8)
    M["folha"], M["nerv"] = mat("folhaj", (.035, .16, .035), .42, Coat_Weight=.3), mat("nervj", (.16, .32, .10), .5)
    return M


# ---------------------------------------------------------------- o jogo americano
def contorno(a, q=1.0):
    """Raio da borda: 20 gomos redondos com quina macia entre eles."""
    c = np.abs(np.cos(a * LOBOS / 2))
    return R * q * (.932 + .068 * np.sqrt(c * c + .035) / math.sqrt(1.035))


def malha_jogo():
    """Uma malha só, base em z=0: tecido (0) + viés da borda e linha de dentro (1). Vértices em Vp pra poder deformar."""
    n = LOBOS * 16
    a = np.linspace(0, math.tau, n, endpoint=False)
    V, F, S = [], [], []
    qs = (.995, .97, .90, .80, .66, .5, .34, .18, .06)
    for z, vira in ((ESP * .82, False), (ESP * .12, True)):
        b0 = len(V)
        for q in qs:
            r = contorno(a, q)
            V += np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z)].tolist()
        for i in range(len(qs) - 1):
            for j in range(n):
                f = (b0 + i * n + j, b0 + i * n + (j + 1) % n, b0 + (i + 1) * n + (j + 1) % n, b0 + (i + 1) * n + j)
                F.append(f[::-1] if vira else f)
                S.append(0)
        f = tuple(range(b0 + (len(qs) - 1) * n, b0 + len(qs) * n))
        F.append(f[::-1] if vira else f)
        S.append(0)

    def cordao(q, rh, rv, zc):
        b0, m = len(V), 10
        r0 = contorno(a, q)
        for k in range(m):
            u = math.tau * k / m
            r = r0 + rh * math.cos(u)
            V.extend(np.c_[r * np.cos(a), r * np.sin(a), np.full(n, zc + rv * math.sin(u))].tolist())
        for k in range(m):
            for j in range(n):
                F.append((b0 + k * n + j, b0 + k * n + (j + 1) % n, b0 + (k + 1) % m * n + (j + 1) % n, b0 + (k + 1) % m * n + j))
                S.append(1)
    cordao(.992, .023, ESP * .5, ESP * .5)
    cordao(.872, .0125, .010, ESP * .84)
    return V, F, S


class Jogo:
    ME = None

    def __init__(s, M, cor, mole=False):
        if Jogo.ME is None or mole:
            V, F, S = malha_jogo()
            o = obj("agua_jogo" if mole else "jogo", V, F, None, 50)
            me = o.data
            me.materials.append(M["t_" + cor])
            me.materials.append(M["creme"])
            me.polygons.foreach_set("material_index", S)
            bpy.data.objects.remove(o)
            if not mole:
                Jogo.ME = me
        else:
            me = Jogo.ME
        s.o = bpy.data.objects.new("agua_jogo" if mole else "jogo", me)
        bpy.context.collection.objects.link(s.o)
        s.o.rotation_mode = "QUATERNION"
        s.o.material_slots[0].link = "OBJECT"
        s.o.material_slots[0].material = M["t_" + cor]
        if mole:
            s.p = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", s.p)
            s.p = s.p.reshape(-1, 3)

    def poe(s, loc, q=None, esc=1.0):
        s.o.location, s.o.rotation_quaternion, s.o.scale = loc, q or Quaternion(), (esc,) * 3

    def onda(s, h):
        """h(x, y, rho, ang) = altura somada."""
        p = s.p.copy()
        p[:, 2] += h(p[:, 0], p[:, 1], np.hypot(p[:, 0], p[:, 1]) / R, np.arctan2(p[:, 1], p[:, 0]))
        s.o.data.vertices.foreach_set("co", p.ravel())
        s.o.data.update()


# ---------------------------------------------------------------- louça
def barra(nome, est, m, pai, n=14, dob=None):
    """Peça ao longo de y com seção oval: est = (y, x, z, meia largura, meia altura)."""
    V = []
    for y, x, z, w, h in est:
        for k in range(n):
            u = math.tau * k / n
            f = dob(u, y) if dob else 1
            V.append((x + w * math.cos(u) * f, y, z + h * math.sin(u) * f))
    L = len(est)
    F = [(i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n) for i in range(L - 1) for k in range(n)]
    F += [tuple(range(n)), tuple(reversed(range((L - 1) * n, L * n)))]
    o = obj(nome, V, F, m, 60)
    o.parent = pai
    return o


def junta(nome, pai):
    """Funde os filhos (já com material) numa malha só, pra repetir leve."""
    bpy.context.view_layer.update()
    V, F, S, ms = [], [], [], []
    for o in [x for x in pai.children_recursive if x.type == "MESH"]:
        me, b = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data, len(V)
        V += [tuple(o.matrix_world @ v.co) for v in me.vertices]
        if o.data.materials[0] not in ms:
            ms.append(o.data.materials[0])
        k = ms.index(o.data.materials[0])
        for p in me.polygons:
            F.append(tuple(b + i for i in p.vertices))
            S.append(k)
    r = obj(nome, V, F, None, 42)
    me = r.data
    for m in ms:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", S)
    for o in [*pai.children_recursive, pai, r]:
        bpy.data.objects.remove(o)
    return me


def moldes(M):
    D = {}
    v = vazio("x")
    H.loft("p", [c_(.56, 0), c_(.60, .0), c_(.62, .022), c_(.74, .040), c_(1.00, .098), c_(1.015, .108), c_(1.0, .116), c_(.74, .062), c_(.66, .046), c_(.2, .044)], M["louca"], v, liso=50)
    H.loft("f", [c_(1.017, .102), c_(1.019, .110), c_(1.0, .1195), c_(.982, .1145)], M["ouro"], v, False, False, liso=60)
    D["prato"] = junta("prato", v)
    v = vazio("x")
    H.loft("p", [c_(.40, 0), c_(.44, .0), c_(.455, .02), c_(.54, .034), c_(.70, .078), c_(.712, .087), c_(.70, .094), c_(.54, .054), c_(.47, .040), c_(.15, .038)], M["louca"], v, liso=50)
    H.loft("f", [c_(.714, .082), c_(.716, .089), c_(.70, .0975), c_(.685, .0925)], M["ouro"], v, False, False, liso=60)
    D["pratinho"] = junta("pratinho", v)
    # garfo e faca, cabo pra -y
    v = vazio("x")
    barra("cabo", [(-.80, 0, .022, .012, .008), (-.785, 0, .022, .040, .016), (-.70, 0, .022, .050, .019), (-.40, 0, .026, .036, .018), (-.05, 0, .045, .022, .018), (.16, 0, .062, .024, .017),
                   (.26, 0, .060, .055, .015), (.36, 0, .048, .092, .013), (.44, 0, .038, .098, .012), (.47, 0, .036, .096, .008)], M["ouro"], v)
    for k in range(4):
        x = -.0765 + .051 * k
        barra("dente", [(.43, x, .038, .0195, .012), (.55, x, .030, .0165, .011), (.70, x * .97, .034, .0125, .010), (.79, x * .95, .046, .006, .006)], M["ouro"], v)
    D["garfo"] = junta("garfo", v)
    v = vazio("x")
    barra("cabo", [(-.80, 0, .022, .012, .008), (-.785, 0, .022, .038, .018), (-.68, 0, .022, .046, .021), (-.30, 0, .022, .034, .020), (-.06, 0, .024, .026, .018), (.0, 0, .024, .034, .012),
                   (.08, -.010, .024, .056, .007), (.45, -.012, .024, .064, .006), (.68, .000, .024, .052, .006), (.79, .022, .024, .024, .005), (.82, .034, .024, .006, .004)], M["ouro"], v)
    D["faca"] = junta("faca", v)
    v = vazio("x")
    H.loft("t", [c_(.30, 0), c_(.305, .012), c_(.26, .026), c_(.06, .05), c_(.030, .10), c_(.026, .40), c_(.032, .60), c_(.10, .67), c_(.24, .78), c_(.315, .96), c_(.33, 1.12), c_(.305, 1.34), c_(.288, 1.50), c_(.280, 1.505),
                 c_(.274, 1.50), c_(.292, 1.34), c_(.316, 1.12), c_(.30, .96), c_(.225, .80), c_(.08, .70), c_(.01, .68)], M["cristal"], v, liso=70)
    H.loft("f", [c_(.2895, 1.487), c_(.2895, 1.505), c_(.280, 1.511), c_(.272, 1.504)], M["ouro"], v, False, False, liso=70)
    D["taca"] = junta("taca", v)
    # guardanapo preso na argola: gravata pregueada
    v = vazio("x")
    pr = lambda u, y: 1 + .16 * math.sin(7 * u + 1) * clamp(abs(y) * 3 - .1)
    barra("g", [(-.60, 0, .070, .285, .030), (-.59, 0, .072, .30, .046), (-.42, 0, .085, .235, .062), (-.22, 0, .092, .150, .074), (-.08, 0, .095, .098, .080), (.08, 0, .095, .098, .080),
                (.22, 0, .092, .150, .074), (.42, 0, .085, .235, .062), (.59, 0, .072, .30, .046), (.60, 0, .070, .285, .030)], M["linho"], v, 84, pr)
    K.tubo("arg", [(.108 * math.cos(math.tau * k / 40), 0, .095 + .090 * math.sin(math.tau * k / 40)) for k in range(41)], .020, M["ouro"], v)
    D["guarda"] = junta("guarda", v)
    # flores num vaso baixo
    v, rnd = vazio("x"), random.Random(8)
    H.loft("vaso", [c_(.17, 0), c_(.24, .015), c_(.33, .13), c_(.345, .24), c_(.30, .37), c_(.245, .43), c_(.25, .46), c_(.22, .46), c_(.2, .40)], M["louca"], v, liso=60)
    pt = [(0, 0)] + [(.62, k * math.tau / 5 + .3) for k in range(5)] + [(1.12, k * math.tau / 8) for k in range(8)]
    for e, a in pt:
        f = vazio("fl", v)
        d = Vector((math.sin(e) * math.cos(a), math.sin(e) * math.sin(a), math.cos(e)))
        f.location = Vector((0, 0, .46)) + d * .34
        f.rotation_quaternion = d.to_track_quat("Z", "Y") @ qz(rnd.uniform(0, 6))
        f.scale = (rnd.uniform(.17, .215),) * 3
        for cam, (np_, ab, tam) in enumerate(((6, 1.18, 1.0), (5, .80, .85), (4, .42, .66))):
            for k in range(np_):
                P, nu, nw = [], 7, 7
                for i in range(nu):
                    u = i / (nu - 1)
                    w = .50 * math.sin(math.pi * (.10 + .80 * u) ** .8) * tam
                    th = ab * (.35 + .75 * u)
                    for j in range(nw):
                        q = 2 * j / (nw - 1) - 1
                        P.append((q * w, u * tam * math.sin(th), u * tam * math.cos(th) + .16 * q * q * tam - .05 * u))
                Q = [(i * nw + j, i * nw + j + 1, (i + 1) * nw + j + 1, (i + 1) * nw + j) for i in range(nu - 1) for j in range(nw - 1)]
                o = obj("pet", P, Q, M["petala"], 180)
                o.parent, o.rotation_euler = f, Euler((0, 0, math.tau * k / np_ + cam * .5))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=.17, location=(0, 0, 0))
        o = bpy.context.object
        o.data.materials.append(M["miolo"])
        o.parent, o.location = f, (0, 0, .22)
    for k in range(9):
        f = G.folha(M, rnd.uniform(.42, .58), .11, k)
        f.parent = v
        f.location = (.12 * math.cos(k * .7), .12 * math.sin(k * .7), .44)
        f.rotation_quaternion = qz(k * .7) @ Quaternion((0, 1, 0), -rnd.uniform(.05, .35))
    D["flor"] = junta("flor", v)
    return D


# lugar de cada peça em volta do prato (cabo pra -y)
LUGAR = dict(prato=((0, 0, 0), 0), pratinho=((0, 0, .050), 0), guarda=((0, 0, .108), .62), garfo=((-1.72, 0, -ESP), 0), faca=((1.70, 0, -ESP), 0), taca=((1.42, 1.34, -ESP), 0))
ALTURA = dict(prato=1.0, pratinho=1.16, guarda=1.36, garfo=.92, faca=1.06, taca=1.22)
GRAV = 30.0


def salto(d, h):
    """Sobe e cai (altura h), com um quiquinho. Devolve z e a fração do voo."""
    T = 2 * math.sqrt(2 * h / GRAV)
    if d <= 0:
        return 0, 0
    if d < T:
        return GRAV / 2 * d * (T - d), d / T
    e = d - T
    v = 1.15
    return max(0, v * e - GRAV / 2 * e * e) if e < 2 * v / GRAV else 0, 1


class Posto:
    """Um lugar à mesa."""

    def __init__(s, D, pai=None):
        s.r = vazio("posto", pai)
        s.p = {}
        for n in LUGAR:
            o = bpy.data.objects.new(n, D[n])
            bpy.context.collection.objects.link(o)
            o.rotation_mode, o.parent = "QUATERNION", s.r
            s.p[n] = o

    def arruma(s, base=ESP):
        for n, (p, a) in LUGAR.items():
            s.p[n].location, s.p[n].rotation_quaternion = Vector(p) + Vector((0, 0, base)), qz(a)

    def pula(s, d, h, b0, b1, giro=0.0):
        """Tudo salta; o apoio muda de b0 pra b1 (entra ou sai o jogo debaixo)."""
        for n, (p, a) in LUGAR.items():
            z, u = salto(d, h * ALTURA[n])
            s.p[n].location = Vector(p) + Vector((0, 0, z + (ESP if p[2] < 0 else b0 + (b1 - b0) * u)))
            g = math.sin(math.pi * u) * giro * (-1 if n in ("garfo", "pratinho") else 1)
            s.p[n].rotation_quaternion = qz(a + g)


def tampo(nome, M, redonda, w, d):
    v = vazio(nome)
    r = redonda or .5
    L = [(w - 2 * k, d - 2 * k, r - k, z) for k, z in ((.10, -.20), (.03, -.185), (0, -.14), (0, -.05), (.02, -.012), (.06, 0))]
    H.loft("tampo", L, M["mesa"], v, liso=50)
    if redonda:
        H.loft("pe", [c_(1.15, -2.6), c_(1.15, -2.54), c_(.9, -2.48), c_(.22, -2.36), c_(.17, -2.0), c_(.17, -.7), c_(.30, -.19)], M["pe"], v, liso=40)
    else:
        for x in (-1, 1):
            for y in (-1, 1):
                H.caixas("pe", [(x * (w / 2 - .5), y * (d / 2 - .5), -1.4, .26, .26, 2.4)], M["pe"], v)
    return v


def estudio():
    B.estudio()
    ob, l = bpy.data.objects, bpy.data.lights
    ob["fundo"].location, ob["fundo"].scale = (0, 1, -2.6), (2, 2.2, 2.2)
    ob["halo"].location.y += 7
    ob["contra"].location.z += .8
    p = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value, p["Roughness"].default_value = (.330, .135, .006, 1), .55
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .95, .86, 1), .42
    l["halo"].color, l["halo"].energy = (1, .80, .40), 380
    l["contra"].color, l["lado"].color = (1, .92, .80), (.95, .97, 1)
    l["chave"].energy, l["topo"].energy, l["frente"].energy, l["lado"].energy = 620, 150, 130, 260


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.D = D = moldes(M)
        s.mesa, s.longa = tampo("mesa", M, 2.55, 5.1, 5.1), tampo("longa", M, 0, 6.5, 10.6)
        s.a = Posto(D, s.mesa)
        s.j = {n: Jogo(M, n) for n in CORES}
        s.mole = Jogo(M, "verde", True)
        s.pc = Posto(D)
        # mesa grande: três lugares de cada lado
        s.seis = []
        for k, (cor, l, y) in enumerate((("rosa", -1, 3.16), ("azul", 1, 3.16), ("verde", -1, 0), ("laranja", 1, 0), ("vermelho", -1, -3.16), ("salvia", 1, -3.16))):
            p = Posto(D)
            s.seis.append((p, Jogo(M, cor), Vector((l * 1.60, y, 0)), l))
        s.flores = []
        for y in (3.16, 0, -3.16):
            o = poe_malha("flor", D["flor"], None, None)
            o.rotation_mode = "QUATERNION"
            s.flores.append((o, y))
        s.tudo = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "fundo"]

    def liga(s, *l):
        for o in l:
            o.hide_render = False

    def pecas(s, v):
        return [o for o in v.children_recursive if o.type == "MESH"]

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        s.mesa.location, s.mesa.scale = (0, 0, 0), (1, 1, 1)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=61, rolo=0, perto=.6, f=2.4):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    CAM0 = (-13, 27, 16.4, (0, .1, .85))

    # ------------------------------------------------ A: mesa pelada, tudo pula, o jogo entra
    TP = 1.12
    TORTO = dict(garfo=((-1.55, -.62, 0), .85), faca=((1.66, -.98, 0), -.95), taca=((1.62, .62, 0), 0))

    def tomadaA(s, t):
        s.liga(*s.pecas(s.mesa))
        tp, d = s.TP, t - s.TP
        # a mesa agacha e dá o tranco
        am = 1 - .035 * math.sin(math.pi * clamp((t - tp + .20) / .20)) if d < 0 else 1 + .03 * math.exp(-d * 9) * math.cos(d * 30)
        s.mesa.location.z = -.12 * math.sin(math.pi * clamp((t - tp + .20) / .24)) + (.05 * math.exp(-d * 9) * math.sin(d * 34) if d > 0 else 0)
        s.mesa.scale = (1, 1, am)
        for n, (p1, a1) in LUGAR.items():
            o = s.a.p[n]
            z, u = salto(d - (.02 if n in ("garfo", "faca") else 0), 1.95 * ALTURA[n])
            p0, a0 = s.TORTO.get(n, ((.10, -.42, p1[2]), a1))
            k = suave(u)
            q = Quaternion()
            if n == "guarda":           # cai do alto no fim
                e = t - 2.28
                o.hide_render = e < -.42
                o.location = Vector(p1) + Vector((0, 0, ESP + (GRAV / 2 * e * e if e < 0 else salto(e, .02)[0])))
                o.rotation_quaternion = qz(a1 + 2.2 * min(0, e))
                continue
            if n == "taca" and d < 0:   # taça bamba
                w = .22 * math.exp(-t * .8) * math.sin(t * 13)
                q, zb = Quaternion((0, 1, 0), w), .30 * abs(math.sin(w))
            elif n == "prato" and d < 0:   # prato dançando feito moeda
                w, fi = .30 * (1 - t / 1.35) ** .8, 9 * t + 9 * t * t
                q, zb = qz(fi) @ qx(w) @ qz(-fi), max(.58 * math.sin(w), 1.02 * math.sin(w) - .098)
            elif n == "pratinho" and d < 0:
                w, fi = .30 * (1 - t / 1.35) ** .8, 9 * t + 9 * t * t
                q = qz(fi) @ qx(w) @ qz(-fi)
                zb = max(.58 * math.sin(w), 1.02 * math.sin(w) - .098)
                o.location = Vector(p0) - Vector((0, 0, p1[2])) + Vector((0, 0, zb)) + q @ Vector((0, 0, p1[2]))
                o.rotation_quaternion = q
                continue
            else:
                zb = 0
            z1 = p1[2] + ESP
            x, y = p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k
            o.location = (x, y, p0[2] + (z1 - p0[2]) * u + z + zb)
            volta = math.tau if n in ("garfo", "faca") else 0
            o.rotation_quaternion = q @ qz(a0 + (a1 - a0 + (volta if n == "garfo" else -volta)) * k)
        # o jogo rola em pé atrás da louça, toma impulso, deita e passa por baixo
        j = s.j["verde"]
        s.liga(j.o)
        zt = s.mesa.location.z
        if d < 0:
            x = -.62 * (1 - suave(t / .85))
            a = math.pi / 2 - .10 * suave((t - .85) / .25)
            y, z, g = 1.42 + .13, R * 1.014 * math.sin(a), -x / R
        else:
            u = clamp((d - .02) / .44)
            x, a = 0, (math.pi / 2 - .10) * (1 - suave(u) ** .8)
            y = 1.55 * (1 - suave(clamp(u * 1.06)))
            z = R * 1.014 * math.sin(a) + .22 * math.sin(math.pi * u)
            g = 1.6 * suave(clamp(d / .60))
        j.poe((x, y, z + zt), qx(a) @ qz(g))
        k = suave((t - .7) / 1.7)
        az, el, di, al = s.CAM0
        tr = .06 * math.exp(-max(0, t - 1.90) * 10) * math.sin((t - 1.90) * 80) if t > 1.90 else 0
        s.mira(az + 17 * k, el + 1.5 * suave(t / 1.0) + 19 * k, di - 2.4 * k, (al[0], al[1] - .1 * k, al[2] - .75 * k + tr))

    # ------------------------------------------------ B: mesa de seis, onda de jogos entrando
    def tomadaB(s, t):
        s.liga(*s.pecas(s.longa))
        E = .865
        for k, (p, j, c, l) in enumerate(s.seis):
            t0 = .30 + .17 * k
            s.liga(*p.p.values())
            p.r.location, p.r.scale = c, (E,) * 3
            p.r.rotation_quaternion = qz(math.pi / 2 * l)
            p.pula(t - t0, 1.25, 0, ESP, .5)
            u = clamp((t - t0 - .02) / .44)
            x = c.x + l * 5.2 * (1 - u) ** 1.7
            j.o.hide_render = u <= 0
            j.poe((x, c.y, .16 * (1 - suave(clamp((u - .72) / .28)))), qz(-l * 5.0 * (1 - u) ** 1.7), E)
        for k, (o, y) in enumerate(s.flores):
            e = t - 1.55 - .16 * k
            o.hide_render = e < -.55
            am = 1 - .17 * math.exp(-e * 10) * math.cos(e * 32) if e > 0 else 1.04
            o.location = (0, y, GRAV / 2 * e * e if e < 0 else 0)
            o.scale = (.78 / math.sqrt(am), .78 / math.sqrt(am), .78 * am)
            o.rotation_quaternion = qz(k * 1.3 + .8 * min(0, e))
        k = suave(t / 2.7)
        s.mira(-9 + 15 * k, 62 - 5 * k, 22.2 - 1.3 * k, (0, -.75, 0), 61, 2 - 3 * k, 0, 5)

    # ------------------------------------------------ C: a borda de perto
    def tomadaC(s, t):
        s.liga(*s.pecas(s.longa), s.mole.o)
        ti = .30
        d = t - ti
        gi = -.55 + .30 * t
        if d < 0:
            z = 2.1 * (1 - (t / ti) ** 2)
            s.mole.onda(lambda x, y, r, a: .16 * r ** 2 * (1 + .6 * np.cos(3 * a + 1)))
        else:
            z = 0
            A, W = .34 * math.exp(-d * 5.0) * abs(math.cos(d * 9)), .085 * math.exp(-d * 3.2)
            bat = d - .95
            C = .05 * math.exp(-bat * 7) if bat > 0 else 0
            s.mole.onda(lambda x, y, r, a: A * r ** 2.4 * (1 + .6 * np.cos(3 * a + 1)) + (W + C) * r ** 2 * (1 + np.sin(r * 11 - d * 26 + 2 * a)))
        s.mole.poe((0, 0, z), qz(gi))
        for n in ("prato", "pratinho"):
            o, e = s.pc.p[n], t - ti - .95 - (.22 if n == "pratinho" else 0)
            o.hide_render = e < -.40
            s.pc.r.location, s.pc.r.scale = (0, 0, 0), (1, 1, 1)
            o.location = (0, 0, ESP + LUGAR[n][0][2] + .012 + (GRAV / 2 * e * e if e < 0 else salto(e, .02)[0]))
            o.rotation_quaternion = Quaternion()
        k = suave(t / 1.8)
        tr = .02 * math.exp(-max(0, d) * 10) * math.sin(d * 80) if d > 0 else 0
        s.mira(-38 + 56 * k, 47 - 4 * k, 10.0 - 3.6 * k, (-.10 + .30 * k, -.40 - .35 * k, .10 + tr), 61, 3 - 5 * k, .35, 2.0)

    # ------------------------------------------------ D: a pilha de cores abre feito flor
    LEQUE = ("marinho", "vermelho", "rosa", "celeste", "salvia", "azul", "bege", "laranja", "verde")

    def tomadaD(s, t):
        s.liga(*s.pecas(s.longa))
        n = len(s.LEQUE)
        ab = B.mola(max(0, t - .92) * 1.25, 5.0, .9) if t > .92 else 0
        for k, nome in enumerate(s.LEQUE):
            j = s.j[nome]
            ti = .06 + .085 * k
            d = t - ti
            j.o.hide_render = d < -.33
            z = (ESP + .001) * k + (GRAV / 2 * d * d if d < 0 else salto(d, .02)[0] * .4)
            a = math.tau * (k + 1) / n * min(ab, 1.04) + math.pi / 2 - .35 * max(0, t - .92)
            r = 1.12 * min(1.06, ab)
            j.poe((r * math.cos(a), r * math.sin(a), z), qz(a * clamp(ab) + .3 * math.sin(k * 2.1) * (1 - clamp(ab))))
        k = suave(t / 2.1)
        s.mira(8 - 14 * k, 60 + 6 * k, 13.8 + 3.5 * k, (0, -.30, .2), 61, -3 + 5 * k, 0, 5)

    # ------------------------------------------------ E: troca de cor num pulo e volta pra câmera do começo
    def tomadaE(s, t):
        s.liga(*s.pecas(s.mesa))
        TR = ((.12, "verde", "marinho"), (.92, "marinho", "rosa"))
        n = 0 if t < TR[1][0] - .06 else 1
        t0, sai_, ent = TR[n]
        d = t - t0
        s.mesa.location.z = -.09 * math.sin(math.pi * clamp((d + .12) / .16)) + (.04 * math.exp(-d * 9) * math.sin(d * 34) if d > 0 else 0)
        zt = s.mesa.location.z
        s.a.pula(d, 1.30, ESP, ESP, .35)
        s.liga(*s.a.p.values())
        a, b = s.j[sai_], s.j[ent]
        u = clamp((d - .03) / .42)
        for c in s.j.values():
            c.poe((-7, 0, 0))
        a.o.hide_render, b.o.hide_render = d > .50, u <= 0
        a.poe((7.0 * u ** 1.9, 0, zt + .05 * math.sin(math.pi * u)), qz(4 * u ** 1.9))
        b.poe((-6.4 * (1 - u) ** 1.9, 0, zt + .13 * (1 - suave(clamp((u - .72) / .28)))), qz(-4 * (1 - u) ** 1.9))
        k = suave(t / 1.86)
        az, el, di, al = s.CAM0
        s.mira(9 + (az - 9) * k, 44 + (el + 6 - 44) * k, 14.6 + (di - 14.6) * k, (0, .05, .15 + .40 * k))


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
