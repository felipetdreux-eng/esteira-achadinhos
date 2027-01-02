"""Peças do aromatizador: disco furado, tênis com cadarço, nuvem de chulé, flores, pétalas, sapateira e vaso sanitário."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector


def _mod(nome, rel):
    e = importlib.util.spec_from_file_location(nome, Path(__file__).resolve().parents[1] / rel)
    m = importlib.util.module_from_spec(e)
    e.loader.exec_module(m)
    return m


P = _mod("prat3d", "prateleira/cena.py")
E = _mod("escp3d", "escova-ventilador/pecas.py")
H, B, K, G = P.H, P.B, P.K, P.G
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio
TAU = math.tau
qx, qy, qz = (lambda a: Quaternion((1, 0, 0), a)), (lambda a: Quaternion((0, 1, 0), a)), (lambda a: Quaternion((0, 0, 1), a))
CORES = dict(rosa=((.93, .27, .49), (.50, .016, .14)), roxo=((.42, .22, .84), (.10, .018, .32)), menta=((.44, .82, .66), (.03, .26, .13)),
             azul=((.12, .42, .88), (.008, .07, .32)), branco=((.82, .81, .84), (.42, .38, .48)))


def materiais():
    M = P.materiais()
    for n, (c, e) in CORES.items():
        M["d_" + n] = mat("d_" + n, c, .30, Coat_Weight=.35, Coat_Roughness=.15, Subsurface_Weight=.12, Subsurface_Scale=.05)
        M["e_" + n] = mat("e_" + n, e, .55)
    M["lona"] = P.bump(mat("lona", (.55, .030, .022), .85, Sheen_Weight=.3), 95, .25, .006)
    M["lona2"] = P.bump(mat("lona2", (.030, .11, .15), .85, Sheen_Weight=.3), 95, .25, .006)
    M["couro"] = mat("couro", (.80, .74, .63), .45, Coat_Weight=.15)
    M["sola"] = mat("sola", (.82, .77, .67), .50)
    M["sola2"] = mat("sola2", (.50, .22, .07), .55)
    M["forro"] = mat("forro", (.16, .10, .07), .95)
    M["cadarco"] = P.bump(mat("cadarco", (.88, .86, .80), .8), 120, .3, .004)
    M["ilhos"] = mat("ilhos", (.62, .60, .56), .25, Metallic=.9)
    M["caule"] = mat("caule", (.06, .26, .04), .5)
    M["folhinha"] = mat("folhinha", (.10, .42, .05), .40, Coat_Weight=.3, Subsurface_Weight=.2, Subsurface_Scale=.03)
    M["miolo"] = P.bump(mat("miolo", (.90, .46, .02), .8), 60, .6, .01)
    for n, c in dict(p_rosa=(.90, .22, .42), p_lilas=(.50, .28, .86), p_branca=(.90, .87, .86), p_coral=(.92, .27, .17)).items():
        M[n] = mat(n, c, .45, Sheen_Weight=.3, Subsurface_Weight=.25, Subsurface_Scale=.04)
    for n, c, e, f in (("creme", (.80, .66, .46), 9, 1.0), ("branco", (.86, .86, .86), 60, .15), ("lilas", (.50, .40, .66), 9, 1.0)):
        M["t_" + n] = P.bump(mat("t_" + n, c, .95, Sheen_Weight=.5), e, f, .03, True)
    M["louca"] = mat("louca", (.84, .85, .86), .08, Coat_Weight=.8, Coat_Roughness=.03)
    M["cromo"] = mat("cromo", (.70, .71, .74), .12, Metallic=1.0)
    M["preto"] = mat("preto", (.006, .010, .006), .12, Coat_Weight=1.0)
    M["fosco"] = mat("fosco", (.012, .016, .008), .95, Specular_IOR_Level=.1)
    M["asa"] = mat("asa", (.80, .86, .90), .2, Alpha=.55)
    M["brilho"] = mat("brilho", (1, 1, 1), .3, Emission_Color=(1, 1, 1, 1), Emission_Strength=1.6)
    # nuvem: miolo cheio, beirada que se desfaz
    m = mat("fedor", (.185, .245, .026), 1.0, Subsurface_Weight=.6, Subsurface_Scale=.30, Specular_IOR_Level=.0)
    nt = m.node_tree
    lw, rp, tr, mx = (nt.nodes.new(x) for x in ("ShaderNodeLayerWeight", "ShaderNodeValToRGB", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    lw.inputs[0].default_value = .5
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .12, .80
    nt.links.new(lw.outputs["Facing"], rp.inputs[0])
    nt.links.new(rp.outputs[0], mx.inputs[0])
    nt.links.new(nt.nodes["Principled BSDF"].outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
    M["fedor"] = m
    # brisa: fita de luz quase transparente
    m = mat("brisa", (1, 1, 1), .5)
    nt = m.node_tree
    em, tr, mx, uv, sp, sn, pw = (nt.nodes.new(x) for x in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeVertexColor", "ShaderNodeSeparateColor", "ShaderNodeMath", "ShaderNodeMath"))
    uv.layer_name = "cor"
    em.inputs[0].default_value, em.inputs[1].default_value = (1, .93, .97, 1), 1.0
    nt.links.new(uv.outputs[0], sp.inputs[0])
    sn.operation, sn.inputs[1].default_value = "MULTIPLY", .42
    nt.links.new(sp.outputs[0], sn.inputs[0])
    nt.links.new(sn.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
    M["brisa"] = m
    f = m.copy()                                      # a mesma fita, verde: linhas de cheiro ruim
    f.node_tree.nodes["Emission"].inputs[0].default_value = (.36, .55, .03, 1)
    f.node_tree.nodes["Math"].inputs[1].default_value = .85
    M["cheiro"] = f
    return M


def grade(V, nu, nv, fu=False, fv=False):
    return [(i * nv + j, i * nv + (j + 1) % nv, ((i + 1) % nu) * nv + (j + 1) % nv, ((i + 1) % nu) * nv + j)
            for i in range(nu if fu else nu - 1) for j in range(nv if fv else nv - 1)]


# ---------------------------------------------------------------- disco
ANG = [math.radians(90 * g + 45 + 8.1 * (k - 4)) for g in range(4) for k in range(9)]   # 4 grupos de 9 furos
RF, ZF = .80, .385


def malha_disco():
    fora = [(.955, .035), (.985, .07), (1.0, .13), (.99, .205), (.955, .275), (.895, .335), (.80, .385), (.68, .417), (.50, .438), (.30, .448), (.12, .452), (.05, .4525)]
    dentro = [(.05, .395), (.50, .380), (.68, .358), (.78, .325), (.86, .28), (.90, .20), (.905, .035)]
    V, F = E.torno(fora + dentro, 120)
    n, k = 120, len(fora) + len(dentro)
    m = len(fora) - 1                       # tira a emenda do meio e tampa os dois lados
    F = F[:m * n] + F[(m + 1) * n:-2] + [tuple(range(m * n, (m + 1) * n)), tuple(range((m + 1) * n, (m + 2) * n))] + [((k - 1) * n + j, (k - 1) * n + (j + 1) % n, (j + 1) % n, j) for j in range(n)]
    o = E.arruma(obj("disco", [tuple(v) for v in V], F, None, 0))
    V, F = [], []
    for a in ANG:
        b, m = len(V), 20
        for z in (.2, .6):
            for j in range(m):
                q = TAU * j / m
                r = RF + .066 * math.cos(q)                       # gota com a ponta pra fora
                l = .034 * math.sin(q) * (1 - .62 * max(0, math.cos(q)) ** 1.3) * 1.12
                V.append((r * math.cos(a) - l * math.sin(a), r * math.sin(a) + l * math.cos(a), z))
        F += [tuple(reversed(range(b, b + m))), tuple(range(b + m, b + 2 * m))] + [(b + j, b + (j + 1) % m, b + m + (j + 1) % m, b + m + j) for j in range(m)]
    c = E.arruma(obj("corte", V, F, None, 0))
    md = o.modifiers.new("f", "BOOLEAN")
    md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", c
    bv = o.modifiers.new("b", "BEVEL")
    bv.width, bv.segments, bv.limit_method, bv.angle_limit = .007, 2, "ANGLE", math.radians(40)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o), bpy.data.objects.remove(c)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(38))
    me.materials.clear()
    return me


class Disco:
    """Raio 1, costas em z=0, frente pra +z. `poe(..., am)`: am < 1 achata contra a parede."""
    me = None

    def __init__(s, M, cor):
        if Disco.me is None or Disco.me.name not in bpy.data.meshes:
            Disco.me = malha_disco()
        s.r = vazio("disco_" + cor)
        me = Disco.me.copy()
        me.materials.append(M["d_" + cor])
        s.o = K.poe_malha("casca", me, None, s.r)
        s.b = H.loft("base", [P.c_(.90, 0), P.c_(.975, .012), P.c_(.985, .035), P.c_(.955, .05), P.c_(.90, .05)], M["e_" + cor], s.r, liso=50)
        s.c = H.loft("miolo_d", [P.c_(.90, .05), P.c_(.89, .22), P.c_(.60, .26)], M["e_" + cor], s.r, liso=50)
        s.p = [s.o, s.b, s.c]

    def poe(s, loc, q, esc, am=1.0):
        for o in s.p:
            o.hide_render = False
        w = esc / math.sqrt(max(.3, am))
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, q, (w, w, esc * am)


PAREDE = qx(math.pi / 2)                       # frente do disco pra -y


def chega(t, ti, de, ate, dur=.34, curva=(0, 0, 0)):
    """Voo até a parede: (pos, u, amasso). Acelera e bate em ti."""
    d = t - ti
    if d < 0:
        u = clamp(1 + d / dur) ** 1.7
        p = Vector(de).lerp(Vector(ate), u) + Vector(curva) * math.sin(math.pi * u)
        return p, u, 1 + .12 * u
    return Vector(ate), 1.0, 1 - .42 * math.exp(-d * 11) * math.cos(d * 36)


# ---------------------------------------------------------------- tênis
EST = [(0, 0, 0, .13, 1.16), (.25, .05, .17, .165, 1.13), (.40, .28, .285, .36, 1.00), (.415, .64, .30, .66, .92), (.405, 1.0, .235, .93, .95),
       (.45, 1.42, .17, 1.15, .89), (.505, 1.82, .15, 1.38, .80), (.47, 2.20, .13, 1.59, .715), (.29, 2.50, .08, 1.71, .675), (0, 2.60, 0, 1.745, .665)]
NS, NV = 140, 26


def _est():
    p = np.array(EST)
    l = np.r_[p, (p * np.array([-1, 1, -1, 1, 1]))[-2:0:-1]]           # volta pelo outro lado
    n, out = len(l), []
    for i in range(n):
        a, b, c, d = l[i - 1], l[i], l[(i + 1) % n], l[(i + 2) % n]
        for t in np.linspace(0, 1, 12, endpoint=False):
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


S_ = _est()
NS = len(S_)
ZS = .235                                       # topo da sola


def superf(v, off=0.0):
    """Cabedal: v (k,) de 0 (sola) a 1 (boca). Devolve (NS, k, 3)."""
    p0 = np.c_[S_[:, 0], S_[:, 1] + .02, np.full(NS, ZS - .03)]
    p3 = np.c_[S_[:, 2], S_[:, 3], S_[:, 4]]
    c = np.array([0, 1.2, 0])
    fora = p0 - c
    fora[:, 1] *= .35
    fora[:, 2] = 0
    fora /= np.linalg.norm(fora, axis=1)[:, None]
    bico = np.clip((S_[:, 1] - 1.6) / .9, 0, 1)[:, None]
    alt = (p3[:, 2:] - p0[:, 2:])
    p1 = p0 + fora * (.05 + .03 * bico) + np.array([0, 0, 1]) * alt * (.50 + .28 * bico)
    d = p0 - p3
    d[:, 2] = 0
    p2 = p3 + d * (.10 + .42 * bico) - np.array([0, 0, 1]) * alt * (.28 - .25 * bico)
    v = np.asarray(v, float)[None, :, None]
    X = (1 - v) ** 3 * p0[:, None] + 3 * v * (1 - v) ** 2 * p1[:, None] + 3 * v * v * (1 - v) * p2[:, None] + v ** 3 * p3[:, None]
    if off:
        a = np.roll(X, -1, 0) - np.roll(X, 1, 0)
        b = np.gradient(X, axis=1)
        n = np.cross(a, b)
        n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]
        X = X + n * off
    return X


def remendo(nome, M_, ids, v0, v1, off, esp, pai, nv=12):
    """Pedaço por cima do cabedal: estações `ids`, altura de v0[i] a v1[i]."""
    X = superf(np.linspace(0, 1, 101), off)
    V = []
    for i, a, b in zip(ids, v0, v1):
        q = np.clip(np.linspace(a, b, nv), 0, 1) * 100
        k = np.minimum(q.astype(int), 99)
        V += [tuple(x) for x in X[i, k] * (1 - (q - k))[:, None] + X[i, k + 1] * (q - k)[:, None]]
    o = obj(nome, V, grade(V, len(ids), nv), M_, 180)
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness, s.offset = esp, 1
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.angle_limit = esp * .4, 2, math.radians(50)
    o.parent = pai
    return o


def assa(raiz):
    """Aplica modificadores e junta por material."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    grupos = {}
    for o in [x for x in raiz.children_recursive if x.type == "MESH"]:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        grupos.setdefault(o.active_material or o.data.materials[0], []).append(me)
        bpy.data.objects.remove(o)
    return grupos


