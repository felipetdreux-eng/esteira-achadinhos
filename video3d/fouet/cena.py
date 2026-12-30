"""Mini fouet de inox com cabo de madeira, formato absurdo: o grumo do achocolatado vira planeta. Reusa ../alho/cena.py.
Copo em GX, potinho do fouet em PX; o fouet nasce de cabeça pra baixo (ponta do arame em z=0, cabo pra cima)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector, noise

_e = importlib.util.spec_from_file_location("alho3d", Path(__file__).resolve().parents[1] / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K = H.B, H.K
clamp, suave, sai, mat, obj, vazio, poe_malha, mola = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha, B.mola

FPS = 30
TOTAL = 372
CORTES = [("A", 0.0), ("Z", 1.9), ("B", 3.9), ("C", 5.0), ("D", 7.0), ("E", 9.2)]
GX, PX = Vector((-.45, 0, 0)), Vector((1.16, .30, 0))
NIVEL, ALT = 1.60, 2.0
COMP = 3.2                                       # fouet de 18 cm; copo de 11 cm
c_ = lambda r, z: (2 * r, 2 * r, r, z)
fora = lambda z: .72 + .08 * z                   # raio de fora do copo
dentro = lambda z: fora(z) - .045
qz = lambda a: Quaternion((0, 0, 1), a)


def liga_cor(m, nome="cor"):
    nt = m.node_tree
    a = nt.nodes.new("ShaderNodeVertexColor")
    a.layer_name = nome
    nt.links.new(a.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def bump(m, escala, forca, dist, tipo="ShaderNodeTexNoise", eixo=None):
    nt = m.node_tree
    co, tx, bu = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new(tipo), nt.nodes.new("ShaderNodeBump")
    tx.inputs["Scale"].default_value = escala
    if eixo:
        tx.bands_direction = eixo
    nt.links.new(co.outputs["Object"], tx.inputs["Vector"])
    nt.links.new(tx.outputs["Fac" if "Fac" in tx.outputs else 0], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = forca, dist
    nt.links.new(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m


def materiais():
    M = {}
    M["vidro"] = mat("vidro", (.97, .985, .98), .01, True, Transmission_Weight=1.0, IOR=1.40)
    M["vidrinho"] = mat("vidrinho", (.85, .93, .90), .03, Alpha=.16, Coat_Weight=1.0, Coat_Roughness=.02)
    M["inox"] = mat("inox", (.36, .37, .39), .20, Metallic=.95)
    M["haste"] = bump(mat("haste", (.33, .34, .36), .26, Metallic=.95), 16, .55, .012, "ShaderNodeTexWave", "Z")
    m = mat("faia", (.70, .43, .20), .45, Coat_Weight=.18, Coat_Roughness=.3)
    nt = m.node_tree
    co, mp, no, rp = (nt.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeValToRGB"))
    mp.inputs["Scale"].default_value = (17, 17, 1.6)
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 1.4, 6
    e = rp.color_ramp.elements
    e[0].position, e[1].position = .32, .70
    e[0].color, e[1].color = (.46, .235, .085, 1), (.70, .42, .19, 1)
    nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs[0], no.inputs["Vector"])
    nt.links.new(no.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    M["faia"] = m
    M["grumo"] = bump(liga_cor(mat("grumo", (.1, .04, .02), .85, Sheen_Weight=.10)), 9, .5, .035)
    M["leite"] = liga_cor(mat("leite", (.5, .3, .2), .16, Coat_Weight=.6, Coat_Roughness=.06, Subsurface_Weight=.12, Subsurface_Scale=.06))
    M["gota"] = mat("gota", (.26, .11, .045), .14, Coat_Weight=.8, Coat_Roughness=.05)
    M["bolha"] = mat("bolha", (.72, .46, .27), .08, Alpha=.34, Coat_Weight=1.0, Coat_Roughness=.03)
    M["bisc"] = bump(mat("bisc", (.62, .33, .105), .75), 7, .5, .03)
    M["pingo"] = mat("pingo", (.075, .028, .012), .35, Coat_Weight=.3)
    M["marsh"] = mat("marsh", (.88, .74, .72), .7, Subsurface_Weight=.3, Subsurface_Scale=.1)
    M["marsh2"] = mat("marsh2", (.84, .36, .40), .7, Subsurface_Weight=.3, Subsurface_Scale=.1)
    M["acucar"] = bump(mat("acucar", (.88, .87, .84), .55), 30, .5, .02)
    M["miolo"], M["crosta"] = bump(mat("miolo", (.78, .52, .24), .85), 12, .5, .03), mat("crosta", (.36, .14, .035), .7)
    return M


def grumo(M, sem, sub=4, crat=9):
    """Bola de achocolatado seco: ruído, crateras e pó mais claro nos altos. Raio ~1."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1)
    o = bpy.context.object
    me = o.data
    rnd = random.Random(sem)
    n = len(me.vertices)
    P = np.empty(n * 3)
    me.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    d = Vector((sem * 7.3, sem * 3.1, 0))
    a = np.array([noise.fractal(Vector(p) * 1.25 + d, 1, 2, 3) for p in P])
    b = np.array([noise.fractal(Vector(p) * 4.2 + d, .9, 2.1, 5) for p in P])
    r = 1 + .085 * a + .040 * b
    fundo = np.zeros(n)
    for _ in range(crat):
        c = np.array((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)))
        c /= np.linalg.norm(c)
        q = np.linalg.norm(P - c, axis=1) / (rnd.uniform(.16, .46) if sub > 5 else rnd.uniform(.25, .5))
        k = np.where(q < 1, -(1 - q ** 2.6) * .10, 0) + .045 * np.exp(-((q - 1.08) / .17) ** 2)
        r += k * (.8 if sub > 5 else 1)
        fundo = np.maximum(fundo, np.clip(1.15 - q, 0, 1))
    r /= r.max()
    me.vertices.foreach_set("co", (P * r[:, None]).ravel())
    u = np.clip(.42 + .75 * b + .35 * a - .55 * fundo, 0, 1)[:, None]
    C = np.array((.060, .021, .009)) * (1 - u) + np.array((.235, .098, .040)) * u
    me.color_attributes.new("cor", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[C, np.ones(n)].astype("f4").ravel())
    me.shade_smooth()
    me.materials.append(M["grumo"])
    bpy.data.objects.remove(o)
    return me


