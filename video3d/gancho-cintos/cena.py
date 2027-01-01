"""Cabide de ganchos pra cintos (formato absurdo: os cintos acordaram e viraram cobras). Reusa ../alho e ../prateleira."""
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
H, B, K, G = P.H, P.B, P.K, P.G
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio

FPS = 30
TOTAL = 378
CORTES = [("A", 0.0), ("B", 2.4), ("C", 4.2), ("D", 6.2), ("E", 7.9), ("F", 9.7)]
EC, EG = 1.12, 1.15           # escala do cinto e do cabide
L = 2.25 * EC                  # comprimento do cinto
LW, TH = .225, .034
VARAO = 5.37
RH, ZH, RT, ZT = .395, -1.36, .585, -.93   # fundo do gancho e ponta
qz = lambda a: Quaternion((0, 0, 1), a)
qx = lambda a: Quaternion((1, 0, 0), a)
qy = lambda a: Quaternion((0, 1, 0), a)
CORES = [(.165, .036, .007), (.012, .011, .013), (.165, .006, .009), (.290, .105, .010), (.050, .015, .007), (.400, .290, .165)]
COST = [(.75, .50, .25), (.55, .55, .55), (.90, .55, .45), (.95, .80, .50), (.60, .38, .20), (.34, .20, .10)]
FI = [math.radians(-106 + 60 * k) for k in range(6)]