def molde_tenis(M, lona, sola):
    r = vazio("tmp")
    cost = NS // 2                               # índice do bico
    X = superf(np.linspace(0, 1, NV))
    V = [tuple(x) for x in X.reshape(-1, 3)]
    o = obj("cabedal", V, grade(V, NS, NV, fu=True), M[lona], 180)
    o.parent = r
    Xi = superf(np.linspace(0, 1, NV), -.035)
    Xi[:, -1] = X[:, -1]
    V = [tuple(x) for x in Xi.reshape(-1, 3)]
    obj("dentro", V, [tuple(reversed(f)) for f in grade(V, NS, NV, fu=True)], M["forro"], 180).parent = r
    # boca acolchoada
    bo = X[:, -1] + np.array([0, 0, .0])
    t, f = E.tubos(bo, .036, 10, fecha=True, ref=(0, .2, 1))
    E.junta("boca", [(t, f)], M["couro"], r, 180)
    # sola com friso
    L = []
    for k, z, w in ((0, 0, -.03), (1, .03, .035), (2, .10, .045), (3, .115, .030), (4, .135, .030), (5, .15, .045), (6, .215, .042), (7, ZS + .01, .025), (8, ZS + .012, -.06)):
        c = np.array([0, 1.25])
        q = S_[:, :2] + np.array([0, .02])
        n = np.roll(q, -1, 0) - np.roll(q, 1, 0)
        n = np.c_[n[:, 1], -n[:, 0]]
        n /= np.linalg.norm(n, axis=1)[:, None]
        n *= np.sign(((q - c) * n).sum(1).mean())
        b = np.clip((q[:, 1] - 1.9) / .8, 0, 1) ** 2 * .07 * (1 - z / ZS * .6)
        L.append(np.c_[q + n * w, z + b])
    V = np.concatenate(L)
    E.junta("sola", [(V, [(a, d, c_, b) for a, b, c_, d in grade(V, 9, NS, fv=True)] + [tuple(range(NS))])], M[sola], r, 40)
    # palmilha
    V = np.c_[S_[:, 0] * .93, S_[:, 1] * .96 + .05, np.full(NS, ZS + .05)]
    E.junta("palmilha", [(V, [tuple(range(NS))])], M["forro"], r, 0)
    # biqueira, contraforte e reforço dos ilhoses
    ids = list(range(cost - 26, cost + 27))
    u = np.abs(np.array(ids) - cost) / 26
    remendo("biqueira", M["couro"], ids, [0.02] * len(ids), .05 + .55 * np.sqrt(np.clip(1 - u ** 2.4, 0, 1)), .004, .018, r)
    ids = [(i) % NS for i in range(-22, 23)]
    u = np.abs(np.arange(-22, 23)) / 22
    remendo("calcanhar", M["couro"], ids, [0.02] * 45, .05 + .62 * np.sqrt(np.clip(1 - u ** 3, 0, 1)), .004, .016, r)
    for l in (1, -1):
        ids = [(l * i) % NS for i in range(46, 97)]
        u = np.linspace(0, 1, 51)
        remendo("reforco", M["couro"], ids if l > 0 else ids[::-1], .985 - .30 * np.sin(np.pi * np.clip(u * .94 + .06, 0, 1)) ** .35, [.99] * 51, .004, .016, r)
    # língua
    V, nu, nv = [], 24, 11
    for i in range(nu):
        q = i / (nu - 1)
        y, z = 1.80 - 1.05 * q, .62 + .36 * q + .34 * max(0, q - .55) ** 1.25 * 1.9
        w = .13 + .14 * q ** .8
        w *= 1 if q < .93 else math.sqrt(max(.2, 1 - ((q - .93) / .075) ** 2 * .55))
        for j in range(nv):
            a = 2 * j / (nv - 1) - 1
            V.append((a * w, y + .05 * a * a * q, z - .07 * a * a))
    o = obj("lingua", V, grade(V, nu, nv), M[lona], 180)
    o.modifiers.new("s", "SOLIDIFY").thickness = .05
    o.parent = r
    # ilhoses e cadarço cruzado
    est = [90, 82, 74, 66, 58]
    Xo = superf(np.array([.88, .90]), .022)[:, 1]
    pe = [(Xo[i], Xo[(-i) % NS]) for i in est]
    for a, b in pe:
        for p, l in ((a, 1), (b, -1)):
            t, f = E.torno([(.026, 0), (.046, .006), (.046, .014), (.030, .018), (.022, .006)], 20)
            n = Vector((l * .62, .12, .78)).normalized()
            R = np.array(n.to_track_quat("Z", "Y").to_matrix())
            E.junta("ilhos", [(t @ R.T + p, f)], M["ilhos"], r, 60)
    tb = []
    def passa(a, b, h):
        q = np.linspace(0, 1, 16)[:, None]
        c = np.asarray(a) * (1 - q) + np.asarray(b) * q
        c[:, 2] += h * np.sin(np.pi * q[:, 0]) ** .7 + .012
        tb.append(E.tubos(c, .030, 8, ref=(0, 1, .01)))
    passa(pe[0][0], pe[0][1], .07)
    for k in range(4):
        passa(pe[k][0], pe[k + 1][1], .085)
        passa(pe[k][1], pe[k + 1][0], .11)
    a, b = pe[4]
    no = (a + b) / 2 + np.array([0, -.0, .12])
    passa(a, no, .03), passa(b, no, .03)
    for l in (-1, 1):
        q = np.linspace(0, TAU, 34)
        lac = np.c_[l * (.20 - .20 * np.cos(q)) * 1.15, .10 * np.sin(q) + .10 * (1 - np.cos(q)) * .5, -.13 * (1 - np.cos(q)) / 2 * 1.2 + .05 * np.sin(q / 2)]
        tb.append(E.tubos(no + lac, .027, 8, ref=(.01, .3, 1)))
        q = np.linspace(0, 1, 18)
        pt = np.c_[l * .30 * q ** .8, .26 * q, -.02 + .05 * np.sin(np.pi * q) - .20 * q * q]
        tb.append(E.tubos(no + pt, .027, 8, ref=(.01, .3, 1)))
    V, F = E.torno([(.01, -.045), (.05, -.03), (.06, 0), (.05, .03), (.01, .045)], 16)
    tb.append((V + no, F))
    E.junta("cadarco", tb, M["cadarco"], r, 180)
    gr = assa(r)
    bpy.data.objects.remove(r)
    return gr