class Fouet:
    def __init__(s, M):
        s.r = vazio("fouet")
        for k in range(4):
            a = math.pi * k / 4 + .2
            est = [(.022, .93), (.030, .84), (.095, .70), (.190, .50), (.232, .33), (.200, .15), (.105, .035)]
            p = [(x, z) for x, z in est] + [(0, .010 * k)] + [(-x, z) for x, z in reversed(est)]
            q = []
            for i in range(len(p) - 1):          # catmull 2D
                p0, p1, p2, p3 = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]
                for j in range(7):
                    u = j / 7
                    q.append(tuple(.5 * (2 * p1[c] + (p2[c] - p0[c]) * u + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * u * u + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * u ** 3) for c in (0, 1)))
            q.append(p[-1])
            K.tubo("arame", [(x * math.cos(a), x * math.sin(a), z) for x, z in q], .0125, M["inox"], s.r)
        K.tubo("anel", [(.062 * math.cos(math.tau * k / 24), .062 * math.sin(math.tau * k / 24), .80) for k in range(25)], .015, M["inox"], s.r)
        H.loft("haste", [c_(.040, .84), c_(.044, .86), c_(.044, 2.0)], M["haste"], s.r, liso=60)
        H.loft("virola", [c_(.062, 1.93), c_(.068, 1.94), c_(.068, 2.03)], M["inox"], s.r, liso=40)
        H.loft("cabo", [c_(.066, 2.0), c_(.078, 2.02), c_(.100, 2.25), c_(.118, 2.55), c_(.120, 2.80), c_(.112, 3.0), c_(.095, 3.11), c_(.065, 3.17), c_(.02, COMP)], M["faia"], s.r, liso=60)
        s.pecas = [o for o in s.r.children_recursive if o.type == "MESH"]

    def poe(s, ponta, direcao, giro=0.0):
        """ponta = lado do arame; direcao = da ponta pro cabo."""
        s.r.location = ponta
        s.r.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(direcao).normalized()) @ qz(giro) if direcao[2] > -.99 else Quaternion((1, 0, 0), math.pi) @ qz(giro)

    def no_pote(s, sobe=0.0, inclina=0.0, giro=0.0, treme=0.0):
        """Em pé no potinho, arame pra cima. inclina>0 = debruça sobre o copo (graus)."""
        a = math.radians(-5 + inclina + treme)
        d = Vector((-math.sin(a), -.10 * math.sin(max(0, a)), math.cos(a))).normalized()
        base = PX + Vector((-.05, 0, .075 + sobe))
        s.r.location = base + d * COMP
        s.r.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d) @ Quaternion((1, 0, 0), math.pi) @ qz(giro)


def colher(M, pai=None):
    """Colher de chá: ponta em z=0, cabo pra cima; concha virada pra -y."""
    r = vazio("colher", pai)
    V, F, nu, nv = [], [], 60, 12
    for i in range(nu + 1):
        z = 2.95 * (i / nu) ** 1.25
        if z < .66:
            w = .205 * math.sqrt(max(0, 1 - ((z - .34) / .345) ** 2)) if z < .5 else 0
            w = max(w, .205 * math.sqrt(max(0, 1 - ((z - .34) / .40) ** 2)), .02)
        else:
            w = .042 + .035 * clamp((z - .9) / 2.0)
        if z >= .60:
            w = max(w, .042 + .035 * clamp((z - .9) / 2.0))
        fd = .115 * max(0, 1 - ((z - .33) / .36) ** 2)
        for j in range(nv + 1):
            x = -1 + 2 * j / nv
            V.append((w * x, fd * (1 - x * x) - .012 * x * x * (z > .7), z))
    F = [(i * (nv + 1) + j, i * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j) for i in range(nu) for j in range(nv)]
    o = obj("colher", V, F, M["inox"], 180)
    m = o.modifiers.new("s", "SOLIDIFY")
    m.thickness, m.offset = .026, 0
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = .008, 2
    o.parent = r
    return r, o