def nrm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ---------------------------------------------------------------- materiais
def couro(nome, cor, cost, larg=LW, k=1.0):
    """Couro com pesponto tracejado e furos, tudo pela UV (u = comprimento, v = -1..1)."""
    m = mat(nome, cor, .42, Coat_Weight=.30, Coat_Roughness=.28)
    nt = m.node_tree
    N, Li = nt.nodes.new, nt.links.new
    p = nt.nodes["Principled BSDF"]
    uv, sp = N("ShaderNodeUVMap"), N("ShaderNodeSeparateXYZ")
    uv.uv_map = "uv"
    Li(uv.outputs[0], sp.inputs[0])

    def M(op, a, b=None):
        n = N("ShaderNodeMath")
        n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                Li(x, n.inputs[i])
        return n.outputs[0]
    u, v = sp.outputs[0], sp.outputs[1]
    av = M("ABSOLUTE", v)
    linha = M("LESS_THAN", M("ABSOLUTE", M("SUBTRACT", av, .74)), .055)
    trac = M("LESS_THAN", M("FRACT", M("MULTIPLY", u, 15.0)), .62)
    pesp = M("MULTIPLY", linha, trac)
    fu = M("SUBTRACT", M("FRACT", M("MULTIPLY", M("SUBTRACT", u, 1.60), 8.0)), .5)
    d = M("SQRT", M("ADD", M("POWER", M("MULTIPLY", fu, .125), 2.0), M("POWER", M("MULTIPLY", v, LW / 2), 2.0)))
    furo = M("MULTIPLY", M("LESS_THAN", d, .0155), M("MULTIPLY", M("GREATER_THAN", u, 1.60), M("LESS_THAN", u, 2.10)))
    no = N("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 9.0, 5
    cb = N("ShaderNodeMapRange")
    cb.inputs["To Min"].default_value, cb.inputs["To Max"].default_value = .72, 1.28
    Li(uv.outputs[0], no.inputs["Vector"])
    Li(no.outputs[0], cb.inputs[0])
    hs = N("ShaderNodeHueSaturation")
    hs.inputs["Color"].default_value = (*cor, 1)
    Li(cb.outputs[0], hs.inputs["Value"])
    m1, m2 = N("ShaderNodeMix"), N("ShaderNodeMix")
    for x in (m1, m2):
        x.data_type = "RGBA"
    Li(pesp, m1.inputs[0])
    Li(hs.outputs[0], m1.inputs[6])
    m1.inputs[7].default_value = (*cost, 1)
    Li(furo, m2.inputs[0])
    Li(m1.outputs[2], m2.inputs[6])
    m2.inputs[7].default_value = (.004, .003, .003, 1)
    Li(m2.outputs[2], p.inputs["Base Color"])
    return m


def materiais():
    M = P.materiais()
    for i, (c, k) in enumerate(zip(CORES, COST)):
        M[f"c{i}"] = couro(f"c{i}", c, k)
    M["aco"] = mat("aco", (.66, .67, .69), .17, Metallic=1.0)
    M["ouro"] = mat("ouro", (.80, .52, .20), .20, Metallic=1.0)
    M["faia"] = P.materiais()["madeira"]
    nt = M["faia"].node_tree
    for n in nt.nodes:
        if n.type == "VALTORGB":
            n.color_ramp.elements[0].color, n.color_ramp.elements[1].color = (.60, .34, .15, 1), (.74, .47, .23, 1)
        if n.type == "MAPPING":
            n.inputs["Scale"].default_value = (9, 9, 1.2)
    M["fora"] = mat("fora", (.004, .042, .038), .36, Coat_Weight=.35, Coat_Roughness=.2)
    M["dentro"] = mat("dentro", (.007, .062, .056), .55)
    M["gav"] = mat("gav", (.006, .060, .053), .34, Coat_Weight=.35, Coat_Roughness=.2)
    return M


# ---------------------------------------------------------------- cinto
class Cinto:
    """Tira de couro de comprimento fixo + fivela rígida. forma(pontos da cabeça pro rabo, dica de largura)."""

    def __init__(s, M, i, metal="aco", n=72, comp=L, esc=EC, couro_=None):
        s.n, s.comp, s.e = n, comp, esc
        s.U = np.linspace(.20 * esc, comp, n)
        a = [(-1, -.55), (-.93, -1), (.93, -1), (1, -.55), (1, .55), (.93, 1), (-.93, 1), (-1, .55)]
        s.perfil = np.array(a)
        V = [(0, 0, 0)] * (n * 8)
        F = [(k * 8 + j, k * 8 + (j + 1) % 8, (k + 1) * 8 + (j + 1) % 8, (k + 1) * 8 + j) for k in range(n - 1) for j in range(8)]
        F += [tuple(reversed(range(8))), tuple(range((n - 1) * 8, n * 8))]
        me = bpy.data.meshes.new("agua_cinto")
        me.from_pydata(V, [], F)
        uv = me.uv_layers.new(name="uv")
        co = np.array([(s.U[l.vertex_index // 8] / esc, a[l.vertex_index % 8][0]) for l in me.loops], dtype=np.float32)
        uv.data.foreach_set("uv", co.ravel())
        me.materials.append(couro_ or M[f"c{i % 6}"])
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(50))
        s.o = bpy.data.objects.new("agua_cinto", me)
        bpy.context.collection.objects.link(s.o)
        # largura: ponta afinada; dobra da fivela mais grossa
        rab = np.clip((comp - s.U) / (.13 * esc), 0, 1)
        s.larg = LW / 2 * esc * np.sqrt(np.maximum(1 - (1 - rab) ** 2, .02))
        s.esp = TH / 2 * esc * (1 + .9 * (s.U < .44 * esc))
        # fivela: barra de longe na origem, cinto entra em z = -.25
        s.f = vazio("agua_fiv")
        me_ = M[metal]
        r = .026
        q = [(x, 0, z - .125) for x, z in B.rr(.335, .25 + .0, .075, 6)]
        K.tubo("agua_aro", q + q[:2], r, me_, s.f)
        s.pino = vazio("agua_pino", s.f)
        s.pino.location = (0, 0, -.25)
        K.tubo("agua_pin", [(0, .012, -.02), (0, .030, .05), (0, .034, .20), (0, .030, .285)], .0185, me_, s.pino, .011)
        s.f.scale = (esc,) * 3
        s.pas = vazio("agua_pas")       # passador de metal
        for (x, y, sx, sy) in ((0, 1, LW + .05, .014), (0, -1, LW + .05, .014), (1, 0, .014, .085), (-1, 0, .014, .085)):
            o = H.caixas("agua_p", [(x * (LW / 2 + .018), y * .040, 0, sx, sy, .075)], me_, s.pas)
        s.pas.scale = (esc,) * 3
        s.p = [s.o, *[o for o in s.f.children_recursive if o.type == "MESH"], *s.pas.children]
        s.liga(False)

    def liga(s, v=True):
        for o in s.p:
            o.hide_render = not v

    def forma(s, pts, dica, lingua=0.0):
        """pts: curva densa (k,3) da fivela pro rabo; dica: (3,) ou (k,3). lingua = graus do pino."""
        pts = np.asarray(pts, float)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        if d[-1] < s.comp:                 # falta curva: continua reto
            e = nrm(pts[-1] - pts[-2])
            pts = np.vstack([pts, pts[-1] + e * (s.comp - d[-1] + .01)])
            d = np.r_[d, s.comp + .01]
            if np.ndim(dica) == 2:
                dica = np.vstack([dica, dica[-1]])
        em = lambda u, A: np.stack([np.interp(u, d, A[:, k]) for k in range(3)], -1)
        q = em(s.U, pts)
        h = .03 * s.e
        T = nrm(em(np.minimum(s.U + h, s.comp), pts) - em(np.maximum(s.U - h, 0), pts))
        D = np.broadcast_to(np.asarray(dica, float), (s.n, 3)) if np.ndim(dica) == 1 else em(s.U, np.asarray(dica, float))
        W = nrm(D - (D * T).sum(1, keepdims=True) * T)
        Nn = np.cross(-T, W)
        V = q[:, None] + s.perfil[None, :, :1] * (s.larg[:, None, None] * W[:, None]) + s.perfil[None, :, 1:] * (s.esp[:, None, None] * Nn[:, None])
        s.o.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
        s.o.data.update()
        # fivela
        p0 = pts[0]
        t = nrm(em(np.array([.25 * s.e]), pts)[0] - p0)
        D0 = D[0]
        w = nrm(D0 - (D0 @ t) * t)
        s.f.matrix_world = Matrix.LocRotScale(Vector(p0), Matrix(np.stack([w, np.cross(-t, w), -t], 1).tolist()).to_quaternion(), Vector((s.e,) * 3))
        s.f.rotation_mode = s.pino.rotation_mode = s.pas.rotation_mode = "QUATERNION"
        s.pino.rotation_quaternion = qx(-math.radians(lingua))
        k = int(np.searchsorted(s.U, .50 * s.e))
        s.pas.matrix_world = Matrix.LocRotScale(Vector(q[k]), Matrix(np.stack([W[k], Nn[k], -T[k]], 1).tolist()).to_quaternion(), Vector((s.e,) * 3))
        s.liga()


def liso(P_, n=90):
    """Catmull por pontos (k,3) -> curva densa."""
    P_ = np.asarray(P_, float)
    A = np.vstack([2 * P_[0] - P_[1], P_, 2 * P_[-1] - P_[-2]])
    m = max(4, n // (len(P_) - 1))
    t = np.linspace(0, 1, m, endpoint=False)[:, None]
    R = [.5 * (2 * A[i + 1] + (A[i + 2] - A[i]) * t + (2 * A[i] - 5 * A[i + 1] + 4 * A[i + 2] - A[i + 3]) * t ** 2 + (-A[i] + 3 * A[i + 1] - 3 * A[i + 2] + A[i + 3]) * t ** 3) for i in range(len(P_) - 1)]
    return np.vstack(R + [P_[-1:]])


def cobra(base, h, giro, t, fase=0.0, bote=0.0, amp=1.0):
    """Cinto em pé, de frente: gingando. giro = pra onde olha (0 = câmera). Devolve (curva, dica)."""
    bx, by, bz = base
    f = np.array([math.sin(giro), -math.cos(giro), 0])    # frente
    l = np.array([math.cos(giro), math.sin(giro), 0])     # lado
    z = np.array([0, 0, 1.0])
    b = np.array([bx, by, bz])
    g = -1 if bx > 0 else 1
    w = lambda k: amp * .20 * math.sin(t * 5.2 + fase - 1.9 * k)
    hh = max(h, .02)
    r = clamp(hh / 1.0)
    pts = [b + z * hh * .93 + f * (.20 * r + bote) + l * w(1.0) * r,
           b + z * hh * 1.00 + f * (.02 * r + .70 * bote) + l * w(.86) * r,
           b + z * hh * .84 - f * (.10 * r - .40 * bote) + l * w(.68) * r,
           b + z * hh * .56 - f * (.07 * r - .12 * bote) + l * w(.42) * r,
           b + z * hh * .26 + f * .05 * r + l * w(.2) * r * .6,
           b, b - z * .22 - f * .03, b - z * .30 - f * .25 + l * .12 * g, b - z * .31 - f * .30 + l * .6 * g, b - z * .32 - f * .1 + l * .8 * g, b - z * .33 + f * .08 + l * .45 * g, b - z * .34 - f * .2 + l * .2 * g, b - z * .35 - f * .2 + l * .7 * g, b - z * .36 + f * .05 + l * .7 * g, b - z * .36 + f * .05 + l * .1 * g]
    return liso(pts, 110), -l


# ---------------------------------------------------------------- cabide
def fio_gancho(fi, n=34):
    """Linha de um gancho, do bloco até a bolinha, em coordenadas do cabide."""
    est = [(.050, -.78), (.055, -.92), (.070, -1.08), (.135, -1.235), (.25, -1.335), (RH, ZH), (.475, -1.320), (.535, -1.225), (.568, -1.08), (RT, ZT)]
    q = liso([(r, 0, z) for r, z in est], n)
    return np.stack([q[:, 0] * math.cos(fi), q[:, 0] * math.sin(fi), q[:, 2]], 1)


class Cabide:
    """Origem = varão. Gancho de cima, bloco de madeira, 6 ganchos com bolinha (medido na foto)."""

    def __init__(s, M):
        s.r = vazio("cabide")
        c, R = -.118, .195
        arco = [(0, R * math.cos(a), c + R * math.sin(a)) for a in np.linspace(math.radians(200), math.radians(-38), 40)]
        y0, z0 = arco[-1][1], arco[-1][2]
        desce = K.bez((0, y0, z0), (0, y0 - .115, z0 - .135), (0, .0, -.44), 14)[1:]
        K.tubo("gancho", arco + desce + [(0, 0, -.50)], .0215, M["aco"], s.r)
        b = H.caixas("bloco", [(0, 0, -.645, .215, .165, .30)], M["faia"], s.r)
        bv = b.modifiers.new("b", "BEVEL")
        bv.width, bv.segments = .010, 3
        for f in FI:
            q = fio_gancho(f)
            K.tubo("fio", [tuple(p) for p in q], .0205, M["aco"], s.r)
            H.loft("bola", [(2 * r, 2 * r, r, z) for r, z in [(max(.002, .036 * math.sin(a)), -.036 * math.cos(a)) for a in np.linspace(0, math.pi, 9)]], M["aco"], s.r, liso=180).location = tuple(q[-1])
        s.p = [o for o in s.r.children_recursive if o.type == "MESH"]

    def poe(s, loc, q):
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, q, (EG,) * 3


YAW = math.radians(24)


# ---------------------------------------------------------------- guarda-roupa
def caixa_sub(nome, c, t, m, pai=None, passo=.12):
    """Caixa com faces divididas (pra amassar)."""
    V, F = [], []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        nu, nv = max(1, int(t[u] / passo)), max(1, int(t[v] / passo))
        for l in (-1, 1):
            b = len(V)
            for i in range(nu + 1):
                for j in range(nv + 1):
                    p = [0, 0, 0]
                    p[ax], p[u], p[v] = c[ax] + l * t[ax] / 2, c[u] + t[u] * (i / nu - .5), c[v] + t[v] * (j / nv - .5)
                    V.append(tuple(p))
            for i in range(nu):
                for j in range(nv):
                    q = (b + i * (nv + 1) + j, b + (i + 1) * (nv + 1) + j, b + (i + 1) * (nv + 1) + j + 1, b + i * (nv + 1) + j + 1)
                    F.append(q if l > 0 else tuple(reversed(q)))
    o = obj(nome, V, F, m, 30)
    o.parent = pai
    return o


A_, B_ = 1.80, .80            # meia largura e meia fundura
TOPO = 5.86


def movel(M, nome, passo=9):
    """Devolve (fixas, tampo, gaveta). Nicho aberto com varão e um gavetão embaixo."""
    e = .11
    cx = lambda c, t, m: caixa_sub(nome, c, t, m, None, passo)
    fix = [cx((-A_ + e / 2, 0, 3.0), (e, 2 * B_, 5.64), M["fora"]), cx((A_ - e / 2, 0, 3.0), (e, 2 * B_, 5.64), M["fora"]),
           cx((0, B_ - .03, 3.0), (2 * A_ - e, .06, 5.64), M["dentro"]), cx((0, 0, .24), (2 * A_ - 2 * e, 2 * B_, .12), M["fora"]),
           cx((0, .01, 1.14), (2 * A_ - 2 * e, 2 * B_ - .02, .10), M["dentro"])]
    tampo = [cx((0, 0, TOPO), (2 * A_ + .14, 2 * B_ + .14, .13), M["fora"])]
    w = 2 * A_ - 2 * e - .04
    gav = [cx((0, -B_ + .045, .695), (w, .09, .76), M["gav"]), cx((-w / 2 + .03, -.05, .64), (.05, 1.44, .60), M["l_creme"]), cx((w / 2 - .03, -.05, .64), (.05, 1.44, .60), M["l_creme"]),
           cx((0, .66, .64), (w, .05, .60), M["l_creme"]), cx((0, -.05, .36), (w - .05, 1.44, .04), M["l_creme"])]
    return fix, tampo, gav


def roupa(M, cor, x, sem, comp=1.95, pai=None):
    """Peça pendurada vista de lado: ombro, corpo com pregas e manga."""
    rnd = random.Random(sem)
    f = [rnd.uniform(0, 6) for _ in range(4)]
    est = [(.05, .16, 0), (.10, .34, -.03), (.16, .84, -.16), (.19, .96, -.34), (.17, .92, -.8), (.20, .97, -1.3), (.24, 1.02, -comp)]
    q = liso([(a, b, c) for a, b, c in est], 42)
    LO = [(a, b, min(.07, a / 2.1), c) for a, b, c in q]
    o = H.loft("roupa", LO + [(LO[-1][0] - .06, LO[-1][1] - .06, .05, LO[-1][3] + .05)], M["r_" + cor], pai, liso=180)
    for v in o.data.vertices:
        k = clamp(-v.co.z / .8)
        v.co.x += .028 * k * math.sin(v.co.y * 13 + f[0]) + .03 * math.sin(v.co.z * 2.2 + f[1]) * k
        v.co.y += .02 * math.sin(v.co.z * 6 + f[2]) * k
    mg = H.loft("roupa", [(.10 + .06 * math.sin(math.pi * min(1, i / 14 + .2)), .30 - .07 * i / 14, .07, -.22 - 1.28 * i / 14) for i in range(15)], M["r_" + cor], pai, liso=180)
    for v in mg.data.vertices:
        u = (-.22 - v.co.z) / 1.28
        v.co.y += -.40 - .05 * math.sin(u * 3) + .012 * math.sin(u * 25 + f[3])
        v.co.x += .085 + .05 * u
    g = K.tubo("roupa_g", [(0, .10 * math.cos(a), .215 + .10 * math.sin(a)) for a in np.linspace(math.radians(190), math.radians(-60), 20)] + [(0, 0, .06), (0, 0, -.02)], .016, M["aco"], pai)
    l = [o, mg, g]
    for a in l:
        a.location = (x, 0, VARAO - .26)
    return l


# ---------------------------------------------------------------- cobra gigante
def raio_rr(a, b, r):
    p = np.array(B.rr(2 * a, 2 * b, r, 24))
    p = np.vstack([p, p[:1]])
    s = np.linspace(0, 1, 12, endpoint=False)
    q = np.vstack([p[i] + (p[i + 1] - p[i]) * s[:, None] for i in range(len(p) - 1)])
    an = np.arctan2(q[:, 1], q[:, 0])
    o = np.argsort(an)
    an, ra = an[o], np.hypot(q[:, 0], q[:, 1])[o]
    return lambda th: np.interp((np.asarray(th) + np.pi) % (2 * np.pi) - np.pi, an, ra, period=2 * np.pi)


R_CINTO = raio_rr(A_ + .13, B_ + .13, .22)
PASSO_H, Z0_H = 1.34, 1.44      # altura por volta e início
TH0 = -math.pi * .5 - .9        # ângulo (polar) onde a hélice nasce
VOLTAS = 2.337
GW = .58


def aperto(th, z, a):
    """Escala horizontal do móvel num ponto: afunda embaixo do cinto, estufa no meio."""
    v = (z - Z0_H) / PASSO_H - (th - TH0) / (2 * np.pi)
    d = (v + .5) % 1 - .5                        # distância à fita, em voltas
    kk = np.round(v - d)
    dentro = np.clip((z - Z0_H + .55) / .5, 0, 1) * np.clip((Z0_H + PASSO_H * VOLTAS + .55 - z) / .5, 0, 1)
    g = np.exp(-(d / .34) ** 6)
    return 1 - a * dentro * (1.25 * g - .32)


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.215, .098, .036, 1)
    nt["Roughness"].default_value = .5
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .95, .88, 1), .50
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .85, .62), 260
    l["contra"].color, l["lado"].color = (1, .92, .80), (1, .96, .92)
    l["chave"].energy, l["frente"].energy, l["lado"].energy = 760, 470, 360
    for n, dz in (("chave", 2.2), ("lado", 2.0), ("contra", 2.6), ("topo", 2.4), ("frente", 1.6), ("halo", 1.0)):
        bpy.data.objects[n].location.z += dz
    bpy.data.objects["chave"].location.y -= 2.2
    bpy.data.objects["lado"].location.y -= 1.6
    ch = bpy.data.objects["chave"]
    ch.rotation_euler = (Vector((0, -.4, 2.6)) - ch.location).to_track_quat("-Z", "Y").to_euler()


CHEGA = [.42, .66, .88, 1.08, 1.26, 1.42]     # instante em que cada fivela bate no gancho (cena E)
ORDEM = [0, 3, 1, 4, 5, 2]                       # gancho de cada pulo
CLACK = .62                                      # cabide chega (cena D)
BUM = .42                                        # gaveta bate (cena F)
ABANA = 1.0


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.fix, s.tampo, s.gav = movel(M, "movel")
        s.pux = H.loft("pux", [(.10, .10, .05, 0), (.10, .10, .05, .05), (.20, .20, .10, .07), (.22, .22, .11, .11), (.17, .17, .085, .15)], M["ouro"], None, liso=40)
        s.pux.rotation_mode = "QUATERNION"
        s.pux.rotation_quaternion = qx(math.pi / 2)
        s.gav.append(s.pux)
        for o in s.fix + s.tampo + s.gav[:-1]:
            b = o.modifiers.new("b", "BEVEL")
            b.width, b.segments, b.limit_method = .014, 2, "ANGLE"
        s.varao = K.tubo("varao", [(-1.69, 0, VARAO), (1.69, 0, VARAO)], .056, M["inox"], None)
        s.roupas = [roupa(M, c, x, i) for i, (c, x) in enumerate((("creme", -1.52), ("terra", -1.30), ("branco", -1.08)))]
        s.rp = [o for r in s.roupas for o in r]
        s.rx = {o.name: o.location.x for o in s.rp}
        s.cab = Cabide(M)
        s.c = [Cinto(M, i, "ouro" if i in (1, 2, 4) else "aco") for i in range(6)]
        s.ex = [Cinto(M, i, "aco" if i in (1, 2, 4) else "ouro") for i in (4, 0, 3, 2, 1, 5, 0, 3)]     # os do ninho
        s.ninho = [Cinto(M, i, "aco") for i in (0, 4, 1, 3, 0, 2, 4, 5)]
        s.arcos = [Cinto(M, i, "ouro") for i in (2, 3, 0)]
        # cena C: móvel que amassa + cinto gigante
        f2, t2, g2 = movel(M, "aguamov", .11)
        s.mole = f2 + g2
        s.tampo2 = t2[0]
        s.base = []
        for o in s.mole:
            a = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get("co", a)
            s.base.append(a.reshape(-1, 3).astype(float))
        s.pux2 = s.pux.copy()
        bpy.context.collection.objects.link(s.pux2)
        s.gig = Cinto(M, 0, "ouro", n=420, comp=16.5, esc=GW / LW, couro_=M["c2"])
        s.gig.esp *= .62
        rnd = random.Random(8)
        cor = ["creme", "terra", "rosa", "azul", "branco", "verde"]
        s.meias = []
        for i in range(26):
            r = rnd.uniform(.14, .19)
            est = [(max(.01, r * math.sin(a)) * 2, max(.01, r * math.sin(a)) * 2, max(.004, r * math.sin(a) * .98), -r * .78 * math.cos(a)) for a in np.linspace(0, math.pi, 11)]
            o = H.loft("meia", est, M["r_" + cor[i % 6]], None, liso=180)
            o.rotation_mode = "QUATERNION"
            K.tubo("punho", [(.62 * r * math.cos(a), .62 * r * math.sin(a), .62 * r) for a in np.linspace(0, math.tau, 25)], .24 * r, M["r_" + cor[i * 5 % 6 - 1]], o)
            s.meias.append(dict(o=o, r=r, x=rnd.uniform(-1.1, 1.1), y=rnd.uniform(-.4, .3), vx=rnd.uniform(-1.9, 1.9), vy=rnd.uniform(-2.6, -.6), vz=rnd.uniform(3.4, 6.2),
                                k=i % 3, d=rnd.uniform(0, .07), e=Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), .2)).normalized(), w=rnd.uniform(-9, 9)))
        s.todos = [*s.fix, *s.tampo, *s.gav, s.varao, *s.rp, *s.cab.p, *s.mole, s.tampo2, s.pux2, *[q for m in s.meias for q in (m["o"], *m["o"].children)]]
        s.cintos = [*s.c, *s.ex, *s.ninho, *s.arcos, s.gig]
        s.traj = [s.caminho(k) for k in range(6)]

    # ------------------------------------------------ pulos
    def caminho(s, k):
        """Caminho da fivela até o fundo do gancho, em coordenadas do cabide."""
        q = fio_gancho(0, 60)
        i = int(np.argmin(np.abs(q[:, 0] - RH) + np.abs(q[:, 2] - ZH)))
        fio = q[i:][::-1]                         # da bolinha pro fundo
        T = nrm(np.gradient(fio, axis=0))
        up = np.stack([T[:, 2], 0 * T[:, 0], -T[:, 0]], 1)        # lado de dentro/cima do fio
        up *= np.sign(up[-1, 2])
        fio = fio + up * .047
        ar = liso([(.80, 0, -4.4), (.80, 0, -3.0), (.80, 0, -1.6), (.79, 0, -.85), (.70, 0, -.62), tuple(fio[0] + np.array([0, 0, .10])), tuple(fio[0])], 80)
        pa = np.vstack([np.array([[ar[0][0], 0, ar[0][2] - 5]]), ar, fio[1:]]) * EG
        return pa, np.r_[0, np.cumsum(np.linalg.norm(np.diff(pa, axis=0), axis=1))]

    def cab_em(s, te):
        """Posição e giro do cabide na cena E/F."""
        a = b = 0.0
        for t0, k in zip(CHEGA, ORDEM):
            if te > t0:
                d = te - t0
                e = math.exp(-d * 4.2) * math.sin(d * 11)
                a += .060 * math.cos(FI[k] + YAW) * e
                b += .045 * e * (1 if k % 2 else -1)
        return Vector((0, 0, VARAO)), qy(a) @ qz(YAW + b)

    def corrente(s, k, d, abana=0.0, ta=0.0):
        """Cinto k no plano do seu gancho (r, lado, z): sobe seguindo o próprio caminho, engata e desaba com balanço."""
        pa, su = s.traj[k]
        n = 90
        q = np.linspace(0, L, n)
        fim = su[-1]
        if d < -.09:
            u = clamp((d + .62) / .53)
            S = 4.9 * EG + (fim - .62 - 4.9 * EG) * (1 - (1 - u) ** 1.5)
        else:
            S = fim - .62 * (1 - clamp((d + .09) / .09))
        if d > 0:
            S = fim - .07 * abs(math.sin(d * 22)) * math.exp(-d * 10)
        at = lambda x: np.stack([np.interp(x, su, pa[:, c]) for c in (0, 2)], 1)
        P_ = at(S - q)
        la = np.zeros(n)
        if d > 0:
            D = np.diff(P_, axis=0)
            an = np.unwrap(np.arctan2(D[:, 0], -D[:, 1]))          # 0 = pra baixo
            an -= np.round(an[-1] / math.tau) * math.tau
            sn = q[1:] / L
            an = an * math.exp(-d * 7.5) * np.cos(np.clip(d * 15 - sn * .8, 0, 99)) + .11 * sn * math.exp(-d * 2.3) * math.sin(d * 8.5) * clamp(d * 6)
            lat = .05 * sn * math.exp(-d * 1.6) * np.sin(d * 7 - sn * 1.5 + k)
            if abana > 0:
                g = np.clip((sn - .40) / .60, 0, 1)
                an = an + abana * 1.15 * g ** 1.15
                lat = lat + abana * 1.45 * g ** .9 * np.sin(ta * math.tau * 3.1 - g * .9)
            ds = L / (n - 1)
            dr = np.stack([np.sin(an) * np.cos(lat), np.sin(lat), -np.cos(an) * np.cos(lat)], 1) * ds
            c0 = np.array([P_[0, 0], 0, P_[0, 1]])
            P3 = np.vstack([c0[None], c0 + np.cumsum(dr, 0)])
            P3[8:, 0] = np.maximum(P3[8:, 0], .30)
            return P3
        return np.stack([P_[:, 0], la, P_[:, 1]], 1)

    def pendura(s, te, abana=0.0, ta=0.0):
        loc, q = s.cab_em(te)
        s.cab.poe(loc, q)
        R = np.array(q.to_matrix())
        for k in range(6):
            d = te - CHEGA[ORDEM.index(k)]
            if d < -.60:
                continue
            p = s.corrente(k, d, abana if k == 0 else 0, ta)
            c_, s_ = math.cos(FI[k]), math.sin(FI[k])
            p = np.stack([p[:, 0] * c_ - p[:, 1] * s_, p[:, 0] * s_ + p[:, 1] * c_, p[:, 2]], 1) @ R.T + np.array(loc)
            s.c[k].forma(p, R @ np.array([s_, -c_, 0]), 163 * clamp((d + .25) / .16))

    # ------------------------------------------------ quadro
    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.todos:
            o.hide_render = True
        for c in s.cintos:
            c.liga(False)
        for o in s.rp:
            o.scale.y, o.location.x = 1, s.rx[o.name]
        s.varao.scale.x = 1
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=1.0, f=3.2):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def quarto(s, abre):
        """Guarda-roupa normal com a gaveta aberta `abre`."""
        s.liga([*s.fix, *s.tampo, *s.gav, s.varao, *s.rp, *s.cab.p])
        for o in s.gav:
            o.location = (0, -abre, 0)
        s.pux.location = (0, -abre - B_, .70)
        s.cab.poe((0, 0, VARAO), qz(YAW))

    def monte(s, t, sobe=1.0, cx=0.0, cy=-1.13):
        """Ninho: cintos deitados escorregando em camadas + arcos que rolam."""
        for i, c in enumerate(s.ninho):
            rnd = random.Random(40 + i)
            a0, sg = rnd.uniform(0, 6), (1 if i % 2 else -1)
            ax, ay = rnd.uniform(.42, .56), rnd.uniform(.26, .33)
            ox = [-.72, .72, -.55, .6, 0, -.75, .75, .1][i]
            v = np.linspace(0, 1, 120)
            a, enc = a0 + sg * (v * 9.0 - t * (1.5 + .15 * i)), 1 - .42 * v
            x = cx + ox + enc * ax * np.cos(a)
            y = cy + enc * ay * np.sin(a) + .03 * np.sin(3 * a)
            z = .44 + .062 * i * sobe + .022 * np.sin(2 * a + i) + .05 * sobe - .05 * v
            p = np.stack([x, y, z], 1)
            T = np.gradient(p, axis=0)
            c.forma(p, np.cross(T, np.array([0, 0, 1.0])), 4)
        for i, c in enumerate(s.arcos):
            r = .44
            a = np.linspace(0, 1, 90) * (L / r) + [0, 2, 4][i] - t * (4.6 + i * .5) * (1 if i != 1 else -1)
            g = [.15, -.20, .25][i]
            d = np.array([math.cos(g), math.sin(g), 0])
            o = np.array([cx + [-.95, .05, .98][i], cy + [0, -.12, .02][i], .86 + .04 * math.sin(t * 6 + i)])
            p = o + np.outer(np.cos(a), d) * r + np.outer(np.sin(a), [0, 0, 1.0]) * r * 1.05
            c.forma(p, np.array([-d[1], d[0], 0]), 4)

    GAV = 1.06

    def ginga(s, c, x, y, h, t, giro=0.0, fase=0.0, bote=0.0, z=.86, amp=1.0):
        if h <= .03:
            return
        p, d = cobra((x, y, z), h * 1.30, giro, t, fase, bote, amp)
        li = 26 * max(0, math.sin(t * 9 + fase * 2)) ** 3 * (1 if math.sin(t * 2.4 + fase) > -.3 else 0)
        c.forma(p, d, li + 40 * clamp(bote * 3))

    def brota(s, t, t0, h):
        d = t - t0
        return 0 if d <= 0 else h * (1 - math.exp(-d * 7.5) * math.cos(d * 13))

    def tomadaA(s, t):
        """Gaveta aberta, cinto em pé feito cobra; mais dois brotam. O cabide treme no varão."""
        s.quarto(s.GAV + .03 * math.sin(t * 31) * math.exp(-t * 2))
        s.cab.poe((.90, 0, VARAO), qy(.05 * math.sin(t * 27)) @ qz(YAW + .10 * math.sin(t * 19)))
        s.monte(t)
        b = .42 * math.sin(math.pi * clamp((t - 1.45) / .5)) ** 2
        s.ginga(s.c[0], -.25, -1.30, 1.72, t + .5, 0, 0, b)
        s.ginga(s.c[3], .78, -1.15, .62 + .55 * suave((t) / .5), t, -.25, 1.3)
        s.ginga(s.c[2], -1.12, -1.10, s.brota(t, .30, 1.15), t, .3, 2.5)
        s.ginga(s.c[5], .17, -.96, s.brota(t, .85, 1.25), t, 0, 4.0)
        k = suave(t / 2.3)
        s.mira(-13 + 9 * k, 9 - 2 * k, 15.9 - 2.6 * k, (0, -.5, 2.95 - .28 * k), 62)

    def tomadaB(s, t):
        """De perto: o ninho ferve e quinze cabeças sobem juntas."""
        s.quarto(s.GAV)
        s.cab.poe((.90, 0, VARAO), qz(YAW))
        s.monte(t + 3)
        pos = [(-1.15, -1.02, 1.05), (-.62, -.95, 1.35), (0.02, -.93, 1.55), (.62, -.95, 1.35), (1.15, -1.02, 1.05),
               (-.92, -1.40, .72), (-.32, -1.46, .88), (.32, -1.46, .88), (.92, -1.40, .72)]
        for i, (x, y, h) in enumerate(pos):
            c = ([*s.c, *s.ex])[[4, 1, 2, 3, 0, 5, 9, 11, 7][i]]
            at = -.12 + .055 * abs(i - 4 if i > 4 and i < 5 else (i % 5) - 2) + (.22 if i > 4 else 0)
            b = .30 * math.sin(math.pi * clamp((t - 1.18 - .03 * (i % 4)) / .45)) ** 2
            s.ginga(c, x, y, s.brota(t, at, h), t, x * -.18, i * 1.1, b)
        k = suave(t / 1.9)
        s.mira(12 - 18 * k, 25 - 9 * k, 10.0 - .9 * k, (0, -1.1, 1.72 + .12 * k), 62, 2 - 4 * k, 1.0, 2.4)

    def tomadaC(s, t):
        """Um cinto gigante se enrola no guarda-roupa e aperta em três trancos."""
        tr = [.62, 1.02, 1.42]
        a = .035 + .03 * suave(t / .6)
        pulo = 0
        for q, v in zip(tr, (.055, .05, .05)):
            d = t - q
            if d > 0:
                a += v * (1 - math.exp(-d * 16) * math.cos(d * 30))
                pulo += .34 * max(0, math.sin(math.pi * clamp(d / .30))) * (1 if d < .30 else 0)
        alto = 1 + .22 * a
        for o, V in zip(s.mole, s.base):
            th, z = np.arctan2(V[:, 1], V[:, 0]), V[:, 2]
            k = aperto(th, z, a)
            W = np.stack([V[:, 0] * k, V[:, 1] * k, z * alto], 1)
            o.data.vertices.foreach_set("co", W.astype(np.float32).ravel())
            o.data.update()
        s.liga([*s.mole, s.tampo2, s.pux2])
        kp = float(aperto(-math.pi / 2, .7, a))
        s.pux2.location = (0, -B_ * kp, .70 * alto)
        s.tampo2.location = (0, 0, TOPO * (alto - 1) + pulo + .02)
        s.tampo2.rotation_mode = "QUATERNION"
        s.tampo2.rotation_quaternion = qy(.10 * pulo) @ qx(-.25 * pulo)
        # roupas ficam lá dentro, espremidas
        s.liga([*s.rp, s.varao, *s.cab.p])
        s.cab.poe((.72, 0, VARAO), qy(.10 * math.sin(t * 24)) @ qz(YAW))
        s.cab.r.scale = (EG * .8, EG * .62, EG)
        for o in s.rp:
            o.scale.y = .66
            o.location.x = s.rx[o.name] * .82
        s.varao.scale.x = .80
        # hélice + cabeça que sai pela frente
        n = 520
        ang = np.linspace(0, 1, n) * 2 * np.pi * VOLTAS
        th = TH0 + ang
        z = Z0_H + PASSO_H * ang / (2 * np.pi)
        k = aperto(th, z, a)
        r = R_CINTO(th) * k
        hel = np.stack([r * np.cos(th), r * np.sin(th), z * alto], 1)
        e = hel[-1]
        ta = nrm(hel[-1] - hel[-6])
        w = math.sin(t * 4.2)
        b = .55 * math.sin(math.pi * clamp((t - 1.30) / .55)) ** 2
        cab = [e + ta * .45 + np.array([0, -.10, .03]), np.array([1.62, -1.55, e[2] + .22]), np.array([1.38, -2.10, e[2] + .62]), np.array([.66 + .10 * w, -2.25 - .4 * b, e[2] + .98]),
               np.array([.10 + .22 * w, -2.62 - b, e[2] + .72 - .15 * b]), np.array([-.02 + .26 * w, -2.90 - 1.2 * b, e[2] + .18 - .3 * b])]
        cv = np.vstack([hel, liso(np.vstack([hel[-8], hel[-1], *cab]), 160)[30:]])
        dz = np.array([0, 0, 1.0])
        m = len(cv)
        q = np.clip((np.arange(m) - n + 10) / (m - n - 30), 0, 1)
        q = (q * q * (3 - 2 * q))[:, None]
        dica = nrm(dz * (1 - q) + np.array([-1.0, 0, 0]) * q)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cv, axis=0), axis=1))]
        fim = d[-1] - 1.0 * (1 - sai(t / .55, 2.2))         # entra escorregando
        u = np.linspace(0, fim, 700)
        em = lambda A: np.stack([np.interp(u, d, A[:, k_]) for k_ in range(3)], -1)[::-1]
        s.gig.comp = fim
        s.gig.U = np.linspace(.20 * s.gig.e, fim - .01, s.gig.n)
        s.gig.forma(em(cv), em(dica), 30 * max(0, math.sin(t * 9 + .4)) ** 3 + 30 * clamp(b * 2))
        for x in s.meias:
            tq = t - tr[x["k"]] - x["d"]
            if tq < 0:
                continue
            o = x["o"]
            o.hide_render = False
            p = Vector((x["x"] + x["vx"] * tq, x["y"] + x["vy"] * tq, TOPO + .05 + x["vz"] * tq - 6.5 * tq * tq))
            if abs(p.x) < A_ + .2 and p.y > -B_ - .25 and p.z < TOPO + .1:
                o.hide_render = True
            o.location, o.rotation_quaternion = p, Quaternion(x["e"], x["w"] * tq)
            o.location.z = max(x["r"], o.location.z)
            for q_ in o.children:
                q_.hide_render = o.hide_render
        sh = sum(.05 * math.exp(-(t - q_) * 9) * math.sin((t - q_) * 85) for q_ in tr if t > q_)
        k = suave(t / 2.1)
        s.mira(-20 + 15 * k, 8 - 1 * k, 18.3 - 1.7 * k, (.12, -.6, 3.25 + sh), 62, 0, 2.2, 4)

    def tomadaD(s, t):
        """O cabide desliza no varão e para num estalo; as cobras travam e se encolhem."""
        s.quarto(s.GAV)
        u = clamp(t / CLACK)
        x = .90 + .10 * math.sin(math.pi * clamp(u / .45)) if u < .45 else .90 * (1 - ((u - .45) / .55) ** 1.5) if u < 1 else 0
        d = t - CLACK
        bal = -.16 * u if d < 0 else -.16 * math.exp(-d * 3.6) * math.cos(d * 12)
        s.cab.poe((x, 0, VARAO), qy(-bal) @ qz(YAW + (.0 if d < 0 else .35 * math.exp(-d * 3) * math.sin(d * 9))))
        s.monte(8 + (t if d < 0 else CLACK + .5 * (1 - math.exp(-d * 4))))
        gel = t if d < .05 else CLACK + .05                # param de gingar
        enc = 0 if d < .05 else 1 - math.exp(-(d - .05) * 9) * math.cos((d - .05) * 16)
        tre = .012 * math.sin(t * 70) * clamp(d * 5) if d > 0 else 0
        for i, (x_, y, h) in enumerate(((-1.10, -1.10, 1.15), (-.68, -1.36, 1.0), (-.10, -1.14, 1.62), (.66, -1.36, 1.0), (1.10, -1.10, 1.15), (.44, -.90, 1.4))):
            s.ginga(s.c[[2, 5, 0, 3, 4, 1][i]], x_ + tre, y, h * (1 - .36 * enc), gel + .9, x_ * -.2, i * 1.2, -.16 * enc)
        k = suave(t / 1.8)
        sh = .03 * math.exp(-d * 9) * math.sin(d * 85) if d > 0 else 0
        s.mira(9 - 9 * k, 5 + 1 * k, 13.9 - 1.1 * k, (0, -.3, 3.15 + sh), 62, 0, .8, 3.2)

    def tomadaE(s, t):
        """De perto: cada cinto pula e a fivela engata no seu gancho."""
        s.quarto(s.GAV)
        s.pendura(t)
        sh = sum(.012 * math.exp(-(t - q) * 12) * math.sin((t - q) * 90) for q in CHEGA if t > q)
        k = suave(t / 2.0)
        s.mira(-20 + 26 * k, 3 + 6 * k, 7.3 + 1.0 * k, (0, 0, VARAO - 1.40 - .35 * k + sh), 62, 0, .35, 2.2)

    def tomadaF(s, t):
        """A gaveta bate, tudo quieto... e o rabo de um deles abana."""
        te = t + dict(CORTES)["F"] - dict(CORTES)["E"]
        d = t - BUM
        s.quarto(s.GAV * (1 - clamp(t / BUM) ** 2) if d < 0 else .03 * math.exp(-d * 12) * abs(math.sin(d * 30)))
        g = suave((t - ABANA) / .45)
        s.pendura(te, g, t - ABANA)
        sh = .04 * math.exp(-d * 10) * math.sin(d * 85) if d > 0 else 0
        k = suave(t / 1.3)
        k2 = suave((t - (TOTAL / FPS - dict(CORTES)["F"] - .75)) / .75)
        s.mira(5 - 12 * k - 6 * k2, 7 + 2 * k2, 13.9 - .9 * k + 2.9 * k2, (0, -.1, 3.45 + .06 * k - .56 * k2 + sh), 62, 0, .5, 3.2)


B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
if __name__ == "__main__":
    B.main()