class Tenis:
    """Calcanhar em y=0, bico em +y, 2,6 de comprimento. Boca perto de (0, .5, 1)."""
    BOCA = Vector((0, .50, .95))

    def __init__(s, M, lona="lona", sola="sola"):
        s.r = vazio("tenis")
        cache = Tenis.__dict__.get("cache")
        s.p = []
        for m, l in molde_tenis(M, lona, sola).items():
            for me in l:
                me.materials.clear()
                me.materials.append(m)
                me.transform(Matrix.Translation((0, -1.3, 0)))
                s.p.append(K.poe_malha("t_peca", me, None, s.r))

    def copia(s):
        n = Tenis.__new__(Tenis)
        n.r = vazio("tenis")
        n.p = [K.poe_malha("t_peca", o.data, None, n.r) for o in s.p]
        return n

    def poe(s, loc, giro, esc, am=1.0, inc=0.0):
        for o in s.p:
            o.hide_render = False
        s.r.location, s.r.rotation_quaternion = loc, qz(giro) @ qx(inc)
        s.r.scale = (esc / math.sqrt(am), esc / math.sqrt(am), esc * am)

    def boca(s):
        m = Matrix.LocRotScale(s.r.location, s.r.rotation_quaternion, s.r.scale)
        return m @ (s.BOCA - Vector((0, 1.3, 0)))


