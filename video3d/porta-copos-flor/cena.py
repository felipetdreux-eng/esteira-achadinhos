"""Porta-copos de silicone em flor (formato absurdo: o copo suou e a mesa virou mar). Reusa ../alho/cena.py."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("alho3d", Path(__file__).resolve().parents[1] / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K, G = H.B, H.K, H.G
clamp, suave, sai, mat, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 372
CORTES = [("A", 0.0), ("B", 1.9), ("C", 3.2), ("D", 4.5), ("E", 6.3), ("F", 8.8), ("G", 9.9)]
T = 1.95                      # raio da mesa
RM = T - .07                  # raio do mar cheio
RF = .64                      # raio da flor
P0 = Vector((-.35, .15, 0))   # lugar do copo
ALT = 1.30                    # altura do copo
ASS = .073                    # onde o copo assenta na flor
c_ = lambda r, z: (2 * r, 2 * r, r, z)
qz = lambda a: Quaternion((0, 0, 1), a)
qx = lambda a: Quaternion((1, 0, 0), a)
qy = lambda a: Quaternion((0, 1, 0), a)
rg = lambda z: .315 + .065 * z / ALT


# ---------------------------------------------------------------- materiais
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


def madeira():
    m = mat("madeira", (.42, .22, .09), .36, Coat_Weight=.35, Coat_Roughness=.18)
    nt = m.node_tree
    co, mp, no, rp = (nt.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeValToRGB"))
    mp.inputs["Scale"].default_value = (.9, 9, 9)
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 1.7, 7, .5
    e = rp.color_ramp.elements
    e[0].position, e[1].position = .30, .72
    e[0].color, e[1].color = (.20, .085, .028, 1), (.47, .245, .095, 1)
    nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs[0], no.inputs["Vector"])
    nt.links.new(no.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def corvert(nome, rough, **kw):
    """Cor por vértice (atributo 'cor')."""
    m = mat(nome, (1, 1, 1), rough, **kw)
    a = m.node_tree.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "cor"
    m.node_tree.links.new(a.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def mat_mar():
    """Água de desenho: fundo escuro, crista clara, espuma quebrada por ruído. Poça = quase transparente (nó 'claro')."""
    m = mat("mar", (0, .1, .2), .07, Coat_Weight=1.0, Coat_Roughness=.03)
    nt = m.node_tree
    N, L, p = nt.nodes.new, nt.links.new, nt.nodes["Principled BSDF"]
    a = N("ShaderNodeVertexColor")
    a.layer_name = "cor"                       # r = crista, g = espuma
    sp = N("ShaderNodeSeparateColor")
    L(a.outputs[0], sp.inputs[0])
    rp = N("ShaderNodeValToRGB")
    e = rp.color_ramp.elements
    e[0].color, e[1].color = (.001, .030, .085, 1), (.030, .40, .50, 1)
    e.new(.5).color = (.003, .115, .215, 1)
    L(sp.outputs[0], rp.inputs[0])
    co, no = N("ShaderNodeTexCoord"), N("ShaderNodeTexNoise")
    no.noise_dimensions = "4D"
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 9, 4
    L(co.outputs["Object"], no.inputs["Vector"])
    so, mr = N("ShaderNodeMath"), N("ShaderNodeMapRange")
    L(sp.outputs[1], so.inputs[0])
    L(no.outputs[0], so.inputs[1])
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = .98, 1.16
    L(so.outputs[0], mr.inputs[0])
    mx = N("ShaderNodeMix")
    mx.data_type = "RGBA"
    L(mr.outputs[0], mx.inputs[0])
    L(rp.outputs[0], mx.inputs[6])
    mx.inputs[7].default_value = (.84, .92, .93, 1)
    L(mx.outputs[2], p.inputs["Base Color"])
    r2 = N("ShaderNodeMapRange")
    r2.inputs["To Min"].default_value, r2.inputs["To Max"].default_value = .07, .65
    L(mr.outputs[0], r2.inputs[0])
    L(r2.outputs[0], p.inputs["Roughness"])
    bu = N("ShaderNodeBump")
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .22, .03
    L(no.outputs[0], bu.inputs["Height"])
    L(bu.outputs[0], p.inputs["Normal"])
    return m, no.inputs["W"], p.inputs["Alpha"], bu.inputs["Strength"]


def materiais():
    M = {}
    M["cristal"], M["mesa"] = cristal(), madeira()
    M["pe"] = mat("pe", (.10, .045, .018), .45)
    M["suco"] = mat("suco", (.84, .27, .008), .12, Coat_Weight=.6, Subsurface_Weight=.15, Subsurface_Scale=.08)
    M["gelo"] = mat("gelo", (.93, .95, .97), .05, Alpha=.34, Coat_Weight=1.0)
    M["gota"] = mat("gota", (.80, .93, 1), .03, Alpha=.24, Coat_Weight=1.0, Coat_Roughness=.02)
    M["pingo"] = mat("pingo", (.10, .46, .60), .04, Alpha=.72, Coat_Weight=1.0, Coat_Roughness=.02)
    M["canudo"] = corvert("canudo", .5)
    M["rosa"] = mat("rosa", (.74, .195, .250), .42, Coat_Weight=.25, Coat_Roughness=.3)
    M["borda"] = mat("borda", (.66, .125, .180), .40, Coat_Weight=.25, Coat_Roughness=.3)
    M["forte"] = mat("forte", (.60, .055, .115), .42)
    M["bco"] = mat("bco", (.88, .84, .84), .42, Coat_Weight=.2)
    M["base"] = mat("base", (.88, .56, .60), .30, Alpha=.66, Coat_Weight=.5, Coat_Roughness=.15)
    M["baseb"] = mat("baseb", (.90, .78, .78), .30, Alpha=.62, Coat_Weight=.5, Coat_Roughness=.15)
    M["glit"] = mat("glit", (.95, .88, .80), .18, Metallic=.9)
    M["preto"] = mat("preto", (.018, .019, .024), .35, Coat_Weight=.4)
    M["tecla"] = mat("tecla", (.30, .31, .34), .5)
    M["verm"] = mat("verm", (.62, .015, .015), .4)
    M["couro"] = corvert("couro", .32, Coat_Weight=.5, Coat_Roughness=.12)
    M["olho"] = mat("olho", (.004, .004, .006), .05, Coat_Weight=1.0)
    M["boia"] = corvert("boia", .25, Coat_Weight=.8, Coat_Roughness=.08)
    M["louca"] = mat("louca", (.80, .33, .36), .16, Coat_Weight=.8, Coat_Roughness=.05)
    M["cafe"] = mat("cafe", (.055, .016, .005), .06, Coat_Weight=.6)
    M["mar"], M["_w"], M["_alfa"], M["_rel"] = mat_mar()
    return M


def pinta(o, cores):
    at = o.data.color_attributes.get("cor") or o.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.asarray(cores, np.float32).ravel())


# ---------------------------------------------------------------- a flor
def flor_r(a):
    """Contorno da flor de cerejeira: 5 pétalas redondas com um dentinho na ponta. Uma pétala pra +y."""
    f = (a - math.pi / 2 + math.pi / 5) % (math.tau / 5) - math.pi / 5
    r = .58 * math.cos(f) + math.sqrt(max(0, .42 ** 2 - (.58 * math.sin(f)) ** 2))
    return r - .085 * max(0, 1 - abs(f) / math.radians(6.5))


NF = 360
CONT = np.array([(flor_r(math.tau * i / NF) * math.cos(math.tau * i / NF), flor_r(math.tau * i / NF) * math.sin(math.tau * i / NF)) for i in range(NF)])
BAIXO = -CONT[:, 1].min()     # quanto a flor em pé desce do centro


def miolo_r(a):
    f = (a - math.pi / 2 + math.pi / 5) % (math.tau / 5) - math.pi / 5
    return .625 * math.cos(f) + math.sqrt(max(0, .375 ** 2 - (.625 * math.sin(f)) ** 2)) - .075 * max(0, 1 - abs(f) / math.radians(7))


CONT2 = np.array([(miolo_r(math.tau * i / NF) * math.cos(math.tau * i / NF), miolo_r(math.tau * i / NF) * math.sin(math.tau * i / NF)) for i in range(NF)])


def placa(nome, perfil, m, pai, loc=(0, 0), esc=1.0, giro=0.0, passo=1, fecha=False, cont=CONT):
    """Empilha o contorno da flor: perfil = [(encolhe, z)]; encolhe é distância até a borda."""
    c = cont[::passo]
    n = len(c)
    nr = np.roll(c, -1, 0) - np.roll(c, 1, 0)
    nr = np.c_[nr[:, 1], -nr[:, 0]] / np.linalg.norm(nr, axis=1)[:, None]
    R_ = np.array([[math.cos(giro), -math.sin(giro)], [math.sin(giro), math.cos(giro)]])
    V, F = [], []
    for q, z in perfil:
        s = 1 - q / .80                       # encolhe por escala (não cria dobra no dentinho)
        p = (c * s * esc) @ R_.T + np.array(loc)
        V += [(x, y, z) for x, y in p]
    L = len(perfil)
    for i in range(L if fecha else L - 1):
        a, b = i * n, ((i + 1) % L) * n
        F += [(a + j, a + (j + 1) % n, b + (j + 1) % n, b + j) for j in range(n)]
    if not fecha:
        F.append(tuple(range((L - 1) * n, L * n)))
        F.append(tuple(reversed(range(n))))
    o = obj(nome, V, F, m, 40)
    o.parent = pai
    return o


class Flor:
    """Porta-copos: base translúcida com glitter, borda alta, flor cheia no meio e florzinhas. Centro em z=0 (fundo)."""

    def __init__(s, M, branca=False):
        s.r = vazio("flor")
        bd = M["bco"] if branca else M["borda"]
        an = [.0, .1, .2, .3, .4, .5, .6, .7]
        placa("base", [(0, .004)] + [(.80 * q, .030) for q in an], M["baseb" if branca else "base"], s.r, esc=RF)
        placa("aro", [(.0, .0), (-.008, .012), (-.008, .046), (.004, .056), (.040, .056), (.052, .046), (.052, .0)], bd, s.r, esc=RF, fecha=True)
        placa("meio", [(0, .031), (0, .050), (.014, .058)] + [(.80 * q, .058) for q in an[1:]], M["rosa"], s.r, esc=RF * .70, cont=CONT2)
        placa("risco", [(.030, .0575), (.030, .0615), (.052, .0615), (.052, .0575)], M["borda"], s.r, esc=RF * .70, fecha=True, cont=CONT2)
        rnd = random.Random(3 + branca)
        lug = []
        for k in range(5):
            a = math.pi / 2 + k * math.tau / 5
            lug += [(a - .25, .80, .098, 0), (a + .24, .82, .080, 1), (a + math.pi / 5 + .03, .585, .070, k % 2)]
        for a, d, t_, tipo in lug:
            x, y = RF * d * math.cos(a), RF * d * math.sin(a)
            g = rnd.uniform(0, 6)
            placa("mini", [(0, .031), (0, .044), (.06, .048)], M["bco"] if tipo else M["forte"], s.r, (x, y), RF * t_ * 1.12, g, 6)
            placa("miolo", [(0, .048), (.1, .051)], M["forte"] if tipo else M["bco"], s.r, (x, y), RF * t_ * .42, g, 12)
        for a, d, t_, tipo in ((.35, .30, .088, 0), (2.5, .27, .082, 1), (4.5, .30, .092, 1)):   # três florzinhas no meio, como na foto
            x, y = RF * d * math.cos(a), RF * d * math.sin(a)
            placa("mini", [(0, .058), (0, .067), (.06, .070)], M["bco"] if tipo else M["forte"], s.r, (x, y), RF * t_ * 1.12, a, 6)
            placa("miolo", [(0, .070), (.1, .072)], M["forte"] if tipo else M["bco"], s.r, (x, y), RF * t_ * .42, a, 12)
        V, F = [], []
        while len(F) < 130:
            a, d = rnd.uniform(0, math.tau), rnd.uniform(.50, .93)
            if d > flor_r(a) - .09 or d < .70 * miolo_r(a) + .02:
                continue
            x, y, e = RF * d * math.cos(a), RF * d * math.sin(a), rnd.uniform(.0022, .0052)
            b = len(V)
            V += [(x + e * math.cos(j * math.tau / 6), y + e * math.sin(j * math.tau / 6), .0315 + rnd.uniform(0, .001)) for j in range(6)]
            F.append(tuple(range(b, b + 6)))
        obj("glit", V, F, M["glit"], 0).parent = s.r
        s.p = [o for o in s.r.children_recursive if o.type == "MESH"]
        s.co = []
        for o in s.p:
            a = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get("co", a)
            s.co.append(a.reshape(-1, 3))

    def dobra(s, fn=None):
        """fn(x, y) -> altura somada; None = plana."""
        for o, c in zip(s.p, s.co):
            d = c.copy()
            if fn:
                d[:, 2] += fn(c[:, 0], c[:, 1])
            o.data.vertices.foreach_set("co", d.ravel())
            o.data.update()

    def poe(s, loc, q=None, fn=None):
        s.r.location, s.r.rotation_quaternion = loc, q or Quaternion()
        s.dobra(fn)


# ---------------------------------------------------------------- copo, caneca, controle
def copo(M):
    v = vazio("copo")
    H.loft("vidro", [c_(rg(0) - .03, 0), c_(rg(0), .02), c_(rg(.3), .3), c_(rg(.8), .8), c_(rg(ALT), ALT - .01), c_(rg(ALT) - .012, ALT), c_(rg(ALT) - .024, ALT - .01),
                     c_(rg(.8) - .024, .8), c_(rg(.1) - .024, .09), c_(.2, .07)], M["cristal"], v, liso=60)
    H.loft("suco", [c_(.24, .075), c_(rg(.1) - .030, .10), c_(rg(.5) - .028, .5), c_(rg(1.02) - .028, 1.02), c_(rg(1.02) - .045, 1.03), c_(.1, 1.03)], M["suco"], v, liso=50)
    for x, y, z, a, b, c in ((-.13, -.14, 1.03, .3, .5, .2), (.14, -.10, 1.05, -.4, .2, 1.0), (.0, .15, 1.04, .2, -.5, .5), (-.02, -.02, 1.12, .6, .3, 2.0)):
        o = H.loft("gelo", [(.15, .15, .03, -.10), (.19, .19, .04, -.07), (.19, .19, .04, .07), (.15, .15, .03, .10)], M["gelo"], v, liso=50)
        o.rotation_mode = "QUATERNION"
        o.location, o.rotation_quaternion = (x, y, z), qx(a) @ qy(b) @ qz(c)
    a, b = Vector((-.12, .04, .30)), Vector((.25, .02, 1.80))
    o = K.tubo("canudo", [tuple(a.lerp(b, k / 60)) for k in range(61)], .034, M["canudo"], v)
    d = (b - a).normalized()
    C = []
    for w in o.data.vertices:
        u = (w.co - a).dot(d)
        C.append((.70, .035, .09, 1) if (u * 7.5) % 1 < .5 else (.86, .84, .80, 1))
    pinta(o, C)
    return v


def caneca(M):
    v = vazio("caneca")
    H.loft("corpo", [c_(.20, 0), c_(.24, .012), c_(.30, .10), c_(.365, .32), c_(.385, .52), c_(.378, .53), c_(.366, .52), c_(.345, .32), c_(.28, .11), c_(.2, .05)], M["louca"], v, liso=60)
    H.loft("cafe", [c_(.30, .30), c_(.362, .455), c_(.1, .457)], M["cafe"], v, liso=50)
    K.tubo("asa", [(.345 + .20 * math.sin(math.pi * k / 16) ** .8, 0, .13 + .31 * k / 16) for k in range(17)], .032, M["louca"], v)
    return v


def controle(M):
    """Controle remoto genérico, comprido em x, fundo em z=0."""
    v = vazio("controle")
    H.loft("corpo", [(1.34, .32, .13, 0), (1.40, .38, .16, .03), (1.40, .38, .16, .085), (1.36, .34, .14, .11)], M["preto"], v, liso=50)
    for i in range(7):
        for j in range(3):
            if i < 2 and j != 1 or i == 2:
                continue
            H.loft("tecla", [(.085, .065, .03, .105), (.085, .065, .03, .122), (.07, .05, .025, .128)], M["tecla"], v, liso=40).location = (-.56 + .155 * i + (.10 if i > 2 else 0), -.10 + .10 * j, 0)
    H.loft("liga", [c_(.040, .105), c_(.040, .124), c_(.03, .130)], M["verm"], v, liso=40).location = (-.60, .11, 0)
    H.loft("roda", [c_(.105, .105), c_(.105, .122), c_(.09, .128), c_(.055, .128), c_(.05, .118)], M["tecla"], v, liso=40).location = (-.12, 0, 0)
    return v


# ---------------------------------------------------------------- tubarão
def barbatana(nome, est, normal, m, pai):
    """est = [(ponto da frente, ponto de trás, grossura)] da base pra ponta."""
    V, F, n, N = [], [], 16, Vector(normal)
    for a, b, g in est:
        a, b = Vector(a), Vector(b)
        for i in range(n):
            w = math.tau * i / n
            u = .5 - .5 * math.cos(w)
            V.append(tuple(a.lerp(b, u) + N * (g * math.sin(w) * (1 - .45 * u))))
    L = len(est)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(L - 1) for j in range(n)]
    F += [tuple(reversed(range(n))), tuple(range((L - 1) * n, L * n))]
    o = obj(nome, V, F, m, 60)
    o.parent = pai
    pinta(o, [(*AZ, 1)] * len(V))
    return o


AZ, BARR = (.165, .185, .215), (.84, .84, .82)


def est_barb(pts, n=5):
    """Suaviza as estações (frente xyz, trás xyz, grossura)."""
    L = G.catmull([(*a, *b, g) for a, b, g in pts], n)
    return [(p[:3], p[3:6], max(.003, p[6])) for p in L]


class Tubarao:
    """Nariz pra +x, barriga pra -z, ~1,5 de comprimento."""

    def __init__(s, M):
        s.r = vazio("tuba")
        L = G.catmull([(-.66, .030, .045, .02), (-.48, .070, .090, .01), (-.22, .155, .175, 0), (.06, .210, .225, 0), (.30, .190, .200, .0), (.50, .135, .140, .012), (.63, .070, .075, .026), (.685, .010, .012, .032)], 9)
        n, V, C = 72, [], []
        for x, w, h, z in L:
            w, h = max(w, .004), max(h, .004)
            for i in range(n):
                a = math.tau * i / n
                V.append((x, w * math.cos(a), z + h * math.sin(a)))
                lim = -.30 + .22 * clamp((x - .30) / .35)
                k = clamp((math.sin(a) - lim) / .10 + .5)
                C.append((*[p * k + q * (1 - k) for p, q in zip(AZ, BARR)], 1))
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(L) - 1) for j in range(n)]
        F += [tuple(reversed(range(n))), tuple(range((len(L) - 1) * n, len(L) * n))]
        o = obj("corpo", V, F, M["couro"], 180)
        o.parent = s.r
        pinta(o, C)
        c = M["couro"]
        barbatana("dorsal", est_barb([((.17, 0, .17), (-.19, 0, .15), .034), ((.06, 0, .32), (-.17, 0, .28), .028), ((-.05, 0, .46), (-.18, 0, .43), .018), ((-.15, 0, .55), (-.215, 0, .53), .008)]), (0, 1, 0), c, s.r)
        s.bra = []
        for l in (-1, 1):
            v = vazio("braco", s.r)
            v.location = (.24, l * .15, -.09)
            barbatana("peito", est_barb([((.07, 0, 0), (-.15, 0, 0), .026), ((.02, l * .15, -.05), (-.15, l * .13, -.05), .021), ((-.07, l * .29, -.11), (-.18, l * .26, -.11), .013), ((-.17, l * .39, -.16), (-.215, l * .37, -.16), .005)]), (0, .3 * l, 1), c, v)
            s.bra.append(v)
        s.cauda = vazio("cauda", s.r)
        s.cauda.location = (-.62, 0, .02)
        barbatana("lob1", est_barb([((.06, 0, -.01), (-.06, 0, -.03), .030), ((-.05, 0, .13), (-.17, 0, .09), .022), ((-.17, 0, .28), (-.25, 0, .24), .012), ((-.27, 0, .38), (-.295, 0, .36), .004)]), (0, 1, 0), c, s.cauda)
        barbatana("lob2", est_barb([((.06, 0, .01), (-.06, 0, .03), .030), ((-.04, 0, -.11), (-.15, 0, -.08), .022), ((-.14, 0, -.22), (-.21, 0, -.19), .012), ((-.22, 0, -.30), (-.245, 0, -.285), .004)]), (0, 1, 0), c, s.cauda)
        for l in (-1, 1):
            for nome, mt, r, p in (("olho", M["olho"], .036, (.455, l * .140, .045)), ("luz", M["bco"], .011, (.475, l * .172, .063))):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=r)
                e = bpy.context.object
                e.name = nome
                e.data.materials.append(mt)
                e.data.shade_smooth()
                e.parent, e.location = s.r, p
            for k in range(3):
                x = .285 - .045 * k
                w, h = np.interp(x, [q[0] for q in L], [q[1] for q in L]), np.interp(x, [q[0] for q in L], [q[2] for q in L])
                K.tubo("guelra", [(x - .012 * math.sin(math.pi * j / 8), l * (w + .001) * math.cos(a_), h * math.sin(a_)) for j in range(9) for a_ in [-.25 + .55 * j / 8]], .0055, M["olho"], s.r)
        # boca triste embaixo do nariz
        bo = []
        for j in range(21):
            a_ = -math.pi / 2 + (j / 20 - .5) * 2.0
            x = .50 - .085 * abs(j / 10 - 1) ** 1.8
            w, h, z = (float(np.interp(x, [q[0] for q in L], [q[i] for q in L])) for i in (1, 2, 3))
            bo.append((x, (w + .002) * math.cos(a_), z + (h + .002) * math.sin(a_)))
        K.tubo("boca", bo, .009, M["olho"], s.r)
        # boia listrada (só quando sai andando)
        V, C, n1, n2 = [], [], 96, 24
        for i in range(n1):
            a = math.tau * i / n1
            for j in range(n2):
                b = math.tau * j / n2
                r = .262 + .082 * math.cos(b)
                V.append((-.13 + .082 * math.sin(b), r * math.cos(a), r * math.sin(a)))
                C.append((.80, .33, .012, 1) if int(i / n1 * 10) % 2 else (.88, .87, .84, 1))
        s.boia = obj("boia", V, [(i * n2 + j, ((i + 1) % n1) * n2 + j, ((i + 1) % n1) * n2 + (j + 1) % n2, i * n2 + (j + 1) % n2) for i in range(n1) for j in range(n2)], M["boia"], 180)
        s.boia.parent = s.r
        pinta(s.boia, C)
        s.p = [o for o in s.r.children_recursive if o.type == "MESH"]

    def jeito(s, pe=0.0, a1=0.0, a2=0.0, rabo=0.0):
        """pe = cauda virada de lado (vira pé); a1/a2 = braços; rabo = nado."""
        s.cauda.rotation_quaternion = qz(rabo) @ qx(pe * math.pi / 2)
        s.bra[0].rotation_quaternion, s.bra[1].rotation_quaternion = qx(-a1) @ qz(0), qx(a2)


# ---------------------------------------------------------------- o mar
def onda(x, y, t):
    """Soma de ondas de crista fina, entre -1 e ~1,2."""
    w = 0
    for a, kx, ky, v, f in ((.50, 2.9, 1.0, 5.0, 0), (.30, -1.9, 3.7, 5.9, 1.3), (.20, 5.6, -3.9, 7.6, 2.1), (.10, 8.2, 8.9, 10.2, .4)):
        w = w + a * (2.5 * (.5 + .5 * np.sin(kx * x + ky * y - v * t + f)) ** 2.2 - .95)
    return w


class Mar:
    NR, NA = 88, 260

    def __init__(s, M):
        s.M = M
        s.th = np.linspace(0, math.tau, s.NA, endpoint=False)
        s.s = np.linspace(0, 1, s.NR)
        n, m = s.NA, s.NR
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
        F = [tuple(reversed(f)) for f in F]
        s.o = obj("agua_mar", [(0, 0, 0)] * (n * m), [], M["mar"], 0)
        s.o.data.clear_geometry()
        s.o.data.from_pydata([(math.cos(a) * (i + 1), math.sin(a) * (i + 1), 0) for i in range(m) for a in s.th], [], F)
        s.o.data.shade_smooth()
        s.o.data.materials.clear()
        s.o.data.materials.append(M["mar"])

    def forma(s, R, alt, amp, t, buraco=0.0, irreg=0.0, P=14, alfa=1.0, centro=(0, 0), espuma=(), labio=0.0, cai=0.0, calmo=()):
        th, q = s.th, s.s
        u = 1 - (1 - q) ** 1.9
        if buraco > 0:
            u = .5 * u + .5 * q ** 1.9
        u = u[:, None]
        ct, st = np.cos(th)[None], np.sin(th)[None]
        Rt = R * (1 + irreg * (.5 * np.sin(3 * th + 1) + .32 * np.sin(5 * th + 2.2) + .2 * np.sin(8 * th + .5)))[None]
        r = buraco + (Rt - buraco) * u
        x, y = centro[0] + r * ct, centro[1] + r * st
        e = np.clip(1 - u ** P, 0, 1) ** .42
        if buraco > 0:
            e = e * np.clip(1 - (1 - u) ** 16, 0, 1) ** .42
        w = onda(x, y, t)
        for cx, cy, cr_ in calmo:             # água lisa embaixo do que boia: nada é furado por crista
            dx, dy, d = x - cx, y - cy, .22
            pl = float(onda(cx, cy, t)) + dx * float(onda(cx + d, cy, t) - onda(cx - d, cy, t)) / (2 * d) + dy * float(onda(cx, cy + d, t) - onda(cx, cy - d, t)) / (2 * d)
            m = np.exp(-(np.hypot(dx, dy) / cr_) ** 6)
            w = w * (1 - m) + pl * m
        h = alt * (1 + labio * np.exp(-((r - buraco) / .30) ** 2)) + amp * w
        z = .004 + e * np.maximum(h, .012)
        fora = np.maximum(0, r - T)
        z = z - cai * fora ** 1.5
        co = np.stack([x, y, z], -1).reshape(-1, 3)
        s.o.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
        s.o.data.update()
        cr = np.clip(.42 + .55 * w, 0, 1) * np.clip(z / max(alt, .05), 0, 1) ** .7
        fo = np.clip((w - .30) * .9, 0, .75) * clamp(amp / .2)
        for ex, ey, er, ef in espuma:
            d = np.hypot(x - ex, y - ey)
            fo = np.maximum(fo, ef * np.exp(-((d - er) / .075) ** 2))
        if buraco > 0:
            fo = np.maximum(fo, .80 * np.exp(-((r - buraco) / .16) ** 2))
        fo = np.maximum(fo, .50 * clamp(amp / .2) * np.exp(-((u - .95) / .03) ** 2))
        fo = fo * np.clip((.985 - u) / .03, 0, 1)
        pinta(s.o, np.stack([cr, fo + 0 * x, 0 * x, 1 + 0 * x], -1))
        s.M["_w"].default_value = t * 1.1
        s.M["_alfa"].default_value = alfa
        s.M["_rel"].default_value = .22 * clamp(amp / .15)


def boiando(x, y, t, alt, amp):
    """Altura da água e giro que acompanha a onda."""
    f = lambda a, b: alt + amp * float(onda(a, b, t))
    d = .22
    n = Vector(((f(x - d, y) - f(x + d, y)) / (2 * d), (f(x, y - d) - f(x, y + d)) / (2 * d), 1)).normalized()
    return f(x, y), Vector((0, 0, 1)).rotation_difference(n)


def estudio():
    B.estudio()
    ob, l = bpy.data.objects, bpy.data.lights
    ob["fundo"].location, ob["fundo"].scale = (0, 1, -2.6), (2, 2.2, 2.2)
    ob["halo"].location.y += 7
    ob["contra"].location.z += .8
    p = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value, p["Roughness"].default_value = (.010, .074, .040, 1), .55
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value = (.90, 1, .94, 1)
    l["halo"].color = (.62, 1, .60)
    l["contra"].color, l["lado"].color = (1, .96, .88), (.95, .98, 1)


def luz(k):
    """k = 0 dia claro, 1 tempestade."""
    l = bpy.data.lights
    for n, a, b in (("chave", 600, 330), ("topo", 170, 120), ("frente", 140, 70), ("lado", 270, 210), ("halo", 360, 150), ("contra", 420, 520)):
        l[n].energy = a + (b - a) * k
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[1].default_value = .42 - .16 * k


def queda(d, v, g=20.0):
    return v * d - g / 2 * d * d


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        v = vazio("mesa")
        H.loft("tampo", [c_(T - k, z) for k, z in ((.10, -.20), (.03, -.185), (0, -.14), (0, -.05), (.02, -.012), (.06, 0), (.5, 0))], M["mesa"], v, liso=50)
        H.loft("pe", [c_(1.05, -2.6), c_(1.05, -2.54), c_(.8, -2.48), c_(.20, -2.36), c_(.15, -2.0), c_(.15, -.7), c_(.28, -.19)], M["pe"], v, liso=40)
        s.mesa = [o for o in v.children_recursive]
        s.copo, s.caneca, s.ctl = copo(M), caneca(M), controle(M)
        s.fl, s.fb = Flor(M), Flor(M, True)
        s.tub = Tubarao(M)
        s.mar = Mar(M)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1)
        o = bpy.context.object
        o.data.shade_smooth()
        bola = o.data
        bpy.data.objects.remove(o)
        bp = bola.copy()
        bp.materials.append(M["pingo"])
        bola.materials.append(M["gota"])
        rnd = random.Random(11)
        # suor parado no vidro
        s.suor = []
        for i in range(210):
            z, a = rnd.uniform(.05, 1.06), rnd.uniform(0, math.tau)
            e = rnd.uniform(.006, .017) * (1 if i % 7 else 1.5)
            o = poe_malha("suor", bola, None, s.copo)
            o.rotation_mode = "QUATERNION"
            o.location, o.rotation_quaternion = (rg(z) * math.cos(a), rg(z) * math.sin(a), z), qz(a)
            o.scale = (e * .55, e, e * rnd.uniform(1.0, 1.35))
            s.suor.append(o)
        # gotas que escorrem (sem borrão: reaparecem em cima)
        s.corre = []
        for i in range(16):
            o = poe_malha("agua_corre", bola, None, None)
            o.rotation_mode = "QUATERNION"
            s.corre.append(dict(o=o, a=rnd.uniform(-2.9, -.2), f=rnd.random(), p=rnd.uniform(.42, .70), e=rnd.uniform(.026, .038)))
        s.heroi = [poe_malha("agua_heroi", bola, None, None) for _ in range(4)]
        for o in s.heroi:
            o.rotation_mode = "QUATERNION"
        s.conta = [poe_malha("agua_conta", bola, None, None) for _ in range(4)]
        s.resp = []
        for i in range(330):
            o = poe_malha("resp", bp, None, None)
            a = rnd.uniform(0, math.tau)
            s.resp.append(dict(o=o, a=a, r=rnd.uniform(.5, 1.75), v=rnd.uniform(1.2, 4.6), vz=rnd.uniform(1.5, 8.0), e=rnd.uniform(.016, .050) * (1.5 if i % 8 == 0 else 1), t=rnd.uniform(0, .10)))
        s.coroa = []
        for i in range(36):
            o = poe_malha("coroa", bola, None, None)
            s.coroa.append(dict(o=o, a=math.tau * i / 12 + rnd.uniform(-.2, .2), v=rnd.uniform(.5, 1.2), vz=rnd.uniform(1.1, 2.3), e=rnd.uniform(.010, .020)))
        s.pec = lambda v: [o for o in v.children_recursive if o.type == "MESH"]
        s.copo_p, s.can_p, s.ctl_p = s.pec(s.copo), s.pec(s.caneca), s.pec(s.ctl)
        s.tudo = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "fundo"]

    def liga(s, *l):
        for o in l:
            o.hide_render = False

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        s.liga(*s.mesa)
        s.copo.location, s.copo.rotation_quaternion, s.copo.scale = P0, Quaternion(), (1, 1, 1)
        s.ctl.location, s.ctl.rotation_quaternion = (.62, 1.12, 0), qz(-.10)
        s.tub.r.scale = (1, 1, 1)
        s.tub.jeito()
        luz(0)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome], t)

    def mira(s, az, el, dist, alvo, lente=61, rolo=0, perto=.5, f=2.4):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def no_vidro(s, o, a, z, e, base=None, estica=1.3):
        """Gota grudada no vidro do copo parado."""
        b = base or s.copo.location
        r = rg(z) + e * .25
        o.location = (b[0] + r * math.cos(a), b[1] + r * math.sin(a), b[2] + z)
        o.rotation_quaternion = qz(a)
        o.scale = (e * .62, e, e * estica)

    def escorrem(s, t, q=1.0):
        for g in s.corre:
            u = (t / g["p"] + g["f"]) % 1
            s.liga(g["o"])
            s.no_vidro(g["o"], g["a"], 1.0 - .98 * u ** 1.5, g["e"] * q * clamp(u * 8) * clamp((1 - u) * 14), estica=1.3 + .9 * u)

    def em_pe(s, x, y, yaw=0.0, tomba=0.0, pulo=0.0, curva=0.0):
        """Flor em pé na mesa, de frente pra câmera; tomba pra trás (+) ou pra frente (-)."""
        h = RF * BAIXO + .008
        q = qz(yaw) @ qx(math.pi / 2 - tomba)
        up = q @ Vector((0, 1, 0))
        s.fl.poe(Vector((x, y, pulo)) + up * h + Vector((0, 0, .02 * abs(math.sin(tomba)))), q, (lambda a, b: curva * (b + h) ** 2) if curva else None)

    # -------------------------------------------------- cenas
    def tomadaA(s, t, g):
        """A gota escorre, pinga e a flor leva um susto."""
        s.liga(*s.copo_p, *s.suor, *s.fl.p)
        ti = .40
        # gota principal
        lan = ((-1.15, -.25, ti), (-1.9, .62, 1.02), (-.75, .95, 1.38))
        for o, (a, t0, t1) in zip(s.heroi, lan):
            u = clamp((t - t0) / (t1 - t0))
            if 0 <= u < 1:
                s.liga(o)
                s.no_vidro(o, a, .98 - .95 * u ** 1.9, .050 * clamp(u * 9 + .05), estica=1.25 + .9 * u)
        for c, g_ in zip(s.coroa, range(36)):
            a, _, t1 = lan[g_ // 12]
            d = t - t1
            b = (P0.x + (rg(0) + .03) * math.cos(a), P0.y + (rg(0) + .03) * math.sin(a))
            z = .02 + queda(max(0, d), c["vz"], 14)
            c["o"].location = (b[0] + math.cos(c["a"]) * c["v"] * max(0, d) * .6, b[1] + math.sin(c["a"]) * c["v"] * max(0, d) * .6, max(.0, z))
            if d >= 0 and z > 0:
                s.liga(c["o"])
                c["o"].scale = (c["e"],) * 3
        # poça nasce
        if t > ti - .03:
            s.liga(s.mar.o)
            R = .16 + .36 * sai((t - ti) / .5) + .10 * sai((t - 1.02) / .4) + .20 * sai((t - 1.38) / .5)
            s.mar.forma(R, .022, .004 * math.exp(-max(0, t - ti) * 2), t * 2, irreg=.16, P=8, alfa=.42, centro=(P0.x + .05, P0.y - .10 - .10 * sai((t - ti) / .5)))
        # a flor: olha, leva susto, pula pra trás
        d = t - ti - .08
        x, tomba, pulo, curva = .62, -.16 * suave(t / .35), 0, .10
        if d > 0:
            u = clamp(d / .34)
            pulo = .46 * math.sin(math.pi * u) if u < 1 else 0
            x += .20 * u
            tomba = -.16 + .44 * u - .22 * clamp((d - .34) / .25)
            curva = .10 - .55 * math.sin(math.pi * clamp(d / .5)) + .10 * math.exp(-max(0, d - .34) * 7) * math.cos((d - .34) * 30) * (d > .34)
            d2 = t - 1.46
            if d2 > 0:
                u = clamp(d2 / .26)
                pulo += .20 * math.sin(math.pi * u)
                x += .07 * u
        s.em_pe(x, .02, -.16 + .1 * math.sin(t * 3), tomba, pulo, curva)
        k = suave(t / 1.9)
        s.mira(-7 + 9 * k, 15 - 2 * k, 7.9 - .3 * k, (.30 + .10 * k, 0, .90), perto=.3)

    def tomadaB(s, t, g):
        """Poça engole a mesa."""
        s.liga(*s.copo_p, *s.suor, *s.fl.p, *s.ctl_p, s.mar.o)
        s.escorrem(g, 1.1)
        k = t / 1.3
        R = .62 + (RM - .62) * suave(k * 1.02) ** .9
        alt, amp = .030 + .05 * k, .035 * k
        s.mar.forma(R, alt, amp, g, irreg=.13 * (1 - suave(k)), P=8 + 6 * k, alfa=.50 + .35 * k, centro=(P0.x * (1 - suave(k)), (P0.y - .15) * (1 - suave(k))), espuma=[(P0.x, P0.y, .40, .45 * k)], calmo=[(1.24, -.55 + RF * BAIXO, .80), (.62, 1.12, .70)])
        b, q = boiando(.62, 1.12, g, alt, amp)
        s.ctl.location = (.62, 1.12, .10 * suave((k - .65) * 3))
        s.ctl.rotation_quaternion = q.slerp(Quaternion(), 1 - clamp((k - .6) * 3)) @ qz(-.10)
        # pulinhos de quem foge da água; no fim ela cai deitada
        u = t / .40
        n = min(2, int(u))
        f = clamp(u - n)
        x, y = .92 + .16 * (n + f if n < 2 else 2), -.05 - .25 * (n + f if n < 2 else 2)
        pulo = .30 * math.sin(math.pi * f) if n < 2 else 0
        tb = .05
        if n == 2:
            d = t - .80
            tb = .05 + (math.pi / 2 - .05) * clamp(d / .34) ** 2.2
        if tb < math.pi / 2 - .01:
            s.em_pe(x, y, -.1, tb, pulo, .12 * math.sin(t * 20) * (n < 2))
        else:
            b, q = boiando(x, y + RF * BAIXO, g, alt, amp)
            d = t - 1.14
            s.fl.poe((x, y + RF * BAIXO, b + .020), q @ qz(-.1), lambda a, b_: .35 * math.exp(-d * 9) * math.cos(d * 30) * (a * a + b_ * b_))
        e = suave(t / 1.3)
        s.mira(-10 + 14 * e, 25 - 3 * e, 11.0 + .9 * e, (0, -.05, .62 + .05 * e))

    FLM = (1.00, .60)      # onde a flor boia no mar
    CTM = (-.15, 1.22)     # onde o controle boia

    def mar_em(s, g):
        """Altura, onda e clima do mar nas cenas C, D e E."""
        k = suave((g - 3.1) / 1.05)
        return .08 + .66 * k, .03 + .22 * k - .085 * suave((g - 4.0) / .7), k

    def copo_boia(s, g, alt, amp, k):
        b, q = boiando(P0.x, P0.y, g, alt, amp)
        s.copo.location = (P0.x, P0.y, max(0, b - .36 * k - .09 * (1 - k)) * clamp(k * 3))
        s.copo.rotation_quaternion = Quaternion().slerp(q, .55 * k) @ qy(.10 * k * math.sin(g * 3.1))

    def boiam(s, g, alt, amp, k):
        s.liga(*s.copo_p, *s.suor, *s.ctl_p, *s.fl.p, s.mar.o)
        s.copo_boia(g, alt, amp, k)
        b, q = boiando(*s.CTM, g, alt, amp)
        s.ctl.location, s.ctl.rotation_quaternion = (*s.CTM, b - .035), q @ qz(.12 + .1 * math.sin(g * 1.7))
        x, y = s.FLM
        b, q = boiando(x, y, g, alt, amp)
        s.fl.poe((x, y, b + .035), q @ qz(.5 + .25 * g), lambda a, c: .05 * np.sin(4 * a + 6 * g) * np.hypot(a, c))

    def calmos(s):
        return [(*s.FLM, .78), (*s.CTM, .62)]

    def tomadaC(s, t, g):
        """A poça sobe e vira mar."""
        alt, amp, k = s.mar_em(g)
        luz(k)
        s.boiam(g, alt, amp, k)
        s.mar.forma(RM, alt, amp, g, P=14 + 20 * k, alfa=.85 + .15 * clamp(k * 3), espuma=[(P0.x, P0.y, .38, .75)], calmo=s.calmos())
        e = suave(t / 1.3)
        s.mira(8 - 14 * e, 21 - 7 * e, 11.9 - .9 * e, (0, 0, .70 + .30 * e), rolo=-4 * math.sin(t * 2.6) * e)

    CAM = [(-1.28, .62), (-1.32, -.10), (-.98, -.78), (-.30, -1.16), (.42, -1.10), (.92, -.72), (1.10, -.40)]

    def nado(s, u):
        """Posição e direção na volta em torno do copo (u de 0 a 1)."""
        q = clamp(u) * (len(s.CAM) - 1)
        L = G.catmull([(*p, 0) for p in s.CAM], 12)
        f = lambda v: Vector(tuple(np.array(L[int(min(v, len(L) - 1))]) * (1 - v % 1) + np.array(L[int(min(v + 1, len(L) - 1))]) * (v % 1)))
        v = q * 12
        d = f(min(v + 1.5, len(L) - 1)) - f(max(0, v - 1.5))
        return f(v), math.atan2(d.y, d.x)

    def tona(s, p, alt, amp, g):
        return alt + amp * .8 * float(np.mean([onda(p.x + a, p.y + b, g) for a in (-.3, 0, .3) for b in (-.3, 0, .3)])) + .0

    def tomadaD(s, t, g):
        """A barbatana dá a volta no copo."""
        alt, amp, k = s.mar_em(g)
        luz(1)
        s.boiam(g, alt, amp, k)
        u = .04 + .96 * t / 2.3
        p, a = s.nado(u)
        s.liga(*s.tub.p)
        s.tub.boia.hide_render = True
        z = s.tona(p, alt, amp, g) - .25 * (1 - suave(t / .30))
        s.tub.r.location, s.tub.r.rotation_quaternion = (p.x, p.y, z), qz(a)
        s.tub.r.scale = (1.15,) * 3
        s.tub.jeito(rabo=.35 * math.sin(t * 13))
        d = Vector((math.cos(a), math.sin(a)))
        s.mar.forma(RM, alt, amp, g, P=34, calmo=s.calmos(), espuma=[(P0.x, P0.y, .38, .75), (p.x - .04 * d.x, p.y - .04 * d.y, .10, .85), (p.x - .30 * d.x, p.y - .30 * d.y, .10, .70), (p.x - .55 * d.x, p.y - .55 * d.y, .12, .55)])
        e = suave(t / 1.8)
        s.mira(-15 + 20 * e, 13 + 2 * e, 9.9 - .7 * e, (0, 0, 1.0), rolo=3 * math.sin(t * 2.4 + 2.5))

    TF, TC, TT, TR = .62, .98, 1.56, 1.34     # flor bate, copo pousa, tubarão cai, controle cai

    def tomadaE(s, t, g):
        """A flor salta, bate no meio, o mar abre e o copo pousa em cima."""
        alt, amp, k = s.mar_em(g)
        cal = suave((t - .55) / .5)
        luz(1 - cal)
        s.liga(*s.copo_p, *s.suor, *s.ctl_p, *s.fl.p, *s.tub.p)
        s.tub.boia.hide_render = True
        # estado inicial = fim da cena D
        b0, q0 = boiando(P0.x, P0.y, g, alt, amp)
        z0 = .40
        # copo: jogado pra cima, desce na flor
        v = (ASS - z0 + 10 * s.TC ** 2) / s.TC
        if t < s.TC:
            s.copo.location = (P0.x, P0.y, z0 + queda(t, v))
            w = 1 - t / s.TC
            s.copo.rotation_quaternion = qy(.34 * math.sin(math.pi * clamp(t / s.TC)) * math.cos(t * 5)) @ Quaternion().slerp(q0, .5 * w)
        else:
            d = t - s.TC
            am = 1 - .10 * math.exp(-d * 11) * math.cos(d * 34)
            s.copo.location, s.copo.scale = (P0.x, P0.y, ASS), (1 / math.sqrt(am), 1 / math.sqrt(am), am)
        # flor: salta do lado e bate no meio
        x0, y0 = s.FLM
        if t < s.TF:
            u = clamp((t - .06) / (s.TF - .06))
            hz = alt + amp * float(onda(x0, y0, g))
            h = hz * (1 - u) + 1.25 * 4 * u * (1 - u) * (1 - .35 * u)
            s.fl.poe((x0 + (P0.x - x0) * u, y0 + (P0.y - y0) * u, h + .012), qz(.5 + .25 * g + 5.2 * u) @ qx(-.55 * math.sin(math.pi * u)), lambda a, c: -.55 * math.sin(math.pi * clamp(u * 1.05)) * (a * a + c * c))
        else:
            d, d2 = t - s.TF, t - s.TC
            fl = .55 * math.exp(-d * 10) * abs(math.cos(d * 26)) + (.30 * math.exp(-d2 * 9) * abs(math.sin(d2 * 26)) if d2 > 0 else 0)
            an = .5 + .25 * (6.3 + s.TF) + 5.2
            an += (round(an / (math.tau / 5)) * math.tau / 5 - an) * suave(d / .2)
            s.fl.poe((P0.x, P0.y, 0), qz(an), lambda a, c: fl * np.maximum(0, np.hypot(a, c) - .12) ** 2)
        # mar: aberto pela flor, despenca da mesa
        d = t - (s.TF - .07)
        bu = 0 if d < 0 else .30 + 6.6 * d
        d2 = max(0, (bu - T - .05) / 6.6)          # o anel passou da borda: despenca e afina até sumir
        bu, q2 = min(bu, T + .05 + d2), clamp(1 - d2 / .27)
        if q2 > 0:
            s.liga(s.mar.o)
            R = RM + (0 if d < 0 else 1.3 * d)
            fi = clamp(1 - (bu - 1.0) / 1.15) if d > 0 else 1
            if d > 0:
                s.mar.forma(max(R, bu + .12), alt * (.25 + .75 * fi) * q2 ** .6, amp * fi * q2, g, alfa=q2 ** .5, buraco=bu, P=22, labio=1.0 * clamp(d * 9) * fi, cai=3.5, espuma=())
                s.mar.o.location = (P0.x * clamp(1 - d * 3.5), P0.y * clamp(1 - d * 3.5), -2.5 * d2 - 10 * d2 * d2)
            else:
                s.mar.forma(RM, alt, amp, g, P=34, espuma=[(P0.x, P0.y, .30, .8)], calmo=[(*s.CTM, .62)] + ([(*s.FLM, .78)] if t < .06 else []))
                s.mar.o.location = (0, 0, 0)
        for c in s.resp:
            e = d - c["t"]
            r = c["r"] + c["v"] * max(0, e)
            z = .55 + queda(max(0, e), c["vz"], 17)
            c["o"].location = (P0.x * .5 + r * math.cos(c["a"]), P0.y * .5 + r * math.sin(c["a"]), z)
            if e > 0 and z > (.02 if r < T else -2.5):
                s.liga(c["o"])
                c["o"].scale = (c["e"],) * 3
        # controle: pula e cai deitado
        x0, y0 = s.CTM
        tr0 = s.TF
        zc = alt + amp * float(onda(x0, y0, 6.3 + tr0)) - .035
        if t < tr0:
            b, q = boiando(x0, y0, g, alt, amp)
            s.ctl.location, s.ctl.rotation_quaternion = (x0, y0, b - .035), q @ qz(.12 + .1 * math.sin(g * 1.7))
        elif t < s.TR:
            u = (t - tr0) / (s.TR - tr0)
            v = (-zc + 10 * (s.TR - tr0) ** 2) / (s.TR - tr0)
            s.ctl.location = (x0 + (.62 - x0) * u, y0 + (1.12 - y0) * u, zc + queda(t - tr0, v) + .10 * math.sin(math.pi * u))
            s.ctl.rotation_quaternion = qz(.12 - .22 * u) @ qx(-math.tau * suave(u))
        else:
            e = t - s.TR
            s.ctl.location.z = max(0, 1.3 * e - 10 * e * e) if e < .13 else 0
        # tubarão: voa e cai de barriga
        p, a = s.nado(.04 + .96 * (1.8 + min(t, .6)) / 2.3)
        pf, af = Vector((1.02, -.76, 0)), math.atan2(-.80, -.60)
        ch = .255
        if t < .60:
            s.tub.r.location = (p.x, p.y, s.tona(p, alt, amp, g))
            s.tub.r.rotation_quaternion = qz(a)
            s.tub.jeito(rabo=.35 * math.sin((t + 1.8) * 13))
            s.tub.r.scale = (1.15,) * 3
        elif t < s.TT:
            tt = s.TT - .60
            u = (t - .60) / tt
            z1 = s.tona(p, alt, amp, 6.9)
            v = (ch - z1 + 10 * tt * tt) / tt
            s.tub.r.location = (p.x + (pf.x - p.x) * u, p.y + (pf.y - p.y) * u, z1 + queda(t - .60, v))
            da = (af - a + math.pi) % math.tau - math.pi
            s.tub.r.rotation_quaternion = qz(a + da * suave(u)) @ qy(-math.tau * suave(u * 1.02))
            s.tub.jeito(a1=.9 * math.sin(t * 40), a2=.9 * math.sin(t * 40), rabo=.5 * math.sin(t * 30))
            s.tub.r.scale = (1.15 - .23 * u,) * 3
        else:
            e = t - s.TT
            am = 1 - .30 * math.exp(-e * 9) * math.cos(e * 26)
            s.tub.r.location = (pf.x, pf.y, ch * am + (max(0, 1.5 * e - 10 * e * e) if e < .15 else 0))
            s.tub.r.rotation_quaternion = qz(af)
            s.tub.r.scale = (.92 / math.sqrt(am), .92 / math.sqrt(am), .92 * am)
            s.tub.jeito(a1=-.25 * math.exp(-e * 6) * math.cos(e * 26), a2=-.25 * math.exp(-e * 6) * math.cos(e * 26), rabo=.30 * math.sin(e * 16) * math.exp(-e * 2.5))
        tre = 0
        for ti, q in ((s.TF, .06), (s.TC, .035), (s.TT, .05)):
            if t > ti:
                tre += q * math.exp(-(t - ti) * 10) * math.sin((t - ti) * 85)
        e, e2 = suave(t / .5), suave((t - .85) / 1.3)
        s.mira(5 - 11 * e2, 15 + 3 * e + 7 * e2, 9.2 + 3.4 * e - 1.9 * e2, (0, 0, 1.02 + .59 * e - 1.05 * e2 + tre))

    def tomadaF(s, t, g):
        """De perto: o copo continua suando, mas agora pinga na flor e fica lá."""
        s.liga(*s.copo_p, *s.suor, *s.fl.p)
        s.copo.location = (P0.x, P0.y, ASS)
        s.fl.poe((P0.x, P0.y, 0))
        for i, (a, t0, t1) in enumerate(((-1.35, -.30, .24), (-2.05, .10, .54), (-.80, .38, .82))):
            u = (t - t0) / (t1 - t0)
            if 0 <= u < 1:
                s.liga(s.heroi[i])
                s.no_vidro(s.heroi[i], a, .95 - .93 * u ** 1.7, .040 * clamp(u * 9), estica=1.25 + .8 * u)
            if t >= t1:
                d = t - t1
                q = 1 - .35 * math.exp(-d * 12) * math.cos(d * 38)
                s.liga(s.conta[i])
                r = rg(0) + .055
                s.conta[i].location = (P0.x + r * math.cos(a), P0.y + r * math.sin(a), .060)
                s.conta[i].scale = (.072 / q, .072 / q, .034 * q)
        for j, c in enumerate(s.coroa):
            a, _, t1 = ((-1.35, 0, .24), (-2.05, 0, .54), (-.80, 0, .82))[j // 12]
            d = t - t1
            z = .07 + queda(max(0, d), c["vz"] * .7, 14)
            r = rg(0) + .05
            c["o"].location = (P0.x + r * math.cos(a) + math.cos(c["a"]) * c["v"] * max(0, d) * .35, P0.y + r * math.sin(a) + math.sin(c["a"]) * c["v"] * max(0, d) * .35, z)
            if d >= 0 and z > .062:
                s.liga(c["o"])
                c["o"].scale = (c["e"] * .8,) * 3
        k = suave(t / 1.1)
        s.mira(-14 + 22 * k, 35 - 5 * k, 4.3 - .35 * k, (P0.x, P0.y - .12, .16), perto=.15, f=2.0)

    def tomadaG(s, t, g):
        """O tubarão vai embora a pé, de boia."""
        s.liga(*s.copo_p, *s.suor, *s.ctl_p, *s.can_p, *s.fl.p, *s.fb.p, *s.tub.p)
        s.copo.location = (P0.x, P0.y, ASS)
        s.fl.poe((P0.x, P0.y, 0))
        x = (1.00, .10, 0)
        s.fb.poe(x, qz(.3))
        s.caneca.location, s.caneca.rotation_quaternion = (x[0], x[1], ASS), qz(-.5)
        passo = .30
        u = t / passo
        fase = math.sin(math.pi * u)
        para = suave((t - 1.02) / .18) * (1 - suave((t - 1.62) / .18))     # para e olha pra trás
        an = lambda w: w - .5 * (suave((w - 1.0) / .2) * .1)
        # distância andada: para entre 1,05 e 1,70
        w = min(t, 1.05) + max(0, t - 1.72)
        u = w / passo
        fase = math.sin(math.pi * u)
        px = .95 - 1.08 * w
        py = -1.12
        pulo = .055 * abs(math.sin(math.pi * u))
        dirv = Vector((-.80, -.60, 0)).normalized()                      # pra onde a barriga aponta
        vira = 1.15 * para
        d = qz(vira) @ dirv
        e = Vector((0, 0, 1))
        R = Matrix((e, (-d).cross(e), -d)).transposed()                  # x local = cima, -z local = d
        ql = R.to_quaternion()
        incl = Quaternion(d, .17 * fase) @ Quaternion(d.cross(e), -.13)  # gingado + cabisbaixo
        q = incl @ ql
        sc = .92
        pe = q @ Vector((-.86 * sc, 0, 0))
        s.tub.r.scale = (sc,) * 3
        s.tub.r.rotation_quaternion = q
        s.tub.r.location = Vector((px, py, pulo + .05)) - pe
        s.tub.jeito(pe=1, a1=.25 + .35 * fase, a2=.25 - .35 * fase)
        k = suave(t / 2.5)
        s.mira(3 - 9 * k, 19 - 2 * k, 10.2 - .6 * k, (.16 - .10 * k, 0, .66 + .04 * k))


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
