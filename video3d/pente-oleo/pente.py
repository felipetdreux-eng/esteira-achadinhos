"""Pente aplicador de óleo: corpo transparente, câmara, 7 dentes com ponta de metal e bolinha, conta-gotas.
Local: x = comprimento (0 na ponta, 5,5 no fim do cabo), dentes pra -z, espessura em y."""
import math

import bpy
import bmesh
import numpy as np
from mathutils import Quaternion, Vector

DX = [.47 + .256 * i for i in range(7)]     # posição dos dentes
PONTA = -1.375                              # z do ponto que toca a pele
RB = .062                                   # raio da bolinha
CONTORNO = [(-.03, -.60), (-.03, -.30), (.02, -.10), (.14, .0), (.45, .05), (1.2, .07), (2.2, .03), (3.0, -.05), (4.0, -.06), (4.8, .0), (5.22, -.08), (5.46, -.30), (5.38, -.66),
            (5.12, -.96), (4.86, -.97), (4.3, -.76), (3.6, -.58), (3.05, -.56), (2.78, -.68), (2.60, -.95), (2.48, -1.20), (2.38, -1.30), (2.27, -1.21),
            (2.235, -1.0), (2.19, -.72), (2.12, -.625)]
FRENTE = [(.36, -.625), (.315, -.75), (.285, -1.05), (.235, -1.24), (.15, -1.32), (.06, -1.23), (.0, -1.0)]


def liso(p, n=8, fecha=False):
    P, r = [Vector(q) for q in p], []
    N = len(P)
    for i in range(N if fecha else N - 1):
        a, b, c, d = (P[(i + k) % N] if fecha else P[min(max(i + k, 0), N - 1)] for k in (-1, 0, 1, 2))
        for j in range(n):
            t = j / n
            r.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not fecha:
        r.append(P[-1])
    return [tuple(q) for q in r]


def mat_claro(nome="claro_p", forca=1.0):
    """Acrílico: some de frente, acende na borda. Sem refração, leve de render."""
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = lambda t: nt.nodes.new("ShaderNode" + t)
    lw, pw, ml, tr, gl, df, m1, m2, out, lp, m3, t2 = (N(x) for x in ("LayerWeight", "Math", "Math", "BsdfTransparent", "BsdfAnisotropic", "BsdfDiffuse", "MixShader", "MixShader", "OutputMaterial", "LightPath", "MixShader", "BsdfTransparent"))
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (1, 1, 1, 1), .06
    df.inputs[0].default_value = (.92, .95, 1, 1)
    tr.inputs[0].default_value = (.975, .98, .99, 1)
    t2.inputs[0].default_value = (.90, .90, .92, 1)
    pw.operation, pw.inputs[1].default_value = "POWER", 2.2
    ml.operation, ml.inputs[1].default_value, ml.use_clamp = "MULTIPLY_ADD", .80 * forca, True
    ml.inputs[2].default_value = .07 if forca >= 1 else .02
    m1.inputs[0].default_value = .30
    L = nt.links.new
    L(lw.outputs["Facing"], pw.inputs[0])
    L(pw.outputs[0], ml.inputs[0])
    L(gl.outputs[0], m1.inputs[1])
    L(df.outputs[0], m1.inputs[2])
    L(ml.outputs[0], m2.inputs[0])
    L(tr.outputs[0], m2.inputs[1])
    L(m1.outputs[0], m2.inputs[2])
    L(lp.outputs["Is Shadow Ray"], m3.inputs[0])
    L(m2.outputs[0], m3.inputs[1])
    L(t2.outputs[0], m3.inputs[2])
    L(m3.outputs[0], out.inputs[0])
    return m