# ---------------------------------------------------------------- nuvem de chulé
def malha_bafo(sem):
    rnd = random.Random(sem)
    bolas = [(np.zeros(3), .74, (1, 1, 1))]
    for i in range(11):
        z = 1 - 2 * (i + .5) / 11
        a = i * 2.39996 + rnd.uniform(-.3, .3)
        d = np.array((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z))
        bolas.append((d * rnd.uniform(.30, .44), rnd.uniform(.50, .62), (1, 1, 1)))
    o = E.funde("bafo", bolas, None, .05, 9)
    me = o.data
    bpy.data.objects.remove(o)
    me.materials.clear()
    return me


class Nuvem:
    def __init__(s, M, n):
        ms = [malha_bafo(i) for i in range(4)]
        for m in ms:
            m.materials.append(M["fedor"])
        s.o = []
        for i in range(n):
            o = K.poe_malha("bafo", ms[i % 4], None, None)
            o.rotation_mode = "QUATERNION"
            s.o.append(o)
        rnd = random.Random(8)
        s.q = [Quaternion((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)), rnd.uniform(0, 6)) for _ in range(n)]
        s.olho = vazio("olho")
        s.ol = []
        for l in (-1, 1):
            for nome, m, r, p in (("ob", "brilho", 1, (0, 0, 0)), ("op", "preto", .52, (0, -.66, 0)), ("oc", "brilho", .15, (.16, -1.14, .2))):
                V, F = E.torno([(r * math.sin(math.pi * k / 16) + 1e-4, -r * math.cos(math.pi * k / 16)) for k in range(17)], 32)
                o = E.junta(nome, [(V, F)], M["olhob"] if nome == "ob" else M[m], s.olho, 180)
                o.location = Vector((l * 1.15, 0, 0)) + Vector(p)
                s.ol.append(o)
            V = [(x, y, z) for x in (-1.0, 1.0) for y in (-.14, .14) for z in (-.16, .16)]
            o = obj("sobr", V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], M["fosco"], 0)
            b = o.modifiers.new("b", "BEVEL")
            b.width, b.segments = .12, 4
            o.parent, o.rotation_mode = s.olho, "QUATERNION"
            o.location = (l * 1.15, -.55, 1.25)
            s.ol.append(o)
            o["l"] = l

    def poe(s, L):
        """L: lista de (pos, raio, giro)."""
        for i, o in enumerate(s.o):
            if i < len(L) and L[i][1] > .012:
                p, r, g = L[i]
                o.hide_render = False
                o.location, o.scale, o.rotation_quaternion = p, (r,) * 3, Quaternion((.3, .2, 1), g) @ s.q[i]
            else:
                o.hide_render = True

    def olhos(s, loc, esc, olha=(0, 0), bravo=1.0, pisca=1.0, giro=0.0):
        for o in s.ol:
            o.hide_render = False
            if o.name.startswith("sobr"):
                o.rotation_quaternion = qy(-o["l"] * -.45 * -bravo)
                o.location.z = 1.25 - .15 * bravo + .25 * (1 - max(0, bravo))
            elif o.name.startswith(("op", "oc")):
                l = -1 if o.location.x < 0 else 1
                b = Vector((l * 1.15, -.66, 0)) if o.name.startswith("op") else Vector((l * 1.15 + .16, -1.14, .2))
                o.location = b + Vector((olha[0] * .3, .05, olha[1] * .3))
        s.olho.location, s.olho.rotation_quaternion = loc, qz(giro)
        s.olho.scale = (esc, esc * .62, esc * pisca)


