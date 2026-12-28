"""Capa de escova de dente com cereja, em 3D. Reusa o estúdio e as ferramentas de ../potes/cena.py."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("base3d", Path(__file__).resolve().parents[1] / "potes" / "cena.py")
B = importlib.util.module_from_spec(_e)
_e.loader.exec_module(B)
clamp, suave, sai, mat, loft, obj = B.clamp, B.suave, B.sai, B.mat, B.loft, B.obj

FPS = 30
TOTAL = 402
CORTES = [("A", 0.0), ("B", 3.0), ("C", 5.4), ("D", 6.9), ("E", 9.4)]
W, H, PROF = 1.05, 1.5, .33
DOB = -.60  # x da dobradiça


def vazio(nome, pai=None):
    o = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(o)
    o.rotation_mode = "QUATERNION"
    o.parent = pai
    return o


def tubo(nome, pts, r, m, pai, r2=None):
    c = bpy.data.curves.new(nome, "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", r, 4, True
    s = c.splines.new("POLY")
    s.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        s.points[i].co = (*p, 1)
        s.points[i].radius = 1 if r2 is None else 1 + (r2 / r - 1) * i / (len(pts) - 1)
    o = bpy.data.objects.new(nome, c)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    me.shade_smooth()
    me.materials.clear()
    me.materials.append(m)
    o = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(o)
    o.parent = pai
    return o


def bez(a, b, c, n=16):
    a, b, c = Vector(a), Vector(b), Vector(c)
    return [tuple(a * (1 - t) ** 2 + b * 2 * t * (1 - t) + c * t * t) for t in [i / n for i in range(n + 1)]]


def materiais():
    M = {}
    M["claro"] = mat("claro", (.985, .985, .99), .02, True, Transmission_Weight=1.0, IOR=1.42)
    M["fume"] = mat("fume", (.72, .74, .78), .02, True, Transmission_Weight=1.0, IOR=1.4)
    M["ouro"] = mat("ouro", (.95, .62, .22), .16, Metallic=1.0)
    M["prata"] = mat("prata", (.9, .9, .93), .14, Metallic=1.0)
    M["rubi"] = mat("rubi", (.40, .0, .008), .03, Transmission_Weight=.35, IOR=1.5, Coat_Weight=1.0, Coat_Roughness=.02)
    M["rosa"] = mat("rosa", (.95, .22, .30), .03, Transmission_Weight=.55, IOR=1.5, Coat_Weight=1.0, Coat_Roughness=.02)
    M["brilho"] = mat("brilho", (1, 1, 1), .0, Transmission_Weight=.6, IOR=2.2, Metallic=.35)
    M["cabo_v"] = mat("cabo_v", (.16, .38, .05), .2, Coat_Weight=.8)
    M["branco"] = mat("branco", (.92, .92, .93), .22, Coat_Weight=.4)
    M["azul"] = mat("azul", (.13, .36, .86), .25, Coat_Weight=.4)
    M["pink"] = mat("pink", (.90, .20, .36), .25, Coat_Weight=.4)
    M["cerda"] = mat("cerda", (.93, .95, .98), .45, Transmission_Weight=.1)
    M["cerda2"] = mat("cerda2", (.25, .55, .95), .45)
    M["po"] = mat("po", (.17, .105, .06), .9)
    for nome, c1, c2, met in (("folha_v", (.0, .06, .025), (.02, .52, .22), .35), ("folha_p", (.45, .45, .48), (1, 1, 1), .9)):
        m = mat(nome, c2, .22, Metallic=met, Coat_Weight=.8, Coat_Roughness=.03)
        nt = m.node_tree
        co, vo, mx = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeMix")
        vo.inputs["Scale"].default_value = 60
        nt.links.new(co.outputs["Object"], vo.inputs["Vector"])
        mx.data_type = "RGBA"
        mx.inputs[6].default_value, mx.inputs[7].default_value = (*c1, 1), (*c2, 1)
        sp = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(vo.outputs["Color"], sp.inputs[0])
        nt.links.new(sp.outputs[0], mx.inputs[0])
        nt.links.new(mx.outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"])
        M[nome] = m
    return M


def malha_cereja():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=30, radius=1)
    o = bpy.context.object
    for v in o.data.vertices:
        x, y, z = v.co
        q = math.hypot(x, y)
        v.co = (x * (1.03 - .05 * z), y * (1.0 - .05 * z), z * .95 - (.24 * math.exp(-(q / .27) ** 2) if z > 0 else 0))
    o.data.shade_smooth()
    me = o.data
    bpy.data.objects.remove(o)
    return me


def poe_malha(nome, me, m, pai, loc=(0, 0, 0), esc=1.0, rot=(0, 0, 0)):
    o = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(o)
    o.parent, o.location, o.scale, o.rotation_euler = pai, loc, (esc,) * 3, rot
    if m:
        if not me.materials:
            me.materials.append(m)
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = m
    return o


class Capa:
    """Clipe transparente de duas conchas, mola dourada e cereja de joia na frente (medido nas fotos)."""

    def __init__(s, nome, M, cereja, rosa=False):
        s.raiz = vazio(nome)
        s.fr, s.tr = vazio(nome + "f", s.raiz), vazio(nome + "t", s.raiz)
        s.fr.location = s.tr.location = (DOB, 0, 0)
        for meia, sg in ((s.fr, -1), (s.tr, 1)):
            t, L = .035, []
            n = 9
            for i in range(n, -1, -1):
                a = math.pi / 2 * i / n
                ins = .17 * (1 - math.cos(a))
                L.append((W - 2 * t - 2 * ins, H - 2 * t - 2 * ins, .37 - t - ins * .55, (PROF - t) * math.sin(a)))
            L += [(W + .035, H + .035, .385, 0), (W + .035, H + .035, .385, .035)]
            for i in range(1, n + 1):
                a = math.pi / 2 * i / n
                ins = .17 * (1 - math.cos(a))
                L.append((W - 2 * ins, H - 2 * ins, .37 - ins * .55, max(.04, PROF * math.sin(a))))
            c = loft(nome + "c", L, M["claro"])
            c.data.transform(Matrix(((1, 0, 0, -DOB), (0, 0, sg, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
            if sg < 0:
                c.data.flip_normals()
            # passagem do cabo
            cil = loft("cil", [(.36, .36, .18, -1.0), (.36, .36, .18, -.45)], None, liso=0)
            cil.location = (-DOB, 0, 0)
            bpy.context.view_layer.update()
            md = c.modifiers.new("b", "BOOLEAN")
            md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", cil
            novo = bpy.data.meshes.new_from_object(c.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            c.modifiers.clear()
            c.data = novo
            novo.shade_smooth()
            novo.set_sharp_from_angle(angle=math.radians(40))
            bpy.data.objects.remove(cil)
            c.parent = meia
            # aba de apertar: ampulheta que abre pra fora
            est = [(.12, .30), (-.02, .25), (-.16, .23), (-.30, .28), (-.44, .39), (-.54, .43), (-.60, .39), (-.62, .28)]
            fino = []
            for i in range(len(est) - 1):
                for k in range(5):
                    u = k / 5
                    p0, p1, p2, p3 = (np.array(est[max(0, min(len(est) - 1, i + d))]) for d in (-1, 0, 1, 2))
                    fino.append(.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
            fino.append(np.array(est[-1]))
            cont = [(x, z) for x, z in fino] + [(x, -z) for x, z in reversed(fino)]

            def y(x):
                return sg * (.10 + .30 * max(0, -x) ** 1.15)
            V, k = [], len(cont)
            cx = -.25
            aneis = [(1.0, 0.0), (1.0, .05), (.97, .062), (.80, .062), (.74, .045), (.5, .045)]
            for e, h in [(.5, 0.0)] + aneis:
                V += [(cx + (x - cx) * e, y(cx + (x - cx) * e) + sg * h, z * e) for x, z in cont]
            na = len(aneis) + 1
            F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(na - 1) for j in range(k)]
            F += [tuple(reversed(range(k))), tuple(range((na - 1) * k, na * k))]
            a = obj(nome + "aba", V, F, M["claro"], 40)
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(a.data)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(a.data)
            bm.free()
            a.parent = meia
            for z in (-.17, .17):  # pinos da dobradiça
                p = loft("pino", [(.10, .10, .05, z - .05), (.10, .10, .05, z + .05)], M["claro"], liso=40)
                p.location = (0, sg * .05, 0)
                p.parent = meia
        mola = [(.062 * math.cos(a), .062 * math.sin(a), -.10 + .20 * i / 90) for i, a in
                enumerate(math.tau * 6 * k / 90 for k in range(91))]
        mo = tubo(nome + "m", [(-.26, .10, -.10)] + mola + [(-.26, -.10, .10)], .013, M["ouro"], s.raiz)
        mo.location = (DOB, 0, 0)
        # joia
        s.joia = vazio(nome + "j", s.fr)
        yb = -PROF - .005
        s.joia.location = (-DOB, yb, 0)
        s.cer = []
        topo = (.02, -.03, .44)
        mc, mh, mf = (M["rosa"], M["cabo_v"], M["folha_p"]) if rosa else (M["rubi"], M["ouro"], M["folha_v"])
        borda = M["prata"] if rosa else M["ouro"]
        for i, (x, z, r) in enumerate(((-.225, -.20, .215), (.185, -.255, .215))):
            v = vazio(nome + "v", s.joia)
            v.location = topo
            lx, lz = x - topo[0], z - topo[2]
            poe_malha("cer", cereja, mc, v, (lx, -.045, lz), r, (0, (-.12, .16)[i], 0))
            tubo("h", bez((0, 0, 0), (lx * .35 + (-.02, .03)[i], -.02, lz * .35), (lx, -.04, lz + r * .74)), .0135, mh, v, .018)
            s.cer.append(v)
        s.folha = vazio(nome + "fo", s.joia)
        s.folha.location = topo
        nu, V, F, tr_ = 22, [], [], []
        comp, larg, inc = .60, .135, math.radians(-54)
        for i in range(nu + 1):
            u = i / nu
            wv = larg * math.sin(math.pi * u ** .8) ** .9
            for v in (-1, -.5, 0, .5, 1):
                V.append((u * comp, -.035 - .035 * (1 - abs(v)) - .02 * math.sin(math.pi * u), v * wv + .03 * math.sin(math.pi * u)))
        F = [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(nu) for j in range(4)]
        fo = obj("folha", V, F, mf, 60)
        fo.modifiers.new("s", "SOLIDIFY").thickness = .012
        R = Matrix.Rotation(-inc, 4, "Y")
        linhas = [[V[i * 5] for i in range(nu + 1)], [V[i * 5 + 4] for i in range(nu + 1)], [V[i * 5 + 2] for i in range(nu + 1)]]
        for i in range(4, nu - 2, 3):
            for v in (0, 4):
                a, b = Vector(V[i * 5 + 2]), Vector(V[min(nu, i + 3) * 5 + v])
                linhas.append([tuple(a), tuple((a + b) / 2 + Vector((0, -.006, 0))), tuple(b)])
        fo.parent = s.folha
        fo.matrix_local = R
        for k, l in enumerate(linhas):
            t = tubo("vn", [(x, y_ - .004, z) for x, y_, z in l], .009 if k < 3 else .004, borda, s.folha)
            t.matrix_local = R
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1)
        ico = bpy.context.object
        gema = ico.data
        bpy.data.objects.remove(ico)
        pts = [(-.05, .02, .036), (.0, .055, .036), (.05, .015, .036), (-.005, -.01, .030)]
        for x, z, r in pts:
            poe_malha("g", gema, M["brilho"], s.folha, (x, -.045, z), r, (.3, .5, x * 9))
            poe_malha("gb", cereja, borda, s.folha, (x, -.022, z), r * 1.22)
        for u, v in ((.30, .02), (.52, -.035), (.70, .02)):
            p = R @ Vector((u * comp, -.085, v + .02))
            poe_malha("g", gema, M["brilho"], s.folha, p, .021, (.2, u * 7, 0))
        s.objs = [o for o in s._filhos(s.raiz) if o.type == "MESH"]

    def _filhos(s, o):
        r = [o]
        for c in o.children:
            r += s._filhos(c)
        return r

    def mostra(s, v):
        for o in s.objs:
            o.hide_render = not v

    def poe(s, loc, q=None, abre=0.0, joia=1.0, cer=(1, 1), balanco=0.0, esc=1.0):
        s.raiz.location, s.raiz.rotation_quaternion, s.raiz.scale = loc, q or Quaternion(), (esc,) * 3
        a = math.radians(abre)
        s.fr.rotation_quaternion, s.tr.rotation_quaternion = Quaternion((0, 0, 1), -a), Quaternion((0, 0, 1), a)
        s.folha.scale = (max(.001, joia),) * 3
        for i, v in enumerate(s.cer):
            v.scale = (max(.001, cer[i]),) * 3
            v.rotation_quaternion = Quaternion((0, 1, 0), balanco * (1, .8)[i])


class Escova:
    """Origem no centro da cabeça; cerdas pra -Y; cabo desce em -Z."""

    def __init__(s, nome, M, cor):
        s.raiz = vazio(nome)
        est = [(.42, .10, .06), (.40, .20, .085), (.34, .245, .095), (0, .25, .10), (-.30, .235, .10), (-.42, .16, .10), (-.55, .115, .105),
               (-.95, .12, .12), (-1.35, .19, .17), (-1.75, .235, .20), (-2.6, .215, .20), (-3.3, .235, .19), (-3.62, .20, .16), (-3.72, .10, .08)]
        L = []
        for i in range(len(est) - 1):
            for k in range(6):
                u = k / 6
                p0, p1, p2, p3 = (np.array(est[max(0, min(len(est) - 1, i + d))]) for d in (-1, 0, 1, 2))
                z, w, d = .5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3)
                L.append((w, d, min(w, d) * .48, z))
        L.append((.10, .08, .038, -3.72))
        L.reverse()
        cb = loft(nome + "cb", L, M["branco"], liso=50)
        cb.parent = s.raiz
        g = [(w * 1.03, d * 1.06, min(w, d) * .5, z) for w, d, _, z in L if -3.3 < z < -1.5]
        n = len(g)
        g = [(w * (.93 + .1 * math.sin(math.pi * i / (n - 1)) ** .3), d * (.93 + .1 * math.sin(math.pi * i / (n - 1)) ** .3), r * .95, z)
             for i, (w, d, r, z) in enumerate(g)]
        gp = loft(nome + "gp", g, M[cor], liso=50)
        gp.parent = s.raiz
        rnd = random.Random(2)
        for m, par in ((M["cerda"], 0), (M["cerda2"] if cor == "azul" else M["pink"], 1)):
            V, F = [], []
            for iz in range(13):
                for ix in range(5):
                    z, x = -.30 + iz * .052, -.088 + ix * .044
                    if (abs(z - .01) > .29 and abs(x) > .07) or ((iz // 3) % 2) != par:
                        continue
                    comp = .235 + (.03 if par else 0) + rnd.uniform(-.006, .006)
                    for _ in range(9):
                        a, q = rnd.uniform(0, 6.28), .017 * math.sqrt(rnd.random())
                        px, pz = x + q * math.cos(a), z + q * math.sin(a)
                        dx, dz = (px - x) * .25 + rnd.uniform(-.003, .003), (pz - z) * .25 + rnd.uniform(-.003, .003)
                        b = len(V)
                        for y_, e, k in ((-.04, 0, 1), (-.04 - comp * .97, 1, 1), (-.04 - comp, 1, .4)):
                            V += [(px + dx * e + .0052 * k * math.cos(t), y_, pz + dz * e + .0052 * k * math.sin(t))
                                  for t in (0, 1.257, 2.513, 3.77, 5.027)]
                        for j in (0, 5):
                            F += [(b + j + i, b + j + (i + 1) % 5, b + j + 5 + (i + 1) % 5, b + j + 5 + i) for i in range(5)]
                        F.append(tuple(b + 10 + i for i in range(5)))
            o = obj(nome + "cd", V, F, m, 60)
            o.parent = s.raiz
        s.objs = [o for o in s.raiz.children if o.type == "MESH"]

    def mostra(s, v):
        for o in s.objs:
            o.hide_render = not v

    def poe(s, loc, q=None):
        s.raiz.location, s.raiz.rotation_quaternion = loc, q or Quaternion()


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.20, .60, .55, 1)
    nt["Roughness"].default_value = .4
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.60, .86, .83, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.75, 1, .96), 380
    l["contra"].color = l["lado"].color = (1, .97, .97)
    l["chave"].energy = 520


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        ce = malha_cereja()
        s.c1, s.c2 = Capa("c1", M, ce), Capa("c2", M, ce, True)
        s.e1, s.e2 = Escova("e1", M, "azul"), Escova("e2", M, "pink")
        # copo fumê
        s.copo = loft("copo", [(1.5, 1.5, .75, 0), (1.62, 1.62, .81, .04), (1.80, 1.80, .90, 2.0), (1.80, 1.80, .90, 2.03),
                               (1.70, 1.70, .85, 2.03), (1.70, 1.70, .85, 2.0), (1.50, 1.50, .75, .22), (1.3, 1.3, .65, .18)], M["fume"], liso=40)
        # poeira
        rnd = random.Random(5)
        ms = []
        for k in range(4):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
            o = bpy.context.object
            for v in o.data.vertices:
                v.co *= rnd.uniform(.6, 1.35)
            o.data.materials.append(M["po"])
            ms.append(o.data)
            bpy.data.objects.remove(o)
        s.po = []
        for i in range(230):
            o = poe_malha("po", rnd.choice(ms), None, None)
            o.rotation_mode = "QUATERNION"
            a, b = rnd.uniform(0, math.tau), rnd.uniform(-1.1, 1.1)
            d = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b) - .35, math.sin(b))).normalized()
            s.po.append(dict(o=o, r=rnd.uniform(.007, .026), d=d, alvo=Vector((rnd.uniform(-.12, .12), rnd.uniform(-.34, -.1), rnd.uniform(-.34, .38))),
                             t0=rnd.uniform(-1.2, 1.5), vel=rnd.uniform(1.4, 2.6), longe=rnd.uniform(1.6, 3.4), giro=rnd.uniform(-1, 1),
                             eixo=Vector((rnd.random(), rnd.random(), rnd.random())).normalized(), solta=rnd.uniform(1.6, 4.2)))
        # chuva de cerejas
        n = 44
        raios = [rnd.uniform(.17, .22) for _ in range(n)]
        nasce = [1.3 * i / n + rnd.uniform(0, .05) for i in range(n)]
        s.nasce, s.traj = nasce, B.simula((4.3, 2.35, 9), raios, nasce, 3.6, 9)
        s.chuva = []
        for i in range(n):
            v = vazio("cv")
            poe_malha("cv", ce, M["rubi"] if rnd.random() < .62 else M["rosa"], v, (0, 0, 0), raios[i])
            tubo("cvh", [(x * raios[i], y * raios[i], z * raios[i]) for x, y, z in
                         bez((0, 0, .7), (rnd.uniform(-.2, .2), 0, 1.3), (rnd.uniform(-.5, .5), rnd.uniform(-.3, .3), 1.8))], .012, M["ouro"], v)
            s.chuva.append(dict(o=v, q=Euler((rnd.uniform(-1.4, 1.4), rnd.uniform(-1.4, 1.4), rnd.uniform(0, 6))).to_quaternion(),
                                eixo=Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), .2)).normalized(), giro=rnd.uniform(-1.4, 1.4)))

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in (s.c1, s.c2, s.e1, s.e2):
            o.mostra(False)
        s.copo.hide_render = True
        for p in s.po:
            p["o"].hide_render = True
        for p in s.chuva:
            for c in p["o"].children:
                c.hide_render = True
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.35):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = .9

    def tomadaA(s, t):
        """Poeira voa na escova; a capa entra aberta e fecha no estalo; a poeira rebate."""
        ts = 1.72
        c = Vector((0, 0, 4))
        s.e1.mostra(True)
        treme = .05 * math.exp(-(t - ts) * 9) * math.sin((t - ts) * 55) if t > ts else 0
        q = Quaternion((0, 1, 0), math.radians(-7) + treme)
        s.e1.poe(c, q)
        if t > .95:
            u = sai((t - .95) / .62, 2.6)
            x = -4.2 * (1 - u)
            ab = 42 * (1 - clamp((t - ts + .09) / .09) ** 2) if t < ts else 5 * math.exp(-(t - ts) * 10) * abs(math.cos((t - ts) * 40))
            s.c1.mostra(True)
            s.c1.poe(c + q @ Vector((x, 0, .02 + .5 * (1 - u))), q @ Quaternion((0, 1, 0), 1.1 * (1 - u)), abre=ab)
        for p in s.po:
            o = p["o"]
            if t < ts:
                k = (t - p["t0"]) * p["vel"] / p["longe"]
                if k < 0:
                    d = p["d"] * (p["longe"] + .15 * k)
                    pos = p["alvo"] + d
                elif k < 1:
                    e = 1 - k ** 1.7
                    lado = p["d"].cross(Vector((0, 0, 1)))
                    pos = p["alvo"] + p["d"] * p["longe"] * e + lado * .5 * math.sin(k * 5 + p["giro"] * 6) * e
                else:
                    pos = p["alvo"]
            else:
                tt = t - ts
                k = min(1, max(0, (ts - p["t0"]) * p["vel"] / p["longe"]))
                e = max(.42, 1 - k ** 1.7) if k > 0 else 1
                pos = p["alvo"] * .4 + p["d"] * (p["longe"] * min(e, 1) * .75 + p["solta"] * (1 - math.exp(-tt * 3.2))) - Vector((0, 0, 1.1 * tt * tt))
            o.location = c + q @ pos
            o.scale = (p["r"],) * 3
            o.rotation_quaternion = Quaternion(p["eixo"], p["giro"] * t * 6)
            o.hide_render = False
        k = suave(t / 1.7)
        z = suave((t - 1.75) / 1.1)
        s.mira(26 - 20 * k - 8 * z, 4 + 3 * k, 5.0 + 1.3 * k - .5 * z, c + Vector((-.06 - .24 * k, 0, -.22)), 62, 3 - 3 * k)

    def tomadaB(s, t):
        """A joia se monta na capa: haste, folha e as duas cerejas batem e balançam."""
        c = Vector((0, 0, 4))
        s.c1.mostra(True)
        s.e1.mostra(True)
        s.e1.poe(c)
        m = [B.mola((t - d) * 1.6, 5, 1.5) if t > d else 0 for d in (.16, .42, .62)]
        s.c1.poe(c + Vector((0, 0, .02)), joia=m[0], cer=(m[1], m[2]), balanco=.20 * math.exp(-max(0, t - .5) * 2.4) * math.sin(t * 13))
        k = suave(t / 2.4)
        s.mira(-38 + 62 * k, 8 - 3 * k, 5.7 - .9 * k, c + Vector((-.24 + .10 * k, 0, -.10)), 62, 0, .55)

    def tomadaC(s, t):
        """Aperta e abre como um clipe, duas vezes, com a mola aparecendo."""
        c = Vector((0, 0, 4))
        ab = 0
        for a in (.18, .82):
            u = t - a
            if 0 <= u < .5:
                ab = 38 * (suave(u / .22) if u < .36 else 1 - clamp((u - .36) / .07) ** 2)
        s.c2.mostra(True)
        q = Quaternion((0, 0, 1), math.radians(-22 + 14 * t)) @ Quaternion((0, 1, 0), math.radians(6))
        s.c2.poe(c, q, abre=ab, balanco=.03 * math.sin(t * 40) * (ab == 0))
        k = suave(t / 1.5)
        s.mira(-24 + 14 * k, 34 - 6 * k, 6.5, c + Vector((-.32, -.12, -.12)), 60, 0, .3)

    def par(s, t, cai=True, abre=(0, 0)):
        yb = .75
        s.copo.hide_render = False
        s.copo.location = (0, yb, 0)
        for e, c, sg, t0 in ((s.e1, s.c1, -1, -.10), (s.e2, s.c2, 1, .20)):
            e.mostra(True)
            c.mostra(True)
            u = (t - t0) / .36
            h = (4.2 * (1 - clamp(u) ** 2) if u < 1 else .10 * abs(math.sin((u - 1) * 3.4)) * math.exp(-(u - 1) * 2.4)) if cai else 0
            inc = math.radians(11.5) * sg + (.05 * math.exp(-max(0, u - 1) * 1.6) * math.sin((u - 1) * 8) if cai and u > 1 else 0)
            q = Quaternion((0, 0, 1), math.radians(-7 * sg)) @ Quaternion((0, 1, 0), inc)
            pe = Vector((-.10 * sg, yb + .12 * sg, .30 + h))
            topo = pe + q @ Vector((0, 0, 3.74))
            e.poe(topo, q)
            c.poe(topo + q @ Vector((0, 0, .02)), q, abre=abre[0 if sg < 0 else 1],
                  balanco=.10 * math.exp(-max(0, u - 1) * 1.5) * math.sin(u * 7) if cai and u > 0 else 0)

    def tomadaD(s, t):
        s.par(t)
        k = suave(t / 2.5)
        s.mira(-20 + 26 * k, 14 - 5 * k, 11.6 - 1.4 * k, (-.36, .75, 2.10 + .45 * k), 60, 0, .2)

    def tomadaE(s, t):
        ab = []
        for a in (2.0, 2.45):
            u = t - a
            ab.append(30 * (suave(u / .2) if u < .32 else 1 - clamp((u - .32) / .07) ** 2) if 0 <= u < .4 else 0)
        s.par(9, False, ab)
        c = t + .5
        q_ = clamp(c * FPS, 0, len(s.traj) - 1)
        a = int(q_)
        P = s.traj[a] * (1 - (q_ - a)) + s.traj[min(a + 1, len(s.traj) - 1)] * (q_ - a)
        for p, x, tn in zip(s.chuva, P, s.nasce):
            for o in p["o"].children:
                o.hide_render = bool(c < tn + .02)
            p["o"].location = (x[0], x[1] - 1.5, x[2] - .12)
            p["o"].rotation_quaternion = Quaternion(p["eixo"], p["giro"] * max(0, x[2] - .6)) @ p["q"]
        k = sai(t / 4, 1.4)
        s.mira(24 - 40 * k, 13 - 2 * k, 13.6 - 1.0 * k, (-.18, .2, 2.50), 58, 0, .5)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