def mat_oleo(B, nome, passa=.55):
    """Óleo dourado: claro no meio, âmbar escuro na borda, com nuvens de luz por dentro."""
    m = B.mat(nome, (.70, .27, .004), .03, True, Transmission_Weight=passa, IOR=1.36, Coat_Weight=1.0, Coat_Roughness=.015)
    nt = m.node_tree
    N, L, b = (lambda t: nt.nodes.new("ShaderNode" + t)), nt.links.new, nt.nodes["Principled BSDF"]
    lw, r1, co, no, mx = N("LayerWeight"), N("ValToRGB"), N("TexCoord"), N("TexNoise"), N("Math")
    lw.inputs[0].default_value = .5
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 3.2, 2
    L(co.outputs["Object"], no.inputs["Vector"])
    mx.operation, mx.inputs[1].default_value = "MULTIPLY_ADD", .75
    L(no.outputs[0], mx.inputs[0])
    L(lw.outputs["Facing"], mx.inputs[2])
    e = r1.color_ramp.elements
    e[0].position, e[1].position = .30, 1.0
    e[0].color, e[1].color = (.88, .47, .015, 1), (.20, .030, .0, 1)
    e.new(.62).color = (.62, .24, .003, 1)
    L(mx.outputs[0], r1.inputs[0])
    L(r1.outputs[0], b.inputs["Base Color"])
    L(r1.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = .26
    return m


def materiais(B):
    M = {}
    mat = B.mat
    M["claro"] = mat_claro()
    M["dentro"] = mat_claro("claro_d", .55)
    M["oleo"], M["fio_ol"] = mat_oleo(B, "oleo"), mat_oleo(B, "fio_ol", .12)
    M["bolh"] = mat("bolh", (1, .80, .35), .05, Alpha=.55, Coat_Weight=1.0, Emission_Color=(1, .75, .25, 1), Emission_Strength=.35)
    M["cromo"] = mat("cromo", (.17, .165, .17), .16, Metallic=1.0)
    M["bola"] = mat("bola", (.80, .78, .75), .16, Metallic=.45, Coat_Weight=1.0)
    nt = M["bola"].node_tree                  # furinhos: dá pra ver a bolinha girar
    co, vo, rp = (nt.nodes.new("ShaderNode" + x) for x in ("TexCoord", "TexVoronoi", "ValToRGB"))
    vo.inputs["Scale"].default_value = 26
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .20, .30
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (.75, .28, .01, 1), (.82, .80, .77, 1)
    nt.links.new(co.outputs["Object"], vo.inputs["Vector"])
    nt.links.new(vo.outputs["Distance"], rp.inputs[0])
    nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    M["lilas"] = mat("lilas", (.62, .52, .92), .22, Alpha=.42, Coat_Weight=.8)
    return M


def torno(perfil, n, c=(0, 0), z0=0):
    """Perfil (r, z) girado em volta de z. Fechado nas pontas."""
    V = [(c[0] + r * math.cos(math.tau * i / n), c[1] + r * math.sin(math.tau * i / n), z0 + z) for r, z in perfil for i in range(n)]
    L = len(perfil)
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(L - 1) for i in range(n)]
    F += [tuple(reversed(range(n))), tuple(range((L - 1) * n, L * n))]
    return V, F


def junta(partes):
    V, F = [], []
    for v, f in partes:
        b = len(V)
        V += v
        F += [tuple(b + i for i in q) for q in f]
    return V, F