# ---------------------------------------------------------------- flores, pétalas, brisa
def malha_petala(m, comp, larg, cava=.35, ponta=.0):
    V, nu, nv = [], 12, 7
    for i in range(nu):
        u = i / (nu - 1)
        w = larg * (math.sin(math.pi * min(1, u * .93 + .05)) ** .7) * (1 - ponta * u) + .002
        for j in range(nv):
            a = 2 * j / (nv - 1) - 1
            V.append((u * comp - comp * .0, a * w, cava * comp * (u * u * .6 - u * .3) + .5 * w * a * a))
    o = obj("petala", V, grade(V, nu, nv), m, 180)
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness = .018 * comp / .3
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    return me


def malha_flor(M, cor, n=8, r=.30):
    """Flor aberta com a cara pra +z, raio ~r, miolo amarelo."""
    pv = malha_petala(M[cor], r, r * .36, -.25)
    co = np.array([v.co for v in pv.vertices])
    fa = [tuple(p.vertices) for p in pv.polygons]
    V, F, I = [], [], []
    for k in range(n * 2 if n > 6 else n):
        a = TAU * k / n + (.5 * TAU / n if k >= n else 0)
        q = np.array((qz(a) @ qy(-.30 if k < n else -.62)).to_matrix())
        b = len(V)
        V += [tuple(x) for x in (co * (1 if k < n else .78) + np.array([r * .10, 0, .0 if k < n else .01])) @ q.T]
        F += [tuple(b + i for i in f) for f in fa]
        I += [0] * len(fa)
    t, f = E.torno([(.001, -.02), (.24 * r, -.01), (.33 * r, .06 * r), (.30 * r, .17 * r), (.17 * r, .25 * r), (.001, .27 * r)], 24)
    b = len(V)
    V += [tuple(x) for x in t]
    F += [tuple(b + i for i in q) for q in f]
    I += [1] * len(f)
    o = obj("flor", V, F, M[cor], 180)
    o.data.materials.append(M["miolo"])
    o.data.polygons.foreach_set("material_index", I)
    me = o.data
    bpy.data.objects.remove(o)
    return me


