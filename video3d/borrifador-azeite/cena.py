"""Borrifador de azeite 2 em 1 em 3D. Reusa ../alho/cena.py (que traz manga, cereja e potes)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

AQUI = Path(__file__).resolve().parent
_e = importlib.util.spec_from_file_location("alho3d", AQUI.parent / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K, G = H.B, H.K, H.G
clamp, suave, sai, mat, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 414
CORTES = [("A", 0.0), ("B", 3.0), ("C", 5.0), ("D", 6.5), ("E", 8.5), ("F", 10.0)]
ESC = .60                      # o frasco é modelado com raio 1 e reduzido
c_ = lambda r, z: (2 * r, 2 * r, r, z)
# vidro: (raio, z) por fora e por dentro
FORA = [(.72, 0), (.90, .02), (.975, .08), (1.0, .20), (1.0, .36), (.985, .60), (.915, 1.9), (.845, 3.20), (.80, 3.34), (.70, 3.44), (.68, 3.50), (.68, 3.86)]
DENTRO = [(.60, .13), (.80, .145), (.90, .22), (.93, .36), (.917, .60), (.85, 1.9), (.780, 3.18), (.735, 3.30), (.635, 3.41), (.62, 3.50), (.62, 3.86)]
QZ, QY = Vector((0, 0, 1)), Vector((0, 1, 0))
giro = lambda eixo, g: Quaternion(eixo, math.radians(g))


def raio(perfil, z):
    for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
        if z <= z1:
            return r0 + (r1 - r0) * clamp((z - z0) / max(1e-6, z1 - z0))
    return perfil[-1][0]


def materiais():
    M = B.materiais()
    for n, c in dict(verde=(.200, .325, .120), preto=(.012, .012, .014)).items():
        M["p_" + n] = mat("p_" + n, c, .42, Coat_Weight=.15, Coat_Roughness=.3)
    M["bico_verde"], M["bico_preto"] = mat("bv", (.42, .58, .26), .4), mat("bp", (.05, .05, .055), .4)
    M["escuro"] = mat("escuro", (.010, .016, .008), .6)
    M["vidro"] = mat("vidro", (.965, .985, .955), .015, True, Transmission_Weight=1.0, IOR=1.45)
    M["azeite"] = mat("azeite", (.86, .58, .02), .02, True, Transmission_Weight=.80, IOR=1.33, Emission_Color=(.75, .42, .01, 1), Emission_Strength=.07)
    M["fio"] = mat("fio", (.90, .54, .015), .03, True, Transmission_Weight=.60, IOR=1.35, Coat_Weight=1.0, Emission_Color=(.8, .45, .01, 1), Emission_Strength=.12)
    M["tubo"] = mat("tuboz", (.80, .74, .30), .3, Coat_Weight=.4)
    M["aco"] = mat("aco", (.68, .69, .71), .2, Metallic=1.0)
    M["rotulo"] = mat("rotulo", (.012, .012, .013), .45)
    M["letra"] = mat("letra", (.90, .89, .85), .5)
    M["louca"] = mat("louca", (.70, .68, .64), .16, Coat_Weight=.8, Coat_Roughness=.06)
    M["gota"] = mat("gotan", (1, .86, .48), .12, Coat_Weight=1.0, Alpha=.42, Emission_Color=(1, .82, .46, 1), Emission_Strength=.5)
    # fumaça: plaquinhas viradas pra câmera; cor do vértice = (u, v, força, semente)
    m = bpy.data.materials.new("fumo")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = lambda t: nt.nodes.new("ShaderNode" + t)
    at, sp, out, tr, em, mx = N("Attribute"), N("SeparateColor"), N("OutputMaterial"), N("BsdfTransparent"), N("Emission"), N("MixShader")
    at.attribute_name = "fu"

    def conta(op, a, b=None, c=None):
        n = N("Math")
        n.operation = op
        for i, x in enumerate((a, b, c)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                nt.links.new(x, n.inputs[i])
        return n.outputs[0]
    nt.links.new(at.outputs["Color"], sp.inputs[0])
    u, v = conta("SUBTRACT", sp.outputs[0], .5), conta("SUBTRACT", sp.outputs[1], .5)
    d = conta("SQRT", conta("ADD", conta("MULTIPLY", u, u), conta("MULTIPLY", v, v)))
    q = conta("MAXIMUM", conta("SUBTRACT", 1.0, conta("MULTIPLY", d, 2.0)), 0.0)
    no, cb = N("TexNoise"), N("CombineXYZ")
    for i, x in enumerate((sp.outputs[0], sp.outputs[1], conta("MULTIPLY", at.outputs["Alpha"], 40.0))):
        nt.links.new(x, cb.inputs[i])
    nt.links.new(cb.outputs[0], no.inputs["Vector"])
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 3.0, 4
    ru = conta("MAXIMUM", conta("SUBTRACT", conta("MULTIPLY", no.outputs[0], 2.6), .55), 0.0)
    a = conta("MINIMUM", conta("MULTIPLY", conta("MULTIPLY", conta("POWER", q, 1.6), sp.outputs[2]), ru), .9)
    em.inputs[0].default_value, em.inputs[1].default_value = (1, .87, .60, 1), .80
    nt.links.new(a, mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    M["fumo"] = m
    return M


def varre(nome, pts, larg, alt, m, pai, r=.06):
    """Perfil arredondado (larg em y, alt na normal) ao longo de um caminho no plano xz."""
    V, F, n = [], [], 0
    P = [Vector((x, 0, z)) for x, z in pts]
    L = len(P)
    lista = [(0, .72)] + [(k, 1) for k in range(L)] + [(L - 1, .72)]
    for j, (k, q) in enumerate(lista):
        d = (P[min(k + 1, L - 1)] - P[max(k - 1, 0)]).normalized()
        nn = Vector((-d.z, 0, d.x))
        w, h = (larg[k] if isinstance(larg, (list, tuple)) else larg), (alt[k] if isinstance(alt, (list, tuple)) else alt)
        fora = d * (-.035 if j == 0 else .035 if j == len(lista) - 1 else 0)
        c = B.rr(w * q, h * q, r * q, 6)
        n = len(c)
        V += [tuple(P[k] + fora + Vector((0, a, 0)) + nn * b) for a, b in c]
    M_ = len(lista)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(M_ - 1) for j in range(n)]
    F += [tuple(reversed(range(n))), tuple(range((M_ - 1) * n, M_ * n))]
    o = obj(nome, V, F, m, 50)
    arruma(o)
    o.parent = pai
    return o


def arruma(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()


def corta(o, c, op):
    md = o.modifiers.new("b", "BOOLEAN")
    md.operation, md.solver, md.object = op, "EXACT", c
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear()
    o.data = me
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(32))


CABECA = [(.845, 3.40), (.87, 3.42), (.87, 3.80), (.855, 3.82), (.855, 3.84), (.87, 3.86), (.87, 4.22), (.855, 4.50), (.825, 4.72), (.79, 4.87), (.745, 4.96), (.66, 5.01), (.40, 5.035), (.03, 5.045)]


def topo_z(x):
    return 5.035 - .17 * x


def cabeca_solida(nome, m, q=1.0, base=0.0):
    o = H.loft(nome, [c_(r * q, z - base) for r, z in CABECA], m, None, liso=32)
    for v in o.data.vertices:
        w = clamp((v.co.z + base - 4.2) / .75)
        v.co.z -= .17 * v.co.x * w * w * (3 - 2 * w)
    arruma(o)
    return o


def cunha(nome, folga):
    """Região da tampinha: frente do topo."""
    p, V, n = [], [], 0
    f = folga
    p = [(-1.4, -.50 + f), (-.30, -.50 + f), (-.18, -.44 + f), (-.12 - f, -.30), (-.12 - f, .30), (-.18, .44 - f), (-.30, .50 - f), (-1.4, .50 - f)]
    n = len(p)
    for z in (4.56 + f, 5.8):
        V += [(x, y, z - (.10 * (x + .85) if z < 5 else 0)) for x, y in p]
    F = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)]
    o = obj(nome, V, F, None, 0)
    arruma(o)
    return o


class Frasco:
    """Base em z=0, bico pra -x, alça pra +x, rótulo pra -y."""

    def __init__(s, M, cor="verde"):
        p, bi = M["p_" + cor], M["bico_" + cor]
        s.r = vazio("frasco")
        s.cab = vazio("cab", s.r)
        g = H.loft("vidro", [c_(r, z) for r, z in FORA] + [c_(r, z) for r, z in reversed(DENTRO)], M["vidro"], s.r, liso=60)
        g.data.shade_smooth()
        s.vidro = [g]
        for z in (3.58, 3.70):
            s.vidro.append(K.tubo("rosca", [(.685 * math.cos(math.tau * k / 64), .685 * math.sin(math.tau * k / 64), z) for k in range(65)], .022, M["vidro"], s.r))
        # rótulo
        s.rot = []
        ex = lambda z: raio(FORA, z)

        def faixa(z0, z1, a0, a1, d, m, nz=10, na=40):
            V = []
            for j in range(nz + 1):
                z = z0 + (z1 - z0) * j / nz
                for i in range(na + 1):
                    a = math.radians(-90 + a0 + (a1 - a0) * i / na)
                    V.append(((ex(z) + d) * math.cos(a), (ex(z) + d) * math.sin(a), z))
            F = [(j * (na + 1) + i, j * (na + 1) + i + 1, (j + 1) * (na + 1) + i + 1, (j + 1) * (na + 1) + i) for j in range(nz) for i in range(na)]
            o = obj("rotulo", V, F, m, 180)
            o.parent = s.r
            s.rot.append(o)
        z0, z1 = 1.00, 2.62
        faixa(z0, z1, -47, 47, .006, M["rotulo"])
        for z in (z0 + .12, z1 - .12):
            faixa(z - .009, z + .009, -40, 40, .010, M["letra"], 1)
            for a in (-40, 40):
                faixa(z - .03, z + .03, a - 1.9, a + 1.9, .010, M["letra"], 1, 4)
        faixa(1.52, 1.535, -12, 12, .010, M["letra"], 1)
        for tx, tam, z in (("Azeite", .40, 1.88), ("extra virgem", .145, 1.65), ("470 ml", .12, 1.30), ("cozinha", .12, 2.30)):
            cu = bpy.data.curves.new("txt", "FONT")
            cu.body, cu.size, cu.align_x = tx, tam, "CENTER"
            cu.font = bpy.data.fonts.load(str(AQUI.parents[1] / "fontes" / "Poppins-Bold.ttf"), check_existing=True)
            o = bpy.data.objects.new("txt", cu)
            bpy.context.collection.objects.link(o)
            bpy.context.view_layer.update()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            bpy.data.objects.remove(o)
            for v in me.vertices:
                zz = z + v.co.y
                R = ex(zz) + .014
                a = -math.pi / 2 + v.co.x / R
                v.co = (R * math.cos(a), R * math.sin(a), zz)
            me.materials.clear()
            me.materials.append(M["letra"])
            o = poe_malha("txt", me, None, s.r)
            s.rot.append(o)
        # cabeça com tampinha recortada
        corpo, tp = cabeca_solida("cabeca", p), cabeca_solida("tampinha", p)
        oco, c1, c2 = cabeca_solida("oco", p, .93, 0), cunha("c1", 0), cunha("c2", .016)
        for v in oco.data.vertices:
            v.co.z -= .06
        corta(corpo, c1, "DIFFERENCE")
        corta(tp, c2, "INTERSECT")
        corta(tp, oco, "DIFFERENCE")
        for o in (oco, c1, c2):
            bpy.data.objects.remove(o)
        corpo.parent = s.cab
        hx, hz = -.13, topo_z(-.13) - .01
        s.fl = vazio("dobra", s.cab)
        s.fl.location = (hx, 0, hz)
        for v in tp.data.vertices:
            v.co -= Vector((hx, 0, hz))
        tp.parent = s.fl
        # bico de despejar (aço) dentro da cavidade
        s.esp = vazio("esp", s.cab)
        s.esp.location, s.esp.rotation_quaternion = (-.42, 0, 4.50), giro(QY, -28)
        s.dentro = [H.loft("aro", [c_(.17, 0), c_(.17, .33), c_(.19, .345), c_(.19, .37), c_(.145, .37), c_(.14, .34), c_(.14, 0)], M["aco"], s.esp, fecha=True, liso=50),
                    H.loft("furo", [c_(.142, .10), c_(.142, .14)], M["escuro"], s.esp),
                    H.caixas("fundo_", [(-.42, 0, 4.545, .74, .90, .02)], M["escuro"], s.cab)]
        # botão de correr
        s.bot = vazio("bot", s.cab)
        s.bot.rotation_quaternion = giro(QY, 9.6)
        b = H.caixas("botao", [(0, 0, 0, .24, .30, .06), (-.05, 0, .035, .03, .24, .03), (.03, 0, .035, .03, .24, .03)], p, s.bot)
        b.modifiers.new("b", "BEVEL").width = .012
        H.caixas("trilho", [(.26, 0, topo_z(.26) - .006, .44, .36, .012)], M["escuro"], s.cab).rotation_euler = (0, 0, 0)
        tr = s.cab.children[-1]
        tr.location = (.26, 0, topo_z(.26))
        for v in tr.data.vertices:
            v.co -= Vector((.26, 0, topo_z(.26)))
        tr.rotation_mode, tr.rotation_quaternion = "QUATERNION", giro(QY, 9.6)
        # bico da névoa na frente
        bc = H.loft("bico", [c_(.155, 0), c_(.155, .06), c_(.14, .09), c_(.07, .095), c_(.055, .075)], bi, s.cab, liso=40)
        bc.rotation_mode, bc.location, bc.rotation_quaternion = "QUATERNION", (-.835, 0, 4.20), giro(QY, -90)
        bf = H.loft("bicofuro", [c_(.05, .070), c_(.05, .085)], M["escuro"], s.cab)
        bf.rotation_mode, bf.location, bf.rotation_quaternion = "QUATERNION", (-.835, 0, 4.20), giro(QY, -90)
        # alavanca
        s.al = vazio("alav", s.cab)
        s.al.location = (.52, 0, 4.72)
        pt = [(0, 0), (.18, .03), (.34, .07), (.50, .13), (.64, .19), (.76, .235), (.84, .25)]
        varre("alavanca", pt, [.34, .34, .33, .33, .36, .38, .34], [.13, .13, .11, .10, .10, .09, .07], p, s.al, .045)
        # alça
        P = [(.60, 4.12), (1.0, 4.14), (1.30, 4.14)] + [(1.30 + .30 * math.sin(a), 3.84 + .30 * math.cos(a)) for a in [math.pi / 2 * k / 10 for k in range(1, 11)]] + [(1.60, 3.3), (1.595, 2.6), (1.59, 1.72)]
        varre("alca", P, .40, .24, p, s.cab, .10)
        s.tubo = [K.tubo("pesc", K.bez((.02, 0, 3.9), (.05, .02, 1.6), (.42, .10, .30), 18), .062, M["tubo"], s.cab),
                  H.loft("bomba", [c_(.13, 2.95), c_(.15, 3.0), c_(.15, 3.38), c_(.20, 3.42), c_(.20, 3.6)], M["tubo"], s.cab)]
        f = H.loft("filtro", [c_(.05, 0), c_(.095, .03), c_(.095, .22), c_(.05, .26)], M["tubo"], s.cab, liso=40)
        f.location = (.42, .10, .17)
        s.tubo.append(f)
        s.pecas = [o for o in s.r.children_recursive if o.type == "MESH"]
        s.da_cab = [o for o in s.cab.children_recursive if o.type == "MESH"]
        # azeite: sólido de dentro, cortado por um plano deitado a cada quadro
        s.oleo = bpy.data.objects.new("agua_oleo", bpy.data.meshes.new("agua_oleo"))
        bpy.context.collection.objects.link(s.oleo)
        s.oleo.data.materials.append(M["azeite"])
        n, V = 72, []
        pf = [(.0, .142)] + [(r - .012, z + .012) for r, z in DENTRO[:-1]]
        s.pf = pf
        for r, z in pf[1:]:
            V += [(r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), z) for i in range(n)]
        L = len(pf) - 1
        F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(L - 1) for i in range(n)]
        F += [tuple(reversed(range(n))), tuple(range((L - 1) * n, L * n))]
        s.geo = (np.array(V), F)
        rnd = np.random.default_rng(1)
        z = rnd.uniform(.15, 3.5, 6000)
        rm = np.array([raio(pf, q) for q in z])
        a, k = rnd.uniform(0, math.tau, 6000), rnd.uniform(0, 1, 6000)
        x, y = .93 * np.sqrt(k) * np.cos(a), .93 * np.sqrt(k) * np.sin(a)
        d = np.hypot(x, y) < rm
        s.am = np.c_[x, y, z][d]
        s.abre(0), s.aperta(0)
        s.W = Matrix()

    def esconde(s):
        for o in [*s.pecas, s.oleo]:
            o.hide_render = True

    def poe(s, loc, q=None, esc=1.0, am=1.0, pivo=(0, 0, 0)):
        """loc = onde fica o ponto pivo (coordenadas do frasco)."""
        q = q or Quaternion()
        e = Vector((1 / math.sqrt(am), 1 / math.sqrt(am), am)) * ESC * esc
        pv = Vector([a * b for a, b in zip(pivo, e)])
        l = Vector(loc) - q @ pv
        s.r.location, s.r.rotation_quaternion, s.r.scale = l, q, e
        s.W = Matrix.LocRotScale(l, q, e)
        for o in s.pecas:
            o.hide_render = False
        for o in s.dentro:
            o.hide_render = s.ab < 1
        s.cab.location, s.cab.rotation_quaternion = (0, 0, 0), Quaternion()

    def abre(s, g):
        s.ab = g
        s.fl.rotation_quaternion = giro(QY, g)
        x = .33 - .14 * clamp(g / 25)
        s.bot.location = (x, 0, topo_z(x) + .02)

    def aperta(s, k):
        s.al.rotation_quaternion = giro(QY, 26 * k)

    def enche(s, frac, incl=(0, 0)):
        """Azeite com a superfície deitada no mundo; incl = balanço."""
        nr = Vector((incl[0], incl[1], 1)).normalized()
        A = np.array(s.W)
        P = s.am @ A[:3, :3].T + A[:3, 3]
        h = float(np.quantile(P @ np.array(nr), clamp(frac, .01, .999)))
        bm = bmesh.new()
        V = s.geo[0] @ A[:3, :3].T + A[:3, 3]
        vs = [bm.verts.new(v) for v in V]
        for f in s.geo[1]:
            bm.faces.new([vs[i] for i in f])
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=nr * h, plane_no=nr, clear_outer=True)
        ar = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if ar:
            bmesh.ops.contextual_create(bm, geom=ar)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = s.oleo.data
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(40))
        s.oleo.hide_render = False
        return h

    def enchendo(s, nivel, t, forca):
        """Azeite em pé até o nível (z do frasco), com ondas do fio caindo no meio."""
        n, na, V, F = 72, 16, [], []
        R = raio(s.pf[1:], nivel)
        for i in range(1, na + 1):
            r = R * i / na
            z = nivel + forca * .055 * math.sin(r * 15 - t * 26) * math.exp(-r * 1.6) + (.10 * forca * math.exp(-(r / .13) ** 2))
            V += [(r * math.cos(math.tau * k / n), r * math.sin(math.tau * k / n), z + forca * .012 * math.sin(3 * math.tau * k / n + t * 15) * r) for k in range(n)]
        c = len(V)
        V.append((0, 0, nivel + .10 * forca))
        F = [(i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n) for i in range(na - 1) for k in range(n)] + [(c, k, (k + 1) % n) for k in range(n)]
        ant = (na - 1) * n
        for r, z in reversed([p for p in s.pf[1:] if p[1] < nivel - .02]):
            b = len(V)
            V += [(r * math.cos(math.tau * k / n), r * math.sin(math.tau * k / n), z) for k in range(n)]
            F += [(ant + k, b + k, b + (k + 1) % n, ant + (k + 1) % n) for k in range(n)]
            ant = b
        F.append(tuple(reversed(range(ant, ant + n))))
        me = s.oleo.data
        me.clear_geometry()
        me.from_pydata([tuple(s.W @ Vector(v)) for v in V], [], F)
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(50))
        s.oleo.hide_render = False


BICO, SAIDA = Vector((-.94, 0, 4.20)), Vector((-.62, 0, 4.86))


class Nevoa:
    """Gotinhas esticadas pela velocidade (uma malha só) + fumaça em plaquinhas."""

    def __init__(s, M, nome, sem, n=15000, nf=84):
        r = np.random.default_rng(sem)
        s.n, s.nf = n, nf
        s.u, s.th, s.ph = r.random(n), r.random(n) ** .62, r.uniform(0, math.tau, n)
        s.v, s.k, s.vt, s.ra, s.vi = r.uniform(.55, 1.12, n), r.uniform(1.6, 3.4, n), r.uniform(.35, 1.5, n), .5 + .9 * r.random(n) ** 3, r.uniform(.6, 1.0, n)
        s.fu, s.fth, s.fph, s.fv, s.fs, s.fsem = r.random(nf), r.random(nf) ** .7, r.uniform(0, math.tau, nf), r.uniform(.5, 1.0, nf), r.uniform(.7, 1.3, nf), r.random(nf)
        s.g, s.f = (bpy.data.objects.new(x + nome, bpy.data.meshes.new(x + nome)) for x in ("agua_g", "agua_f"))
        for o, m in ((s.g, "gota"), (s.f, "fumo")):
            bpy.context.collection.objects.link(o)
            o.data.materials.append(M[m])
            o.visible_shadow = False

    def esconde(s):
        s.g.hide_render = s.f.hide_render = True

    @staticmethod
    def malha(o, V, faces, lado, cor=None):
        me = o.data
        me.clear_geometry()
        nv, nf = len(V), len(faces)
        if not nv:
            o.hide_render = True
            return
        me.vertices.add(nv)
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(nf * lado)
        me.loops.foreach_set("vertex_index", faces.astype(np.int32).ravel())
        me.polygons.add(nf)
        me.polygons.foreach_set("loop_start", np.arange(0, nf * lado, lado, dtype=np.int32))
        me.update(calc_edges=True)
        if cor is not None:
            at = me.color_attributes.new("fu", "FLOAT_COLOR", "POINT")
            at.data.foreach_set("color", cor.astype(np.float32).ravel())
        else:
            me.shade_smooth()
        o.hide_render = False

    def poe(s, t, jatos, cam, abert=20, forca=7.0, vida=1.1, tam=.011, fumo=.5, grav=1.0, fesc=1.0):
        """jatos = [(início, duração, bico(t) -> (origem, direção))]."""
        Vg, Vf, Cf = [], [], []
        qc = cam.rotation_quaternion
        cx, cy = np.array(qc @ Vector((1, 0, 0))), np.array(qc @ Vector((0, 1, 0)))
        for j, (t0, dur, bico) in enumerate(jatos):
            if t < t0:
                continue

            def anda(u, th, ph, v, k, vt):
                nasc = t0 + u * dur
                a = t - nasc
                ks = np.linspace(0, 1, 9)
                pd = [bico(t0 + q * dur) for q in ks]
                O = np.stack([np.interp(u, ks, [p[0][i] for p in pd]) for i in range(3)], 1)
                D = np.stack([np.interp(u, ks, [p[1][i] for p in pd]) for i in range(3)], 1)
                D /= np.linalg.norm(D, axis=1)[:, None]
                e1 = np.cross(D, (0, 1.0, .01))
                e1 /= np.linalg.norm(e1, axis=1)[:, None]
                e2 = np.cross(D, e1)
                an = np.radians(abert) * th
                d = D * np.cos(an)[:, None] + (e1 * np.cos(ph)[:, None] + e2 * np.sin(ph)[:, None]) * np.sin(an)[:, None]
                ex = np.exp(-k * np.maximum(a, 0))
                q = (1 - ex) / k
                P = O + d * (forca * v * q)[:, None]
                P[:, 2] -= grav * vt * (np.maximum(a, 0) - q)
                W = d * (forca * v * ex)[:, None]
                W[:, 2] -= grav * vt * (1 - ex)
                return a, P, W
            a, P, W = anda((s.u + .37 * j) % 1, s.th, s.ph + j, s.v, s.k, s.vt)
            vi = vida * s.vi
            ok = (a > 0) & (a < vi) & (P[:, 2] > .02)
            a, P, W, R = a[ok], P[ok], W[ok], s.ra[ok] * tam * np.clip(a[ok] / .03, .3, 1) * np.clip((vi[ok] - a[ok]) / .25, 0, 1)
            vel = np.linalg.norm(W, axis=1) + 1e-6
            d = W / vel[:, None]
            e1 = np.cross(d, (.3, 1.0, .1))
            e1 /= np.linalg.norm(e1, axis=1)[:, None]
            e2 = np.cross(d, e1)
            c = (R + vel * .0032)[:, None]
            R = R[:, None]
            Vg.append(np.stack([P + d * c, P - d * c, P + e1 * R, P + e2 * R, P - e1 * R, P - e2 * R], 1).reshape(-1, 3))
            nf = s.nf
            a, P, _ = anda((s.fu + .21 * j) % 1, s.fth * .72, s.fph + j, s.fv, np.full(nf, 2.6), np.full(nf, .45))
            vf = vida * 1.05
            ok = (a > 0) & (a < vf)
            a, P = a[ok], P[ok]
            T = (.05 + 1.15 * (1 - np.exp(-a * 2.4))) * s.fs[ok] * fesc
            al = fumo * np.clip(a / .04, 0, 1) * (1 - a / vf) ** 1.5 * (.30 + .9 * np.exp(-a * 3.2))
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                Vf.append((len(Vf), P + cx * (sx * T / 2)[:, None] + cy * (sy * T / 2)[:, None]))
                Cf.append(np.c_[np.full(len(a), (sx + 1) / 2), np.full(len(a), (sy + 1) / 2), al, s.fsem[ok]])
        if not Vg:
            return s.esconde()
        Vg = np.concatenate(Vg)
        b = np.arange(len(Vg) // 6)[:, None, None] * 6
        s.malha(s.g, Vg, (b + np.array([(0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 2), (1, 3, 2), (1, 4, 3), (1, 5, 4), (1, 2, 5)])).reshape(-1, 3), 3)
        V, C = [], []
        for q in range(0, len(Vf), 4):
            V.append(np.stack([Vf[q + i][1] for i in range(4)], 1).reshape(-1, 3))
            C.append(np.stack(Cf[q:q + 4], 1).reshape(-1, 4))
        V, C = np.concatenate(V), np.concatenate(C)
        s.malha(s.f, V, np.arange(len(V)).reshape(-1, 4), 4, C)


class Fio:
    """Fio de azeite: tubo pelos pontos, com ondinhas correndo."""

    def __init__(s, M, nome):
        s.o = bpy.data.objects.new("agua_" + nome, bpy.data.meshes.new("agua_" + nome))
        bpy.context.collection.objects.link(s.o)
        s.o.data.materials.append(M["fio"])

    def poe(s, pts, rs, t):
        n, V = 20, []
        P = [Vector(p) for p in pts]
        L = len(P)
        for k, (p, r) in enumerate(zip(P, rs)):
            d = (P[min(k + 1, L - 1)] - P[max(k - 1, 0)]).normalized()
            e1 = Vector((0, 1, 0))
            e2 = d.cross(e1).normalized()
            for i in range(n):
                a = math.tau * i / n
                q = r * (1 + .07 * math.sin(k * .55 - t * 34) + .05 * math.sin(2 * a + k * .3 - t * 20))
                V.append(tuple(p + e1 * (q * math.cos(a)) + e2 * (q * math.sin(a))))
        F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(L - 1) for i in range(n)]
        F += [tuple(reversed(range(n))), tuple(range((L - 1) * n, L * n))]
        me = s.o.data
        me.clear_geometry()
        me.from_pydata(V, [], F)
        me.shade_smooth()
        s.o.hide_render = False

    def poca(s, c, R, alt, sem, t):
        """Poça com borda irregular e gordinha."""
        n, na, V = 96, 14, []
        for j in range(1, na + 1):
            u = j / na
            for i in range(n):
                a = math.tau * i / n
                q = R * (1 + .10 * math.sin(2 * a + sem) + .06 * math.sin(3 * a + 2 * sem) + .03 * math.sin(5 * a + t))
                on = .010 * math.sin(u * 16 - t * 22) * math.exp(-u * 3)
                V.append((c[0] + q * u * math.cos(a), c[1] + q * u * math.sin(a), c[2] + alt * (1 - u ** 6) ** .5 + on))
        k = len(V)
        V.append((c[0], c[1], c[2] + alt))
        F = [((j) * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(na - 1) for i in range(n)] + [(k, i, (i + 1) % n) for i in range(n)]
        me = s.o.data
        me.clear_geometry()
        me.from_pydata(V, [], F)
        me.shade_smooth()
        s.o.hide_render = False


def voa(p, v, t, g=17.0, piso=.07):
    p, v, ar = Vector(p), Vector(v), 0
    for k in range(4):
        tc = (v.z + math.sqrt(max(0, v.z ** 2 + 2 * g * max(0, p.z - piso)))) / g
        if t < tc:
            return Vector((p.x + v.x * t, p.y + v.y * t, max(piso, p.z + v.z * t - g / 2 * t * t))), ar + t
        p = Vector((p.x + v.x * tc, p.y + v.y * tc, piso))
        v = Vector((v.x * .5, v.y * .5, abs(v.z - g * tc) * (.40 if k == 0 else .25)))
        t -= tc
        ar += tc
    return p, ar


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.036, .008, .085, 1)
    nt["Roughness"].default_value = .42
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.90, .84, 1, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.72, .36, 1), 330
    l["contra"].color, l["lado"].color = (1, .90, .70), (1, .95, .90)
    l["chave"].energy = 560


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.v, s.p = Frasco(M), Frasco(M, "preto")
        s.n1, s.n2 = Nevoa(M, "1", 3), Nevoa(M, "2", 8)
        s.fio, s.poca = Fio(M, "fio"), Fio(M, "poca")
        com = B.Comida(M)
        rnd = random.Random(6)
        s.tig = H.loft("tigela", [c_(.42, 0), c_(.46, .03), c_(.62, .10), c_(.90, .36), c_(1.05, .72), c_(1.045, .745), c_(1.02, .735), c_(.86, .38), c_(.58, .15), c_(.40, .12)], M["louca"], None, liso=60)
        s.prato = H.loft("prato", [c_(.70, 0), c_(.78, .02), c_(1.18, .13), c_(1.19, .155), c_(1.16, .155), c_(.80, .055), c_(.70, .045)], M["louca"], None, liso=60)

        def tom(m):
            o = poe_malha("tom", m, None, None)
            o.rotation_mode = "QUATERNION"
            return o

        def comida(tipo):
            if tipo == "f":
                return [tom(rnd.choice(com.folhas))]
            o = tom(com.tv if tipo == "t" else com.av)
            r = [o]
            if tipo == "t" and rnd.random() < .7:
                c = tom(com.tc)
                c.parent = o
                r.append(c)
            return r
        # salada: folhas em roda, tomates por cima
        s.sal = []
        for i in range(40):
            u = i / 40
            r, a = .80 * math.sqrt(1 - u) * rnd.uniform(.75, 1), i * 2.4 + rnd.uniform(-.3, .3)
            s.sal.append(dict(o=comida("f"), p=Vector((r * math.cos(a), r * math.sin(a), .48 + .42 * u)), e=rnd.uniform(.62, .80),
                              q=Quaternion(QZ, a) @ Euler((rnd.uniform(-.4, .4), rnd.uniform(-.75, -.05), rnd.uniform(-.5, .5))).to_quaternion(), v=rnd.uniform(.4, 1), w=rnd.uniform(-1, 1)))
        for i in range(26):                          # coroa de folhas encostada na borda
            a = i * math.tau / 26 + rnd.uniform(-.1, .1)
            rr_ = .66 if i % 2 else .50
            s.sal.append(dict(o=comida("f"), p=Vector((rr_ * math.cos(a), rr_ * math.sin(a), .74 + .08 * (i % 2 == 0))), e=rnd.uniform(.58, .70),
                              q=Quaternion(QZ, a + rnd.uniform(-.5, .5)) @ Euler((rnd.uniform(-.3, .3), rnd.uniform(-.55, -.25), 0)).to_quaternion(), v=rnd.uniform(.3, .7), w=rnd.uniform(-1, 1)))
        for x in s.sal:                              # nenhuma folha fura a tigela
            co = np.array([v.co[:] for v in x["o"][0].data.vertices]) @ np.array(x["q"].to_matrix()).T
            for _ in range(30):
                P = co * x["e"] + np.array(x["p"])
                lim = np.interp(P[:, 2], [.12, .15, .38, .735, .80, 1.0], [.38, .54, .82, .97, 1.12, 1.5])
                if (np.hypot(P[:, 0], P[:, 1]) < lim - .02).all() and P[:, 2].min() > .16:
                    break
                x["e"] *= .965
                x["p"] = Vector((x["p"].x * .97, x["p"].y * .97, x["p"].z + .012))
        for i, (r, a, z) in enumerate(((.58, -112, .98), (.62, -28, .96), (.60, 60, 1.0), (.62, 170, .98), (.12, -50, 1.20), (.84, -72, .82))):
            a = math.radians(a)
            s.sal.append(dict(o=comida("a" if i % 3 == 1 else "t"), p=Vector((r * math.cos(a), r * math.sin(a), z)), e=rnd.uniform(.17, .20),
                              q=Euler((rnd.uniform(-.7, .7), rnd.uniform(-.7, .7), rnd.uniform(0, 6))).to_quaternion(), v=rnd.uniform(.7, 1.2), w=rnd.uniform(-2, 2)))
        # prato: tomates e folhas em volta da poça
        s.pra = []
        for i in range(9):
            a = math.radians(20 + 40 * i)
            s.pra.append(dict(o=comida("a" if i % 3 == 0 else "t"), p=Vector((.80 * math.cos(a), .80 * math.sin(a), .055 + .17)), e=.17, q=Euler((rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), rnd.uniform(0, 6))).to_quaternion()))
        for i in range(12):
            a = math.radians(5 + 30 * i)
            s.pra.append(dict(o=comida("f"), p=Vector((.84 * math.cos(a), .84 * math.sin(a), .15)), e=.52, q=Quaternion(QZ, a + rnd.uniform(-.5, .5)) @ Euler((rnd.uniform(-.2, .2), -.12, 0)).to_quaternion()))
        # chuva do final
        s.chu = []
        fim = []                                     # onde cada um para: ninguém em cima de ninguém
        for i in range(24):
            tp = "f" if i % 5 in (1, 3) else ("a" if i % 5 == 4 else "t")
            e = .55 if tp == "f" else rnd.uniform(.17, .21)
            for _ in range(400):
                x = rnd.uniform(-1.9, 1.9)
                y = rnd.uniform(1.2, 2.4) if i % 3 == 2 else rnd.uniform(-2.5, -1.3)
                v = (rnd.uniform(-.3, .3), rnd.uniform(-.2, .2), -2)
                q = voa((x, y, 6.6), v, 6, 15, e)[0]
                if y < 0 and .22 < abs(q.x) < 1.15 and q.y > -2.0:
                    continue
                if all(math.hypot(q.x - a.x, q.y - a.y) > (.66 if "f" in (tp, tb) else .46) for a, tb in fim):
                    break
            else:
                continue
            fim.append((q, tp))
            s.chu.append(dict(o=comida(tp), tp=tp, p=(x, y, 6.6), v=v, t=-.7 + 2.9 * i / 24, e=e,
                              q=Euler((rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), rnd.uniform(0, 6))).to_quaternion(), ax=Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), .2)).normalized(), w=rnd.uniform(-6, 6)))
        s.todos = [s.tig, s.prato, s.fio.o, s.poca.o] + [o for x in s.sal + s.pra + s.chu for o in x["o"]]

    def pose(s, f):
        bpy.context.scene.cycles.transparent_max_bounces = 256
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.todos:
            o.hide_render = True
        for x in (s.v, s.p, s.n1, s.n2):
            x.esconde()
        for x in (s.v, s.p):
            x.abre(0), x.aperta(0)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=1.6):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    @staticmethod
    def bomba(t, lista):
        """Quanto a alavanca está apertada: desce rápido, volta mole."""
        k = 0
        for t0, d in lista:
            if t0 - .07 < t < t0 + d + .22:
                k = max(k, clamp((t - t0 + .07) / .07) if t < t0 + d else 1 - suave((t - t0 - d) / .22))
        return k

    def bico_de(s, fr, pose, mundo=None):
        def b(t):
            loc, q, esc, am, pv = pose(t)
            e = Vector((1 / math.sqrt(am), 1 / math.sqrt(am), am)) * ESC * esc
            m = lambda c: Vector([a * b_ for a, b_ in zip(c, e)])
            l = Vector(loc) - q @ m(pv)
            return l + q @ m(BICO), (q @ Vector((-1, 0, 0)) + Vector(mundo or (0, 0, 0))).normalized()
        return b

    def tomadaA(s, t):
        """Névoa na salada: três apertos, e a salada pula a cada um."""
        js = [(-.28, .42), (.80, .42), (1.80, .45)]
        k_ = lambda t: s.bomba(t, js)

        def pose(t):
            r = k_(t)
            return (.50 + .05 * r, 0, 2.78 + .05 * r + .04 * math.sin(t * 2.2)), giro(QZ, 20) @ giro(QY, -40 + 4 * r), 1.0, 1, (.1, 0, 2.6)
        s.v.aperta(k_(t))
        s.v.poe(*pose(t))
        s.v.enche(.66, (.10 * math.sin(t * 9) * math.exp(-(t % 1) * 2), .03 * math.sin(t * 7)))
        s.tig.hide_render = False
        c = Vector((-.42, -.35, 0))
        s.tig.location = c
        for x in s.sal:
            pulo = 0
            for t0, _ in js:
                d = t - t0 - .22 - .06 * (1 - x["v"])
                T = .26 + .10 * x["v"]
                if 0 < d < T:
                    pulo = max(pulo, .22 * x["v"] * 4 * (d / T) * (1 - d / T))
            for o in x["o"]:
                o.hide_render = False
            o = x["o"][0]
            o.location, o.scale = c + x["p"] + Vector((0, 0, pulo)), (x["e"],) * 3
            o.rotation_quaternion = Quaternion((1, 0, 0), pulo * x["w"]) @ x["q"]
        k = suave(t / 3.0)
        s.mira(-14 + 20 * k, 15 - 3 * k, 15.0 - 1.2 * k, (-.02, 0, 2.12), 62)
        s.n1.poe(t, [(a, d, s.bico_de(s.v, pose, (.25, -.10, -.75))) for a, d in js], s.cam, 25, 5.6, 1.05, .0021, .75, 1.6, 1.15)

    def tomadaB(s, t):
        """Cai em pé, firme, gira e mostra tudo."""
        ti = .22
        d = t - ti
        z = 2.6 * (1 - clamp(t / ti) ** 2) if t < ti else max(0, 1.5 * d - 13 * d * d) if d < .116 else 0
        am = 1 - .13 * math.exp(-d * 9) * math.cos(d * 30) if d > 0 else 1.04
        s.v.poe((-.20, 0, z), giro(QZ, 46 - 58 * suave((t + .25) / 2.6)), 1.06, am)
        s.v.enche(.72, (.16 * math.exp(-max(0, d) * 2.2) * math.sin(d * 15) if d > 0 else 0, .08 * math.exp(-max(0, d) * 2.2) * math.cos(d * 13) if d > 0 else 0))
        k = suave(t / 2.1)
        tr = .06 * math.exp(-max(0, d) * 10) * math.sin(d * 85) if d > 0 else 0
        s.mira(-10 + 14 * k, 22 - 13 * k, 11.2 - .8 * k, (0, 0, 1.62 + tr), 62, 2 - 2 * k)

    def tomadaC(s, t):
        """De perto: a alavanca desce e a névoa explode."""
        js = [(.14, .50), (.88, .60)]

        def pose(t):
            r = s.bomba(t, js)
            return (.34 + .04 * r, 0, 2.9), giro(QZ, 30) @ giro(QY, -6 + 3 * r), 1.0, 1, (0, 0, 4.2)
        s.v.aperta(s.bomba(t, js))
        s.v.poe(*pose(t))
        s.v.enche(.90, (.05 * math.sin(t * 12), 0))
        k = suave(t / 1.8)
        s.mira(-16 + 16 * k, 8 - 2 * k, 9.0 - .8 * k, (-.02, 0, 2.75), 62, 0, .45, 1.6)
        s.n1.poe(t, [(a, d, s.bico_de(s.v, pose)) for a, d in js], s.cam, 28, 5.6, 1.15, .0018, 1.0, .8, 1.0)

    def tomadaD(s, t):
        """A tampinha abre, o frasco deita e despeja o fio dourado."""
        incl = -22 - 54 * suave((t - .30) / .42)
        s.v.abre(68 * min(1.1, B.mola(max(0, t - .08) * 1.5, 5, 1.1)) if t > .08 else 0)
        q = giro(QZ, 44) @ giro(QY, incl)
        s.v.poe((.20, .25, 3.05), q, 1.0, 1, (.1, 0, 3.3))
        s.v.enche(.60, (.10 * math.exp(-max(0, t - .7) * 2) * math.sin(t * 13), 0))
        s.prato.hide_render = False
        b = s.v.W @ SAIDA
        d = (s.v.W.to_3x3() @ Vector((-.55, 0, .83))).normalized()
        c = Vector((b.x + d.x * .34, b.y + d.y * .34, 0))
        s.prato.location = (c.x, c.y, 0)
        for x in s.pra:
            for o in x["o"]:
                o.hide_render = False
            o = x["o"][0]
            o.location, o.rotation_quaternion, o.scale = Vector((c.x, c.y, 0)) + x["p"], x["q"], (x["e"],) * 3
        s.jorra(t - .62, b, d, c, .055, .055)
        k = suave(t / 2.0)
        s.mira(-14 + 20 * k, 17 - 2 * k, 14.6 - 1.0 * k, (-.05, -.2, 1.85), 62, 0, .4, 1.8)

    def jorra(s, t, b, d, c, r, piso):
        """Fio com começo que cai de verdade e poça que cresce."""
        if t <= 0:
            return
        g, v = 11.0, 1.0
        dh = Vector((d.x, d.y, 0))
        alt = b.z - piso
        vz = min(0, d.z) * v
        T = (vz + math.sqrt(vz * vz + 2 * g * alt)) / g
        fim = min(T, t)
        alcance = Vector((c.x - b.x, c.y - b.y, 0))
        L, R = [], []
        for i in range(41):
            u = fim * i / 40
            L.append(b + alcance * (1 - (1 - clamp(u / T)) ** 2.2) + Vector((0, 0, vz * u - g / 2 * u * u)))
            R.append(r * (1 - .42 * (u / T) ** .6) * (1 + (.55 * math.exp(-((fim - u) / .025) ** 2) if t < T else .5 * math.exp(-((T - u) / .012) ** 2))))
        s.fio.poe(L, R, t)
        if t > T:
            s.poca.poca((c.x, c.y, piso - .01), .14 + .50 * (1 - math.exp(-(t - T) * 1.7)), .045, 1.0, t)

    def tomadaE(s, t):
        """O vidro enche de azeite e a cabeça encaixa."""
        td, tc = 1.02, 1.26
        d = t - tc
        am = 1 - .10 * math.exp(-d * 9) * math.cos(d * 30) if d > 0 else 1
        s.v.poe((-.14, 0, 0), giro(QZ, -8 + 12 * t), 1.06, am)
        for o in s.v.da_cab:
            o.hide_render = t < td - .05
        for o in s.v.dentro:
            o.hide_render = True
        s.v.cab.location = (0, 0, 5.2 * (1 - clamp((t - td) / (tc - td)) ** 1.6))
        nivel = .30 + 2.55 * (1 - (1 - clamp(t / .86)) ** 1.25)
        fo = 1 if t < .86 else math.exp(-(t - .86) * 6)
        if d > 0:
            fo += .5 * math.exp(-d * 5)
        s.v.enchendo(nivel, t, fo)
        ini = s.v.W @ Vector((0, 0, nivel))
        topo = 6.2
        if t > .72:
            topo = 6.2 - 15 * (t - .72) - 20 * (t - .72) ** 2
        if topo > ini.z + .05:
            s.fio.poe([(ini.x, ini.y, topo + (ini.z - .06 - topo) * i / 60) for i in range(61)], [.075 * (1 - .25 * i / 60) * min(1, .25 + i / 8) for i in range(61)], t)
        k = suave(t / 1.6)
        tr = .05 * math.exp(-max(0, d) * 10) * math.sin(d * 85) if d > 0 else 0
        s.mira(-8 + 12 * k, 14 - 4 * k, 10.4 + .5 * k, (0, 0, 1.55 + .15 * k + tr), 62, 0, .5, 1.6)

    def tomadaF(s, t):
        """Os dois lado a lado, borrifando no ritmo, com tomate e folha caindo."""
        ja, jb = [(.45, .32), (1.35, .32), (2.25, .32), (3.15, .45)], [(.90, .32), (1.80, .32), (2.70, .30), (3.17, .45)]

        def faz(x, a, js, dt):
            def pose(t):
                d = t - dt
                z = 2.6 * (1 - clamp((t - dt + .24) / .24) ** 2) if d < 0 else 0
                am = 1 - .12 * math.exp(-d * 9) * math.cos(d * 30) if d > 0 else 1.03
                for t0, _ in js:
                    e = t - t0
                    if e > 0:
                        am -= .06 * math.exp(-e * 8) * math.cos(e * 26)
                return (x, .15, z), giro(QZ, a), .92, am, (0, 0, 0)
            return pose
        pa, pb = faz(-.76, 50, ja, .02), faz(.78, 130, jb, .14)
        for fr, p, js, n in ((s.v, pa, ja, s.n1), (s.p, pb, jb, s.n2)):
            fr.aperta(s.bomba(t, js))
            fr.poe(*p(t))
            fr.enche(.72, (.05 * math.sin(t * 8), .02 * math.cos(t * 7)))
        for x in s.chu:
            tt = t - x["t"]
            if tt < 0:
                continue
            p, ar = voa(x["p"], x["v"], tt, 15, x["e"] * .93 if x["tp"] != "f" else .05)
            for o in x["o"]:
                o.hide_render = False
            o = x["o"][0]
            o.location, o.scale = p, (x["e"],) * 3
            o.rotation_quaternion = Quaternion(x["ax"], x["w"] * max(0, 1.1 - ar) ** 2) @ x["q"]
        k = sai(t / 4, 1.4)
        s.mira(14 - 24 * k, 13 - 3 * k, 13.2 - .9 * k, (0, 0, 1.75), 62, 0, .5, 2.0)
        s.n1.poe(t, [(a, d, s.bico_de(s.v, pa, (0, -.15, .35))) for a, d in ja], s.cam, 26, 4.6, 1.1, .0023, .55, 1.0, .9)
        s.n2.poe(t, [(a, d, s.bico_de(s.p, pb, (0, -.15, .35))) for a, d in jb], s.cam, 26, 4.6, 1.1, .0023, .55, 1.0, .9)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
