"""Moedor de alho manual em 3D. Reusa ../manga/cena.py (que já traz potes e cereja)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector

_e = importlib.util.spec_from_file_location("manga3d", Path(__file__).resolve().parents[1] / "manga" / "cena.py")
G = importlib.util.module_from_spec(_e)
_e.loader.exec_module(G)
B, K = G.B, G.K
clamp, suave, sai, mat, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 330
CORTES = [("A", 0.0), ("B", 2.0), ("C", 3.5), ("D", 5.35), ("E", 7.0)]
NG = 8            # grade 8x8
LADO = .98        # abertura quadrada
PASSO = LADO / NG
TOPO = 1.06


def loft(nome, loops, m, pai, tampa0=True, tampa1=True, fecha=False, liso=35):
    V, F, n = [], [], 0
    for w, d, r, z in loops:
        p = B.rr(w, d, r, 20)
        n = len(p)
        V += [(x, y, z) for x, y in p]
    L = len(loops)
    for i in range(L if fecha else L - 1):
        a, b = i * n, ((i + 1) % L) * n
        F += [(a + j, a + (j + 1) % n, b + (j + 1) % n, b + j) for j in range(n)]
    if tampa0 and not fecha:
        F.append(tuple(reversed(range(n))))
    if tampa1 and not fecha:
        F.append(tuple(range((L - 1) * n, L * n)))
    o = obj(nome, V, F, m, liso)
    o.parent = pai
    return o


def caixas(nome, lista, m, pai):
    """Várias caixas (cx, cy, cz, sx, sy, sz) numa malha só."""
    V, F = [], []
    for cx, cy, cz, sx, sy, sz in lista:
        b = len(V)
        V += [(cx + i * sx / 2, cy + j * sy / 2, cz + k * sz / 2) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
        F += [tuple(b + q for q in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    o = obj(nome, V, F, m, 0)
    o.parent = pai
    return o


def materiais():
    M = {}
    M["verde"] = mat("verde", (.17, .335, .012), .30, Coat_Weight=.5, Coat_Roughness=.12)
    M["branco"] = mat("branco", (.90, .90, .88), .35)
    M["aco"] = mat("aco", (.62, .64, .67), .22, Metallic=1.0)
    M["claro"] = mat("claro", (.975, .985, .99), .02, True, Transmission_Weight=1.0, IOR=1.42)
    M["alho"] = mat("alho", (.93, .76, .42), .30, Coat_Weight=.5, Coat_Roughness=.12, Subsurface_Weight=.25, Subsurface_Scale=.06)
    M["cubo"] = mat("cubo", (.95, .82, .50), .28, Coat_Weight=.7, Coat_Roughness=.08, Subsurface_Weight=.2, Subsurface_Scale=.04)
    m = mat("casca", (.88, .82, .76), .5, Sheen_Weight=.2, Subsurface_Weight=.15, Subsurface_Scale=.05)
    nt = m.node_tree
    a, r = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes["Principled BSDF"]
    a.layer_name = "cor"
    nt.links.new(a.outputs[0], r.inputs["Base Color"])
    M["casca"] = m
    M["raiz"] = mat("raiz", (.42, .27, .13), .9)
    return M


def dente(m, sem):
    """Dente de alho descascado: gota curva com um lado chato."""
    rnd = random.Random(sem)
    est = [(-.27, .012, .02), (-.25, .075, .015), (-.17, .135, .0), (-.05, .165, -.01), (.07, .145, .0), (.17, .095, .03), (.25, .045, .07), (.29, .012, .09)]
    L, n, V, F = G.catmull(est, 5), 32, [], []
    for z, r, x in L:
        r = max(r, .004)
        for i in range(n):
            a = math.tau * i / n
            y = r * math.sin(a) * .92
            V.append((x + r * math.cos(a) * (1 if math.cos(a) > 0 else .62), y, z + .004 * math.sin(a * 5 + rnd.random())))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(L) - 1) for j in range(n)]
    F += [tuple(reversed(range(n))), tuple(range((len(L) - 1) * n, len(L) * n))]
    o = obj("dente", V, F, m, 180)
    me = o.data
    bpy.data.objects.remove(o)
    return me


def cabeca(M):
    """Cabeça de alho com gomos, listras roxas e raizinha."""
    est = [(-.80, .10, 0), (-.77, .42, 0), (-.60, .80, 0), (-.30, 1.0, 0), (.02, .98, 0), (.32, .76, 0), (.55, .44, 0), (.74, .22, 0), (.98, .15, 0), (1.22, .13, 0), (1.30, .02, 0)]
    L, n, V, F, C = G.catmull(est, 6), 160, [], [], []
    for z, r, _ in L:
        g = clamp((.72 - z) / .9) * clamp((z + .85) / .3)
        for i in range(n):
            a = math.tau * i / n
            s = abs(math.sin(a * 4.5 + .25 * z))
            k = r * (1 + .13 * g * (s ** .55 - .75) + .006 * math.sin(a * 37))
            V.append((k * math.cos(a), k * math.sin(a), z))
            l = max(0, math.sin(a * 31 + 1.7 * math.sin(a * 7) + z * 1.2)) ** 3 * .5 * clamp(g * 1.3)
            C.append((.66 - .30 * l, .58 - .42 * l, .50 - .22 * l, 1))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(L) - 1) for j in range(n)]
    F += [tuple(reversed(range(n))), tuple(range((len(L) - 1) * n, len(L) * n))]
    o = obj("cabeca", V, F, M["casca"], 180)
    me = o.data
    at = me.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
    for i, c in enumerate(C[:len(me.vertices)]):
        at.data[i].color = c
    bpy.data.objects.remove(o)
    return me


class Moedor:
    def __init__(s, M):
        s.r = vazio("moedor")
        s.copo, s.meio, s.eixo = vazio("copo", s.r), vazio("meio", s.r), vazio("eixo", None)
        c = lambda r, z: (2 * r, 2 * r, r, z)
        q = lambda l, z: (l, l, .07, z)
        s.vidro = loft("vidro", [c(.62, .0), c(.80, .035), c(.90, .14), c(.93, .30), c(.93, .70), c(.88, .70), c(.88, .30), c(.85, .17), c(.76, .09), c(.60, .07)], M["claro"], s.copo, liso=60)
        loft("anel", [q(LADO, .66), c(.94, .66), c(.99, .68), c(1.0, .74), c(1.0, .98), c(.975, 1.03), c(.93, TOPO), q(LADO + .06, TOPO), q(LADO, TOPO - .05)], M["verde"], s.meio, fecha=True, liso=32)
        g = [((i - NG / 2) * PASSO, 0, .93, .017, LADO, .10) for i in range(NG + 1)] + [(0, (i - NG / 2) * PASSO, .93, LADO, .017, .10) for i in range(NG + 1)]
        caixas("grade", g, M["aco"], s.meio)
        # dobradiça
        s.eixo.parent = s.meio
        s.eixo.location = (0, 1.0, TOPO + .02)
        caixas("orelha", [(-.27, 1.0, TOPO - .03, .16, .16, .16), (.27, 1.0, TOPO - .03, .16, .16, .16)], M["verde"], s.meio)
        s.tampa = vazio("tampa", s.eixo)
        s.tampa.location = (0, -1.0, 0)
        loft("casco", [c(.92, .0), c(.975, .025), c(1.0, .08), c(.99, .16), c(.93, .25), c(.78, .33), c(.52, .38), c(.25, .40), c(.04, .405)], M["verde"], s.tampa, liso=60)
        caixas("aba", [(0, 1.0, .03, .34, .16, .14)], M["verde"], s.tampa)
        loft("moldura", [q(LADO + .02, .0), q(LADO + .02, -.035), q(LADO - .06, -.045)], M["branco"], s.tampa)
        d = PASSO - .040
        caixas("pinos", [((i - (NG - 1) / 2) * PASSO, (j - (NG - 1) / 2) * PASSO, -.11, d, d, .15) for i in range(NG) for j in range(NG)], M["verde"], s.tampa)
        for o in (s.r, s.copo, s.meio, s.eixo, s.tampa):
            o.rotation_mode = "QUATERNION"
        s.abre(0)

    def abre(s, graus):
        s.eixo.rotation_quaternion = Quaternion((1, 0, 0), -math.radians(graus))

    def todos(s):
        return [o for o in s.r.children_recursive if o.type == "MESH"]


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.50, .034, .036, 1)
    nt["Roughness"].default_value = .38
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.95, .80, .76, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .50, .22), 560
    l["contra"].color, l["lado"].color = (1, .86, .70), (1, .93, .88)
    l["chave"].energy = 600


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.m = Moedor(M)
        rnd = random.Random(5)
        s.dentes = []
        for i, (x, y, a) in enumerate(((-.24, -.12, 20), (.20, -.20, 160), (.02, .22, 95))):
            o = poe_malha("dente", dente(M["alho"], i), None, None)
            o.rotation_mode = "QUATERNION"
            q = Euler((math.radians(86), 0, math.radians(a))).to_quaternion()
            o.scale = (1.22,) * 3
            s.dentes.append((o, Vector((x, y, TOPO + .10)), q))
        # cubinhos no copo
        ms = []
        for k in range(5):
            bpy.ops.mesh.primitive_cube_add(size=1)
            o = bpy.context.object
            for v in o.data.vertices:
                v.co = Vector([c * rnd.uniform(.84, 1.12) for c in v.co])
            o.data.materials.append(M["cubo"])
            b = o.modifiers.new("b", "BEVEL")
            b.width, b.segments = .10, 2
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            me.shade_smooth()
            ms.append(me)
            bpy.data.objects.remove(o)
        s.cubos = []
        for i in range(330):
            o = poe_malha("cubo", ms[i % 5], None, None)
            o.rotation_mode = "QUATERNION"
            u = i / 330
            r, a = .74 * math.sqrt(rnd.random()), rnd.uniform(0, math.tau)
            z = .13 + .40 * u * (1.18 - .30 * (r / .74) ** 2)
            r *= min(1, .78 + 1.2 * (z - .1))
            c = ((rnd.randrange(NG) - (NG - 1) / 2) * PASSO, (rnd.randrange(NG) - (NG - 1) / 2) * PASSO)
            e = rnd.uniform(.35, 1.25)
            s.cubos.append(dict(o=o, p=Vector((r * math.cos(a), r * math.sin(a), z)), ini=Vector((*c, .86)), t=.02 + .42 * u + rnd.uniform(0, .06),
                                q=Quaternion((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)), rnd.uniform(0, 6)), e=.098 * rnd.uniform(.85, 1.15),
                                eixo=Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), w=rnd.uniform(-12, 12),
                                v=Vector((math.cos(a) * e, math.sin(a) * e, rnd.uniform(5.2, 9.2))), t2=.10 * (1 - u) + rnd.uniform(0, .10)))
        # palitos saindo da grade (cena B)
        s.pal = []
        for i in range(NG):
            for j in range(NG):
                x, y = (i - (NG - 1) / 2) * PASSO, (j - (NG - 1) / 2) * PASSO
                fora = math.hypot(x + .02, y) > .47 + rnd.uniform(-.05, .05)
                for k in range(5):
                    o = poe_malha("palito", ms[rnd.randrange(5)], None, None)
                    o.rotation_mode = "QUATERNION"
                    s.pal.append(dict(o=o, x=x, y=y, k=k, fora=fora, d=rnd.uniform(0, .10), v=rnd.uniform(.85, 1.15),
                                      eixo=Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), w=rnd.uniform(-9, 9), dx=rnd.uniform(-.5, .5), dy=rnd.uniform(-.5, .5)))
        # chuva de cabeças de alho
        cab = cabeca(M)
        nn = 15
        s.esc = [rnd.uniform(.34, .43) for _ in range(nn)]
        raios = [.98 * e for e in s.esc]
        s.nasce = [1.5 * i / nn + rnd.uniform(0, .05) for i in range(nn)]
        s.traj = B.simula((4.6, 2.5, 9), raios, s.nasce, 4.6, 21)
        s.chuva = []
        for i in range(nn):
            v = vazio("cv")
            v.rotation_mode = "QUATERNION"
            o = poe_malha("cb", cab, None, v)
            o.scale = (s.esc[i],) * 3
            s.chuva.append(dict(v=v, o=o, q=Euler((rnd.uniform(-1.3, 1.3), rnd.uniform(-1.3, 1.3), rnd.uniform(0, 6))).to_quaternion(),
                                e=Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), .2)).normalized(), w=rnd.uniform(-5, 5)))
        s.enf = []
        for i, (x, y, r, a) in enumerate(((-1.62, .75, .50, .5), (1.68, .95, .55, 2.0))):
            o = poe_malha("cb0", cab, None, None)
            o.scale, o.location, o.rotation_euler = (r,) * 3, (x, y, .80 * r), Euler((0, 0, a))
            s.enf.append(o)

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in [*s.m.todos(), *[d[0] for d in s.dentes], *[c["o"] for c in s.cubos], *[p["o"] for p in s.pal], *[c["o"] for c in s.chuva], *s.enf]:
            o.hide_render = True
        s.m.r.location, s.m.r.scale, s.m.r.rotation_quaternion = (0, 0, 0), (1, 1, 1), Quaternion()
        s.m.meio.location, s.m.meio.rotation_quaternion = (0, 0, 0), Quaternion()
        s.m.copo.location, s.m.copo.rotation_quaternion = (0, 0, 0), Quaternion()
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.7):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = 1.1

    def liga(s, *l):
        for o in l:
            o.hide_render = False

    def cheio(s, balanco=0.0):
        for c in s.cubos:
            s.liga(c["o"])
            c["o"].location, c["o"].rotation_quaternion, c["o"].scale = c["p"] + Vector((0, 0, balanco * c["p"].z)), c["q"], (c["e"],) * 3

    def tomadaA(s, t):
        """Dentes na grade, tampa desce numa batida e o copo enche."""
        ti = .62
        s.liga(*s.m.todos(), *s.enf)
        if t < ti:
            # respira pra trás e desce acelerando
            a = 82 + 10 * math.sin(math.pi * clamp(t / .42)) if t < .42 else 82 * (1 - clamp((t - .42) / (ti - .42)) ** 2.2)
        else:
            a = 5 * math.exp(-(t - ti) * 9) * abs(math.sin((t - ti) * 22))
        s.m.abre(a)
        d = t - ti
        am = 1 - .13 * math.exp(-d * 8) * math.cos(d * 27) if d > 0 else 1
        s.m.r.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)
        if d < 0:
            for o, p, q in s.dentes:
                s.liga(o)
                o.location, o.rotation_quaternion = p, q
        else:
            for c in s.cubos:
                tt = d - c["t"]
                if tt < 0:
                    continue
                s.liga(c["o"])
                cai = c["ini"].z - c["p"].z
                tq = math.sqrt(2 * cai / 26)
                u = min(1, tt / tq)
                z = c["ini"].z - 13 * min(tt, tq) ** 2
                if tt > tq:
                    b = tt - tq
                    z = c["p"].z + max(0, .9 * b - 13 * b * b)
                h = clamp(tt / (tq + .1))
                c["o"].location = Vector((c["ini"].x + (c["p"].x - c["ini"].x) * h, c["ini"].y + (c["p"].y - c["ini"].y) * h, z))
                c["o"].rotation_quaternion = Quaternion().slerp(c["q"], h)
                c["o"].scale = (c["e"],) * 3
        k = suave(t / 2)
        tr = .06 * math.exp(-max(0, d) * 9) * math.sin(d * 90) if d > 0 else 0
        s.mira(-24 + 22 * k, 24 - 11 * k, 9.9 - 3.0 * k, (0, 0, 1.95 - .95 * k + tr), 62, 3 - 3 * k)

    def tomadaB(s, t):
        """Por baixo da grade: o alho atravessa em palitos e cai em cubos."""
        z0 = 3.4
        s.m.r.location = (0, 0, z0)
        s.liga(*[o for o in s.m.todos() if o is not s.m.vidro])
        s.m.abre(0)
        base = z0 + .885
        L = PASSO * .98
        for p in s.pal:
            if p["fora"]:
                continue
            solta = .72 + p["d"] * 4.2
            ex = 5 * L * (1 - (1 - clamp((t - .06 - p["d"]) / .62)) ** 2) * p["v"]
            z = base + L * (p["k"] + .5) - ex + .0
            if z > base + .10:
                continue
            s.liga(p["o"])
            o = p["o"]
            o.scale = (PASSO * .80, PASSO * .80, L * .97)
            tt = t - solta
            if tt > 0:
                o.location = (p["x"] + p["dx"] * tt, p["y"] + p["dy"] * tt, z - 6.5 * tt * tt * (1.25 - .06 * p["k"]))
                o.rotation_quaternion = Quaternion(p["eixo"], p["w"] * tt)
            else:
                o.location, o.rotation_quaternion = (p["x"], p["y"], z), Quaternion()
        k = suave(t / 1.5)
        s.mira(-14 + 30 * k, -24 + 6 * k, 6.9 - .4 * k, (0, 0, z0 + .45), 60, -4 + 7 * k, .9)

    def tomadaC(s, t):
        """Volta completa com a tampa abrindo: dá pra ver pinos, grade e copo cheio."""
        s.liga(*s.m.todos())
        s.cheio()
        s.m.abre(104 * min(1.12, B.mola(max(0, t - .12) * 1.25, 5, 1.1)))
        k = suave(t / 1.85)
        s.m.r.rotation_quaternion = Quaternion((0, 0, 1), math.radians(-34 + 62 * k))
        s.m.r.location = (0, 0, .0)
        s.mira(-6 + 10 * k, 21 - 5 * k, 8.4 - .6 * k, (0, .1, 1.16), 60, 0)

    def tomadaD(s, t):
        """O topo sobe e o alho picado pula pra fora do copo, tipo pipoca."""
        s.liga(*s.m.todos())
        s.m.abre(0)
        u = B.mola(t * 1.3, 5, 1.0)
        s.m.meio.location = (0, 0, 2.05 * u)
        s.m.meio.rotation_quaternion = Quaternion((0, 0, 1), 1.1 * u) @ Quaternion((1, 0, 0), .20 * u)
        am = 1 + .10 * math.exp(-t * 6) * math.cos(t * 25)
        s.m.copo.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)
        for i, c in enumerate(s.cubos):
            s.liga(c["o"])
            o, tt = c["o"], t - c["t2"] - .05
            o.scale = (c["e"],) * 3
            if i < 150 or tt <= 0:
                o.location, o.rotation_quaternion = c["p"], c["q"]
                continue
            v, g, piso = c["v"] * .62, 15.0, .05
            p = c["p"] + v * tt - Vector((0, 0, g / 2 * tt * tt))
            r0 = math.hypot(p.x, p.y)
            desce = v.z - g * tt < 0
            if desce and r0 < .80 and p.z < .44:         # volta pro copo
                p.z = .44
            if r0 >= .80 and p.z < piso:
                # quica uma vez no chão
                tc = (v.z + math.sqrt(v.z ** 2 + 2 * g * (c["p"].z - piso))) / g
                b = tt - tc
                p.z = piso + max(0, 1.3 * b - g / 2 * b * b)
            if .80 <= r0 < 1.02 and p.z < .78:           # não atravessa a parede
                f_ = 1.04 / r0
                p.x, p.y = p.x * f_, p.y * f_
            o.location = p
            o.rotation_quaternion = Quaternion(c["eixo"], c["w"] * min(tt, 1.1)) @ c["q"]
        k = suave(t / 1.65)
        s.mira(16 - 24 * k, 14 + 3 * k, 8.8 + .5 * k, (0, 0, 1.50), 60, 0)

    def tomadaE(s, t):
        """Chuva de cabeças de alho; a tampa bate palma."""
        s.liga(*s.m.todos())
        c = t + .45
        bate = 0
        for tb in (1.55, 2.15):
            u = (t - tb) / .42
            if 0 < u < 1:
                bate = 58 * math.sin(math.pi * u) ** .8
        s.m.abre(bate)
        am = 1
        for tb in (1.97, 2.57):
            if t > tb:
                am -= .09 * math.exp(-(t - tb) * 8) * math.cos((t - tb) * 26)
        s.m.r.location = (0, 1.0, 0)
        s.m.r.scale = (1.12 / math.sqrt(am), 1.12 / math.sqrt(am), 1.12 * am)
        s.m.r.rotation_quaternion = Quaternion((0, 0, 1), math.radians(-16 + 9 * t))
        for x in s.cubos:
            s.liga(x["o"])
            p = Quaternion((0, 0, 1), math.radians(-16 + 9 * t)) @ x["p"]
            x["o"].location, x["o"].rotation_quaternion, x["o"].scale = Vector((p.x * 1.12, 1.0 + p.y * 1.12, p.z * 1.12)), x["q"], (x["e"] * 1.12,) * 3
        q_ = clamp(c * FPS, 0, len(s.traj) - 1)
        i0 = int(q_)
        P = s.traj[i0] * (1 - (q_ - i0)) + s.traj[min(i0 + 1, len(s.traj) - 1)] * (q_ - i0)
        for x, p, tn in zip(s.chuva, P, s.nasce):
            x["o"].hide_render = bool(c < tn + .02)
            x["v"].location = (p[0], p[1] - 1.45, p[2] - .14)
            x["v"].rotation_quaternion = Quaternion(x["e"], x["w"] * max(0, .75 - (c - tn)) ** 2) @ x["q"]
        k = sai(t / 4, 1.4)
        s.mira(20 - 34 * k, 19 - 3 * k, 11.0 - 1.1 * k, (0, 0, 1.22), 58)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
