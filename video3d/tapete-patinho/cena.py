"""Tapete de banheiro de patinho em 3D. Reusa ../alho/cena.py (estúdio, câmera) e tapete.py (pano felpudo com estampa)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector


def _mod(nome, p):
    e = importlib.util.spec_from_file_location(nome, p)
    m = importlib.util.module_from_spec(e)
    e.loader.exec_module(m)
    return m


AQUI = Path(__file__).resolve().parent
H = _mod("alho3d", AQUI.parent / "alho" / "cena.py")
TP = _mod("tapete", AQUI / "tapete.py")
B, K = H.B, H.K
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio

FPS = 30
TOTAL = 315
CORTES = [("A", 0.0), ("B", 3.9), ("C", 5.1), ("D", 6.5), ("E", 8.1)]
SOLTA, BATE = 1.55, 2.30                 # pregador solta; tapete bate no chão
VARAL = (1.0, 3.22)                      # y, z da corda
CT = (0.0, -.15)                         # centro do tapete no chão
TOPO = .100                              # altura da felpa


def mistura(a, b, k):
    return a + (b - a) * k


def q_(x=0, y=0, z=0):
    return Euler((math.radians(x), math.radians(y), math.radians(z))).to_quaternion()


def materiais():
    M = {}
    for nome in ("felpa",):
        m = M[nome] = mat(nome, (.8, .8, .8), .92, Sheen_Weight=.25, Sheen_Roughness=.5)
        at = m.node_tree.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "cor"
        m.node_tree.links.new(at.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    # costas: borracha com bolinhas
    m = M["costas"] = mat("costas", (.42, .44, .46), .55)
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    uv, vo, rp, bu, cr = N("ShaderNodeUVMap"), N("ShaderNodeTexVoronoi"), N("ShaderNodeValToRGB"), N("ShaderNodeBump"), N("ShaderNodeMix")
    uv.uv_map = "uv"
    vo.inputs["Scale"].default_value, vo.inputs["Randomness"].default_value = 11, 0
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .22, .34
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (1, 1, 1, 1), (0, 0, 0, 1)
    cr.data_type = "RGBA"
    cr.inputs[6].default_value, cr.inputs[7].default_value = (.20, .23, .25, 1), (.72, .76, .76, 1)
    L(uv.outputs[0], vo.inputs["Vector"])
    L(vo.outputs["Distance"], rp.inputs[0])
    L(rp.outputs[0], bu.inputs["Height"])
    L(rp.outputs[0], cr.inputs[0])
    L(cr.outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .8, .03
    L(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    M["agua"] = mat("agua", (.86, .96, 1.0), .0, True, Transmission_Weight=1.0, IOR=1.33)
    M["sola"] = mat("sola", (.86, .50, .02), .42, Coat_Weight=.35, Coat_Roughness=.2)
    M["tira"] = mat("tira", (.90, .55, .035), .36, Coat_Weight=.5, Coat_Roughness=.15)
    M["corda"] = mat("corda", (.80, .78, .72), .8)
    M["pau"] = mat("pau", (.60, .36, .16), .5, Coat_Weight=.3, Coat_Roughness=.25)
    M["inox"] = mat("inox", (.68, .69, .71), .2, Metallic=1.0)
    m = M["brilho"] = mat("brilho", (1, 1, 1), .5)
    b = m.node_tree.nodes["Principled BSDF"].inputs
    b["Emission Color"].default_value, b["Emission Strength"].default_value = (1, .97, .88, 1), 3.0
    # bolha de sabão: só a borda aparece
    m = M["bolha"] = mat("bolha", (1, 1, 1), .02)
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    lw, pw, tr, em, gl, mx, m2, rp = (N(x) for x in ("ShaderNodeLayerWeight", "ShaderNodeMath", "ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeBsdfGlossy", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeValToRGB"))
    pw.operation, pw.inputs[1].default_value = "POWER", 3.5
    gl.inputs["Roughness"].default_value = .03
    e = rp.color_ramp.elements
    e[0].color, e[1].color, e[0].position = (1, .62, .85, 1), (.55, .88, 1, 1), .55
    e.new(.85).color = (.80, 1, .85, 1)
    L(lw.outputs[1], pw.inputs[0])
    L(lw.outputs[1], rp.inputs[0])
    L(rp.outputs[0], em.inputs[0])
    L(pw.outputs[0], mx.inputs[0])
    L(tr.outputs[0], mx.inputs[1])
    L(em.outputs[0], mx.inputs[2])
    m2.inputs[0].default_value = .07
    L(mx.outputs[0], m2.inputs[1])
    L(gl.outputs[0], m2.inputs[2])
    L(m2.outputs[0], nt.nodes["Material Output"].inputs[0])
    return M


def estudio():
    B.estudio()
    bpy.data.objects.remove(bpy.data.objects["fundo"])
    # piso de azulejo que sobe na parede, com uma cor só
    perf = [(-10, 0), (5.0, 0)] + [(5.0 + 3 * math.sin(a), 3 - 3 * math.cos(a)) for a in [math.pi / 2 * i / 20 for i in range(1, 21)]] + [(8.0, 16)]
    V, F, c, cs = [], [], 0, []
    for i, (y, z) in enumerate(perf):
        c += math.dist(perf[i - 1], (y, z)) if i else 0
        cs.append(c)
        V += [(-18, y, z), (18, y, z)]
    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(perf) - 1)]
    m = mat("fundo", (.008, .060, .230), .30, Specular_IOR_Level=.35)
    o = obj("fundo", V, F, m, 180)
    uv = o.data.uv_layers.new(name="uv")
    for l in o.data.loops:
        uv.data[l.index].uv = (V[l.vertex_index][0] + .55, cs[l.vertex_index // 2] + .10)
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    u, br, bu, no, rr = N("ShaderNodeUVMap"), N("ShaderNodeTexBrick"), N("ShaderNodeBump"), N("ShaderNodeTexNoise"), N("ShaderNodeMapRange")
    u.uv_map = "uv"
    br.offset, br.squash = 0, 1
    for k, v in {"Scale": 1, "Brick Width": 1.1, "Row Height": 1.1, "Mortar Size": .014, "Mortar Smooth": .4}.items():
        br.inputs[k].default_value = v
    br.inputs["Color1"].default_value = (.004, .030, .135, 1)
    br.inputs["Color2"].default_value = (.005, .036, .155, 1)
    br.inputs["Mortar"].default_value = (.002, .012, .055, 1)
    b = nt.nodes["Principled BSDF"]
    L(u.outputs[0], br.inputs["Vector"])
    L(br.outputs["Color"], b.inputs["Base Color"])
    bu.invert = True
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .6, .02
    L(br.outputs["Fac"], bu.inputs["Height"])
    L(bu.outputs[0], b.inputs["Normal"])
    no.inputs["Scale"].default_value = 1.4
    L(u.outputs[0], no.inputs["Vector"])
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = .30, .50
    L(no.outputs[0], rr.inputs[0])
    L(rr.outputs[0], b.inputs["Roughness"])
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.90, .95, 1, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.35, .60, 1), 200
    l["contra"].color, l["lado"].color = (1, .96, .90), (1, .97, .94)
    l["chave"].energy, l["contra"].energy, l["topo"].energy = 560, 420, 200


class Chinelo:
    """Chinelo de banho (bico pra +y, base em z=0)."""
    COMP = 1.22

    def __init__(s, M, lado):
        s.r = vazio("chinelo")
        s.r.rotation_mode = "QUATERNION"
        # contorno da sola
        v = np.linspace(0, 1, 40)
        dirt = np.interp(v, (0, .08, .25, .5, .75, .92, 1), (.0, .165, .205, .190, .235, .17, .0))
        esq = np.interp(v, (0, .08, .25, .5, .75, .92, 1), (.0, .165, .200, .160, .215, .15, .0))
        y = s.COMP * (v - .5)
        cont = [(d, yy) for d, yy in zip(dirt, y)] + [(-e, yy) for e, yy in zip(esq[1:-1][::-1], y[1:-1][::-1])]
        C = np.array(cont)
        for _ in range(4):
            C = .5 * C + .25 * (np.roll(C, 1, 0) + np.roll(C, -1, 0))
        # mais pontos
        t = np.linspace(0, len(C), 120, endpoint=False)
        C = np.stack([np.interp(t, np.arange(len(C) + 1), np.r_[C[:, a], C[:1, a]]) for a in (0, 1)], 1)
        if lado < 0:
            C[:, 0] *= -1
            C = C[::-1]
        T = np.roll(C, -1, 0) - np.roll(C, 1, 0)
        nr = np.stack([T[:, 1], -T[:, 0]], 1)
        nr /= np.linalg.norm(nr, axis=1, keepdims=True)
        V, n = [], len(C)
        secs = [(.030, 0), (.004, .012), (0, .035), (.004, .052), (.010, .056), (.004, .062), (0, .080), (0, .112), (.006, .128), (.022, .134), (.036, .126), (.060, .112), (.10, .106)]
        for ins, z in secs:
            p = C - nr * ins
            V += [(a, b, z + .05 * clamp((-b - .15) / .5) * (z / .13)) for a, b in p]
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(secs) - 1) for j in range(n)]
        F += [tuple(reversed(range(n))), tuple(range((len(secs) - 1) * n, len(secs) * n))]
        o = obj("sola", V, F, M["sola"], 50)
        o.parent = s.r
        # palmilha com risquinhos
        H.caixas("risco", [(0, -.42 + .09 * i, .113 + .018 * clamp((.27 - .09 * i) / .5), .20, .022, .012) for i in range(5)], M["tira"], s.r)
        # tira acolchoada
        na, ny = 40, 46
        an = np.linspace(-.12, math.pi + .12, na)
        yy = np.linspace(-.03, .44, ny)
        gomo = .020 * np.abs(np.sin((yy - yy[0]) / (yy[-1] - yy[0]) * math.pi * 5)) ** .6
        bei = np.sqrt(np.clip(1 - (2 * (yy - yy[0]) / (yy[-1] - yy[0]) - 1) ** 10, 0, 1))
        def folha(d):
            G = np.empty((na, ny, 3))
            k = d * bei * (.016 + (gomo if d > 0 else 0))
            sobe = 1 - .18 * np.clip((yy - .2) / .25, 0, 1)
            G[..., 0] = np.cos(an)[:, None] * (.222 + k)
            G[..., 1] = yy
            G[..., 2] = .085 + np.sin(an)[:, None] * (.235 * sobe + k)
            return G
        P = np.concatenate([folha(1), folha(-1)[:, ::-1]], 1)
        m = P.shape[1]
        a = np.arange(na * m).reshape(na, m)
        bb = np.roll(a, -1, 1)
        Q = np.stack([a[:-1], bb[:-1], bb[1:], a[1:]], -1).reshape(-1, 4).tolist()
        Q += [a[0].tolist()[::-1], a[-1].tolist()]
        o = obj("tira", P.reshape(-1, 3).tolist(), Q, M["tira"], 60)
        o.parent = s.r
        s.pecas = [x for x in s.r.children_recursive if x.type == "MESH"]

    def poe(s, loc, q=None, am=1.0):
        for o in s.pecas:
            o.hide_render = False
        s.r.location = loc
        s.r.rotation_quaternion = q or Quaternion()
        s.r.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)


DIR = Quaternion((0, 0, 1), -math.pi / 2)      # bico pra +x


class Poca:
    """Água parada: campo de bolotas; encolhe puxada por um ponto."""

    def __init__(s, M, x0, x1, y0, y1, nx, ny, bolas, nome):
        s.px, s.py = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
        c = np.full_like(s.px, -9.0)
        for a, b, r in bolas:
            c = np.logaddexp(8 * c, 8 * (r - np.hypot(s.px - a, s.py - b))) / 8
        s.c = c
        a = np.arange(nx * ny).reshape(ny, nx)
        F = np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], -1).reshape(-1, 4)
        s.o = obj("agua_" + nome, np.stack([s.px, s.py, 0 * s.px], -1).reshape(-1, 3).tolist(), F.tolist(), M["agua"], 180)

    def poe(s, t, corta=0.0, alt=.060, aneis=(), base=0.0, campo=None, mexe=.008):
        """corta: número ou matriz tirada do campo; aneis: (x, y, t0, força)."""
        c = (s.c if campo is None else campo) - corta
        u = np.clip(c / .16, 0, 1)
        h = alt * np.sqrt(u * (2 - u))
        w = mexe * np.sin(s.px * 6 + t * 7) * np.sin(s.py * 7 - t * 6)
        for x, y, t0, f in aneis:
            d = t - t0
            if d > 0:
                r = np.hypot(s.px - x, s.py - y)
                w = w + f * np.exp(-d * 3.2) * np.exp(-((r - 2.6 * d) / .22) ** 2) * np.cos((r - 2.6 * d) * 16)
        h = np.where(u > .01, np.maximum(h + w * np.clip(c * 5, 0, 1), .006), -.06 - 3 * base)
        s.o.data.vertices.foreach_set("co", np.stack([s.px, s.py, h + base], -1).astype(np.float32).ravel())
        s.o.data.update()
        s.o.hide_render = False


def jorro(sem, n, x, y, z, t0, vr, vz, raio=(.02, .07), arco=(0, math.tau), r0=.1, dt=.05, achata=1.0):
    """Gotas que saem em coroa de um ponto."""
    g = random.Random(sem)
    L = []
    for _ in range(n):
        a = g.uniform(*arco)
        v = g.uniform(.35, 1)
        L.append(dict(p=(x + r0 * math.cos(a), y + r0 * math.sin(a) * achata, z), v=(vr * v * math.cos(a), vr * v * math.sin(a) * achata, vz * g.uniform(.35, 1)), t0=t0 + g.uniform(0, dt), r=raio[0] + (raio[1] - raio[0]) * g.random() ** 2))
    return L


def gotas(t, lista, g=13.0, chao=.0):
    S = []
    for j in lista:
        d = t - j["t0"]
        if d <= 0:
            continue
        p = [j["p"][k] + j["v"][k] * d for k in range(3)]
        p[2] -= g / 2 * d * d
        if p[2] < chao:
            continue
        S.append((p, j["r"] * 1.7 * clamp(d / .04 + .3)))
    return S


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.tap = TP.Tapete(M["felpa"], M["costas"])
        s.che, s.chd = Chinelo(M, -1), Chinelo(M, 1)
        g = random.Random(3)
        bol = [(g.uniform(-1.5, 1.5), g.uniform(-1.75, .55), g.uniform(.16, .46)) for _ in range(22)] + [(-.9, -1.5, .42), (.5, -1.55, .45), (1.25, -1.35, .3)]
        s.poca = Poca(M, -2.6, 2.6, -2.5, 1.3, 260, 190, bol, "poca")
        d = np.maximum(np.abs(s.poca.px) - .64, 0), np.maximum(np.abs(s.poca.py - CT[1]) - .04, 0)
        s.dist = np.hypot(*d) - .86                     # distância da poça até a beira do tapete
        s.domo = Poca(M, -1.0, 1.0, -.8, .8, 150, 120, [(0, 0, .1)], "domo")
        s.gobj, s.mb = B.gotas_obj(M, 330)
        s.mb.resolution = s.mb.render_resolution = .030
        # varal e pregadores
        y, z = VARAL
        s.corda = K.tubo("agua_corda", [(x, y + .02, z + .05 + .018 * (x * x - 1)) for x in np.linspace(-6, 6, 40)], .020, M["corda"], None)
        s.preg = []
        for l in (-1, 1):
            v = vazio("preg")
            v.rotation_mode = "QUATERNION"
            for k in (-1, 1):
                o = H.loft("pl", [(.095, .035, .012, -.17), (.10, .055, .012, .0), (.10, .050, .012, .17)], M["pau"], v, liso=40)
                o.location, o.rotation_euler = (0, k * .040, 0), (-k * .10, 0, 0)
            K.tubo("mola", [(-.065, 0, .03), (.065, 0, .03)], .026, M["inox"], v)
            s.preg.append((v, [o for o in v.children_recursive if o.type == "MESH"], l))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=1)
        me = bpy.context.object.data
        me.shade_smooth()
        me.materials.append(M["bolha"])
        bpy.data.objects.remove(bpy.context.object)
        s.bol = [K.poe_malha("bolha", me, None, None) for _ in range(12)]
        V, n = [], 4
        for i in range(2 * n):
            a, r = math.pi * i / n, (1 if i % 2 == 0 else .11)
            V.append((r * math.cos(a), r * math.sin(a), 0))
        s.est = obj("agua_estrela", V + [(0, 0, 0)], [(i, (i + 1) % (2 * n), 2 * n) for i in range(2 * n)], M["brilho"], 0)
        s.est.rotation_mode = "QUATERNION"
        # gotas
        s.jA = (jorro(1, 90, .25, -1.55, .03, -.28, 2.8, 5.0, raio=(.03, .10), arco=(2.0, 4.2), dt=.5) + jorro(2, 60, -1.05, -1.6, .03, .62, 2.6, 4.4, raio=(.03, .09)) + jorro(3, 90, 1.0, -1.5, .03, .95, 3.0, 5.6, raio=(.03, .10)))
        s.jB = jorro(4, 150, CT[0], CT[1], .05, BATE, 3.6, 3.4, raio=(.02, .065), r0=1.35, achata=.62, dt=.04)
        s.tudo = [*s.tap.pecas, *s.che.pecas, *s.chd.pecas, s.poca.o, s.domo.o, s.gobj, s.corda, *[o for p in s.preg for o in p[1]], *s.bol, s.est]

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        bpy.context.scene.cycles.transparent_max_bounces = 24
        for c in (s.che, s.chd):
            c.r.location, c.r.rotation_quaternion, c.r.scale = (0, 0, -9), DIR, (1, 1, 1)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=61, rolo=0, perto=.6, f=3.2):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def agua(s, lista):
        s.gobj.hide_render = not lista
        B.poe_gotas(s.mb, lista[:330])

    # ------------------------------------------------ tapete no varal, no ar e no chão
    def tapete_A(s, t):
        y, z = VARAL
        mole = lambda x, y_: .020 * np.sin(2.3 * x + 2.2 * t) * (.9 - y_) + .030 * np.cos(x * 4.4) * np.clip((y_ + .2), 0, 1) ** 2 * -1
        pend = np.array((0, y - .03, z - .86))
        if t < SOLTA:
            k = 0.0
            s.tap.poe(tuple(pend), lambda a: 90 - 5 * np.cos(2.2 * t) * (.9 - a), mole, chao=False)
            return
        u = (t - SOLTA) / (BATE - SOLTA)
        if u < 1:
            k = suave(u * 1.12)
            th = 90 * (1 - k)
            barriga = 62 * math.sin(math.pi * clamp(u)) ** 1.2 + 26 * u
            cz = pend[2] + .95 * u - (pend[2] + .95 - ESPC) * u ** 2.3
            cy = mistura(pend[1], CT[1], suave(u) * .6 + .4 * u)
            s.tap.poe((0, cy, cz), lambda a: th + barriga * a / .9 * (.35 + .65 * np.abs(a / .9)), lambda x, y_: mole(x, y_) * (1 - u) + .05 * math.sin(math.pi * u) * np.sin(3 * x + 9 * t))
        else:
            d = t - BATE
            sobra = 26 * math.exp(-d * 11) * math.cos(d * 26)
            def onda(x, y_):
                r = np.hypot(x, y_ * 1.3)
                return .085 * math.exp(-d * 5.5) * np.exp(-((r - 3.4 * d) / .30) ** 2) + .03 * math.exp(-d * 8) * np.abs(np.sin(5 * x - 20 * d))
            s.tap.poe((0, CT[1], ESPC), lambda a: max(0, sobra) * a / .9 * np.abs(a / .9), onda)

    def pregadores(s, t):
        y, z = VARAL
        s.liga([s.corda])
        for v, pc, l in s.preg:
            s.liga(pc)
            d = t - SOLTA + .05 * (l < 0)
            p, q = Vector((l * .60, y - .01, z + .02)), Quaternion()
            if d > 0:
                p = p + Vector((l * 1.3 * d, -.5 * d, 4.2 * d - 8 * d * d))
                q = Quaternion((.4, l, .3), 13 * d)
            v.location, v.rotation_quaternion = p, q

    def chinelos_A(s, t):
        """O da frente derrapa, sobe girando e se estatela; o de trás cai de bico."""
        # da frente (chd): desliza até .22, decola e cai em .95
        t1, t2 = .10, .95
        if t < t1:
            p, q = Vector((.25 + 2.0 * t, -1.55, .10 + .5 * t)), q_(0, -26 - 60 * t, 0)
        elif t < t2:
            d = t - t1
            T = t2 - t1
            p = Vector((.45 + .55 * d / T, -1.55 + .05 * d / T, .15 + 4.62 * d - 5.6 * d * d))
            q = q_(0, -32 - 328 * (d / T) ** .9, 18 * math.sin(math.pi * d / T))
        else:
            d = t - t2
            p = Vector((1.0 + .10 * sai(d / .5), -1.5, .02 + max(0, .9 * d - 6 * d * d)))
            q = q_(6 * math.exp(-d * 7) * math.cos(d * 30), 0, -14 * sai(d / .5))
        # de trás (che)
        t3 = .62
        if t < t3:
            u = t / t3
            p2 = Vector((-1.15 + .15 * u, -1.60, .55 + 1.05 * u - 1.58 * u * u))
            q2 = q_(0, 34 - 34 * u ** 2 - 22 * math.sin(math.pi * u), -10 * u)
        else:
            d = t - t3
            p2 = Vector((-1.0, -1.60, .02 + max(0, .8 * d - 6 * d * d)))
            q2 = q_(-7 * math.exp(-d * 7) * math.cos(d * 28), 0, -10 - 9 * sai(d / .4))
        d = t - BATE
        if d > 0:                                      # o tapete bate e os dois pulam
            h = max(0, 2.1 * d - 7 * d * d)
            p, p2 = p + Vector((-.06 * sai(d / .3), -.22 * sai(d / .3), h)), p2 + Vector((.14 * sai(d / .3), -.18 * sai(d / .3), h * .8))
            q, q2 = q_(0, 10 * math.sin(math.pi * clamp(d / .3)), 0) @ q, q_(0, -9 * math.sin(math.pi * clamp(d / .27)), 0) @ q2
        return (p, q), (p2, q2)

    def acao(s, t, puxa=True):
        s.liga(s.tap.pecas)
        s.tapete_A(t)
        s.pregadores(t)
        (p, q), (p2, q2) = s.chinelos_A(t)
        am = 1
        s.chd.poe(p, q @ DIR, am)
        s.che.poe(p2, q2 @ DIR)
        aneis = [(.3, -1.55, -.1, .05), (-1.0, -1.6, .62, .07), (1.0, -1.5, .95, .08)]
        corta = 0.0
        d = t - BATE
        if d > 0:
            k = suave((d - .05) / 2.3)
            corta = np.maximum(0, (k * 1.75 - .25) - np.maximum(0, s.dist) * .55) * .9
            corta = corta + np.where(s.dist < .06, 9, 0)
            aneis = [*aneis, *[(x, CT[1] - .9, BATE, .06) for x in (-.8, 0, .8)]]
        s.poca.poe(t, corta, aneis=aneis)
        s.agua(gotas(t, s.jA + s.jB))

    def cam_A(s, t):
        k = suave((t - 1.35) / 1.0)
        d = t - BATE
        tr = .05 * math.exp(-d * 9) * math.sin(d * 85) if d > 0 else 0
        az = mistura(-7 + 4 * t, 7 + 1.0 * (t - 1.9), k)
        s.mira(az, mistura(15 + t, 54, k), mistura(11.3, 11.1 - .35 * max(0, d), k), (0, mistura(0, -.55, k), mistura(1.72, .0, k) + tr), 61, 0, mistura(1.0, .2, k))

    def tomadaA(s, t):
        s.acao(t)
        s.cam_A(t)

    # ------------------------------------------------ bebe a água
    HITS = [(-.78, .02, .06, .17), (-.20, -.52, .36, .15), (-.82, -.26, .62, .20)]

    def tomadaB(s, t):
        s.liga(s.tap.pecas)
        s.hitsB(t)
        k = suave(t / 1.2)
        s.mira(-20 + 16 * k, 30 - 3 * k, 5.9 - .7 * k, (-.55, -.30, .22), 61, 0, .1, 2.6)

    def hitsB(s, t):
        S, molhas, campo = [], [], np.full_like(s.domo.px, -9.0)
        h_ = []
        for i, (x, y, t0, r) in enumerate(s.HITS):
            d = t - t0
            if d < 0:
                z = TOPO + r * .8 - 7.5 * d
                if z < 3.4:
                    S += [((x, y + CT[1], z), r * 1.75, 1.25), ((x, y + CT[1], z + r * 1.1), r * 1.0, 1.5), ((x, y + CT[1], z + r * 2.0), r * .5, 1.5)]
                continue
            R = r * (1.0 + 1.35 * sai(d / .16))
            some = suave((d - .12) / .34)
            h_.append((x, y, R * (1 - .55 * some), some, d, r))
            S += gotas(t, jorro(20 + i, 34, x, y + CT[1], TOPO + .03, t0, 1.5, 2.9, (.014, .045), r0=r * .8, dt=.03), 13, TOPO)
            molhas.append((x, y, R * (1.0 + .35 * sai((d - .1) / .5)), clamp(d / .08) * (1 - .5 * suave((d - .35) / .5))))
        # água em cima: junta os domos
        alt = np.zeros_like(campo)
        for x, y, R, some, d, r in h_:
            q = np.hypot((s.domo.px - .55) - x, (s.domo.py - .30) - y)
            campo = np.maximum(campo, (R - q) * (1 if some < .999 else -1))
            alt = np.maximum(alt, np.clip((R + .05 - q) * 20, 0, 1) * (1 - some) * r * (.75 - .2 * sai(d / .16)))
        s.domo.o.location = (-.55, -.30 + CT[1], 0)
        if h_ and alt.max() > .004:
            s.domo.poe(t, 0, alt, campo=np.where(alt > .004, campo, -9), base=TOPO - .035, mexe=.007)
        s.agua(S)

        def molha(x, y):
            m = 0 * x
            for a, b, R, f in molhas:
                q = np.hypot(x - a, y - b) + .025 * np.sin(9 * x + 3) * np.sin(11 * y)
                m = np.maximum(m, f * np.clip((R - q) / .10 + .3, 0, 1))
            return m

        def onda(x, y):
            o = 0 * x
            for (a, b, t0, r) in s.HITS:
                d = t - t0
                if d > 0:
                    q = np.hypot(x - a, y - b)
                    o = o + .05 * math.exp(-d * 7) * np.exp(-((q - 1.8 * d) / .16) ** 2)
            return o
        s.tap.poe((0, CT[1], ESPC), onda=onda, molha=molha, aperta=lambda x, y: .8 * molha(x, y))

    # ------------------------------------------------ não escorrega
    def tomadaC(s, t):
        """Mostra a base de borracha; os chinelos chegam derrapando e param em seco."""
        s.liga(s.tap.pecas)
        k = suave(t / .24) * (1 - suave((t - .52) / .17) ** 1.5) if t > 0 else 0
        k = .55 + .45 * suave(t / .20) if t < .5 else k
        ba = .69
        ang = 100 * k

        def th(a):
            a0, L = .22, .42
            return np.where(a < a0, -ang * np.clip((a0 - a) / L, 0, 1), 0)
        tp = 1.02                                       # freada
        d = t - tp
        de = .085 * math.exp(-d * 7) * math.cos(d * 30) if d > 0 else 0
        b = t - ba

        def onda(x, y):
            return .05 * math.exp(-b * 9) * np.exp(-(((y + .9) - 3.2 * b) / .25) ** 2) if b > 0 else 0 * x
        pos = []
        for c, y0, at, x1 in ((s.che, .22, 0, -1.04), (s.chd, -.33, .05, -.95)):
            q = t - tp - at
            x = x1 + (7.5 * q if q < 0 else .10 * math.exp(-q * 9) * math.sin(q * 28))
            sobe = clamp((x + 2.05) / .25)              # sobe na beira do tapete
            z = .01 + (TOPO - .035) * sobe
            inc = 0 if q < 0 else 20 * math.exp(-q * 7) * abs(math.cos(q * 13)) * clamp(q / .03)
            if x > -4.2:
                R = q_(0, inc, 0)
                bico = Vector((.58, 0, 0))
                c.poe(Vector((x, y0 + CT[1], z)) + bico - R @ bico, R @ DIR, 1 - (.06 * math.exp(-q * 10) * math.cos(q * 30) if q > 0 else 0))
                pos.append((x, y0))
        s.tap.poe((0, CT[1], ESPC), th, onda, aperta=s.pisada(pos), torce=lambda x, y: de * np.exp(-((x + .9) / .9) ** 2))
        S = []
        for i, y0 in enumerate((.22, -.33)):
            S += gotas(t, jorro(40 + i, 60, -1.95, y0 + CT[1], .05, tp - .19 + .05 * i, 2.6, 3.0, (.015, .055), arco=(1.8, 4.5), r0=.2, dt=.06), 13, 0)
        s.agua(S)
        k = suave(t / 1.4)
        s.mira(mistura(-2, -16, k), mistura(20, 33, suave((t - .45) / .5)), mistura(9.6, 9.9, k), (-.05, -.35, .18), 61, 0, .6)

    @staticmethod
    def pisada(pos):
        def f(x, y):
            m = 0 * x
            for a, b in pos:
                q = np.hypot(np.maximum(np.abs(x - a) - .42, 0), np.maximum(np.abs(y - b) - .02, 0))
                m = np.maximum(m, np.clip((.24 - q) / .05, 0, 1))
            return m
        return f if pos else None

    # ------------------------------------------------ charme
    def tomadaD(s, t):
        """Rosto do pato de perto: brilho nos óculos e bolhas de sabão."""
        s.liga(s.tap.pecas)
        s.tap.poe((0, CT[1], ESPC), onda=lambda x, y: .012 * np.exp(-((x + 1.6 - 2.6 * t) / .25) ** 2))
        g = random.Random(6)
        for i, o in enumerate(s.bol):
            r = g.uniform(.05, .15)
            x, y, z, v = g.uniform(-.9, 1.0), g.uniform(-.9, .5), g.uniform(.15, 1.5), g.uniform(.25, .5)
            f = g.uniform(0, 6)
            o.hide_render = False
            o.location = (x + .07 * math.sin(2.2 * t + f), y + CT[1], z + v * t)
            k = r * (1 + .04 * math.sin(9 * t + f))
            o.scale = (k, k, 2 * r - k)
        k = suave(t / 1.6)
        s.mira(-24 + 40 * k, 52 - 5 * k, 4.9 - .35 * k, (.08, .02 + CT[1], .10), 61, -5 + 7 * k, .0, 3.0)
        for t0, x, y in ((.42, -.12, .08),):
            d = t - t0
            if 0 < d < .75:
                e = .36 * math.sin(math.pi * clamp(d / .75)) ** .8
                s.est.hide_render = False
                s.est.location = Vector((x, y + CT[1], .12))
                s.est.location += (s.cam.location - s.est.location).normalized() * .25
                s.est.rotation_quaternion = s.cam.rotation_quaternion @ Quaternion((0, 0, 1), .5 * d)
                s.est.scale = (e, e, e)

    # ------------------------------------------------ pingando, e volta pro começo
    def tomadaE(s, t):
        """Chinelos pulam no tapete, pinga de cima e some; no fim tudo volta pro varal."""
        ta = 1.72                                      # começa a voltar
        u = (t - ta) / (2.4 - ta)
        if u >= 0:
            s.acao(BATE * (1 - clamp(u) ** .9) * 1.0)
            s.cam_A(BATE * (1 - clamp(u) ** .9))
            return
        s.liga(s.tap.pecas)
        (pa, qa), (pb, qb) = s.chinelos_A(BATE)
        pos, ap = [], []
        for c, y0, x0, at, (pf, qf) in ((s.che, .24, -1.02, 0, (pb, qb)), (s.chd, -.34, -.94, .14, (pa, qa))):
            P = Vector((x0, y0 + CT[1], TOPO - .035))
            z, am, inc = 0, 1, 0
            for tb in (.0, .42, .84):                   # pulinhos
                d = t - tb - at
                if 0 <= d < .26:
                    v = d / .26
                    z, inc = .34 * 4 * v * (1 - v), -14 * math.sin(math.tau * v)
                elif d >= .26:
                    am = 1 - .10 * math.exp(-(d - .26) * 14) * math.cos((d - .26) * 36)
            q = Quaternion()
            d = (t - 1.44 + at * 1.1) / .27
            if d > 0:                                   # pula de volta pro piso
                v = clamp(d)
                P = P.lerp(Vector((pf.x, pf.y, .02)), v)
                z, am, inc = .55 * 4 * v * (1 - v), 1, 0
                q = Quaternion().slerp(qf, v)
            c.poe(P + Vector((0, 0, z)), q_(0, inc, 0) @ q @ DIR, am)
            if z < .03 and d <= 0:
                ap.append((x0, y0))
        g = random.Random(9)
        S, mo = [], []
        for i in range(26):
            x, y, tc = g.uniform(-1.25, 1.3), g.uniform(-.7, .7), -.35 + 1.65 * i / 26
            if TP.borda(x, y) < .1:
                continue
            r, d = g.uniform(.045, .085), t - tc
            if -.6 < d < 0:
                z = TOPO - 7.0 * d
                S += [((x, y + CT[1], z), r * 1.7, 1.4), ((x, y + CT[1], z + r * 1.3), r * .9, 1.6)]
            elif d >= 0:
                S += gotas(t, jorro(60 + i, 7, x, y + CT[1], TOPO, tc, 1.0, 2.0, (.012, .03), r0=.05, dt=.02), 13, TOPO)
                mo.append((x, y, r * (1.3 + 1.5 * sai(d / .2)), clamp(d / .05) * (1 - suave((d - .25) / .55))))

        def molha(x, y):
            m = 0 * x
            for a, b, R, f in mo:
                if f > .01:
                    m = np.maximum(m, f * np.clip((R - np.hypot(x - a, y - b)) / .05 + .3, 0, 1))
            return m
        for j in (jorro(90, 40, pb.x, pb.y, .03, 1.70, 2.4, 2.6) + jorro(91, 40, pa.x, pa.y, .03, 1.55, 2.4, 2.6)):
            S += gotas(t, [j])
        s.tap.poe((0, CT[1], ESPC), molha=molha, aperta=s.pisada(ap))
        vol = suave((t - 1.2) / .5)                     # a poça volta
        if vol > .01:
            s.poca.poe(t, (1 - vol) * .9 + np.where(s.dist < .06, 9, 0), aneis=[(pb.x, pb.y, 1.60, .05)])
        s.agua(S)
        k = suave(t / ta)
        # termina na câmera do quadro BATE da cena A
        kA = suave((BATE - 1.35) / 1.0)
        fim = dict(az=mistura(-7 + 4 * BATE, 7 + 1.0 * (BATE - 1.9), kA), el=mistura(15 + BATE, 54, kA), dist=mistura(11.3, 11.1, kA))
        s.mira(mistura(-12, fim["az"], k), mistura(40, fim["el"], k), mistura(10.1, fim["dist"], k), (0, mistura(-.30, mistura(0, -.55, kA), k), mistura(.10, mistura(1.72, 0, kA), k)), 61, 0, .2)


ESPC = TP.ESP + .002

if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