class Leite:
    """Achocolatado: tampo em anéis e lateral, com cor por vértice (leite + riscos de chocolate que viram um tom só)."""
    NR, NA, NZ = 50, 260, 80

    def __init__(s, M):
        A = np.arange(s.NA) * math.tau / s.NA
        F, n = [], s.NA
        L = s.NR + s.NZ
        for i in range(L - 1):
            for j in range(n):
                F.append((i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n))
        s.ca, s.sa, s.A, s.L = np.cos(A), np.sin(A), A, L
        s.o = obj("agua_leite", [(0, 0, 0)] * 0 or [(i * .001 + 1, j * .001, i * .01) for i in range(L) for j in range(n)], F, M["leite"], 180)
        s.o.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")

    @staticmethod
    def ruido(x, y, z):
        a = np.sin(1.7 * x + 2.3 * np.sin(1.3 * y + z) + .7)
        b = np.sin(2.1 * y + 1.9 * np.sin(1.6 * x - 1.2 * z) + 1.9)
        c = np.sin(3.3 * (x - y) + 2.2 * a + 1.5 * z)
        return (a + b + .8 * c) / 2.8

    def forma(s, h, mix, gira, espuma=0.0, nivel=NIVEL):
        """h(x, y, r) -> altura extra; mix 0 = mal mexido, 1 = liso."""
        R = dentro(nivel) + .003
        rt = R * (np.arange(s.NR) / (s.NR - 1)) ** .85
        rt[0] = .002
        X, Y = rt[:, None] * s.ca, rt[:, None] * s.sa
        r = np.broadcast_to(rt[:, None], X.shape)
        Z = nivel + h(X, Y, r) + .022 * np.exp(-(R - r) / .035)
        zb = np.linspace(0, 1, s.NZ + 1)[1:]
        borda = Z[-1]
        Zs = borda[None] * (1 - zb[:, None]) + .15 * zb[:, None]
        Rs = dentro(Zs) + .003
        X, Y, Z = np.r_[X, Rs * s.ca], np.r_[Y, Rs * s.sa], np.r_[Z, Zs]
        s.o.data.vertices.foreach_set("co", np.stack((X, Y, Z), -1).astype("f4").ravel())
        # cor: mármore torcido pelo giro
        rr = np.hypot(X, Y)
        an = np.arctan2(Y, X) - gira * (1.15 - .75 * rr / R) + 1.6 * (NIVEL - Z)
        f = s.ruido(3.1 * rr * np.cos(an) * 1.2, 3.1 * rr * np.sin(an) * 1.2, 2.2 * Z)
        u = np.clip((f + .10) / .55, 0, 1)
        u = u * u * (3 - 2 * u)
        leite, choco, liso, creme = (np.array(c) for c in ((.70, .50, .345), (.150, .055, .022), (.205, .080, .030), (.47, .255, .125)))
        C = leite * (1 - u[..., None]) + choco * u[..., None]
        C = C * (1 - mix) + liso * mix
        if espuma > 0:
            e = np.clip((rr / R - .72) / .2, 0, 1) * np.clip((Z - nivel + .16) / .07, 0, 1) + .55 * np.clip((s.ruido(5 * rr * np.cos(an), 5 * rr * np.sin(an), 0 * Z) - .25) / .4, 0, 1) * (Z > nivel - .14)
            e = np.clip(e, 0, 1)[..., None] * espuma
            C = C * (1 - e) + creme * e
        s.o.data.color_attributes["cor"].data.foreach_set("color", np.concatenate((C, np.ones(C.shape[:2] + (1,))), -1).astype("f4").ravel())
        s.o.data.update()
        s.o.hide_render = False


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.060, .078, .030, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .97, .90, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.95, 1, .55), 300
    l["contra"].color, l["lado"].color = (1, .95, .85), (1, .97, .93)
    l["chave"].energy, l["contra"].energy = 560, 560