class Chuva:
    """Um monte de pétalas, folhinhas e flores soltas; cada `poe` usa as próximas livres."""

    def __init__(s, M, n=230):
        cs = ["p_rosa", "p_lilas", "p_branca", "p_coral"]
        pe = [malha_petala(M[c], .17, .062, .6) for c in cs]
        fo = [malha_petala(M["folhinha"], .20, .046, .4, .5)]
        fl = [malha_flor(M, c, 6 if i % 2 else 8, .13) for i, c in enumerate(cs)]
        rnd = random.Random(12)
        s.o = []
        for i in range(n):
            me = fl[i // 5 % 4] if i % 5 == 0 else fo[0] if i % 5 == 1 else pe[rnd.randrange(4)]
            o = K.poe_malha("solta", me, None, None)
            o.rotation_mode = "QUATERNION"
            s.o.append((o, Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), rnd.uniform(3, 8) * rnd.choice((-1, 1)), rnd.uniform(0, 6)))

    def poe(s, i, loc, t, esc=1.0):
        o, e, w, a = s.o[i % len(s.o)]
        o.hide_render = esc < .02
        o.location, o.rotation_quaternion, o.scale = loc, Quaternion(e, a + w * t), (esc,) * 3


class Brisa:
    """Fios de ar que saem dos furos: fitas que desaparecem nas duas pontas."""

    def __init__(s, M, n=36, k=26, m="brisa"):
        s.n, s.k = n, k
        V = np.zeros((n * k * 2, 3))
        F = [(i * k * 2 + 2 * j, i * k * 2 + 2 * j + 1, i * k * 2 + 2 * j + 3, i * k * 2 + 2 * j + 2) for i in range(n) for j in range(k - 1)]
        s.o = obj("agua_brisa", [tuple(v) for v in V + np.arange(len(V))[:, None] * 1e-4], F, M[m], 180)
        s.a = s.o.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
        s.o.visible_shadow = False

    def poe(s, X, A, larg, cam):
        """X (n,k,3) linhas; A (n,k) força 0..1."""
        s.o.hide_render = False
        T = np.gradient(X, axis=1)
        d = X - np.array(cam)
        e = np.cross(T, d)
        e /= np.maximum(np.linalg.norm(e, axis=2), 1e-9)[..., None]
        V = np.stack([X - e * larg / 2, X + e * larg / 2], 2).reshape(-1, 3)
        s.o.data.vertices.foreach_set("co", V.astype("f4").ravel())
        C = np.repeat(A.reshape(-1), 2)
        s.a.data.foreach_set("color", np.c_[C, C, C, np.ones_like(C)].astype("f4").ravel())
        s.o.data.update()