def bloco(x0, x1, y, z0, z1, r=.04):
    """Caixa de cantos chanfrados ao longo de x."""
    c = [(-y + r, z0), (y - r, z0), (y, z0 + r), (y, z1 - r), (y - r, z1), (-y + r, z1), (-y, z1 - r), (-y, z0 + r)]
    V = [(x, a, b) for x in (x0, x1) for a, b in c]
    return V, [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [tuple(reversed(range(8))), tuple(range(8, 16))]


def arruma(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()


class Pente:
    def __init__(s, B, K, M, nome="p"):
        s.r = K.vazio("pente" + nome)
        s.B = B
        obj = B.obj
        # corpo: contorno com beirada redonda
        pts = liso(CONTORNO, 7) + liso(FRENTE + [(-.03, -.60)], 7)[:-1]
        cu = bpy.data.curves.new("corpo", "CURVE")
        cu.dimensions, cu.fill_mode, cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.offset = "2D", "BOTH", .065, .06, 4, -.055
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, (x, z) in enumerate(pts):
            sp.points[i].co = (x, z, 0, 1)
        sp.use_cyclic_u = True
        o = bpy.data.objects.new("tmp", cu)
        bpy.context.collection.objects.link(o)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(o)
        for v in me.vertices:
            v.co = (v.co.x, -v.co.z, v.co.y)
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(40))
        o = K.poe_malha("corpo", me, M["claro"], s.r)
        o.data.materials.clear()
        o.data.materials.append(M["claro"])
        # friso por dentro da borda e nervuras (linhas da foto)
        K.tubo("nerv", [(x, 0, -.10 + .03 * math.sin(x)) for x in np.linspace(.30, 2.5, 30)], .012, M["dentro"], s.r)
        K.tubo("nerv", [(x, 0, -.21 + .02 * math.sin(x)) for x in np.linspace(.42, 2.5, 30)], .012, M["dentro"], s.r)
        cab = liso([(2.75, -.18), (3.4, -.17), (4.2, -.16), (4.9, -.14), (5.22, -.26), (5.22, -.58), (5.0, -.80), (4.5, -.70), (3.8, -.50), (3.2, -.42), (2.8, -.42)], 7, True)
        K.tubo("friso", [(x, 0, z) for x, z in cab + cab[:1]], .014, M["dentro"], s.r)
        # câmara, boca e dentes ocos
        cone = [(.112, 0), (.105, -.05), (.082, -.20), (.066, -.36), (.060, -.44)]
        V, F = junta([bloco(.33, 2.27, .098, -.60, -.315), bloco(.0, .36, .100, -.60, -.10)])
        o = obj("camara", V, F, M["dentro"], 30)
        o.parent = s.r
        arruma(o)
        V, F = junta([torno(cone, 24, (x, 0), -.60) for x in DX])
        o = obj("cones", V, F, M["claro"], 50)
        o.parent = s.r
        arruma(o)
        ponta = [(.064, 0), (.070, -.005), (.070, -.05), (.064, -.055), (.064, -.07), (.070, -.075), (.070, -.11), (.064, -.115), (.064, -.13), (.068, -.135), (.068, -.300), (.062, -.318), (.050, -.318)]
        V, F = junta([torno(ponta, 28, (x, 0), -1.0) for x in DX])
        o = obj("pontas", V, F, M["cromo"], 40)
        o.parent = s.r
        arruma(o)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=RB)
        me = bpy.context.object.data
        bpy.data.objects.remove(bpy.context.object)
        me.shade_smooth()
        me.materials.append(M["bola"])
        s.bolas = []
        for x in DX:
            b = K.poe_malha("bolinha", me, None, s.r, (x, 0, PONTA + RB))
            b.rotation_mode = "QUATERNION"
            s.bolas.append(b)
        # tampinha com dobradiça nas costas
        s.eixo = K.vazio("eixo", s.r)
        s.eixo.location = (-.035, 0, -.06)
        V, F = bloco(-.075, -.005, .115, -.52, .02, .03)
        o = obj("tampinha", V, F, M["claro"], 30)
        o.parent = s.eixo
        md = o.modifiers.new("b", "BEVEL")
        md.width, md.segments = .018, 3
        # óleo (cortado por um plano a cada quadro)
        e = .012
        cone2 = [(r - .014, z) for r, z in cone]
        V, F = junta([bloco(.33 + e, 2.27 - e, .098 - e, -.60 + e, -.315 - e, .08), bloco(.012, .36, .100 - e, -.60 + e, -.10 - e, .08)] + [torno(cone2, 20, (x, 0), -.592) for x in DX])
        o = obj("tmpo", V, F, M["oleo"], 40)
        arruma(o)
        s.bm0 = bmesh.new()
        s.bm0.from_mesh(o.data)
        bpy.data.objects.remove(o)
        s.pts = np.array(V)
        s.ol = obj("agua_oleo", [(0, 0, 0)], [], M["oleo"], 0)
        s.ol.parent = s.r
        g = np.random.default_rng(5)              # bolhinhas de ar que sobem no óleo
        s.bx = np.c_[g.uniform(.36, 2.22, 90), g.choice((-1, 1), 90) * g.uniform(.055, .082, 90), g.uniform(-.56, -.36, 90)]
        s.br, s.bv = g.uniform(.006, .015, 90), g.uniform(.05, .22, 90)
        s.bV, F0 = (lambda v, f: (np.array(v), f))(*torno([(.01, -1), (.7, -.7), (1, 0), (.7, .7), (.01, 1)], 8))
        nb = len(s.bV)
        s.bo = obj("agua_bolhas", [(0, 0, 0)] * (90 * nb), [], M["bolh"], 0)
        s.bo.data.clear_geometry()
        s.bo.data.from_pydata([(0, 0, 0)] * (90 * nb), [], [tuple(k * nb + i for i in q) for k in range(90) for q in F0])
        s.bo.data.shade_smooth()
        s.bo.parent = s.r
        s.pecas = [o for o in s.r.children_recursive if o.type == "MESH"]
        s.tampa(0)

    def tampa(s, g):
        s.eixo.rotation_quaternion = Quaternion((0, 1, 0), -math.radians(g))

    def gira(s, a):
        for b in s.bolas:
            b.rotation_quaternion = Quaternion((1, 0, 0), a)

    def poe(s, loc, q, esc=1.0):
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, q, (esc,) * 3

    def enche(s, frac, balanco=0.0, t=0.0):
        """Óleo até a fração da altura, com a superfície na horizontal do mundo."""
        s.bo.hide_render = True
        me = s.ol.data
        me.clear_geometry()
        if frac <= .004:
            return
        cima = (s.r.rotation_quaternion.inverted() @ (Quaternion((0, 1, 0), balanco) @ Vector((0, 0, 1)))).normalized()
        h = s.pts @ np.array(cima)
        co = cima * float(h.min() + (h.max() - h.min()) * frac)
        bm = s.bm0.copy()
        if frac < .999:
            r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=cima, clear_outer=True)
            ed = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if ed:
                bmesh.ops.holes_fill(bm, edges=ed)
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(50))
        c = s.bx.copy()
        c[:, 0] = .36 + (c[:, 0] - .36 + np.sign(cima.x) * s.bv * t) % 1.86
        ok = c @ np.array(cima) < float(co.dot(cima)) - .03
        V = c[:, None] + s.bV[None] * (s.br * ok)[:, None, None]
        s.bo.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
        s.bo.data.update()
        s.bo.hide_render = False


