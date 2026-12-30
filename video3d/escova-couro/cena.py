"""Escova massageadora de couro cabeludo em 3D. Reusa ../prateleira/cena.py (que traz alho, cereja e potes).
Cabelo = fios de verdade (Curves do Blender) mexidos por quadro com numpy; espuma, shampoo e água = metaballs que andam pelos fios."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("prat3d", Path(__file__).resolve().parents[1] / "prateleira" / "cena.py")
P = importlib.util.module_from_spec(_e)
_e.loader.exec_module(P)
H, B, K = P.H, P.B, P.K
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio

FPS = 30
TOTAL = 345
CORTES = [("A", 0.0), ("B", 2.6), ("E", 4.7), ("C", 6.8), ("D", 9.1)]
CAB = np.array((0, 0, 3.55))            # centro da cabeça
EIXOS = np.array((1.0, 1.10, 1.18))     # meio-eixos do crânio
COROA = np.array((0, -.30, 1.0)) / math.hypot(.30, 1.0)
HC = .62                                # altura da cerda (escova de raio 1)
ESC = .62                               # tamanho da escova perto da cabeça
c_ = lambda r, z: (2 * r, 2 * r, r, z)
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ---------------------------------------------------------------- materiais
def mat_cabelo(nome, melanina, rough=.22):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    h = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    h.model = "CHIANG"
    h.parametrization = "MELANIN"
    h.inputs["Melanin"].default_value = melanina
    h.inputs["Melanin Redness"].default_value = .62
    h.inputs["Roughness"].default_value = rough
    h.inputs["Radial Roughness"].default_value = .35
    h.inputs["Coat"].default_value = .35
    h.inputs["Random Color"].default_value = .35
    nt.links.new(h.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m


def mat_espuma():
    m = mat("espuma", (.60, .60, .62), .45, Subsurface_Weight=.35, Subsurface_Scale=.06, Coat_Weight=.3, Coat_Roughness=.2)
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    co, v1, v2, ad, bu = (N(x) for x in ("ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeTexVoronoi", "ShaderNodeMath", "ShaderNodeBump"))
    v1.inputs["Scale"].default_value, v2.inputs["Scale"].default_value = 17, 42
    for v in (v1, v2):
        L(co.outputs["Object"], v.inputs["Vector"])
    ad.operation = "ADD"
    L(v1.outputs["Distance"], ad.inputs[0])
    L(v2.outputs["Distance"], ad.inputs[1])
    bu.invert = True
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .55, .03
    L(ad.outputs[0], bu.inputs["Height"])
    L(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m


def materiais():
    M = {}
    M["coral"] = mat("coral", (.82, .185, .075), .42, Subsurface_Weight=.12, Subsurface_Scale=.05)
    M["pessego"] = mat("pessego", (.86, .47, .29), .40, Subsurface_Weight=.12, Subsurface_Scale=.05)
    M["cabelo"] = mat_cabelo("cabelo", .80)
    M["espuma"] = mat_espuma()
    M["shampoo"] = mat("shampoo", (.92, .50, .20), .10, Coat_Weight=1.0, Coat_Roughness=.03, Subsurface_Weight=.4, Subsurface_Scale=.10)
    M["agua"] = mat("agua", (.86, .96, 1.0), .0, True, Transmission_Weight=1.0, IOR=1.33)
    m = bpy.data.materials.new("bolha")           # bolha de sabão: só a borda e o brilho
    m.use_nodes = True
    nt = m.node_tree
    lw, tr, gl, mx, pw = (nt.nodes.new(x) for x in ("ShaderNodeLayerWeight", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfAnisotropic", "ShaderNodeMixShader", "ShaderNodeMath"))
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (1, .86, .95, 1), .02
    pw.operation, pw.inputs[1].default_value = "POWER", 3.0
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    nt.links.new(pw.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
    M["bolha"] = m
    M["pele"] = P.bump(mat("pele", (.80, .45, .32), .42, Subsurface_Weight=.35, Subsurface_Scale=.12), 30, .12, .02)
    M["roupao"] = P.bump(mat("roupao", (.74, .66, .58), .95, Sheen_Weight=.6), 34, .8, .03)
    M["balao"] = mat("balao", (.03, .36, .52), .16, Coat_Weight=.5, Coat_Roughness=.04)
    return M


# ---------------------------------------------------------------- produto
def lugares():
    """Cerdas em anéis, como na foto: 1 + 6 + 12 + 17."""
    r = [(0, 0)]
    for n, ra, a0 in ((6, .27, .3), (12, .54, .1), (17, .80, .0)):
        r += [(ra * math.cos(a0 + math.tau * i / n), ra * math.sin(a0 + math.tau * i / n)) for i in range(n)]
    return np.array(r)


CERDAS = lugares()


class Escova:
    """Raio 1. Base das cerdas em z=0, cerdas pra -z, pegador pra +z."""

    def __init__(s, M):
        s.r = vazio("escova")
        s.r.rotation_mode = "QUATERNION"
        H.loft("disco", [c_(.86, -.015), c_(.90, -.018), c_(.955, .0), c_(.99, .045), c_(1.0, .10), c_(1.0, .20), c_(.985, .235), c_(.95, .25)], M["coral"], s.r, liso=60)
        V, F = [], []
        for i in range(44):                       # risquinhos da borda
            a = math.tau * i / 44
            b, rr_ = len(V), []
            e, tg = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            for q in range(8):
                w = math.tau * q / 8
                V.append(tuple(e * 1.0 + tg * .010 * math.cos(w) + Vector((0, 0, .125 + .040 * math.sin(w)))))
            for q in range(8):
                w = math.tau * q / 8
                V.append(tuple(e * 1.012 + tg * .006 * math.cos(w) + Vector((0, 0, .125 + .034 * math.sin(w)))))
            F += [(b + q, b + (q + 1) % 8, b + 8 + (q + 1) % 8, b + 8 + q) for q in range(8)] + [tuple(range(b + 8, b + 16))]
        obj("riscos", V, F, M["coral"], 60).parent = s.r
        # corpo: afunila até o pegador, com túnel pros dedos
        co = H.loft("corpo", [(1.94, 1.94, .97, .235), (1.95, 1.94, .97, .30), (1.93, 1.84, .92, .45), (1.88, 1.60, .80, .65), (1.78, 1.28, .62, .85), (1.62, 1.02, .50, 1.03),
                              (1.40, .84, .40, 1.17), (1.10, .72, .34, 1.265), (.70, .60, .29, 1.31), (.30, .40, .14, 1.325)], M["pessego"], None, liso=0)
        tun = obj("tunel", *s.cilindro(.56, .30, .80, 1.6), None, 0)
        cs = [tun]
        for lx, ly in ((-1, -1), (1, -1), (-1, 1), (1, 1)):   # covinhas dos dedos
            bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=1)
            e = bpy.context.object
            e.scale = (.36, .13, .17)
            e.location = (lx * .66, ly * .76, .55)
            e.rotation_euler = (.35 * ly, 0, -lx * ly * .72)
            cs.append(e)
        for c in cs:
            m = co.modifiers.new("b", "BOOLEAN")
            m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", c
        m = co.modifiers.new("r", "REMESH")
        m.mode, m.voxel_size = "VOXEL", .022
        m = co.modifiers.new("s", "SMOOTH")
        m.factor, m.iterations = .5, 7
        me = bpy.data.meshes.new_from_object(co.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        for c in cs + [co]:
            bpy.data.objects.remove(c)
        me.materials.clear()
        me.materials.append(M["pessego"])
        me.materials.append(M["coral"])
        for p in me.polygons:
            x, y, z = p.center
            p.use_smooth = True
            p.material_index = int((x / .56) ** 2 + ((z - .80) / .30) ** 2 < 1.10)
        K.poe_malha("corpo", me, None, s.r)
        # cerdas (malha que entorta por quadro)
        n, est = 14, [(.115, 0), (.105, .05), (.088, .16), (.068, .30), (.046, .44), (.028, .55), (.016, .60), (.004, HC)]
        V, F, s.alt, s.dono = [], [], [], []
        for j, (cx, cy) in enumerate(CERDAS):
            b = len(V)
            for r, h in est:
                for i in range(n):
                    a = math.tau * i / n
                    V.append((cx + r * math.cos(a), cy + r * math.sin(a), -h))
                    s.alt.append(h)
                    s.dono.append(j)
            F += [(b + q * n + i, b + (q + 1) * n + i, b + (q + 1) * n + (i + 1) % n, b + q * n + (i + 1) % n) for q in range(len(est) - 1) for i in range(n)]
            F.append(tuple(b + (len(est) - 1) * n + i for i in reversed(range(n))))
        s.V0, s.alt, s.dono = np.array(V), np.array(s.alt), np.array(s.dono)
        s.ce = obj("agua_cerdas", V, F, M["coral"], 180)
        s.ce.parent = s.r
        s.pecas = [o for o in s.r.children_recursive if o.type == "MESH"]

    @staticmethod
    def cilindro(rx, rz, cz, comp, n=48):
        V = [(rx * math.cos(math.tau * i / n), y, cz + rz * math.sin(math.tau * i / n)) for y in (-comp, comp) for i in range(n)]
        return V, [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)] + [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]

    def entorta(s, d):
        """d (35, 2): quanto a ponta de cada cerda anda de lado (em raio da escova)."""
        d = np.broadcast_to(np.asarray(d, float), (len(CERDAS), 2))[s.dono]
        k = (s.alt / HC) ** 1.8
        V = s.V0.copy()
        V[:, :2] += d * k[:, None]
        V[:, 2] += (d ** 2).sum(1) * k / HC * .55
        s.ce.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
        s.ce.data.update()

    def poe(s, loc, q, esc):
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, q, (esc,) * 3


# ---------------------------------------------------------------- cabelo
def fios(nome, P0, raio, m):
    n, k, _ = P0.shape
    c = bpy.data.hair_curves.new(nome)
    c.add_curves([k] * n)
    c.materials.append(m)
    o = bpy.data.objects.new(nome, c)
    bpy.context.collection.objects.link(o)
    a = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")
    a.data.foreach_set("value", raio.astype(np.float32).ravel())
    poe_fios(o, P0)
    return o


def poe_fios(o, Q):
    o.data.position_data.foreach_set("vector", Q.astype(np.float32).ravel())
    o.data.update_tag()


def fora(p, off, c, e):
    """Empurra pontos pra fora de um elipsoide aumentado em off."""
    ee = e + off[:, None]
    q = (p - c) / ee
    r = np.linalg.norm(q, axis=1, keepdims=True)
    return np.where(r < 1, c + q / np.maximum(r, 1e-6) * ee, p)


OMBRO_C, OMBRO_E = np.array((0, .15, 1.05)), np.array((2.05, .95, 1.02))


def penteia(n, k, sem, comp=4.0):
    """Anda cada fio da raiz até a ponta: sai da coroa, contorna a cabeça e cai."""
    g = np.random.default_rng(sem)
    # raízes espalhadas no couro cabeludo
    t1 = np.cross(COROA, (1, 0, 0))
    t1 /= np.linalg.norm(t1)
    t2 = np.cross(COROA, t1)
    th = np.arccos(1 - g.random(n) ** .85 * (1 - math.cos(math.radians(98))))
    ph = g.uniform(0, math.tau, n)
    d = np.cos(th)[:, None] * COROA + np.sin(th)[:, None] * (np.cos(ph)[:, None] * t1 + np.sin(ph)[:, None] * t2)
    dirc = np.cos(ph)[:, None] * t1 + np.sin(ph)[:, None] * t2
    alto = 1 - th / math.radians(98)
    off = .03 + .13 * alto ** .7 * g.uniform(.45, 1, n) + .02 * g.random(n)
    p = CAB + d * (EIXOS + .01)
    L = comp * (1 - .30 * (th / 1.7)) * g.uniform(.86, 1.03, n)
    ds = (L / (k - 1))[:, None]
    # mechas: cada fio segue a fase da mecha dele
    mec = np.floor(ph / math.tau * 46).astype(int)
    fase, amp = g.uniform(0, 6.3, 60)[mec], g.uniform(.5, 1.2, 60)[mec]
    Q = np.empty((n, k, 3))
    v = dirc.copy()
    for i in range(k):
        Q[:, i] = p
        s = i / (k - 1)
        w = clamp((s - .02) * 3.2)
        alvo = dirc * (1 - w) + np.array((0, -.10, -1.0)) * w
        alvo = alvo + np.array((0, -.45, 0)) * clamp(s * 4) * clamp((.45 - s) * 5) * (p[:, 1:2] > -.2)
        baixo = np.clip((CAB[2] + .25 - p[:, 2]) / .5, 0, 1) * np.clip((p[:, 2] - 2.2) / .5, 0, 1)
        alvo[:, 0] -= baixo * p[:, 0] * .34
        v = nrm(v * .55 + nrm(alvo) * .45)
        p = p + v * ds
        o = off * min(1, i / 3)
        p = fora(p, o, CAB, EIXOS)
        p = fora(p, o * 1.2 + .03, OMBRO_C, OMBRO_E)
    # onda das mechas e juntada nas pontas
    s = np.linspace(0, 1, k)[None, :]
    on = amp[:, None] * .085 * np.clip((s - .30) / .5, 0, 1) * np.sin(s * 15 + fase[:, None])
    Q[..., 0] += on
    Q[..., 1] -= .5 * on * np.sign(-Q[..., 1] + .01)
    cen = np.zeros((60, k, 3))
    cnt = np.bincount(mec, minlength=60)
    for a in range(3):
        for i in range(k):
            cen[:, i, a] = np.bincount(mec, Q[:, i, a], 60) / np.maximum(cnt, 1)
    j = (np.clip((s - .35) / .65, 0, 1) ** 1.3 * .42)[..., None]
    Q = Q * (1 - j) + cen[mec] * j
    Q += np.cumsum(g.normal(0, .0022, Q.shape), 1)
    r = np.repeat(g.uniform(.0050, .0085, n)[:, None], k, 1) * (1 - .75 * s ** 5)
    return Q, r, th


# ---------------------------------------------------------------- coisas moles
class Mole:
    def __init__(s, nome, m, n, res, alonga=False):
        s.alonga = alonga
        mb = bpy.data.metaballs.new(nome)
        mb.resolution = mb.render_resolution = res
        mb.threshold = .22
        mb.materials.append(m)
        s.o = bpy.data.objects.new(nome, mb)
        bpy.context.collection.objects.link(s.o)
        s.el = [mb.elements.new() for _ in range(n)]

    def poe(s, C, R):
        n = 0
        for c, r in zip(C, R):
            if r > .012 and n < len(s.el):
                e = s.el[n]
                e.co, e.radius = tuple(c), float(r)
                if s.alonga:
                    e.type, e.size_x, e.size_y, e.size_z = "ELLIPSOID", .55, .55, 1.0 + 1.5 * clamp((c[2] - 5.0) / .5)
                n += 1
        for e in s.el[n:]:
            e.co, e.radius = (0, 0, -40), .02
        s.o.hide_render = n == 0


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.125, .040, .150, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .95, .86, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .62, .85), 330
    l["contra"].color, l["lado"].color = (1, .93, .82), (1, .96, .92)
    l["chave"].energy, l["contra"].energy = 560, 620


def base(z):
    """Quaternion que leva o +z da escova pra direção z."""
    return Vector((0, 0, 1)).rotation_difference(Vector(z))


# ---------------------------------------------------------------- filme
class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.luzes = [(o, o.location.copy()) for o in bpy.data.objects if o.type == "LIGHT"]
        s.cam = B.camera()
        s.e = Escova(M)
        g = np.random.default_rng(3)
        # cabeça
        s.Q, r, th = penteia(17000, 40, 1)
        s.fios = fios("agua_fios", s.Q, r, M["cabelo"])
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=40, radius=1)
        s.cranio = bpy.context.object
        s.cranio.name = "cranio"
        s.cranio.location, s.cranio.scale = CAB, EIXOS * .995
        s.cranio.data.materials.append(mat("couro", (.06, .028, .018), .8))
        s.cranio.data.shade_smooth()
        V, F, n = [], [], 72
        perf = [(.50, .46, 2.25), (.62, .56, 2.12), (.70, .62, 2.02), (.82, .66, 1.95), (1.15, .74, 1.86), (1.55, .84, 1.70), (1.88, .92, 1.42), (2.02, .95, 1.0), (2.05, .95, .4), (2.05, .95, -.1)]
        for x, y, z in perf:
            V += [(x * math.cos(math.tau * i / n), .15 + y * math.sin(math.tau * i / n), z) for i in range(n)]
        F = [(q * n + i, (q + 1) * n + i, (q + 1) * n + (i + 1) % n, q * n + (i + 1) % n) for q in range(len(perf) - 1) for i in range(n)]
        s.corpo = obj("roupao", V, F, M["roupao"], 180)
        s.corpo.modifiers.new("s", "SUBSURF").render_levels = 1
        s.gola = K.tubo("gola", [(.66 * math.cos(a), .15 + .62 * math.sin(a), 2.10 + .06 * math.sin(a)) for a in np.linspace(0, math.tau, 60)], .15, M["roupao"], None)
        s.cabeca = [s.fios, s.cranio, s.corpo, s.gola]
        # caminhos por cima do cabelo (fios de cima, sem afundar), por onde escorre tudo
        cima = np.where((th < .22))[0]
        s.cam_fio = s.Q[cima]
        s.cam_n = nrm((s.cam_fio - CAB) / EIXOS ** 2)
        # espuma
        s.esp = Mole("espuma", M["espuma"], 900, .036)
        s.sh = Mole("shampoo", M["shampoo"], 330, .028)
        s.ag = Mole("aguinha", M["agua"], 760, .038, True)
        fx = [s.cam_fio[:, 9, 0], s.cam_fio[:, 9, 1]]
        s.rios = [int(np.argmin((fx[0] - x) ** 2 + (fx[1] + 1.2) ** 2 * .5)) for x in (-.05, -.55, .42, -.85, .75, .20, -.30)]
        s.prepara_espuma(g)
        s.prepara_macro(g, M)
        # balão
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=1)
        s.bal = bpy.context.object
        s.bal.name = "agua_balao"
        s.bal.data.materials.append(M["balao"])
        s.bal.data.shade_smooth()
        v = np.empty(len(s.bal.data.vertices) * 3, np.float32)
        s.bal.data.vertices.foreach_get("co", v)
        s.B0 = v.reshape(-1, 3).astype(float)
        s.no = H.loft("no", [c_(.035, -.02), c_(.045, .03), c_(.10, .10), c_(.115, .115), c_(.06, .10)], M["balao"], None, liso=60)
        # bolhas de sabão soltas
        s.bol = []
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1)
        me = bpy.context.object.data
        me.shade_smooth()
        me.materials.append(M["bolha"])
        bpy.data.objects.remove(bpy.context.object)
        for i in range(26):
            s.bol.append((K.poe_malha("bolha", me, None, None), g.uniform(-1.4, 1.4), g.uniform(-1.3, .4), g.uniform(0, 1), g.uniform(.03, .11), g.uniform(.5, 1.1), g.uniform(0, 6)))
        s.tudo = [*s.cabeca, *s.e.pecas, s.bal, s.no, *s.macro, *[b[0] for b in s.bol]]

    # ------------------------------------------------ apoio
    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        for m in (s.esp, s.sh, s.ag):
            m.o.hide_render = True
        s.e.entorta((0, 0))
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def sobe_luz(s, z):
        for o, p in s.luzes:
            o.location = p + Vector((0, 0, z))

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.9, f=2.0):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def solta_bolhas(s, t, t0):
        for o, x, y, ph, r, v, w in s.bol:
            e = t - t0 - ph
            if e < 0:
                continue
            o.hide_render = False
            k = r * min(1, e / .2)
            o.location = (x * (1 + .25 * e) + .08 * math.sin(3 * e + w), y - .6, CAB[2] + .75 + v * e + .05 * math.sin(4 * e + w))
            o.scale = (k,) * 3

    # ------------------------------------------------ escova na cabeça
    def contato(s, t):
        """Ponto do couro (direção) onde a escova está, em círculos."""
        a = t * 8.4
        return nrm(np.array((.05 + .30 * math.cos(a), -.30 + .20 * math.sin(a), 1.0)))

    def na_cabeca(s, t, alt=0.0):
        d = s.contato(t)
        n = nrm(d / EIXOS)
        p = CAB + d / np.linalg.norm(d / EIXOS)
        return p, n, p + n * (ESC * HC * .98 + alt)

    def mexe(s, t, forca):
        """Fios acompanham as cerdas; devolve a posição de todos."""
        if forca <= 0:
            return s.Q
        p, n, _ = s.na_cabeca(t)
        p0, *_ = s.na_cabeca(t - .05)
        m = np.mean([s.na_cabeca(q * math.tau / 8.4 / 8)[0] for q in range(8)], 0)
        d2 = ((s.Q - p) ** 2).sum(-1)
        g1 = np.exp(-d2 / .30) * forca
        k = np.minimum(np.arange(s.Q.shape[1]) / 4, 1)[None, :]
        return s.Q + (g1 * k)[..., None] * ((p - m) * .42 + (p - p0) * .4)

    def cerdas_arrastam(s, t, q, forca=1.0):
        v = (s.na_cabeca(t + .02)[0] - s.na_cabeca(t - .02)[0]) / .04
        l = q.inverted() @ Vector(v)
        n = max(1e-6, math.hypot(l.x, l.y))
        s.e.entorta((-l.x / n * .20 * forca, -l.y / n * .20 * forca))

    def prepara_espuma(s, g):
        """Bolotas de espuma em cima do cabelo; nascem quando a escova passa."""
        n = 1150
        az, el = g.uniform(-math.pi, math.pi, n), np.arcsin(g.uniform(.25, 1.0, n))
        d = np.c_[np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)]
        nn = nrm(d / EIXOS)
        p = CAB + d / np.linalg.norm(d / EIXOS, axis=1, keepdims=True)
        cen = nrm(np.array((.05, -.42, 1.0)))
        ang = np.arccos(np.clip((d * cen).sum(1), -1, 1))
        vai = ang < g.uniform(.50, 1.05, n)
        alto = np.clip(1.05 - ang, 0, 1)
        s.ep, s.en, s.ean = p[vai], nn[vai], ang[vai]
        m = vai.sum()
        s.ealt = .13 + g.random(m) ** 1.5 * .24 * alto[vai]
        s.er = g.uniform(.085, .165, m) * (.75 + .5 * alto[vai])
        s.et = g.uniform(0, .35, m) + 1.1 * np.clip(ang[vai] - .30, 0, 1)
        s.ef = g.uniform(0, 6.3, m)
        s.g1 = g.random(420)
        s.g2 = g.random(420)
        s.g3 = g.integers(0, len(s.cam_fio), 420)

    def espuma(s, t, quanto, lava=0.0, buraco=None, gordo=1.0):
        """quanto: segundos de esfregada; lava: segundos de enxágue."""
        c = np.array([B.mola(max(0, quanto - x) * 1.6, 5, .9) if quanto > x else 0 for x in s.et])
        P_ = s.ep + s.en * (s.ealt * gordo ** 1.6 * np.minimum(1, c))[:, None]
        P_ = P_ + .012 * np.sin(t * 9 + s.ef)[:, None] * s.en
        R = s.er * c * gordo
        if buraco is not None:                       # a escova abre espaço na espuma
            bp, bn = buraco
            v = P_ - bp
            h = (v * bn).sum(1, keepdims=True)
            lat = v - h * bn
            dl = np.linalg.norm(lat, axis=1, keepdims=True)
            alvo = ESC * 1.02 + R[:, None] * .55
            alto = h[:, 0] > ESC * .32
            R = R * np.where((dl[:, 0] < alvo[:, 0]) & alto, np.clip(1.25 - (alvo - dl)[:, 0] * 1.9, 0, 1), 1)
            P_ = np.where((dl < alvo) & alto[:, None], P_ + lat / np.maximum(dl, 1e-3) * (alvo - dl), P_)
        if lava > 0:
            e = np.maximum(0, lava - .10 - .22 * s.ean * .6)
            P_ = P_ + np.c_[0 * e, -.25 * e, -1.2 * e - 5.2 * e * e]
            P_ = fora(P_, np.full(len(P_), .12), CAB, EIXOS)
            R = R * np.clip(1 - e * 1.35, 0, 1)
        s.esp.poe(P_, R)

    def escorre(s, mole, t, n, vel, raio, off, faixa, dur=9.0, fluxo=None):
        """Coisas líquidas que andam por cima dos fios."""
        C, R = [], []
        kk = s.cam_fio.shape[1]
        for i in range(n):
            e = t - s.g1[i] * faixa
            if fluxo:
                e = e % fluxo if e > 0 else -1
            if e < 0 or e > dur:
                continue
            u = (vel * e * (.7 + .6 * s.g2[i])) / 4.0 * (kk - 1)
            if u >= kk - 2:
                continue
            j, i0 = s.g3[i], int(u)
            p = s.cam_fio[j, i0] * (1 - u + i0) + s.cam_fio[j, i0 + 1] * (u - i0)
            C.append(p + s.cam_n[j, i0] * off)
            R.append(raio * (.7 + .6 * s.g2[(i * 7) % 420]))
        return C, R

    # ------------------------------------------------ cenas
    PARADA = (Vector((1.00, -.75, 5.56)), Quaternion((0, 1, 0), .45) @ Quaternion((1, 0, 0), -.72))

    def shampoo(s, t):
        """Fio de shampoo cai na coroa e escorrega por cima do cabelo (t=0 é o quadro 0)."""
        topo = CAB + COROA / np.linalg.norm(COROA / EIXOS) * 1.13
        C, R = [], []
        ini, fim = -.45, .40                       # o fio cai entre estes tempos
        for k in range(110):
            q = .030 * k
            z = topo[2] + q
            atr = math.sqrt(max(0, 3.3 - q) * 2 / 22)
            if ini + atr - .55 < t < fim + atr - .30:
                C.append((topo[0] + .03 * math.sin(t * 13 + q * 7) * max(0, 1 - q), topo[1] + .02 * math.cos(t * 11 + q * 6) * max(0, 1 - q), z))
                R.append(.066)
        enc = clamp((t - ini) / .85)
        for k in range(22):                        # poça na coroa
            a = k * 2.4
            r = .30 * math.sqrt(k / 22) * (.35 + .65 * enc)
            d = nrm(COROA + np.array((r * math.cos(a), r * math.sin(a) - .05, 0)))
            C.append(CAB + d / np.linalg.norm(d / EIXOS) * 1.0 + nrm(d / EIXOS) * .16)
            R.append(.15 * enc)
        # riozinhos por cima dos fios, só do lado da câmera
        for j, (gi, v) in enumerate(zip(s.rios, (1.0, .55, 1.25, .40, .62, .85, 1.35))):
            comp = v * 1.05 * clamp((t + .55) / 1.5) ** .8
            for q in np.arange(.12, comp, .035):
                u = q / 4.0 * (s.cam_fio.shape[1] - 1)
                i0 = int(u)
                p = s.cam_fio[gi, i0] * (1 - u + i0) + s.cam_fio[gi, i0 + 1] * (u - i0)
                C.append(p + s.cam_n[gi, i0] * .03)
                R.append(.050 + .035 * clamp(1 - (comp - q) / .12) + .012 * math.sin(q * 17 + j))
        return C, R

    def tomadaA(s, t):
        """Shampoo só por cima; a escova mergulha, gira e a espuma cresce."""
        s.sobe_luz(2.5)
        s.liga(s.cabeca + s.e.pecas)
        ti = .86
        d = t - ti
        if d < 0:
            u = clamp((t - .42) / (ti - .42))
            w = u * u
            p, n, alvo = s.na_cabeca(0)
            p0, q0 = s.PARADA
            fl = Vector((0, 0, .05 * math.sin(t * 5)))
            rec = -.22 * math.sin(math.pi * clamp((t - .22) / .36))
            loc = (p0 + fl).lerp(Vector(alvo), w) + Vector((.3, -.2, .6)) * -rec * (1 - w)
            q = q0.slerp(base(n), suave(u * 1.15))
            s.e.poe(loc, q, ESC)
            poe_fios(s.fios, s.Q)
            C, R = s.shampoo(t)
            s.sh.poe(C, R)
            s.esp.poe([], [])
        else:
            p, n, loc = s.na_cabeca(d, .05 * math.exp(-d * 8) * abs(math.sin(d * 20)))
            q = base(n)
            s.e.poe(Vector(loc), q, ESC)
            s.cerdas_arrastam(d, q, clamp(d / .15))
            poe_fios(s.fios, s.mexe(d, clamp(d / .15)))
            C, R = s.shampoo(t)
            k = clamp(1 - d / .55)
            s.sh.poe(C, [r * k for r in R])
            s.espuma(d, d * 1.05, 0, (p + n * .12, n))
            s.solta_bolhas(d, .35)
        k = suave(t / 2.6)
        tr = .05 * math.exp(-max(0, d) * 9) * math.sin(d * 80) if d > 0 else 0
        s.mira(-12 + 26 * k, 9 + 6 * k, 12.6 - 2.4 * k, (.04 * k, 0, 4.62 + .10 * k + tr), 62, 0, .9, 2.4)

    # ------------------------------------------------ de perto
    def prepara_macro(s, g, M):
        n, k = 7600, 64
        x = np.linspace(-3.4, 3.4, k)
        y0 = g.uniform(-4.6, 2.8, n)
        raiz = g.uniform(-3.6, 2.6, n)
        alt = .03 + .34 * g.random(n) ** 1.4
        f1, f2 = g.uniform(0, 6.3, (2, n))
        mec = np.sin(y0 * 9) * .05
        X = np.repeat(x[None], n, 0)
        sub = np.clip((X - raiz[:, None]) / .7, 0, 1)
        Z = alt[:, None] * (1 - (1 - sub) ** 2) + .012 * np.sin(X * 2.2 + f1[:, None]) - .02 * (X < raiz[:, None])
        Y = y0[:, None] + mec[:, None] * np.sin(X * 1.3) + .035 * np.sin(X * 1.7 + f2[:, None] * .4)
        # raiz pra trás do começo: esconde o pedaço dentro da pele
        Z = np.where(X < raiz[:, None], -.06, Z)
        s.mq = np.stack([X, Y, Z], -1)
        s.my0 = y0
        r = np.repeat(g.uniform(.0075, .0125, n)[:, None], k, 1)
        s.mf = fios("agua_macro", s.mq, r, M["cabelo"])
        V, F, a, b = [], [], 90, 60
        for j in range(b):
            for i in range(a):
                V.append((-4.2 + 8.4 * i / (a - 1), -4.9 + 8.1 * j / (b - 1), 0))
        F = [(j * a + i, j * a + i + 1, (j + 1) * a + i + 1, (j + 1) * a + i) for j in range(b - 1) for i in range(a - 1)]
        n0 = len(V)                                  # frente da pele: corte grosso
        V += [(-4.2 + 8.4 * i / (a - 1), -4.9 - .10 * math.sin(q), -.10 + .10 * math.cos(q)) for q in np.linspace(.3, math.pi / 2, 6) for i in range(a)]
        V += [(-4.2 + 8.4 * i / (a - 1), -5.0, -3.2) for i in range(a)]
        F += [(n0 + j * a + i, n0 + j * a + i + 1, n0 + (j + 1) * a + i + 1, n0 + (j + 1) * a + i)[::-1] for j in range(6) for i in range(a - 1)]
        F += [(i, i + 1, n0 + i + 1, n0 + i)[::-1] for i in range(a - 1)]
        s.mp = obj("agua_pele", V, F, M["pele"], 180)
        s.mpv = np.array(V)
        s.macro = [s.mf, s.mp]
        m = 800
        rr_, aa = 1.12 * np.sqrt(g.random(m)), g.uniform(0, math.tau, m)
        s.fx, s.fy = rr_ * np.cos(aa), rr_ * np.sin(aa)
        s.fz, s.fr, s.ft = g.uniform(.12, .46, m), g.uniform(.085, .165, m), g.uniform(.35, 1.4, m)

    def tomadaB(s, t):
        """De perto: as cerdas entram no meio dos fios, tocam a pele e a espuma cresce."""
        s.sobe_luz(1.6)
        ZB = 2.2
        s.liga(s.macro + s.e.pecas)
        ti = .30
        d = t - ti
        cx, cy = (.38 * math.cos(d * 5.6), .16 * math.sin(d * 11.2)) if d > 0 else (.38, 0)
        if d < 0:
            alt = 1.5 * (1 - (t / ti) ** 2)
            ent = clamp(1 - alt / .55)
        else:
            alt, ent = .05 * math.exp(-d * 7) * abs(math.sin(d * 18)), 1
        toque = clamp(d / .10) if d > 0 else 0
        z = HC - .035 * toque + alt
        s.e.poe((cx, cy, ZB + z), Quaternion(), 1)
        vx = -.38 * 5.6 * math.sin(d * 5.6) if d > 0 else 0
        vy = .16 * 11.2 * math.cos(d * 11.2) if d > 0 else 0
        dob = np.array((-.08 * vx, -.06 * vy)) * toque
        s.e.entorta(dob)
        # fios abrem em volta de cada cerda
        Q = s.mq.copy()
        Q[..., 1] += .8 * cy * np.exp(-((Q[..., 0] - cx) / 1.3) ** 4) * np.exp(-(s.my0[:, None] / 1.3) ** 4) * ent
        X, Y, Z = Q[..., 0], Q[..., 1].copy(), np.clip(Q[..., 2], 0, HC)
        dy = np.zeros_like(X)
        for ax, ay in CERDAS:
            h = np.clip(Z + (z - HC), 0, HC)           # altura do fio medida a partir da ponta
            raio = (.012 + .115 * (h / HC) ** .95 + .022) * ent
            px, py = cx + ax + dob[0] * (1 - h / HC) ** 1.8, cy + ay + dob[1] * (1 - h / HC) ** 1.8
            lado = np.where(s.my0 > ay, 1.0, -1.0)[:, None]
            dd = (Y - py) * lado
            falta = np.maximum(0, raio * 1.25 - dd) * (dd > -.35)
            dy += lado * falta * np.exp(-((X - px) / .15) ** 2) * (np.abs(dd) < .45)
        Q[..., 1] = Y + dy
        Q[..., 2] += ZB
        poe_fios(s.mf, Q)
        V = s.mpv.copy()
        if toque > 0:                                  # covinha onde a ponta aperta
            for ax, ay in CERDAS:
                r2 = (V[:, 0] - cx - ax - dob[0]) ** 2 + (V[:, 1] - cy - ay - dob[1]) ** 2
                V[:, 2] -= .040 * toque * np.exp(-r2 / .008) * (V[:, 2] > -.02)
        V[:, 2] += ZB
        s.mp.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
        s.mp.data.update()
        # espuma entre as cerdas
        c = np.array([B.mola(max(0, d - x) * 1.5, 5, .9) if d > x else 0 for x in s.ft])
        C = np.c_[s.fx + cx * .85, s.fy + cy * .8, ZB + .06 + s.fz * .8]
        for ax, ay in CERDAS:                          # não cobre a cerda: escorrega pro lado
            v = C[:, :2] - (cx + ax, cy + ay)
            l = np.linalg.norm(v, axis=1, keepdims=True)
            C[:, :2] += np.where(l < .15, v / np.maximum(l, 1e-3) * (.15 - l), 0)
        s.esp.poe(C, s.fr * c)
        k = suave(t / 2.1)
        tr = .04 * math.exp(-max(0, d) * 10) * math.sin(d * 85) if d > 0 else 0
        s.mira(-24 + 34 * k, 19 - 3 * k, 9.6 - .9 * k, (cx * .60, 0, ZB + .42 + tr), 62, 2 - 4 * k, 1.0, 2.6)

    def tomadaC(s, t):
        """Parece que espeta: um balão cai nas pontas, elas dobram e ele quica."""
        s.sobe_luz(.4)
        s.liga(s.e.pecas + [s.bal, s.no])
        ZE = 1.325
        RB, PONTA = 1.02, ZE + HC
        # quiques: tempos de chegada e alturas
        g, bat = 17.0, []
        t0, h = .52, 2.6
        z, ap = None, 0
        ini = t0 - math.sqrt(2 * h / g)
        if t < t0:
            z = h - g / 2 * max(0, t - ini) ** 2
        tc, v = t0, math.sqrt(2 * g * h) * .62
        while z is None:
            CT = .17                                    # tempo encostado
            if t < tc + CT or v < .7:
                u = (t - tc) / CT
                ap = min(.42, v * .055) * math.sin(math.pi * clamp(u)) if v >= .7 else 0
                z = -ap
                break
            tv = 2 * v / g
            if t < tc + CT + tv:
                e = t - tc - CT
                z = v * e - g / 2 * e * e
                break
            tc += CT + tv
            v *= .58
        rep = .07 * clamp((t - 1.3) / .6)              # assenta com o peso
        z -= rep * (1 if z <= 0 else 0)
        ap = max(0, -z)
        s.e.poe((0, 0, ZE), Quaternion((0, 0, 1), .95 + .3 * t) @ Quaternion((1, 0, 0), math.pi), 1)
        r = np.linalg.norm(CERDAS, axis=1, keepdims=True)
        s.e.entorta(CERDAS / np.maximum(r, .05) * np.minimum(r / .5, 1) * ap * .62 + .02 * np.sin(t * 30 + r * 5) * ap)
        # balão: achata embaixo e engorda; uma covinha em cada ponta
        cz = PONTA + RB * .985 + z
        V = s.B0.copy()
        am = 1 - .32 * ap + (.05 * clamp(-(z - .3)) if z > 0 else 0)
        osc = .045 * math.exp(-max(0, t - t0) * 2.2) * math.sin((t - t0) * 30) if t > t0 else 0
        V[:, 2] *= RB * (1.06 if True else 1) * (am + osc)
        V[:, :2] *= RB / math.sqrt(am + osc)
        V[:, :2] *= (1 + .06 * np.clip(V[:, 2:3], -1, 1))
        V[:, 2] += cz
        rot = .3 * t + .95
        chao = PONTA - ap * .60 + .0
        xy = V[:, :2]
        cs, sn = math.cos(rot), math.sin(rot)
        for ax, ay in CERDAS:
            ay = -ay
            px, py = cs * ax - sn * ay, sn * ax + cs * ay
            q = np.exp(-((xy[:, 0] - px) ** 2 + (xy[:, 1] - py) ** 2) / .020)
            lim = chao + .012 - .14 * (1 - q)
            V[:, 2] = np.maximum(V[:, 2], np.where(q > .02, lim, -9))
        V[:, 2] = np.maximum(V[:, 2], chao - .14)
        s.bal.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
        s.bal.data.update()
        s.no.location = (0, 0, V[:, 2].max() + .01)
        k = suave(t / 2.4)
        tr = .03 * math.exp(-max(0, t - t0) * 9) * math.sin((t - t0) * 80) if t > t0 else 0
        s.mira(18 - 34 * k, 13 - 4 * k, 10.4 - 1.0 * k, (0, 0, 2.12 + tr), 62, 0, .9, 2.4)

    def tomadaE(s, t):
        """Cafuné: a escova roda no alto da cabeça e a espuma vira uma nuvem."""
        s.sobe_luz(2.5)
        s.liga(s.cabeca + s.e.pecas)
        p, n, loc = s.na_cabeca(t + .2)
        q = base(n)
        s.e.poe(Vector(loc), q @ Quaternion((0, 0, 1), .5 + .25 * math.sin(t * 4.2)), ESC)
        s.cerdas_arrastam(t + .2, q)
        poe_fios(s.fios, s.mexe(t + .2, 1))
        s.espuma(t, 1.0 + t * .8, 0, (p + n * .12, n), 1 + .32 * suave(t / 1.9))
        s.solta_bolhas(t, .25)
        k = suave(t / 2.1)
        s.mira(-24 + 44 * k, 20 - 6 * k, 9.4 - .5 * k, (0, 0, 4.72), 62, -2 + 4 * k, .9, 2.4)

    def tomadaD(s, t):
        """Cafuné na espuma, água leva tudo e volta pro quadro 0."""
        s.sobe_luz(2.5)
        s.liga(s.cabeca + s.e.pecas)
        ts, tl, dur = .42, .56, 2.4                  # sai da cabeça; começa a água
        p, n, loc = s.na_cabeca(t + .35)
        q = base(n)
        if t < ts:
            s.e.poe(Vector(loc), q, ESC)
            s.cerdas_arrastam(t + .35, q)
        else:
            p1, n1, l1 = s.na_cabeca(ts + .35)
            u = suave((t - ts) / .80)
            p0, q0 = s.PARADA
            tt = t - dur
            fim = p0 + Vector((0, 0, .05 * math.sin(tt * 5)))
            s.e.poe(Vector(l1).lerp(fim, u) + Vector((.35, -.75, .45)) * math.sin(math.pi * u), (base(n1)).slerp(q0, u), ESC)
        poe_fios(s.fios, s.mexe(min(t, ts + .3) + .35, 1 - clamp((t - ts) / .3)))
        lava = max(0, t - tl)
        s.espuma(t, 3.0, lava, (p + n * .12, n) if t < ts else None, 1.32)
        if 0 < lava:
            C, R = s.escorre(s.ag, lava, 420, 5.2, .21, .05, .80)
            top = CAB + COROA * 1.33
            for i in range(330):                       # jorro que vem de cima
                e = lava - s.g1[i] * .80 + .26
                if 0 < e < .27:
                    C.append((top[0] + .75 * (s.g2[i] - .5), top[1] + .55 * (s.g1[(i * 5) % 400] - .5), top[2] + 2.8 - 41 * e * e))
                    R.append(.20)
            s.ag.poe(C, R)
        if t > dur - .55:
            C, R = s.shampoo(t - dur)
            s.sh.poe(C, R)
        s.solta_bolhas(t + 1.2, 0) if t < .9 else None
        k = suave(t / 2.4)
        s.mira(16 - 28 * k, 13 - 4 * k, 11.2 + 1.4 * k, (0, 0, 4.72 - .10 * k), 62, 0, .9, 2.4)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
