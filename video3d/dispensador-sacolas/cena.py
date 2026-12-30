"""Puxa-saco de tela (dispensador de sacolas de parede) em 3D. Reusa ../alho/cena.py. Sacolas simuladas por dobra.py (sacolas.npz)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector

AQUI = Path(__file__).resolve().parent
_e = importlib.util.spec_from_file_location("alho3d", AQUI.parent / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K, G = H.B, H.K, H.G
clamp, suave, sai, mat, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 315
CORTES = [("A", 0.0), ("B", 2.7), ("C", 3.7), ("D", 4.5), ("E", 6.3), ("F", 8.1)]
V3 = Vector
QX, QY, QZ = (lambda a: Quaternion((1, 0, 0), a)), (lambda a: Quaternion((0, 1, 0), a)), (lambda a: Quaternion((0, 0, 1), a))
RT, AT, ZF, RF = .53, 3.1, -.34, .150          # raio, altura do tubo, furo de baixo
ALCA = .86                                      # altura da alça acima da borda
PAREDE = .66
c_ = lambda r, z: (2 * r, 2 * r, r, z)
CORES = dict(branca=(.80, .80, .79), estampa=(.80, .80, .79), vermelha=(.62, .018, .016), azul=(.72, .16, .008), verde=(.020, .30, .10), amarela=(.80, .42, .012), lilas=(.30, .13, .52))


# ---------------------------------------------------------------- materiais
def sacola_mat(nome, cor, img=None):
    """Plástico fininho: luz passa, brilho nas dobras."""
    m = mat("s_" + nome, cor, .34, Coat_Weight=.35, Coat_Roughness=.16)
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    p, out = nt.nodes["Principled BSDF"], nt.nodes["Material Output"]
    uv, mp, no, bu = N("ShaderNodeUVMap"), N("ShaderNodeMapping"), N("ShaderNodeTexNoise"), N("ShaderNodeBump")
    mp.inputs["Scale"].default_value = (1.5, 1, 1)
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 16, 3, 1.2
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .35, .03
    L(uv.outputs[0], mp.inputs[0])
    L(mp.outputs[0], no.inputs["Vector"])
    L(no.outputs[0], bu.inputs["Height"])
    L(bu.outputs[0], p.inputs["Normal"])
    tl, mx = N("ShaderNodeBsdfTranslucent"), N("ShaderNodeMixShader")
    tl.inputs[0].default_value = (*[min(1, c * 1.12) for c in cor], 1)
    if img:
        im = N("ShaderNodeTexImage")
        im.image = bpy.data.images.load(str(AQUI / img))
        mu = N("ShaderNodeMix")
        mu.data_type, mu.blend_type = "RGBA", "MULTIPLY"
        mu.inputs[0].default_value = 1
        mu.inputs[7].default_value = (*cor, 1)
        L(uv.outputs[0], im.inputs[0])
        L(im.outputs[0], mu.inputs[6])
        L(mu.outputs[2], p.inputs["Base Color"])
        L(mu.outputs[2], tl.inputs[0])
    mx.inputs[0].default_value = .42
    L(p.outputs[0], mx.inputs[1])
    L(tl.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs[0])
    return m


def materiais():
    M = {n: sacola_mat(n, c, "estampa.png" if n == "estampa" else None) for n, c in CORES.items()}
    M["fio"] = mat("fio", (.010, .010, .012), .45, Coat_Weight=.2)
    M["tule"] = mat("tule", (.012, .012, .015), .6, Alpha=.16)
    m = M["fita"] = mat("fita", (.007, .007, .008), .6, Coat_Weight=.12, Coat_Roughness=.4)
    nt = m.node_tree                              # trama do tecido
    co, bk, bu = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeBump")
    bk.inputs["Scale"].default_value = 38
    nt.links.new(co.outputs["Object"], bk.inputs["Vector"])
    nt.links.new(bk.outputs[0], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .5, .012
    nt.links.new(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    M["metal"] = mat("metal", (.62, .63, .65), .18, Metallic=.7, Coat_Weight=.4)
    M["placa"] = mat("placa", (.92, .95, .97), .05, Alpha=.22, Coat_Weight=1.0, Coat_Roughness=.02)
    return M


# ---------------------------------------------------------------- produto
class Tubo:
    """Tela preta, viés em cima e embaixo, faixa do lado, rede hexagonal que afunila até o furo com elástico, e alça.
    Origem no viés de baixo. As malhas começam com 'agua' porque a tela estufa por quadro."""

    def __init__(s, M):
        s.r = vazio("tubo")
        s.partes = []
        # fios verticais e anéis
        nv, nz, w = 44, 64, .0065
        P, Fc = [], []
        for i in range(nv):
            a, b = math.tau * i / nv, len(P)
            for k in range(nz + 1):
                z = AT * k / nz
                P += [(a - w / RT, z, -w), (a + w / RT, z, -w), (a + w / RT, z, w), (a - w / RT, z, w)]
            Fc += [(b + 4 * k + q, b + 4 * k + (q + 1) % 4, b + 4 * k + 4 + (q + 1) % 4, b + 4 * k + 4 + q) for k in range(nz) for q in range(4)]
        na, passo = 112, math.tau * RT / nv
        for i in range(1, int(AT / passo)):
            z, b = passo * i, len(P)
            for j in range(na):
                a = math.tau * j / na
                P += [(a, z - w, -w), (a, z - w, w), (a, z + w, w), (a, z + w, -w)]
            Fc += [(b + 4 * j + q, b + 4 * ((j + 1) % na) + q, b + 4 * ((j + 1) % na) + (q + 1) % 4, b + 4 * j + (q + 1) % 4) for j in range(na) for q in range(4)]
        s.nova("agua_tela", P, Fc, M["fio"], 0)
        # tule entre os fios
        P = [(math.tau * j / 96, AT * k / 48, -.004) for k in range(49) for j in range(96)]
        s.nova("agua_tule", P, [(k * 96 + j, k * 96 + (j + 1) % 96, k * 96 + 96 + (j + 1) % 96, k * 96 + 96 + j) for k in range(48) for j in range(96)], M["tule"], 180)
        # vieses
        for z0, z1 in ((-.02, .17), (AT - .17, AT + .02)):
            pf = [(z0, -.012), (z0 - .008, .010), (z0 + .008, .030), (z0 + .03, .034), (z1 - .03, .034), (z1 - .008, .030), (z1 + .008, .010), (z1, -.012), (z1 - .02, -.020), (z0 + .02, -.020)]
            n, m = 96, len(pf)
            P = [(math.tau * j / n, z, o) for z, o in pf for j in range(n)]
            s.nova("agua_vies", P, [(k * n + j, k * n + (j + 1) % n, ((k + 1) % m) * n + (j + 1) % n, ((k + 1) % m) * n + j) for k in range(m) for j in range(n)], M["fita"], 60)
        # faixa do lado
        P, L = [], []
        for k in range(nz + 1):
            z = AT * k / nz
            for u, o in ((-1, .008), (-.92, .020), (0, .022), (.92, .020), (1, .008)):
                P.append((math.radians(-152) + u * .17, z, o))
        s.nova("agua_faixa", P, [(k * 5 + j, k * 5 + j + 1, k * 5 + 6 + j, k * 5 + 5 + j) for k in range(nz) for j in range(4)], M["fita"], 60)
        # rede hexagonal do funil: (ângulo, u) com u 0 no viés e 1 no elástico
        nc, nl = 24, 8
        nos, ar = {}, set()

        def no(i, j):
            return nos.setdefault((i % (2 * nc), j), len(nos))
        for j in range(nl + 1):
            for i in range(2 * nc):
                a, b = no(i, j), no(i + 1, j)
                ar.add((a, b))
                if j < nl and (i + j) % 2 == 0:
                    ar.add((no(i, j), no(i, j + 1)))
        inv = {v: k for k, v in nos.items()}

        def lugar(i, j):
            zig = .17 if (i + j) % 2 == 0 else -.17
            return math.tau * i / (2 * nc), clamp((j + .5 + zig) / (nl + 1))
        P, Fc = [], []
        for a, b in ar:
            (a0, u0), (a1, u1) = lugar(*inv[a]), lugar(*inv[b])
            if a1 - a0 > math.pi:
                a0 += math.tau
            if a0 - a1 > math.pi:
                a1 += math.tau
            for q in range(3):
                b0 = len(P)
                for f in (q / 3, (q + 1) / 3):
                    aa, uu = a0 + (a1 - a0) * f, u0 + (u1 - u0) * f
                    vert = abs(a1 - a0) < 1e-6
                    e = .0062
                    for sx, so in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        P.append((aa + (sx * e / (RT * (1 - .6 * uu)) if vert else 0), -(uu + (0 if vert else sx * e / .52)), so * e))
                Fc += [(b0 + k, b0 + (k + 1) % 4, b0 + 4 + (k + 1) % 4, b0 + 4 + k) for k in range(4)]
        s.nova("agua_rede", P, Fc, M["fio"], 0)
        # elástico
        n, m = 96, 8
        P = [(math.tau * j / n, -1.0 - .0 * k, k) for k in range(m) for j in range(n)]
        s.elast = s.nova("agua_elastico", P, [(k * n + j, k * n + (j + 1) % n, ((k + 1) % m) * n + (j + 1) % n, ((k + 1) % m) * n + j) for k in range(m) for j in range(n)], M["fita"], 180)
        s.nm = (n, m)
        # alça: sobe de trás da borda até o gancho
        zt = AT + ALCA
        pe = [V3((-.36, .425, AT - .12)), V3((-.33, .44, AT + .05)), V3((-.20, .49, AT + .45)), V3((-.075, .515, zt - .10)), V3((-.045, .52, zt - .035)), V3((0, .52, zt)), V3((.045, .52, zt - .035)), V3((.075, .515, zt - .10)), V3((.20, .49, AT + .45)), V3((.33, .44, AT + .05)), V3((.36, .425, AT - .12))]
        cam = []
        for i in range(len(pe) - 1):
            a, b, c, d = pe[max(0, i - 1)], pe[i], pe[i + 1], pe[min(len(pe) - 1, i + 2)]
            for k in range(6):
                u = k / 6
                cam.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
        cam.append(pe[-1])
        V, Fc = [], []
        for k, p in enumerate(cam):
            t = (cam[min(k + 1, len(cam) - 1)] - cam[max(k - 1, 0)]).normalized()
            perto = clamp((zt - p.z) / .22)       # no gancho a fita vira de lado; nas pernas fica de frente
            lado = (V3((0, 1, 0)) * (1 - perto) + V3((-t.z, 0, t.x)) * (perto if k < len(cam) / 2 else perto) * (1 if t.z > 0 else -1) + V3((0, .25, 0)) * perto)
            lado = (lado - t * lado.dot(t)).normalized() * .068
            V += [tuple(p - lado), tuple(p + lado)]
        Fc = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(cam) - 1)]
        o = obj("alca", V, Fc, M["fita"], 180)
        o.modifiers.new("s", "SOLIDIFY").thickness = .020
        o.parent = s.r
        s.partes.append((o, None))
        s.forma()

    def nova(s, nome, P, F, m, liso):
        P = np.array(P, float)
        o = obj(nome, np.zeros((len(P), 3)), [tuple(f) for f in F], m, 0)
        if liso:
            o.data.shade_smooth()
        o.parent = s.r
        s.partes.append((o, P))
        return o

    def forma(s, bojos=(), rf=RF, zf=ZF):
        """bojos: (altura, quanto, largura) da estufada; rf: abertura do elástico; zf: altura do furo."""
        for o, P in s.partes:
            if P is None:
                continue
            a, z, off = P[:, 0], P[:, 1], P[:, 2]
            if o is s.elast:
                n, m = s.nm
                f = math.tau * off / m
                fr = 1 + .18 * np.sin(a * 34)
                r, z = rf + .024 + .026 * np.cos(f) * fr, zf + .026 * np.sin(f) * fr
            else:
                u = np.clip(-z, 0, 1)
                fun = o.name.startswith("agua_rede")
                r = RT + off + ((rf + .020 - RT) * u ** 1.25 if fun else 0)
                if fun:
                    z = zf * u + .02 * (1 - u)
                for zb, q, l in bojos:
                    r = r + q * np.exp(-((z - zb) / l) ** 2)
            co = np.stack([r * np.cos(a), r * np.sin(a), z], 1)
            o.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
            o.data.update()

    def pecas(s):
        return [o for o, _ in s.partes]


def gancho(M):
    """Gancho adesivo genérico. Origem onde a alça apoia."""
    r = vazio("gancho")
    y = PAREDE - .52
    H.loft("placa", [(.32, .32, .08, 0), (.35, .35, .09, .010), (.35, .35, .09, .024), (.32, .32, .08, .034)], M["placa"], r, liso=40).rotation_euler = Euler((math.pi / 2, 0, 0))
    r.children[0].location = (0, y - .004, .20)
    K.tubo("haste", [(0, y - .03, .24), (0, y - .06, .24), (0, y - .075, .20), (0, y - .075, .02), (0, y - .10, -.030), (0, y - .15, -.045), (0, y - .20, -.030), (0, y - .225, .02), (0, y - .225, .07)], .017, M["metal"], r)
    H.loft("botao", [c_(.075, 0), c_(.075, .02), c_(.05, .035), c_(.012, .04)], M["metal"], r, liso=40).rotation_euler = Euler((math.pi / 2, 0, 0))
    r.children[-1].location = (0, y - .03, .24)
    return r


# ---------------------------------------------------------------- sacolas
D = np.load(AQUI / "sacolas.npz")
QUAD, UVS = D["f"], D["uv"]
PUXA = [D[f"puxa{i}"].astype(np.float32) / 6000 for i in (0, 1)]
MAE, IDEAL = D["mae"].astype(np.float32) / 6000, D["ideal"].astype(np.float32) / 6000
SOLTA = [D[f"solta{i}"].astype(np.float32) / 6000 for i in range(4)]
BOLA = [D[f"bola{i}"].astype(np.float32) / 6000 for i in range(6)]


def malha_sacola(nome, co, m):
    me = bpy.data.meshes.new(nome)
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.ravel())
    me.loops.add(len(QUAD) * 4)
    me.loops.foreach_set("vertex_index", QUAD.ravel())
    me.polygons.add(len(QUAD))
    me.polygons.foreach_set("loop_start", np.arange(0, len(QUAD) * 4, 4, dtype=np.int32))
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", UVS[QUAD.ravel()].ravel())
    me.update(calc_edges=True)
    me.shade_smooth()
    me.materials.append(m)
    return me


class Sacola:
    """Sacola que muda de forma: x = lista de quadros da simulação."""

    def __init__(s, M, cor):
        s.r = vazio("sac")
        s.o = bpy.data.objects.new("agua_sac", malha_sacola("agua_sac", IDEAL, M[cor]))
        bpy.context.collection.objects.link(s.o)
        s.o.parent = s.r

    def poe(s, X, q, loc, rot=None, esc=1.0):
        q = clamp(q, 0, len(X) - 1)
        i = int(q)
        co = X[i] if q == i else X[i] * (1 - (q - i)) + X[min(i + 1, len(X) - 1)] * (q - i)
        s.o.data.vertices.foreach_set("co", co.ravel())
        s.o.data.update()
        s.o.hide_render = False
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, rot or Quaternion(), (esc,) * 3


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.040, .150, .300, 1)
    nt["Roughness"].default_value = .55
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.92, .96, 1, 1), .55
    l = bpy.data.lights
    l["halo"].energy = 0
    l["contra"].color, l["lado"].color = (1, .95, .92), (1, .97, .95)
    l["chave"].energy, l["frente"].energy = 620, 300


# ---------------------------------------------------------------- filme
NB = 16                                           # sacolas no tubo
MAEP = V3((-1.22, -.62, 0))                       # sacola das sacolas no chão
ZA = .62                                          # altura do tubo na cena A
SEQ = ["branca", "estampa", "vermelha", "branca", "azul", "branca", "amarela", "estampa", "branca", "verde", "branca", "vermelha", "estampa", "lilas", "branca", "azul"]


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.luz = {o.name: (o, o.location.copy()) for o in bpy.data.objects if o.type == "LIGHT"}
        pf = [(-9, 0), (PAREDE - .35, 0)] + [(PAREDE - .35 + .35 * math.sin(a), .35 - .35 * math.cos(a)) for a in [math.pi / 2 * i / 10 for i in range(1, 11)]] + [(PAREDE, 26)]
        s.parede = obj("parede", [(x, y, z + .002) for y, z in pf for x in (-16, 16)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pf) - 1)], bpy.data.materials["fundo"], 180)
        s.t = Tubo(M)
        s.g = gancho(M)
        rnd = random.Random(7)
        s.b = []
        for i in range(NB):
            o = bpy.data.objects.new("bola", malha_sacola("bola", BOLA[i % 6], M[SEQ[i]]))
            bpy.context.collection.objects.link(o)
            o.rotation_mode = "QUATERNION"
            s.b.append(dict(o=o, no=o.data, livre=malha_sacola("bolal", SOLTA[i % 4], M[SEQ[i]]), z=.24 + (AT - .62) * i / (NB - 1), q=QZ(rnd.uniform(0, 6)) @ QX(rnd.choice((0, math.pi)) + rnd.uniform(-.12, .12)),
                            e=V3((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), w=rnd.uniform(5, 11) * rnd.choice((-1, 1)), d=rnd.uniform(-1, 1), a=rnd.uniform(-.4, .4)))
        s.mae = Sacola(M, "estampa")
        s.s = [Sacola(M, c) for c in ("vermelha", "estampa", "azul", "amarela", "verde", "branca", "lilas")]
        s.tudo = [*s.t.pecas(), *[o for o in s.g.children_recursive if o.type == "MESH"], *[b["o"] for b in s.b], s.mae.o, *[x.o for x in s.s]]

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.5, f=2.4):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    # ---- peças
    def pendura(s, z=0.0, ang=0.0, frente=0.0, giro=0.0, bojos=(), rf=RF, zf=ZF, solto=None, gz=None):
        """Tubo pendurado: balança em volta do gancho (ang de lado). Devolve função local -> mundo."""
        topo = V3((0, .52, z + AT + ALCA))
        for o, p in s.luz.values():                # as luzes sobem junto
            o.location = p + V3((0, 0, z - ZA + .9))
        for o in s.t.pecas():
            o.hide_render = False
        for o in s.g.children_recursive:
            o.hide_render = False
        s.g.location = topo if gz is None else V3((0, .52, gz + AT + ALCA))
        q = QY(ang) @ QX(frente) @ QZ(giro)
        base = topo + (solto or V3())
        s.t.r.rotation_quaternion = q
        s.t.r.location = base + q @ V3((0, -.52, -AT - ALCA))
        s.t.forma(bojos, rf, zf)
        return lambda p: s.t.r.location + q @ V3(p), q

    def dentro(s, i, w, q, sobe=0.0, esc=1.0):
        """Sacola i no lugar dela dentro do tubo."""
        b = s.b[i]
        b["o"].hide_render = False
        b["o"].data = b["no"]
        b["o"].location, b["o"].rotation_quaternion = w((0, 0, b["z"] + sobe)), q @ b["q"]
        b["o"].scale = (.985 * esc,) * 3

    LUG = ((-.28, -.05, .08), (.30, -.08, .04), (.02, -.30, .12), (-.05, .24, .22), (.06, -.04, .48), (-.34, .22, .36), (.36, .18, .34))

    def espia(s, i, t, d, base):
        """Sacolas transbordando da boca da sacola das sacolas."""
        b, n = s.b[i], len(s.LUG)
        v = .035 * math.sin(t * 40 + i * 2)
        b["o"].hide_render, b["o"].data = False, b["livre"]
        b["o"].location = base + V3((.0, .0, 1.62)) + V3(s.LUG[n - 1 - i]) + V3((v, 0, .3 * abs(v) + .5 * clamp(1 + d / .12)))
        b["o"].rotation_quaternion, b["o"].scale = b["q"], (.74,) * 3

    # ---- A
    def tomadaA(s, t):
        """A sacola das sacolas estoura e o puxa-saco engole uma por uma."""
        G0, P1, VOO = .06, .082, .48               # primeira sai, intervalo, duração do voo
        cheg = [G0 + P1 * i + VOO for i in range(NB)]
        tf = 2.28                                  # a mãe entra
        bj, ang = [], 0
        for i, c in enumerate(cheg + [tf]):
            d = t - c
            if 0 < d < .9:
                zf = s.b[i]["z"] if i < NB else AT - .35
                z = max(zf, AT - .1 - 7.5 * d)
                bj.append((z, .055 * math.exp(-d * 7) * (1.5 if i == NB else 1), .26))
                ang += (.012 if i < NB else .045) * (1 if i % 2 else -1) * math.exp(-d * 4) * math.sin(d * 13)
        w, q = s.pendura(ZA, ang, bojos=bj)
        boca = MAEP + V3((.02, 0, 1.55))
        for i, b in enumerate(s.b):
            d = t - (G0 + P1 * i)
            if d < 0:                              # espiando na boca da sacola
                if i < len(s.LUG):
                    s.espia(i, t, d, MAEP)
                continue
            u = d / VOO
            alto = V3((0, -.10, ZA + AT + .85))
            if u < 1:
                b["o"].hide_render, b["o"].data = False, b["livre"]
                p0 = (MAEP + V3((0, 0, 2.12)) + V3(s.LUG[len(s.LUG) - 1 - i])) if i < len(s.LUG) else boca + V3((.25 * b["d"], -.1, .35))
                if u < .72:                        # arco até em cima da boca do tubo
                    k = u / .72
                    c1 = V3((-1.35 + .35 * b["d"], -.75 + .5 * b["a"], ZA + AT + 1.12 + .2 * b["d"]))
                    p = p0 * (1 - k) ** 2 + c1 * 2 * k * (1 - k) + alto * k * k
                else:
                    k = (u - .72) / .28
                    p = alto.lerp(w((0, 0, AT + .1)), k ** 1.5)
                b["o"].location = p
                b["o"].rotation_quaternion = Quaternion(b["e"], b["w"] * (1 - u)) @ b["q"]
                b["o"].scale = (.74 + .16 * clamp(u * 2.5),) * 3
            else:
                dd = d - VOO
                z = max(b["z"], AT + .1 - 5.5 * dd - 6 * dd * dd)
                s.dentro(i, w, q, z - b["z"], .87 + .13 * clamp(dd / .15))
        # a mãe esvazia, vira bolinha e entra também
        tq = tf - .46
        if t < tq:
            x = 46 * clamp((t - .05) / (tq - .05))
            tr = .012 * math.sin(t * 95) * clamp(1.6 - t)
            s.mae.poe(MAE, x, MAEP + V3((tr, 0, 0)))
        elif t < tf + .25:
            u = (t - tq) / .46
            alto = V3((0, -.10, ZA + AT + .85))
            if u < .8:
                k = u / .8
                p = (MAEP + V3((0, 0, .25))) * (1 - k) ** 2 + V3((-1.3, -.9, ZA + AT + 1.7)) * 2 * k * (1 - k) + alto * k * k
            else:
                p = alto.lerp(w((0, 0, AT - .15)), clamp((u - .8) / .2) ** 1.4) if u < 1 else w((0, 0, AT - .15 - .12 * sai((t - tf) / .2)))
            r = Quaternion((.6, .7, .3), 9 * (1 - clamp(u)))
            r.normalize()
            s.mae.poe(MAE, 46, p + r @ V3((0, 0, -.25)), r, .95)
        if t >= tf + .25:
            s.mae.poe(MAE, 46, w((0, 0, AT - .27)) + q @ V3((0, 0, -.25)), q, .95)
        k = suave(t / 2.7)
        d = t - tf
        tr = .04 * math.exp(-d * 9) * math.sin(d * 70) if d > 0 else 0
        s.mira(-13 + 17 * k, 5 + 2 * k, 15.0 - 1.4 * k, (-.46 + .36 * k, 0, 2.50 + .08 * k + tr), 62, 1.5 - 1.5 * k)

    def cheio(s, w, q, n=NB, sobe=0.0):
        for i in range(n):
            s.dentro(i, w, q, sobe)

    # ---- B
    def tomadaB(s, t):
        """Voa cheio e engancha: balança com peso."""
        ti = .26
        d = t - ti
        z = ZA
        if d < 0:
            u = clamp(t / ti)
            solto = V3((1.5 * (1 - u) ** 1.3, -1.0 * (1 - u) ** 1.2, .16 * math.sin(math.pi * u) - .5 * (1 - u) ** 2))
            ang, bj = -.50 + .10 * u, ()
        else:
            solto = None
            ang = -.40 * math.exp(-d * 2.3) * math.cos(d * 8.2)
            bj = [(.5, .035 * math.exp(-d * 6) * math.cos(d * 24), .6)]
        w, q = s.pendura(z, ang, giro=-.9 * math.exp(-t * 2.2), bojos=bj, solto=solto)
        s.cheio(w, q)
        k = suave(t / 1.0)
        tr = .04 * math.exp(-d * 9) * math.sin(d * 75) if d > 0 else 0
        s.mira(20 - 26 * k, 1 + 6 * k, 13.6 - 1.0 * k, (0, 0, z + 1.95 + tr), 62, -4 + 4 * k)

    # ---- C
    def tomadaC(s, t):
        """De cima, de perto: duas entram pela boca."""
        z = 1.2
        bj, ang = [], 0
        tc = (.16, .46)
        for c in tc:
            d = t - c
            if d > 0:
                bj.append((max(AT - .75, AT - .1 - 5 * d), .07 * math.exp(-d * 6), .24))
                ang += .02 * math.exp(-d * 4) * math.sin(d * 14)
        w, q = s.pendura(z, ang, bojos=bj)
        s.cheio(w, q, NB - 3, -.12)
        for c, i in zip(tc, (NB - 3, NB - 2)):
            b, d = s.b[i], t - c
            b["o"].hide_render, b["o"].data = d < -.30, b["livre"] if d < 0 else b["no"]
            topo = AT - (.62 if i == NB - 3 else .34)
            if d < 0:
                zz = AT + .1 + 2.6 * (max(0, -d) / .30) ** .8
                ro = Quaternion(b["e"], b["w"] * -d * 1.2) @ b["q"]
                am = .86
            else:
                zz = max(topo, AT + .1 - 6 * d) + .05 * math.exp(-d * 8) * math.sin(d * 30)
                ro, am = q @ b["q"], .86 + .125 * clamp(d / .1)
            b["o"].location, b["o"].rotation_quaternion, b["o"].scale = w((0, -.03 if d < 0 else 0, zz)), ro, (am,) * 3
        k = suave(t / .8)
        s.mira(-18 + 14 * k, 31 - 6 * k, 7.6 - .5 * k, (0, 0, z + AT - .10), 62, 3 - 3 * k, .5, 2.0)

    # ---- D
    def sai_uma(s, sac, X, d, z, w, q0=QZ(0), vel=30.0, vai=(0, 0, 0), espera=.50):
        """d = tempo desde que começou a puxar. Depois de aberta, vai embora flutuando."""
        if d < 0:                                  # escondida, mas já no lugar: senão o borrão sai riscado
            sac.r.location, sac.r.rotation_quaternion = V3((0, 0, z)).lerp(w((0, 0, -.15)) + V3((0, 0, .15)), 1), q0
            return
        e = max(0, d - espera)
        loc = V3((0, 0, z)).lerp(w((0, 0, -.15)) + V3((0, 0, .15)), 1 - suave((d - .25) / .2)) + V3(vai) * (e * e * 6 + e * 1.1)
        ro = QZ(.5 * e * (1 if vai[0] > 0 else -1)) @ QY(.35 * clamp(e * 3) * (-1 if vai[0] > 0 else 1) * .6)
        # gira em volta do meio da sacola
        c = V3((0, 0, -2.4))
        sac.poe(X, d * vel, loc + c - (ro @ c), ro @ q0)

    def furo(s, ds, z):
        """Abertura do elástico e puxão pra baixo conforme as sacolas passam."""
        rf, zf, ang = RF, ZF, 0
        for d in ds:
            if d > 0:
                rf += .035 * math.sin(math.pi * clamp(d / .46)) + .020 * math.exp(-max(0, d - .46) * 9) * math.sin(max(0, d - .46) * 40)
                zf -= .10 * math.sin(math.pi * clamp(d / .46)) ** 1.5 - .07 * math.exp(-max(0, d - .46) * 8) * math.sin(max(0, d - .46) * 34)
                ang += .022 * math.exp(-max(0, d - .42) * 4) * math.sin(max(0, d - .42) * 15)
        return rf, zf, ang

    TP = (.02, .56, 1.08)

    def tomadaD(s, t):
        """Embaixo: puxa uma, sai uma. Três estalos."""
        z = 4.6
        ds = [t - a for a in s.TP]
        rf, zf, ang = s.furo(ds, z)
        w, q = s.pendura(z, ang * .5, rf=rf, zf=zf)
        s.cheio(w, q)
        for k, (sac, X, vai, g) in enumerate(((s.s[0], 0, (-1.6, -.5, -.6), .3), (s.s[1], 1, (1.6, -.5, -.4), 0.0), (s.s[2], 0, (-1.4, -.4, -.5), 2.6))):
            s.sai_uma(sac, PUXA[X], ds[k], z, w, QZ(g), vai=vai)
        k = suave(t / 1.8)
        tr = sum(.03 * math.exp(-(d - .42) * 10) * math.sin((d - .42) * 80) for d in ds if d > .42)
        s.mira(-12 + 20 * k, 4 - 3 * k, 12.6 - .5 * k, (0, 0, z - 1.35 + tr), 62, -2 + 3 * k, .4, 2.4)

    # ---- E
    TE = (.10, .52, .94, 1.30)

    def tomadaE(s, t):
        """A tela mostra o nível descendo a cada puxada."""
        z = 4.6
        tira = 3
        cai = sum(tira * suave((t - a - .10) / .26) for a in s.TE)
        ds = [t - a for a in s.TE]
        rf, zf, ang = s.furo(ds, z)
        w, q = s.pendura(z, ang, rf=rf, zf=zf, giro=.25 - .3 * t)
        dz = (AT - .62) / (NB - 1)
        for i in range(NB):
            alt = s.b[i]["z"] - cai * dz
            if alt < .10:
                continue
            s.dentro(i, w, q, -cai * dz)
        for k, sac in enumerate((s.s[3], s.s[5], s.s[4], s.s[0])):
            s.sai_uma(sac, PUXA[k % 2], ds[k], z, w, QZ(k * 1.3), vel=36, vai=((-1) ** k * 1.5, -.3, -1.8), espera=.36)
        k = suave(t / 1.8)
        s.mira(14 - 20 * k, 5 - 2 * k, 13.4 - .6 * k, (0, 0, z + .75), 62, 0, .5, 2.4)

    # ---- F
    def tomadaF(s, t):
        """As últimas abrem e sobem que nem balão; a sacola das sacolas cai de novo no lugar do quadro 0."""
        T = (TOTAL - CORTES[-1][1] * FPS) / FPS
        tt = (.0, .26, .52, .78)
        ds = [t - a for a in tt]
        rf, zf, ang = s.furo(ds, ZA)
        z = ZA + 3.3 * (1 - suave((t - 1.25) / (T - 1.25)))
        w, q = s.pendura(z, ang * 1.8 * clamp((T - t) / .4), rf=rf, zf=zf)
        dz = (AT - .62) / (NB - 1)
        for i in range(12, NB):                    # as quatro últimas descem
            alt = .24 + (i - 12) * dz * 1.3 - sum(dz * 1.6 * suave((t - a - .05) / .25) for a in tt)
            if alt > .05:
                s.dentro(i, w, q, alt - s.b[i]["z"])
        for k, (d, sac) in enumerate(zip(ds, (s.s[1], s.s[0], s.s[4], s.s[3]))):
            if d < 0:
                sac.r.location, sac.r.rotation_quaternion = w((0, 0, 0)), QZ((0, .3, 1.3, 2.6)[k])
                continue
            e = max(0, d - .38)
            l = -(-1) ** k
            sobe = e * 1.0 + 7.0 * e * e
            c = V3((0, 0, -2.4))
            ro = QZ(l * .8 * e) @ QY(-l * .22 * math.sin(clamp(e * 2.4) * math.pi / 2))
            if d < 1.6:
                sac.poe(PUXA[k % 2], d * 36, V3((l * 1.80 * sai(e / .34, 2), -.75 * sai(e / .34, 2), z + sobe)) + (w((0, 0, -.15)) + V3((0, 0, .15 - z))) * (1 - suave((d - .25) / .2)) + c - (ro @ c), ro @ QZ((0, .3, 1.3, 2.6)[k]))
        d = t - T
        if d > -.42:
            base = MAEP + V3((0, 0, 15 * d * d - 1.2 * d))
            s.mae.poe(MAE, 0, base)
            for i in range(len(s.LUG)):
                s.espia(i, 0, -.3, base)
                s.b[i]["o"].location.z += .10 * clamp(-d * 5) * (1 + i * .3)
        k, k2 = suave((t - .3) / (T - .3)), z - ZA
        s.mira(6 - 19 * k, 3 + 2 * k, 14.2 + .8 * k, (-.46 * k, 0, 2.30 + .20 * k + k2 - .9 * (k2 / 3.3)), 62, 1.5 * k)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