class Contagotas:
    """Ponta em (0,0,0), corpo pra +z."""

    def __init__(s, B, K, M):
        s.r = K.vazio("conta")
        P = [(.030, 0), (.045, .30), (.060, .75), (.10, 1.0), (.115, 1.1), (.115, 1.9), (.15, 1.96), (.15, 2.04), (.125, 2.08), (.17, 2.25), (.19, 2.55), (.165, 2.85), (.08, 2.98), (.01, 3.0)]
        L = [(max(.004, r), z) for r, z in liso(P, 5)]
        V, F = torno(L, 32)
        s.o = B.obj("agua_conta", V, F, M["lilas"], 60)
        s.V0 = np.array(V)
        V, F = torno([(max(.004, r - .016), z) for r, z in L if .02 < z < 1.85], 28)
        s.l = B.obj("agua_contal", V, F, M["oleo"], 60)
        s.V1 = np.array(V)
        for o in (s.o, s.l):
            o.parent = s.r
        s.pecas = [s.o, s.l]

    def aperta(s, k, nivel=1.0):
        V = s.V0.copy()
        z = V[:, 2]
        g = np.exp(-((z - 2.5) / .30) ** 2) * k
        V[:, 0] *= 1 - .50 * g
        V[:, 1] *= 1 + .22 * g
        s.o.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
        s.o.data.update()
        V = s.V1.copy()
        V[:, 2] = np.minimum(V[:, 2], .05 + 1.8 * nivel)
        s.l.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
        s.l.data.update()