class Filme:
    CAM0 = (-6, 17, 11.7, (.04, 0, 1.60))        # câmera do quadro 0 e do último

    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        rnd = random.Random(11)
        s.copo = vazio("copo")
        s.vid = [H.loft("vidro", [c_(.60, 0), c_(.69, .012), c_(fora(.05), .05), *[c_(fora(z), z) for z in (.4, .9, 1.4, 1.9)], c_(fora(2) - .006, 1.985), c_(fora(2) - .022, ALT), c_(dentro(2) + .006, 1.985),
                                  *[c_(dentro(z), z) for z in (1.9, 1.4, .9, .4, .2)], c_(.60, .15), c_(.05, .14)], M["vidro"], s.copo, liso=60)]
        s.pote = vazio("pote")
        s.pote.location = PX
        s.vid2 = [H.loft("potinho", [c_(.24, 0), c_(.275, .015), c_(.29, .06), c_(.29, .90), c_(.277, .92), c_(.262, .90), c_(.262, .08), c_(.22, .055), c_(.02, .05)], M["vidrinho"], s.pote, liso=60)]
        s.f = Fouet(M)
        s.col, s.colm = colher(M)
        s.leite = Leite(M)
        s.leite.o.parent = s.copo
        ms = [grumo(M, i + 1) for i in range(6)]
        s.planeta = poe_malha("planeta", grumo(M, 20, 7, 34), None, None)
        s.planeta.rotation_mode = "QUATERNION"
        # grumos do copo: ângulo em relação à colher, raio do lugar, altura, tamanho, hora de brotar
        s.gr = []
        for i, (a, r, z, e, t0) in enumerate(((0, 0, .04, .275, -.42), (78, .50, .03, .205, -.30), (186, .50, .02, .215, -.20), (240, .51, .04, .20, -.12),
                                              (132, .51, .02, .20, .42), (290, .51, .03, .185, .85), (105, .42, .36, .19, 1.35), (213, .42, .36, .195, 2.12), (159, .42, .37, .18, 2.45), (265, .42, .36, .18, 2.78), (190, .02, .50, .20, 3.15))):
            o = poe_malha("grumo", ms[i % 6], None, None)
            o.rotation_mode = "QUATERNION"
            s.gr.append(dict(o=o, a=math.radians(a), r=r, z=z, e=e, t0=t0, q=Quaternion((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)), rnd.uniform(0, 6)), eixo=Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), f=rnd.uniform(0, 6)))
        s.mig = []
        for i in range(34):                       # farelos: pedaços na hora de bater
            o = poe_malha("farelo", ms[i % 6], None, None)
            o.rotation_mode = "QUATERNION"
            s.mig.append(dict(o=o, a=rnd.uniform(-1.2, 1.2), r=rnd.uniform(.12, .62), e=rnd.uniform(.35, .60), d=rnd.uniform(.22, .55), q=Quaternion((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)), rnd.uniform(0, 6))))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1)
        o = bpy.context.object
        bola = o.data
        bola.shade_smooth()
        bpy.data.objects.remove(o)
        g, b = bola.copy(), bola.copy()
        g.materials.append(M["gota"])
        b.materials.append(M["bolha"])
        s.gotas = [dict(o=poe_malha("gota", g, None, None), a=rnd.uniform(0, math.tau), v=rnd.uniform(.3, 1.5), vz=rnd.uniform(1.8, 4.6), r=rnd.uniform(.018, .050), t=rnd.uniform(0, .05), u=rnd.random(), k=rnd.random()) for _ in range(90)]
        s.bol = []
        for i in range(130):
            a = rnd.uniform(0, math.tau)
            r = dentro(NIVEL) - rnd.uniform(.03, .16) if i % 3 else .50 * math.sqrt(rnd.random())
            s.bol.append(dict(o=poe_malha("bolha", b, None, s.copo), a=a, r=r, e=rnd.uniform(.009, .027), t=rnd.uniform(0, .5)))
        # o que entra em órbita
        s.orb = []

        def entra(nome, faz, raio, fase, inc, vel, e=1.0):
            v = vazio(nome)
            faz(v)
            s.orb.append(dict(v=v, p=[x for x in v.children_recursive if x.type == "MESH"], r=raio, f=fase, i=inc, w=vel, e=e, eixo=Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), g=rnd.uniform(1.2, 2.6)))

        def bisc(v):
            H.loft("bisc", [c_(.27, -.045), c_(.31, -.02), c_(.31, .015), c_(.27, .05), c_(.10, .065)], M["bisc"], v, liso=70)
            for k in range(9):
                a, r = k * 2.4, .055 + .19 * math.sqrt(k / 9)
                H.loft("pingo", [c_(.042, .035), c_(.036, .072), c_(.012, .088)], M["pingo"], v, liso=70).location = (r * math.cos(a), r * math.sin(a), 0)

        def marsh(c):
            return lambda v: H.loft("marsh", [c_(.11, -.13), c_(.145, -.115), c_(.15, 0), c_(.145, .115), c_(.11, .13)], M[c], v, liso=70)

        def cubo(v):
            x = H.caixas("cubo", [(0, 0, 0, .21, .21, .21)], M["acucar"], v)
            m = x.modifiers.new("b", "BEVEL")
            m.width, m.segments = .025, 3

        def torrada(v):
            H.loft("miolo", [(.60, .60, .13, -.055), (.60, .60, .13, .055)], M["miolo"], v, liso=40)
            H.loft("crosta", [(.60, .60, .13, -.055), (.66, .66, .15, -.05), (.66, .66, .15, .05), (.60, .60, .13, .055)], M["crosta"], v, tampa0=False, tampa1=False, liso=40)

        def lua(i):
            return lambda v: poe_malha("lua", ms[i], None, v)
        colm = lambda v: poe_malha("colher2", s.colm.data, M["inox"], v, (0, 0, -.87), .60).modifiers.new("s", "SOLIDIFY").__setattr__("thickness", .03)
        for k, (n, fz, r, e) in enumerate((("bisc", bisc, 2.12, 1.05), ("cubo", cubo, 2.02, 1), ("lua", lua(2), 2.10, .24), ("marsh", marsh("marsh"), 2.0, 1.1), ("torrada", torrada, 2.16, 1.0), ("cubo", cubo, 1.98, .9),
                                           ("marsh", marsh("marsh2"), 2.10, 1.1), ("colher", colm, 2.14, 1.0), ("lua", lua(4), 2.05, .17), ("bisc", bisc, 2.10, .95), ("cubo", cubo, 2.05, 1.0))):
            entra(n, fz, r, math.tau * k / 11, 0, 1.55, e)
        # anel de pó
        V, F = [], []
        for _ in range(3400):
            r, a, e = 1.52 + .26 * rnd.random() ** .8, rnd.uniform(0, math.tau), rnd.uniform(.009, .026)
            c = Vector((r * math.cos(a), r * math.sin(a), rnd.gauss(0, .012)))
            i = len(V)
            V += [c + Vector(p) * e for p in ((1, 0, 0), (-.5, .87, 0), (-.5, -.87, 0), (0, 0, 1.2), (0, 0, -1.2))]
            F += [(i, i + 1, i + 3), (i + 1, i + 2, i + 3), (i + 2, i, i + 3), (i + 1, i, i + 4), (i + 2, i + 1, i + 4), (i, i + 2, i + 4)]
        s.anel = obj("anelpo", V, F, mat("po", (.52, .27, .12), .8), 0)
        s.anel.rotation_mode = "QUATERNION"
        s.some = [*s.vid, *s.vid2, *s.f.pecas, s.colm, s.leite.o, s.planeta, s.anel, *[g["o"] for g in s.gr + s.mig + s.gotas + s.bol], *[p for o in s.orb for p in o["p"]]]

    # ------------------------------------------------------------ apoio
    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.some:
            o.hide_render = True
        s.copo.location, s.copo.rotation_quaternion, s.copo.scale = GX, Quaternion(), (1, 1, 1)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=2.2):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def respinga(s, d, c, i0, n, forca=1.0, larg=.1):
        for g in s.gotas[i0:i0 + n]:
            q = d - g["t"]
            if q < 0 or q > .7:
                continue
            r = larg + g["v"] * q * forca * .55
            z = c[2] + g["vz"] * forca * q - 8 * q * q
            if (r < .86 and z < NIVEL) or z < .02:
                continue
            if .70 < r + .03 < 1.0 and z < ALT + .05:
                continue
            g["o"].hide_render = False
            g["o"].location = (c[0] + r * math.cos(g["a"]), c[1] + r * math.sin(g["a"]), z)
            g["o"].scale = (g["r"],) * 3

    def espuma(s, q, t=0.0, afunda=lambda r: 0.0):
        for b in s.bol:
            u = clamp((q - b["t"]) / .4)
            if u <= 0:
                continue
            b["o"].hide_render = False
            a = b["a"] + t
            b["o"].location = (b["r"] * math.cos(a), b["r"] * math.sin(a), NIVEL + .008 + afunda(b["r"]) + (.012 if b["r"] > .6 else 0))
            b["o"].scale = (b["e"] * u,) * 3

    def teta(s, t):
        return -2.0 + math.tau * .95 * t

    def mexe(s, t, caido=0.0):
        """Colher rodando no copo; caido = quanto falta descer."""
        th = s.teta(t)
        u = Vector((math.cos(th), math.sin(th), 0))
        pe = GX + u * .24 + Vector((0, 0, .32 + caido))
        d = (u * .185 + Vector((0, 0, 1))).normalized()
        s.liga([s.colm])
        s.col.location = pe
        s.col.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d) @ qz(.35)

    def ondas(s, th, forca=1.0):
        def h(x, y, r):
            a = np.arctan2(y, x)
            return forca * (-.055 * (1 - (r / .8) ** 2) + .032 * r / .8 * np.cos(a - th - .5) + .014 * np.sin(2 * (a - th) + 9 * r))
        return h

    def lugar(s, g, t, th):
        a = th + g["a"]
        return GX + Vector((g["r"] * math.cos(a), g["r"] * math.sin(a), NIVEL + g["z"] + .012 * math.sin(t * 7 + g["f"])))

    # ------------------------------------------------------------ cenas
    def acaoA(s, t):
        """A colher mexe e os grumos vão brotando. Vale também pra t negativo (o fim do vídeo volta pra cá)."""
        th = s.teta(t)
        s.liga([*s.vid, *s.vid2, *s.f.pecas])
        s.mexe(t, 3.6 * clamp((-.22 - t) / .22) ** 1.4)
        susto = 0
        for i, g in enumerate(s.gr):
            d = t - g["t0"]
            if d < 0:
                continue
            u = mola(d * 1.9, 5, 1.4)
            s.liga([g["o"]])
            p = s.lugar(g, t, th)
            g["o"].location = p + Vector((0, 0, -.42 * (1 - min(1, d / .13)) ** 1 + (.30 * math.sin(math.pi * clamp(d / .30)) if g["z"] < .2 else .16 * math.sin(math.pi * clamp(d / .26)))))
            g["o"].scale = (g["e"] * max(.05, min(1, d / .10)) * (.94 + .06 * u),) * 3
            g["o"].rotation_quaternion = qz(th * .6) @ Quaternion(g["eixo"], 5 * math.exp(-d * 6)) @ g["q"]
            s.respinga(d, tuple(p), (i * 9) % 80, 10, .75, .16)
            if t > .2:
                susto += 7 * math.exp(-d * 9) * math.sin(d * 42)
        s.f.no_pote(treme=susto)
        return th

    def tomadaA(s, t):
        th = s.acaoA(t)
        s.leite.forma(s.ondas(th), 0, th * .8)
        k = suave(t / 1.9)
        az, el, di, al = s.CAM0
        s.mira(az + 9 * k, el + 4 * k, di - .9 * k, (al[0], 0, al[2] + .10 * k))

    def tomadaZ(s, t):
        """De perto: brota um atrás do outro até empilhar."""
        t0 = dict(CORTES)["Z"]
        th = s.acaoA(t + t0)
        for o in [*s.f.pecas, *s.vid2]:            # ficaria cortado na borda
            o.hide_render = True
        s.leite.forma(s.ondas(th), 0, th * .8)
        k = suave(t / 2)
        inc = 1 + .14 * max(0, math.sin((t - 1.55) * 16)) * (t > 1.55)      # o do meio começa a pulsar
        s.gr[0]["o"].scale = (s.gr[0]["e"] * inc,) * 3
        s.mira(14 - 24 * k, 31 - 7 * k, 7.9 - .5 * k, (GX.x + .12, 0, 1.92 + .10 * k), 62, 0, .3, 2.0)

    PASSOS = ((.06, .275, .50), (.42, .50, .84), (.80, .84, 1.22))

    def tomadaB(s, t):
        """O grumo do meio incha em três socos, espirra os outros e cospe a colher."""
        t0 = dict(CORTES)["B"]
        th = s.teta(t0)
        s.liga([*s.vid, *s.vid2, *s.f.pecas, s.planeta])
        R, am, bat = .275, 1.0, 0
        for ti, a, b in s.PASSOS:
            d = t - ti
            if d > 0:
                R = a + (b - a) * mola(d * 2.0, 5.5, 1.5)
                am -= .10 * math.exp(-d * 10) * math.cos(d * 36)
                bat += math.exp(-d * 9) * math.sin(d * 75)
        ri = dentro(2) - .01
        zc = NIVEL + .04 + .55 * (R - .275) if R < .62 else 0
        if R >= .62:
            zc = max(NIVEL + .04 + .55 * (R - .275), 2.03 + math.sqrt(max(0, (R * 1.0) ** 2 - ri ** 2)))
        s.copo.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)
        s.planeta.location = GX + Vector((0, 0, zc * am))
        s.planeta.scale = (R,) * 3
        s.planeta.rotation_quaternion = qz(.5 * t + .3) @ Quaternion((1, 0, 0), .25 * t)
        # os outros grumos voam
        for i, g in enumerate(s.gr[1:]):
            p = s.lugar(g, t0, th)
            ts = .10 if g["z"] > .2 else .44
            d = t - ts
            s.liga([g["o"]])
            u = p - GX
            a = math.atan2(u.y, u.x)
            if abs(a) < 1.15:                      # não bate no potinho
                a = math.copysign(1.15 + .4 * abs(a), a)
            if d <= 0:
                q = clamp(t / .3)
                g["o"].location = p + Vector((math.cos(a), math.sin(a), 0)) * .04 * q
                g["o"].rotation_quaternion = qz(th * .6) @ g["q"]
            else:
                v = 2.5 + .35 * (i % 3)
                vz, gr = 5.9 + .7 * (i % 4), 17.0
                z0, piso = p.z, g["e"] * .92
                tc = (vz + math.sqrt(vz * vz + 2 * gr * (z0 - piso))) / gr
                z = z0 + vz * d - gr / 2 * d * d if d < tc else piso + max(0, 1.9 * (d - tc) - gr / 2 * (d - tc) ** 2)
                dh = max(0, d - .10)                # sobe reto até passar da borda
                g["o"].location = Vector((p.x + math.cos(a) * v * dh, p.y + math.sin(a) * v * dh, z))
                g["o"].rotation_quaternion = Quaternion(g["eixo"], 9 * d) @ qz(th * .6) @ g["q"]
            g["o"].scale = (g["e"],) * 3
        # colher cuspida
        d = t - .42
        u = Vector((math.cos(th), math.sin(th), 0))
        dr = (u * .185 + Vector((0, 0, 1))).normalized()
        if d < .5:
            s.liga([s.colm])
            s.col.location = GX + u * (.24 + .12 * clamp(t / .4)) + Vector((0, 0, .32 + .12 * clamp(t / .3))) + dr * (15 * max(0, d))
            s.col.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(dr) @ qz(.35)
        for k, (ti, _, _) in enumerate(s.PASSOS[:2]):
            s.respinga(t - ti, (GX.x, 0, 1.75), 45 * k, 45, 1.15, .3)
        s.leite.forma(lambda x, y, r: -.02 + .03 * bat * np.cos(9 * r), 0, th * .8)
        s.f.no_pote(treme=4 * bat, inclina=-6 * suave(t / .9))
        k = suave(t / 1.2)
        s.mira(4 - 8 * k, 14 - 6 * k, 11.4 + 2.3 * k, (.0, 0, 1.85 + .30 * k + .05 * bat))

    def tomadaC(s, t):
        """Virou planeta: tem anel, lua e a mesa do café em órbita. No fim o fouet pula e ele murcha de medo."""
        dur = dict(CORTES)["D"] - dict(CORTES)["C"]
        tj = dur - .72                             # o fouet salta
        tm = tj + .30                              # o planeta murcha
        s.liga([*s.vid, *s.vid2, *s.f.pecas, s.planeta])
        m = clamp((t - tm) / .36)
        C = GX + Vector((.10, 0, 4.15 + .06 * math.sin(t * 2)))
        R = 1.36
        medo = clamp((t - tj - .08) / .1) * (1 - m)
        C += Vector((.045 * math.sin(t * 95), 0, .03 * math.sin(t * 120))) * medo
        fim = GX + Vector((0, 0, 1.72))
        P = C.lerp(fim, m * m)
        s.planeta.location = P
        s.planeta.scale = (R + (.26 - R) * (1 - (1 - m) ** 2.2),) * 3
        plano = Quaternion((0, 1, 0), math.radians(-19)) @ Quaternion((1, 0, 0), math.radians(17))
        s.planeta.rotation_quaternion = plano @ qz(.55 * t + 1)
        solta = t - tm
        if solta < .22:
            s.liga([s.anel])
            s.anel.location, s.anel.rotation_quaternion = C, plano @ qz(.9 * t)
            s.anel.scale = (1 - .8 * clamp(solta / .22),) * 3
        for o in s.orb:
            tt = min(t, tm)
            a = o["f"] + o["w"] * tt
            p = C + plano @ Vector((o["r"] * math.cos(a), o["r"] * math.sin(a), 0)) * (1.35 - .35 * sai(t / .5))
            if solta > 0:
                v = Vector((p.x - C.x, p.y - C.y, 0)).normalized() * 3.2
                p = p + v * solta - Vector((0, 0, 11 * solta * solta))
            if p.z < .3:
                continue
            s.liga(o["p"])
            o["v"].location, o["v"].scale = p, (o["e"],) * 3
            o["v"].rotation_quaternion = Quaternion(o["eixo"], o["g"] * t + o["f"])
            if o["v"].name.startswith("colher"):   # comprida: vai de lado na órbita, sem bater em ninguém
                o["v"].rotation_quaternion = plano @ qz(a) @ Quaternion((1, 0, 0), math.pi / 2) @ qz(1.2 + .8 * t)
        # leite puxado pra cima
        puxa = clamp(t / .3) * (1 - clamp(solta / .15))
        s.leite.forma(lambda x, y, r: puxa * (.50 + .05 * math.sin(t * 9)) * np.exp(-(r / .20) ** 1.5) - .04 * puxa + .012 * np.sin(14 * r - 11 * t), 0, 3 + 2.2 * t)
        for g in s.gotas[:46]:
            u = (g["u"] + t * (.75 + .3 * g["k"])) % 1
            z = 2.12 + u * u * .95
            if puxa < .5 or z > 2.95:
                continue
            g["o"].hide_render = False
            r = .13 * (1 - .6 * u) * g["k"] + .02
            a = g["a"] + 5 * u
            g["o"].location = (GX.x + .10 * u + r * math.cos(a), r * math.sin(a), z)
            g["o"].scale = (g["r"] * 1.05, g["r"] * 1.05, g["r"] * (1.2 + 1.2 * u))
        # fouet
        j = t - tj
        if j < 0:
            s.f.no_pote(treme=1.4 * math.sin(t * 40), inclina=4 * suave(t / .6))
        else:
            s.f.no_pote(sobe=.62 * mola(j * 1.6, 5, .8), inclina=4 - 2 * clamp(j / .2), giro=16 * j)
        k = sai(t / dur, 1.5)
        s.mira(-9 + 15 * k, 5 + 2 * k, 17.6 - .9 * k, (-.16, 0, 2.85), 62, 3 - 4 * k, 1.0, 3.0)

    # bate de verdade: o fouet roda no copo e os grumos se desfazem
    ENTRA, SAI = .20, 1.55

    def tomadaD(s, t):
        s.liga(s.vid)
        tb = clamp(t - s.ENTRA, 0, s.SAI - s.ENTRA)
        ph = math.tau * 3.1 * tb + .6
        gir = clamp(tb / .15) * (1 - .75 * clamp((t - s.SAI) / .5))
        prof = .55
        z = prof
        if t < s.ENTRA:
            z = prof + 2.2 * (1 - (t / s.ENTRA) ** 1.6)
        elif t > s.SAI:
            z = prof + 1.75 * suave((t - s.SAI) / .45)
        rz = .27 * (1 - .8 * clamp((t - s.SAI) / .3))
        pt = GX + Vector((rz * math.cos(ph), rz * math.sin(ph), z))
        s.liga(s.f.pecas)
        s.f.poe(pt, Vector((-.13 * math.cos(ph) * rz / .27, -.13 * math.sin(ph) * rz / .27, 1)), ph * .7)
        mix = suave((tb - .15) / .85)
        def funil(r):
            return -.17 * gir * np.exp(-(r / .42) ** 2) + .055 * gir * (r / .8) ** 2
        def h(x, y, r):
            a = np.arctan2(y, x)
            q = np.hypot(x - rz * math.cos(ph), y - rz * math.sin(ph))
            return funil(r) + .03 * gir * np.cos(2 * (a - ph) + 7 * r) - .06 * gir * np.exp(-(q / .2) ** 2) + .010 * (1 - gir) * np.sin(20 * r - 15 * t) * (t > s.SAI)
        s.leite.forma(h, mix, 5 + 7.5 * tb, .85 * suave((tb - .55) / .7))
        # grumos: rodam atrás do fouet, são alcançados e viram farelo
        n = 0
        for i, g in enumerate(s.gr[:8]):
            tq = .10 + .115 * i                   # hora em que o fouet pega
            rel0 = 1.1 + .62 * ((i * 3) % 8)
            raio = (.44, .52, .50, .54, .47, .53, .50, .45)[i]
            if tb < tq:
                a = ph + rel0 * (1 - (tb / tq) ** 2 * .85)
                s.liga([g["o"]])
                g["o"].location = GX + Vector((raio * math.cos(a), raio * math.sin(a), NIVEL + .03 + float(funil(raio))))
                g["o"].scale = (g["e"] * .92,) * 3
                g["o"].rotation_quaternion = qz(a) @ Quaternion(g["eixo"], 8 * tb) @ g["q"]
            else:
                a0 = math.tau * 3.1 * tq + .6
                for k in range(4):
                    c = s.mig[(i * 4 + k) % 34]
                    d = tb - tq
                    if d > c["d"]:
                        continue
                    u = d / c["d"]
                    a = a0 + c["a"] * sai(u) + 9 * d
                    r = raio + (c["r"] - raio) * sai(u)
                    c["o"].hide_render = False
                    c["o"].location = GX + Vector((r * math.cos(a), r * math.sin(a), NIVEL + .02 + float(funil(r)) + .16 * math.sin(math.pi * min(1, u * 1.6)) * (k % 2) - .06 * u))
                    c["o"].scale = (g["e"] * c["e"] * (1 - u) ** .8,) * 3
                    c["o"].rotation_quaternion = Quaternion((0, 1, 0), 9 * d) @ c["q"]
        s.espuma(1.1 * clamp((tb - .55) / .75), 9 * tb, lambda r: float(funil(r)))
        s.respinga(t - s.ENTRA + .02, (GX.x, 0, 1.7), 0, 45, 1.0, .25)
        # pingos do fouet saindo
        if t > s.SAI + .12:
            for g in s.gotas[50:62]:
                q = t - s.SAI - .12 - g["u"] * .6
                if q < 0:
                    continue
                zz = z + .02 - 9 * q * q
                if zz < NIVEL:
                    continue
                g["o"].hide_render = False
                g["o"].location = pt + Vector((.05 * math.cos(g["a"]), .05 * math.sin(g["a"]), zz - z))
                g["o"].scale = (.024, .024, .036)
        k = suave(t / 2.2)
        tr = .035 * math.exp(-max(0, t - s.ENTRA) * 9) * math.sin((t - s.ENTRA) * 80) if t > s.ENTRA else 0
        s.mira(-20 + 34 * k, 35 - 5 * k, 9.3 - 1.1 * k, (GX.x, 0, 1.72 + tr), 62, 0, .4, 2.0)

    def tomadaE(s, t):
        """Um grumo põe a cabeça pra fora, o fouet se debruça, ele afunda. Aí a colher volta (e o vídeo emenda)."""
        dur = TOTAL / FPS - dict(CORTES)["E"]
        ta = t - dur                               # tempo da cena A (negativo)
        T1, T2, T3, T4 = .12, .74, 1.42, dur - 1.0
        if ta > -.44:
            th = s.acaoA(ta)
            v = suave((ta + .40) / .34)
            ond = s.ondas(th, clamp((ta + .3) / .25))
            s.leite.forma(ond, 1 - v, th * .8, .85 * (1 - v))
            s.espuma(1.0 * (1 - v) + .0, 3 * v)
        else:
            s.liga([*s.vid, *s.vid2, *s.f.pecas])
            th = s.teta(ta)
        g = s.gr[4]
        d, a = t - T1, t - T3
        z, e = None, .27
        if d > 0 and a < .75:
            z = NIVEL + .13 + .10 * suave((d - .3) / .3) - .55 * (1 - min(1, d / .16)) + .20 * math.sin(math.pi * clamp(d / .34))
            if t > T2 + .12 and a < 0:            # treme de medo
                z += .010 * math.sin(t * 90)
            if a > 0:
                z -= .62 * clamp(a / .7) ** 1.5
            s.liga([g["o"]])
            g["o"].location = GX + Vector((.12 + (.016 * math.sin(t * 100) if T2 + .12 < t < T3 + .3 else 0), -.12, z))
            g["o"].scale = (e * min(1, .3 + d / .12),) * 3
            g["o"].rotation_quaternion = Quaternion((1, 0, 0), -.7 * suave((t - T2) / .15)) @ g["q"]
            s.respinga(d, (GX.x + .1, -.1, NIVEL), 0, 16, .75, .18)
        if ta <= -.44:
            def h(x, y, r):
                q = np.hypot(x - .12, y + .12)
                w = 0
                if d > 0:
                    w = .035 * math.exp(-d * 2.2) * np.cos(17 * q - 15 * d) * np.exp(-q * 1.2)
                if a > .35:
                    w = w + .03 * math.exp(-(a - .35) * 4) * np.cos(20 * q - 18 * (a - .35)) * np.exp(-q * 2)
                return w
            s.leite.forma(h, 1, 15, .85)
            s.espuma(1.1, 0)
            if .5 < a < .95:                       # blub blub
                for k, b in enumerate(s.gotas[70:74]):
                    q = (a - .5 - .09 * k) / .16
                    if 0 < q < 1:
                        b["o"].hide_render = False
                        b["o"].location = GX + Vector((.12 + .07 * math.cos(k * 2.2), -.12 + .06 * math.sin(k * 2.2), NIVEL + .01))
                        b["o"].scale = (.055 * math.sin(math.pi * q / 1.3),) * 3
            # fouet se debruça, ameaça girando, volta e senta no potinho
            va = sai((t - T2) / .16, 2) * (1 - suave((t - T4 - .10) / .20))
            sb = 1.10 * sai((t - T2 + .10) / .14, 2) * (1 - clamp((t - T4 - .28) / .15) ** 2)
            cai = t - T4 - .43
            sb += (max(0, .5 * cai - 9 * cai * cai) if cai > 0 else 0)
            gi = 26 * suave((t - T2 - .15) / .7) + 12 * suave((t - T3 - .55) / .45)
            s.f.no_pote(sobe=sb, inclina=(31 + 6 * sum(math.sin(math.pi * clamp((t - x) / .24)) for x in (T2 + .26, T2 + .52, T3 + .62))) * va, giro=gi % math.tau if False else gi * (1 - 0))
            if t >= T4 + .43:
                s.f.no_pote(sobe=max(0, .5 * cai - 9 * cai * cai))
        az, el, di, al = s.CAM0
        k = 1 - suave(t / dur)
        s.mira(az - 5 * k, el + 9 * k, di - .9 * k, (al[0] + .03 * k, 0, al[2] + .22 * k))


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