class Buque:
    """Flores que brotam da boca do tênis."""

    def __init__(s, M, n=7, sem=1):
        rnd = random.Random(sem)
        cs = ["p_rosa", "p_branca", "p_lilas", "p_coral"]
        s.f = []
        fl = [malha_flor(M, c, 8 if i != 3 else 6, .27) for i, c in enumerate(cs)]
        fo = malha_petala(M["folhinha"], .42, .10, .5, .4)
        for k in range(n):
            a = TAU * k / max(1, n - 1) + rnd.uniform(-.25, .25)
            r = 0 if k == n - 1 else rnd.uniform(.34, .50)
            topo = Vector((r * math.cos(a), r * math.sin(a), rnd.uniform(.50, .68) + (.14 if r == 0 else 0)))
            pts = K.bez((topo.x * .16, topo.y * .16, -.35), (topo.x * .25, topo.y * .25, .25), topo, 14)
            c = K.tubo("caule", pts, .020, M["caule"], None)
            f = K.poe_malha("flor", fl[(k + sem) % 4], None, None)
            h = K.poe_malha("folh", fo, None, None) if k % 2 else None
            for o in (c, f, h):
                if o:
                    o.rotation_mode = "QUATERNION"
            s.f.append(dict(c=c, f=f, h=h, pts=pts, d=.07 * ((k * 3) % n), q=Vector((topo.x * .9, topo.y * .9 - .55, .75)).to_track_quat("Z", "Y"), a=a))

    def poe(s, base, t, esc=1.0, bal=0.0):
        for x in s.f:
            u = B.mola(max(0, t - x["d"]) * 1.35, 4.6, 1.15) if t > x["d"] else 0
            for o in (x["c"], x["f"], x["h"]):
                if o:
                    o.hide_render = u < .02
            q = qy(bal * math.sin(t * 3 + x["a"])) @ qx(bal * math.cos(t * 2.6 + x["a"]))
            k = esc * max(.02, u)
            x["c"].location, x["c"].rotation_quaternion, x["c"].scale = base, q, (esc * min(1, .4 + u), esc * min(1, .4 + u), k)
            p = Vector(x["pts"][-1])
            p = Vector((p.x * esc * min(1, .4 + u), p.y * esc * min(1, .4 + u), p.z * k))
            ab = clamp((t - x["d"] - .10) / .3)
            x["f"].location, x["f"].rotation_quaternion = Vector(base) + q @ p, q @ x["q"]
            x["f"].scale = (max(.02, esc * B.mola(ab * .9, 5, 1.2) if ab > 0 else .02),) * 3
            if x["h"]:
                p = Vector(x["pts"][9])
                x["h"].location = Vector(base) + q @ Vector((p.x * esc, p.y * esc, p.z * k))
                x["h"].rotation_quaternion = q @ qz(x["a"]) @ qy(-.5)
                x["h"].scale = (max(.02, esc * min(1, u)),) * 3

    def pecas(s):
        return [o for x in s.f for o in (x["c"], x["f"], x["h"]) if o]


# ---------------------------------------------------------------- móveis
SX, SY, Z0, ZM, ZT = 1.66, .86, .42, 2.02, 3.92      # sapateira: meia largura, meia fundura, pisos e teto


def bisel(o, w=.02, n=3):
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = w, n
    return o


def sapateira(M):
    e = .10
    cx = lambda *t: bisel(H.caixas("sapateira", [t], M["madeira"], None))
    z0, z1 = Z0 - e, ZT + e
    l = [cx(-SX - e / 2, 0, (z0 + z1) / 2, e, 2 * SY, z1 - z0), cx(SX + e / 2, 0, (z0 + z1) / 2, e, 2 * SY, z1 - z0),
         cx(0, 0, Z0 - e / 2, 2 * SX, 2 * SY, e), cx(0, .01, ZM - e / 2, 2 * SX, 2 * SY - .02, e), cx(0, 0, ZT + e / 2, 2 * SX, 2 * SY, e),
         cx(0, SY - .03, (z0 + z1) / 2, 2 * SX, .06, z1 - z0 - .02)]
    for x in (-1.5, 1.5):
        for y in (-.62, .62):
            p = H.loft("pes", [P.c_(.045, 0), P.c_(.08, z0 + .01)], M["metal"], None)
            p.location = (x, y, 0)
            l.append(p)
    return l


def vaso(M):
    """Privada de caixa acoplada vista de frente/lado: devolve (raiz, peças)."""
    r = vazio("vaso")
    q = lambda w, d, ra, z: (w, d, ra, z)
    o = H.loft("caixa", [q(1.50, .66, .14, 1.52), q(1.60, .74, .16, 1.58), q(1.72, .80, .17, 2.3), q(1.78, .84, .18, 2.95), q(1.74, .80, .16, 2.97)], M["louca"], r, liso=50)
    o.location.y = .62
    o = H.loft("tampacx", [q(1.80, .86, .18, 2.96), q(1.90, .96, .21, 2.99), q(1.92, .98, .22, 3.06), q(1.90, .96, .21, 3.13), q(1.78, .84, .16, 3.17)], M["louca"], r, liso=50)
    o.location.y = .62
    o = H.loft("botao", [P.c_(.14, 3.16), P.c_(.14, 3.20), P.c_(.12, 3.215)], M["cromo"], r, liso=40)
    o.location.y = .62
    # bacia: anéis ovais
    def oval(nome, L, m, n=72):
        V, F = [], []
        for cy, a, b, z in L:
            for j in range(n):
                t = TAU * j / n
                s = math.sin(t)
                V.append((a * math.cos(t), cy + b * (s if s < 0 else s * .80), z))
        F = grade(V, len(L), n, fv=True) + [tuple(reversed(range(n))), tuple(range((len(L) - 1) * n, len(L) * n))]
        k = obj(nome, V, F, m, 50)
        k.parent = r
        return k
    oval("bacia", [(.05, .50, .70, 0), (.05, .52, .72, .04), (.05, .46, .62, .25), (-.02, .50, .66, .6), (-.12, .68, .86, 1.0), (-.18, .78, .98, 1.3), (-.18, .80, 1.0, 1.42), (-.18, .78, .98, 1.47)], M["louca"])
    oval("assento", [(-.16, .78, .97, 1.475), (-.16, .815, 1.01, 1.49), (-.16, .815, 1.01, 1.545), (-.16, .79, .98, 1.56)], M["louca"])
    oval("tampav", [(-.15, .79, .98, 1.565), (-.15, .82, 1.01, 1.58), (-.15, .82, 1.01, 1.62), (-.15, .74, .92, 1.665), (-.15, .5, .64, 1.69), (-.15, .1, .12, 1.70)], M["louca"])
    return r, [o for o in r.children_recursive if o.type == "MESH"]


def dobrada(M, cor, w=1.3, d=1.66, n=3, h=.13, sem=0, gola=False):
    """Peça de tricô ou camisa dobrada: camadas moles, com dobra na frente."""
    it, rnd = P.Item("dobrada"), random.Random(sem)
    for k in range(n):
        f = [rnd.uniform(0, 6) for _ in range(4)]
        L = []
        for i in range(15):
            a = math.pi * i / 14
            ins = .075 * (1 - math.sin(a) ** .55)
            L.append((w - 2 * ins - .05 * k, d - 2 * ins - .05 * k, .17 - .03 * k, h * .92 * k + h / 2 - h / 2 * math.cos(a)))
        q = []
        for a, b, c_, z in L:
            q.append((a, b, c_, z))
        for s in (.8, .55, .28, .05):
            a, b, c_, z = L[-1]
            q.append((a * s, b * s, c_ * s, z + .035 * (1 - s)))
        o = H.loft("dobra", q, M["t_" + cor], it.r, liso=180)
        for v in o.data.vertices:
            x, y, z = v.co
            v.co.z += .020 * math.sin(x * 4.2 + f[0]) * math.sin(y * 3.4 + f[1]) + .010 * math.sin(x * 9 + y * 5 + f[2])
            v.co.x += .022 * math.sin(y * 5 + f[2] + k)
            v.co.y += .022 * math.sin(x * 4 + f[3]) + (rnd.uniform(-.0, .0))
    topo = h * .92 * (n - 1) + h + .03
    if gola:
        for l in (-1, 1):
            V = [(0, -.62, 0), (l * .34, -.50, .0), (l * .30, -.18, .0), (l * .03, -.34, .0)]
            o = obj("gola", [(x, y, topo + .02 + .03 * (i == 1)) for i, (x, y, z) in enumerate(V)], [(0, 1, 2, 3) if l > 0 else (3, 2, 1, 0)], M["t_" + cor], 0)
            m = o.modifiers.new("s", "SOLIDIFY")
            m.thickness = .035
            bisel(o, .012)
            o.parent = it.r
        for i in range(3):
            o = H.loft("botaoz", [P.c_(.035, topo), P.c_(.04, topo + .012), P.c_(.03, topo + .02)], M["sola"], it.r)
            o.location = (0, -.20 + .28 * i, .01)
    return it, topo


class Moscas:
    def __init__(s, M, n=4):
        s.m = []
        for i in range(n):
            r = vazio("mosca")
            V, F = E.torno([(.05 * math.sin(math.pi * k / 10) + 1e-4, -.085 * math.cos(math.pi * k / 10)) for k in range(11)], 16, "y")
            c = E.junta("mosca_c", [(V, F)], M["fosco"], r, 180)
            a = []
            for l in (-1, 1):
                V = [(l * (.02 + .17 * (1 - math.cos(q)) / 2), .04 * math.sin(q) + .06 * (1 - math.cos(q)) / 2, 0) for q in np.linspace(0, TAU, 18, endpoint=False)]
                o = obj("asa", V, [tuple(range(18))], M["asa"], 0)
                o.parent, o.rotation_mode, o.location = r, "QUATERNION", (0, 0, .035)
                a.append(o)
            s.m.append((r, c, a))

    def poe(s, i, loc, giro, t, esc=1.0):
        r, c, a = s.m[i]
        for o in (c, *a):
            o.hide_render = esc < .05
        r.location, r.rotation_quaternion, r.scale = loc, qz(giro), (esc,) * 3
        for o, l in zip(a, (-1, 1)):
            o.rotation_quaternion = qy(-l * (.25 + .75 * (.5 + .5 * math.sin(t * 95 + i))))
