"""Organizador de gaveta de tela em 3D. Reusa ../alho/cena.py (que traz manga, cereja e potes) e monte.npz (monte.py)."""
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
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio

FPS = 30
TOTAL = 360
CORTES = [("A", 0.0), ("B", 2.8), ("C", 5.2), ("D", 7.1), ("E", 8.5), ("F", 9.9)]
c_ = lambda r, z: (2 * r, 2 * r, r, z)
Z = Vector((0, 0, 1))
MEIAVOLTA = Quaternion((0, 0, 1), math.pi / 2)

# ---- medidas
CW, CD, CH, NC = 3.62, 1.28, 1.15, 7                 # caixa: comprimento, largura, altura, vãos
VAO = CW / NC
ZG, FECHA = .75, 3.10                                # piso da gaveta; quanto ela anda
TAMPO = 2.17                                         # altura do tampo da cômoda
COMP, LARG, PASSO = 2.60, .94, .070                  # meia
NL, NA = 15, 6
SL, SA = 71, 21                                      # malha fina da meia
YC = (-.66, .68)                                     # onde cada caixa mora na gaveta
YT = (2.36, 3.80)                                    # e em cima da cômoda
S0, SP = 15, 345                                     # quadro 0 do vídeo = quadro 15 da simulação; no fim ela começa no 345


# ---------------------------------------------------------------- materiais
def imagem(nome, a):
    """a: [altura, largura, 3] em sRGB 0..1, linha 0 embaixo."""
    h, w = a.shape[:2]
    im = bpy.data.images.new(nome, w, h)
    q = np.ones((h, w, 4), np.float32)
    q[..., :3] = np.clip(a, 0, 1)
    im.pixels.foreach_set(q.ravel())
    im.pack()
    return im


def malha_trico(m, eu, ev, forca):
    """Relevo de tricô pelas coordenadas UV (não escorrega quando o pano dobra)."""
    nt = m.node_tree
    uv, mp, wv, bu = (nt.nodes.new(x) for x in ("ShaderNodeUVMap", "ShaderNodeMapping", "ShaderNodeTexWave", "ShaderNodeBump"))
    mp.inputs["Scale"].default_value = (eu, ev, 1)
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 1, .6
    nt.links.new(uv.outputs[0], mp.inputs[0])
    nt.links.new(mp.outputs[0], wv.inputs[0])
    nt.links.new(wv.outputs[1], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = forca, .010
    nt.links.new(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])


def pano(nome, a, eu=9, ev=2):
    m = mat(nome, (1, 1, 1), .88, Sheen_Weight=.25)
    nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = imagem(nome, a)
    nt.links.new(t.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    malha_trico(m, eu, ev, .55)
    return m


PARES = [  # base, detalhe (dedo, calcanhar e cano), desenho
    ((.96, .74, .20), (.13, .20, .36), "liso"), ((.13, .20, .36), (.93, .90, .84), "listra"), ((.93, .90, .84), (.86, .32, .30), "bola"),
    ((.20, .55, .52), (.96, .74, .20), "liso"), ((.62, .63, .66), (.25, .26, .30), "listra"), ((.95, .62, .66), (.93, .90, .84), "bola"),
    ((.25, .26, .30), (.96, .74, .20), "zig"), ((.93, .90, .84), (.20, .55, .52), "listra"), ((.55, .44, .72), (.93, .90, .84), "bola"),
    ((.93, .52, .22), (.13, .20, .36), "zig"), ((.45, .66, .84), (.93, .90, .84), "liso"), ((.93, .90, .84), (.25, .26, .30), "zig"),
    ((.40, .56, .33), (.93, .90, .84), "listra"), ((.13, .20, .36), (.95, .62, .66), "bola")]


def desenho(base, det, tipo):
    """Textura da meia: u = largura, v = do dedo ao cano."""
    h, w = 520, 190
    v, u = np.mgrid[0:h, 0:w]
    v, u = v / h * COMP, u / w * LARG
    a = np.ones((h, w, 3)) * base
    if tipo == "listra":
        k = (v / .26) % 1 < .42
    elif tipo == "bola":
        p = .27
        li = np.floor(v / p)
        k = ((u + (li % 2) * p / 2) % p - p / 2) ** 2 + (v % p - p / 2) ** 2 < .068 ** 2
    elif tipo == "zig":
        k = ((v + .11 * np.abs((u / .235) % 1 * 2 - 1)) / .30) % 1 < .34
    else:
        k = np.zeros((h, w), bool)
    a[k] = det
    a[v < .36] = det                                                   # dedo
    a[((v - 1.32) / .34) ** 2 + ((u - LARG) / .52) ** 2 < 1] = det      # calcanhar
    a[v > COMP - .40] = det                                            # cano
    a[(v > COMP - .46) & (v < COMP - .40)] = np.array(base) * .8
    return a


def tela():
    """Tela branca meio transparente, com trama fininha."""
    m = mat("tela", (.86, .87, .90), .6, Sheen_Weight=.2)
    nt = m.node_tree
    uv, sp = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs[0], sp.inputs[0])
    s = []
    for k in range(2):
        a, b = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
        a.operation, a.inputs[1].default_value = "MULTIPLY", math.tau / .042
        b.operation = "SINE"
        nt.links.new(sp.outputs[k], a.inputs[0])
        nt.links.new(a.outputs[0], b.inputs[0])
        s.append(b)
    mx, mr = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMapRange")
    mx.operation = "MAXIMUM"
    nt.links.new(s[0].outputs[0], mx.inputs[0])
    nt.links.new(s[1].outputs[0], mx.inputs[1])
    mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = -.2, 1, .16, .50
    nt.links.new(mx.outputs[0], mr.inputs[0])
    nt.links.new(mr.outputs[0], nt.nodes["Principled BSDF"].inputs["Alpha"])
    return m


def materiais():
    M = {}
    M["vies"] = mat("vies", (.014, .014, .016), .8, Sheen_Weight=.3)
    M["tela"] = tela()
    M["meia"] = [pano(f"meia{i}", desenho(*p)) for i, p in enumerate(PARES)]
    M["movel"] = mat("movel", (.80, .77, .72), .35, Coat_Weight=.35, Coat_Roughness=.2)
    M["fenda"] = mat("fenda", (.05, .035, .03), .8)
    m = mat("madeira", (.55, .33, .16), .5)
    nt = m.node_tree
    co, mp, no, rp = (nt.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeValToRGB"))
    mp.inputs["Scale"].default_value = (1, 9, 9)
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 2, 5
    e = rp.color_ramp.elements
    e[0].position, e[1].position, e[0].color, e[1].color = .32, .7, (.36, .19, .085, 1), (.56, .34, .17, 1)
    nt.links.new(co.outputs["Object"], mp.inputs[0])
    nt.links.new(mp.outputs[0], no.inputs[0])
    nt.links.new(no.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    M["madeira"] = m
    M["latao"] = mat("latao", (.80, .52, .18), .25, Metallic=.9)
    return M


# ---------------------------------------------------------------- meia
def catmull_mat(n, m):
    """Matriz que leva n pontos pra m pontos numa curva macia."""
    W = np.zeros((m, n))
    for k in range(m):
        x = k * (n - 1) / (m - 1)
        i = min(int(x), n - 2)
        t = x - i
        for d, c in zip((-1, 0, 1, 2), ((-t + 2 * t * t - t ** 3) / 2, (2 - 5 * t * t + 3 * t ** 3) / 2, (t + 4 * t * t - 3 * t ** 3) / 2, (t ** 3 - t * t) / 2)):
            W[k, min(n - 1, max(0, i + d))] += c
    return W


WL, WA = catmull_mat(NL, SL), catmull_mat(NA, SA)
SS = np.linspace(0, COMP, SL)
UU = np.linspace(-.5, .5, SA)
_d = np.minimum(1, SS / COMP / .13)
LARGS = LARG * (.50 + .50 * np.sqrt(np.maximum(0, 1 - (1 - _d) ** 2)))
_bu = np.sqrt(np.maximum(0, 1 - np.abs(UU * 2) ** 6))
_bs = np.sqrt(np.clip(SS / .10, 0, 1)) * np.sqrt(np.clip((COMP - SS) / .05, 0, 1))
GORDO = _bs[:, None] * _bu[None]                      # 0 na beirada, 1 no meio


def grade_faces(L, A):
    n = L * A
    F, i = [], lambda k, a, b: k * n + a * A + b
    for a in range(L - 1):
        for b in range(A - 1):
            F.append((i(0, a, b), i(0, a, b + 1), i(0, a + 1, b + 1), i(0, a + 1, b)))
            F.append((i(1, a, b), i(1, a + 1, b), i(1, a + 1, b + 1), i(1, a, b + 1)))
    beira = [(0, b) for b in range(A)] + [(a, A - 1) for a in range(1, L)] + [(L - 1, b) for b in range(A - 2, -1, -1)] + [(a, 0) for a in range(L - 2, 0, -1)]
    for (a, b), (c, d) in zip(beira, beira[1:] + beira[:1]):
        F.append((i(0, a, b), i(1, a, b), i(1, c, d), i(0, c, d)))
    return F


def casca(P, h):
    """Folha [L,A,3] vira almofada de meia espessura h."""
    a, b = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = np.cross(a, b)
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    N *= h[..., None]
    return np.concatenate([(P + N).reshape(-1, 3), (P - N).reshape(-1, 3)])


def raio(s):
    return np.sqrt(s * PASSO / math.pi + .03 ** 2)


def rolando(sig, base=None):
    """Meia ao longo de +x, enrolada até o comprimento sig. base = folha aberta (senão, reta). Devolve folha e centro."""
    P = np.zeros((SL, SA, 3))
    P[..., 0], P[..., 1], P[..., 2] = SS[:, None], UU[None] * LARGS[:, None], .045
    if base is not None:
        P = base
    if sig > 0:
        R, r = raio(sig), raio(SS)
        fi = (R - r) * math.tau / PASSO
        k = SS < sig
        Q = P.copy()
        Q[..., 0], Q[..., 2] = (sig - r * np.sin(fi))[:, None], (R - r * np.cos(fi))[:, None]
        Q[..., 1] = UU[None] * LARGS[:, None]
        P = np.where(k[:, None, None], Q, P)
    return P


ROLO = rolando(COMP)
RR = float(raio(COMP))
ROLO = ROLO - np.array([COMP, 0, RR])


class Meia:
    F = grade_faces(SL, SA)

    def __init__(s, m, nome="agua_meia"):
        s.v = vazio("meia")
        s.v.rotation_mode = "QUATERNION"
        V = casca(ROLO, .034 * GORDO + .004)
        s.o = obj(nome, [tuple(x) for x in V], s.F, m, 180)
        s.o.parent = s.v
        me = s.o.data
        uv = me.uv_layers.new(name="UVMap")
        vi = np.zeros(len(me.loops), np.int64)
        me.loops.foreach_get("vertex_index", vi)
        vi %= SL * SA
        uv.data.foreach_set("uv", np.stack([(vi % SA) / (SA - 1), (vi // SA) / (SL - 1)], 1).astype(np.float32).ravel())
        s.estado = "rolo"

    def forma(s, P, h=.034):
        me = s.o.data
        me.vertices.foreach_set("co", casca(P, h * GORDO + .004).astype(np.float32).ravel())
        me.update()
        s.estado = None

    def rolo(s):
        if s.estado != "rolo":
            s.forma(ROLO)
            s.estado = "rolo"

    def poe(s, loc, q=Quaternion(), am=1.0):
        s.o.hide_render = False
        s.v.location, s.v.rotation_quaternion = loc, q
        s.v.scale = (1 / math.sqrt(am), 1, am)


# ---------------------------------------------------------------- organizador
def barra(pts, a, b, lado):
    """Fita grossa seguindo pontos; lado = eixo da largura a; b na outra direção."""
    V, F, n = [], [], len(pts)
    lado = Vector(lado).normalized()
    for k, p in enumerate(pts):
        d = (Vector(pts[min(k + 1, n - 1)]) - Vector(pts[max(k - 1, 0)])).normalized()
        o = d.cross(lado).normalized()
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            V.append(tuple(Vector(p) + lado * a / 2 * i + o * b / 2 * j))
    for k in range(n - 1):
        F += [(4 * k + j, 4 * k + (j + 1) % 4, 4 * k + 4 + (j + 1) % 4, 4 * k + 4 + j) for j in range(4)]
    F += [(3, 2, 1, 0), tuple(4 * n - 4 + j for j in range(4))]
    return V, F


class Caixa:
    def __init__(s, M):
        s.v = vazio("caixa")
        s.v.rotation_mode = "QUATERNION"
        X, Y = CW / 2 - .035, CD / 2 - .035
        V, F = [], []

        def soma(vf):
            b = len(V)
            V.extend(vf[0])
            F.extend(tuple(b + i for i in f) for f in vf[1])
        bar = lambda x: 1 - (2 * x - 1) ** 4                      # barriga do pano entre os cantos
        top = CH - .035
        linha = lambda a, b, z, q, n=14: [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, z - q * bar(k / n)) for k in range(n + 1)]
        for l in (-1, 1):
            soma(barra(linha((-X, l * Y), (X, l * Y), top, .035), .085, .05, (0, 0, 1)))
            soma(barra(linha((l * X, -Y), (l * X, Y), top, .055), .085, .05, (0, 0, 1)))
            soma(barra(linha((-X, l * Y), (X, l * Y), .035, 0, 2), .07, .05, (0, 0, 1)))
            soma(barra(linha((l * X, -Y), (l * X, Y), .035, 0, 2), .07, .05, (0, 0, 1)))
            for m in (-1, 1):
                soma(barra([(l * X, m * Y, 0), (l * X, m * Y, CH * .5), (l * X, m * Y, CH + .03)], .075, .075, (1, 0, 0)))
        for i in range(1, NC):
            x = -CW / 2 + VAO * i
            soma(barra(linha((x, -Y), (x, Y), top - .02, .10), .075, .035, (0, 0, 1)))
        s.vies = obj("viescx", V, F, M["vies"], 0)
        # tela: paredes, fundo e divisórias
        P, Q, U = [], [], []

        def painel(o, u, w, nu, nv, cai=0):
            b = len(P)
            o, u, w = Vector(o), Vector(u), Vector(w)
            for j in range(nv + 1):
                for i in range(nu + 1):
                    p = o + u * (i / nu) + w * (j / nv)
                    p.z -= cai * bar(i / nu) * j / nv
                    P.append(tuple(p))
                    U.append((u.length * i / nu, w.length * j / nv))
            for j in range(nv):
                for i in range(nu):
                    a = b + j * (nu + 1) + i
                    Q.append((a, a + 1, a + nu + 2, a + nu + 1))
        for l in (-1, 1):
            painel((-X, l * Y, .03), (2 * X, 0, 0), (0, 0, top - .03), 14, 3, .035)
            painel((l * X, -Y, .03), (0, 2 * Y, 0), (0, 0, top - .03), 8, 3, .055)
        painel((-X, -Y, .02), (2 * X, 0, 0), (0, 2 * Y, 0), 2, 2)
        for i in range(1, NC):
            painel((-CW / 2 + VAO * i, -Y, .03), (0, 2 * Y, 0), (0, 0, top - .05), 8, 3, .10)
        s.tela = obj("telacx", P, Q, M["tela"], 180)
        uv = s.tela.data.uv_layers.new(name="UVMap")
        for lp in s.tela.data.loops:
            uv.data[lp.index].uv = U[lp.vertex_index]
        s.base = {}
        for o in (s.vies, s.tela):
            o.parent = s.v
            s.base[o.name] = np.array([v.co for v in o.data.vertices])
        s.ang = 0
        s.o = [s.vies, s.tela]

    def dobra(s, a):
        """Deita todas as divisórias juntas, igual paralelogramo. a em graus."""
        if a == s.ang:
            return
        s.ang = a
        t = math.radians(a)
        for o in s.o:
            C = s.base[o.name].copy()
            z = C[:, 2].copy()
            C[:, 0] += z * math.sin(t)
            C[:, 2] = z * math.cos(t) + .02 * math.sin(t)
            # a lona lateral fofa pra fora no meio da dobra
            C[:, 1] += np.sign(C[:, 1]) * (np.abs(C[:, 1]) > CD / 2 - .10) * .10 * math.sin(2 * t) * np.sin(np.clip(z / CH, 0, 1) * math.pi)
            o.data.vertices.foreach_set("co", C.astype(np.float32).ravel())
            o.data.update()

    def poe(s, loc, q=Quaternion(), am=1.0):
        for o in s.o:
            o.hide_render = False
        s.v.location, s.v.rotation_quaternion, s.v.scale = loc, q, (1 / math.sqrt(am), 1 / math.sqrt(am), am)


def casa(i, k):
    """Centro do rolo no vão i, andar k (0 embaixo), relativo à caixa."""
    return Vector((-CW / 2 + VAO * (i + .5), 0, .285 + .505 * k))


# ---------------------------------------------------------------- peça que dobra
def curva(a, n, a0, r, fi):
    """Dobra o que passa de a0, pro lado +n, com raio r e ângulo fi."""
    q = np.maximum(0, a - a0)
    th = np.minimum(q / r, fi)
    ex = q - th * r
    ro = r - n
    na = a0 + ro * np.sin(th) + ex * math.cos(fi)
    nn = r - ro * np.cos(th) + ex * np.sin(th)
    return np.where(q > 0, na, a), np.where(q > 0, nn, n)


class Peca:
    """Calcinha ou cueca aberta que se dobra em três e depois ao meio."""
    L, A, ALT = 60, 91, 2.10
    F = grade_faces(L, A)

    def __init__(s, m, tipo):
        s.v = vazio("peca")
        s.v.rotation_mode = "QUATERNION"
        v, u = np.linspace(0, 1, s.L)[:, None], np.linspace(-1, 1, s.A)[None]
        if tipo == "calcinha":
            q = np.clip((v - .34) / .66, 0, 1)
            w = 1.40 + .10 * np.clip(v / .34, 0, 1) - 1.14 * (1 - (1 - q) ** 2.4)
            z = -v * s.ALT + .10 * (1 - v) * u ** 2 + 0 * u
        else:
            w = 1.38 + .12 * v
            z = -v * (s.ALT - .42 * np.exp(-(u / .16) ** 2)) + 0 * u
        s.x, s.z = w * u, z + s.ALT / 2
        s.on = .012 * np.sin(s.x * 5 + 1) * np.sin(s.z * 6)
        b = np.sqrt(np.clip((1 - np.abs(u)) / .02, 0, 1)) * np.sqrt(np.clip(v / .012, 0, 1)) * np.sqrt(np.clip((1 - v) / .012, 0, 1))
        s.h = .015 * b + .002
        s.o = obj("agua_peca", [tuple(x) for x in casca(s.folha(0), s.h)], s.F, m, 180)
        s.o.parent = s.v
        me = s.o.data
        uv = me.uv_layers.new(name="UVMap")
        vi = np.zeros(len(me.loops), np.int64)
        me.loops.foreach_get("vertex_index", vi)
        vi %= s.L * s.A
        uv.data.foreach_set("uv", np.stack([(vi % s.A) / (s.A - 1), 1 - (vi // s.A) / (s.L - 1)], 1).astype(np.float32).ravel())

    def folha(s, d):
        """d de 0 (aberta) a 3 (dobrada em três e ao meio); frente pra -y."""
        x, z, n = s.x, s.z, s.on * (1 - .8 * clamp(d / 3))
        a, b, c = (suave(clamp(d - k)) * math.pi for k in range(3))
        if a > 0:
            x, n = curva(x, n, .50, .030, a)
        if b > 0:
            x, n = curva(-x, n, .50, .068, b)
            x = -x
        if c > 0:
            z, n = curva(z, n, -.15, .165, c)
        return np.stack([x, -n, z], 2)

    def forma(s, d):
        s.o.data.vertices.foreach_set("co", casca(s.folha(d), s.h).astype(np.float32).ravel())
        s.o.data.update()

    def poe(s, loc, q=Quaternion(), am=1.0):
        s.o.hide_render = False
        s.v.location, s.v.rotation_quaternion, s.v.scale = loc, q, (1 / math.sqrt(am), 1 / math.sqrt(am), am)


def pano_peca(base, cos, tipo):
    h, w = 420, 560
    v, u = np.mgrid[0:h, 0:w]
    v, u = 1 - v / h, u / w * 2 - 1
    a = np.ones((h, w, 3)) * base
    if tipo == "bola":
        p = .11
        X, Y = u * 1.4, v * 2.1
        li = np.floor(Y / (2 * p))
        a[((X + (li % 2) * p) % (2 * p) - p) ** 2 + (Y % (2 * p) - p) ** 2 < .034 ** 2] = cos
    if tipo == "listra":
        a[(v * 2.1 / .20) % 1 < .30] = cos
    a[v < .10] = cos
    if tipo == "cueca":
        a[(v < .115) & (v > .10)] = np.array(base) * .6
        a[(np.abs(u) < .012) & (v > .1)] = np.array(base) * .6
        a[(np.abs(np.abs(u) - .26 - .10 * v) < .008) & (v > .1)] = np.array(base) * .6
        a[v > .95] = np.array(base) * .75
    else:
        a[(v < .112) & (v > .10)] = np.array(base) * .85
    return a


# ---------------------------------------------------------------- cômoda
class Comoda:
    def __init__(s, M):
        s.r, s.g = vazio("comoda"), vazio("gaveta")
        X, y0, y1 = 2.16, 1.52, 4.78
        ym, d = (y0 + y1) / 2, y1 - y0
        s.o = [H.caixas("corpo", [t], M["movel"], s.r) for t in (
            (0, ym, 2.10, 2 * X + .10, d + .10, .14), (0, ym, .53, 2 * X, d, .14), (-X + .08, ym, 1.31, .16, d, 1.5), (X - .08, ym, 1.31, .16, d, 1.5), (0, y1 - .05, 1.31, 2 * X, .08, 1.5))]
        s.o.append(H.caixas("dentro", [(0, y1 - .12, 1.31, 2 * X - .3, .04, 1.4), (0, ym + .1, .612, 2 * X - .3, d - .2, .02)], M["fenda"], s.r))
        for x in (-1, 1):
            for y in (y0 + .25, y1 - .3):
                p = H.loft("pe", [c_(.055, 0), c_(.10, .47)], M["madeira"], s.r)
                p.location = (x * (X - .25), y, 0)
                s.o.append(p)
        # gaveta: centro do vão em y=0 quando aberta
        a = 1.20
        s.o += [H.caixas("gmad", [t], M["madeira"], s.g) for t in (
            (0, 0, ZG - .04, 3.84, 2.96, .08), (-1.90, 0, ZG + a / 2, .08, 2.92, a), (1.90, 0, ZG + a / 2, .08, 2.92, a), (0, 1.44, ZG + a / 2, 3.84, .08, a))]
        s.o.append(H.caixas("gfrente", [(0, -1.50, 1.315, 3.96, .14, 1.34)], M["movel"], s.g))
        for o in s.o:
            if not o.name.startswith("pe"):
                b = o.modifiers.new("b", "BEVEL")
                b.width, b.segments = .018, 3
        for x in (-.95, .95):
            k = H.loft("puxador", [c_(.05, 0), c_(.05, .10), c_(.13, .13), c_(.145, .18), c_(.12, .23), c_(.03, .245)], M["latao"], s.g, liso=60)
            k.location, k.rotation_mode = (x, -1.57, 1.32), "QUATERNION"
            k.rotation_quaternion = Quaternion((1, 0, 0), math.pi / 2)
            s.o.append(k)

    def poe(s, y, tr=(0, 0, 0), inc=0):
        for o in s.o:
            o.hide_render = False
        s.r.location, s.r.rotation_mode = tr, "QUATERNION"
        s.r.rotation_quaternion = Quaternion((0, 1, 0), inc)
        s.g.rotation_mode = "QUATERNION"
        s.g.location, s.g.rotation_quaternion = Vector(tr) + Vector((0, y, 0)), Quaternion((0, 1, 0), inc)


def gaveta(q):
    """Igual a monte.py."""
    u = min(1, max(0, q / 12))
    return FECHA * (1 - (1 - (1 - u) ** 2.2) ** 1.15)


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.170, .012, .030, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .88, .86, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .55, .45), 380
    l["contra"].color, l["lado"].color = (1, .92, .86), (1, .95, .93)
    l["chave"].energy, l["frente"].energy = 620, 300
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.visible_camera = False


# ---------------------------------------------------------------- filme
class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.com = Comoda(M)
        s.cx = [Caixa(M) for _ in range(4)]
        z = np.load(AQUI / "monte.npz")
        s.sim, s.plano = z["p"].astype(np.float32) / 4000, z["plano"].astype(np.float64)
        s.meias = [Meia(M["meia"][i // 2]) for i in range(28)]       # par i = meias 2i e 2i+1
        # em que ordem os pares caem: onda da esquerda pra direita, alternando as duas caixas
        s.lugar, n = {}, 0
        for col in range(NC):
            for b in (0, 1):
                for k in (0, 1):
                    s.lugar[(col * 2 + b) * 2 + k] = dict(b=b, c=col, k=k, n=n)
                    n += 1
        ps = [((.95, .66, .70), (.98, .93, .90), "bola"), ((.17, .24, .40), (.80, .81, .84), "cueca"), ((.94, .92, .88), (.95, .66, .70), "listra"),
              ((.72, .66, .86), (.98, .95, .97), "liso"), ((.66, .67, .70), (.25, .26, .30), "cueca"), ((.95, .66, .70), (.98, .93, .90), "liso"), ((.55, .73, .70), (.97, .95, .90), "bola")]
        s.pecas = [Peca(pano(f"peca{i}", pano_peca(*p), 40, 1), "cueca" if p[2] == "cueca" else "calcinha") for i, p in enumerate(ps)]
        s.luz = {o.name: (o, o.location.copy()) for o in bpy.data.objects if o.type == "LIGHT"}
        s.tudo = [*s.com.o, *[o for c in s.cx for o in c.o], *[m.o for m in s.meias], *[p.o for p in s.pecas]]

    def pose(s, f):
        bpy.context.scene.cycles.transparent_max_bounces = 48
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        for c in s.cx:
            if nome != "E":
                c.dobra(0)
        sobe = 1.1 if nome in "AF" else 0
        for o, p in s.luz.values():
            o.location = p + Vector((0, 0, sobe))
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=1.8):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def cam_a(s, k, tr=0):
        s.mira(-13 + 15 * k, 31 - 3 * k, 17.4 - 1.5 * k, (0, .55, 1.95 - .45 * k + tr), 62, 0, .8, 2.6)

    def fina(s, q, i):
        """Forma da meia i no quadro q da simulação, em malha fina."""
        q = clamp(q, 0, len(s.sim) - 1)
        a = int(q)
        P = s.sim[a, i] * (1 - (q - a)) + s.sim[min(a + 1, len(s.sim) - 1), i] * (q - a)
        P = np.einsum("ai,bj,ijk->abk", WL, WA, P)
        w = suave((q - 5) / 7) * (1 - suave((q - 24) / 9))
        if i == 0 and w > 0:                                          # a meia sem par salta na frente, aberta: é a capa
            e = (q - S0) / FPS
            L = np.einsum("ai,bj,ijk->abk", WL, WA, s.plano) * .92
            L[..., 2] += (.10 * np.sin(SS * 3.2 - 9 * e))[:, None]
            g = Euler((math.radians(62), 0, .10 + .7 * e)).to_matrix() @ Euler((0, 0, -.30 - .8 * e)).to_matrix()
            de, pra = P.reshape(-1, 3).mean(0), np.array([.30, -2.35, 3.0 + 1.1 * e - 5.5 * e * e])
            u = np.array([w, w ** 2.5, 1 - (1 - w) ** 2.5])           # sobe antes de ir pra frente: passa por cima da gaveta
            P = (P - de) * (1 - w) + L @ np.array(g).T * w + de * (1 - u) + pra * u + np.array([0, 0, 4.4 * w * (1 - w)])
        return P

    @staticmethod
    def amasso(d, a=.18, f=11, w=34):
        return 1 - a * math.exp(-d * f) * math.cos(d * w) if d > 0 else 1

    def tomadaA(s, t):
        """Gaveta explode de meia; as caixas pulam pra dentro; tudo enrola no ar e cai em par."""
        q = S0 + t * FPS
        tr = 0
        for tb, v in ((1.02, .07), (1.12, .06)):
            if t > tb:
                tr += v * math.exp(-(t - tb) * 9) * math.sin((t - tb) * 80)
        kick = .05 * math.exp(-max(0, t - .60) * 9) * math.sin((t - .60) * 60) if t > .6 else 0
        s.com.poe(gaveta(q), (0, 0, max(0, kick)))
        for b, (t0, t1) in enumerate(((.78, 1.02), (.88, 1.12))):
            u = clamp((t - t0) / (t1 - t0))
            y = YT[b] + (YC[b] - YT[b]) * suave(clamp(u / .62)) if u > 0 else YT[b]
            zz = TAMPO + .22 * math.sin(math.pi * clamp(u / .62)) - (TAMPO - ZG) * clamp((u - .58) / .42) ** 2
            agacha = 1 - .14 * math.sin(math.pi * clamp((t - t0 + .16) / .16)) if t < t0 else s.amasso(t - t1, .16)
            s.cx[b].poe((0, y, zz + (kick if u == 0 else 0)), Quaternion((1, 0, 0), .22 * math.sin(math.pi * u)), agacha)
        for i, m in enumerate(s.meias):
            g = s.lugar[i]
            casa_ = casa(g["c"], g["k"]) + Vector((0, YC[g["b"]], ZG))
            paira = Vector((casa_.x, casa_.y, 3.95 + .56 * g["k"]))
            t0, chega = .70 + .010 * g["n"], 1.40 + .040 * g["n"]
            queda = math.sqrt(2 * (paira.z - casa_.z) / 40)
            w = suave((t - t0) / .34)
            if w < 1:
                P = s.fina(q, i)
                c = P.reshape(-1, 3).mean(0)
                D = P - c
                c[2] = min(c[2], 4.1 + .25 * (c[2] - 4.1))       # não invade o título
                if w > 0:
                    a = (1 - w) * 2.6
                    ca, sa = math.cos(a), math.sin(a)
                    R = ROLO @ np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]])
                    D = D * (1 - w) + R * w
                m.forma(D)
                m.poe(Vector(c).lerp(paira, w))
            else:
                m.rolo()
                d = t - chega
                if d < -queda:
                    p = paira + Vector((0, 0, .06 * math.sin((t - t0 - .34) * 7 + g["n"])))
                    p.z += .10 * math.sin(math.pi * clamp((d + queda + .10) / .10)) if d > -queda - .1 else 0
                    m.poe(p)
                elif d < 0:
                    m.poe((casa_.x, casa_.y, paira.z - 20 * (d + queda) ** 2), am=1.08)
                else:
                    m.poe(casa_ + Vector((0, 0, max(0, .9 * d - 13 * d * d))), am=s.amasso(d))
        s.cam_a(suave(clamp((t - .1) / 2.9)), tr)

    def tomadaB(s, t):
        """De perto: o par se enrola sozinho e pula pro vão."""
        cx = Vector((0, 1.05, 0))
        am = 1
        ja = [(0, 0), (1, 2), (2, 5), (6, 8)]                       # vão, par
        for v, p in ja:
            for k in (0, 1):
                m = s.meias[2 * p + k]
                m.rolo()
                m.poe(cx + casa(v, k))
        for n, (t0, v, p) in enumerate(((-.10, 3, 1), (.66, 4, 3), (1.38, 5, 6))):
            for k in (0, 1):
                m, e = s.meias[2 * p + k], t - t0 - .05 * k
                if e < 0:
                    continue
                x = -.62 + 1.24 * k
                base = rolando(0)
                cai = clamp(e / .14)
                L = np.einsum("ai,bj,ijk->abk", WL, WA, s.plano)     # aberta em L
                vira = np.array([1, -1, 1]) if k else 1               # o segundo pé é espelhado
                L = L + np.array([COMP / 2, 0, .045])
                es = suave((e - .06) / .20)
                base = L * (1 - es) + base * es
                alto = .55 * (1 - cai ** 2) if n else 0
                x += (2 * k - 1) * ((3.0 * (1 - cai) ** 2 if n else 0) + .50 * (1 - es))
                base[..., 2] += (.16 * (1 - cai) * np.sin(SS * 4 + 2 * e))[:, None] if n else 0
                sig = COMP * suave(clamp((e - .22) / .36)) if e > .22 else 0
                h = e - .60
                if h < 0:
                    m.forma(rolando(sig, base) * vira)
                    m.poe((x, -2.95, alto), MEIAVOLTA)
                else:
                    m.forma(ROLO * vira)
                    u = clamp(h / .30)
                    de, pra = Vector((x, -2.95 + COMP, RR)), cx + casa(v, k)
                    pt = de.lerp(pra, u)
                    pt.z += (1.75 + .3 * k) * 4 * u * (1 - u)
                    g = Quaternion((0, 0, 1), math.pi / 2 * (1 - suave(u)))
                    d = h - .30
                    if d > 0:
                        pt.z += max(0, .8 * d - 13 * d * d)
                        am *= s.amasso(d, .035, 10, 30)
                    m.poe(pt, g, s.amasso(d) if d > 0 else 1 + .06 * math.sin(math.pi * u))
        s.cx[0].poe(cx, am=am)
        k = suave(t / 2.5)
        s.mira(12 - 22 * k, 36 - 5 * k, 13.2 - .7 * k, (0, -.45 + .30 * k, .55), 62, 0, .6, 2.4)

    def tomadaC(s, t):
        """Calcinha e cueca se dobram no ar e entram em pé."""
        cx = Vector((0, .3, 0))
        am = 1
        em_pe = Quaternion((0, 0, 1), math.pi / 2)
        for i, v in ((2, 0), (3, 1), (4, 2), (5, 5), (6, 6)):
            p = s.pecas[i]
            p.forma(3)
            p.poe(cx + Vector((-CW / 2 + VAO * (v + .5) - .16, 0, 1.15 if v % 2 else 1.12)), em_pe)
        for i, (t0, v, x) in enumerate(((0, 3, -.05), (.78, 4, .05))):
            p, e = s.pecas[i], t - t0
            if e < 0:
                continue
            at = .14 * i
            p.forma(3 * clamp((e - .22 - at) / .40))
            ent = 1 if i == 0 else sai(e / .16, 2)
            ar = Vector((x + (1 - ent) * 3.2, -.2, 3.05 + .05 * math.sin(e * 8)))
            alvo = cx + Vector((-CW / 2 + VAO * (v + .5) - .16, 0, 1.13))
            gi, u = suave((e - .56 - at) / .18), clamp((e - .72 - at) / .18)
            pt = Vector((ar.x + (alvo.x - ar.x) * gi, ar.y + (alvo.y - ar.y) * gi, ar.z + .25 * gi - (ar.z + .25 - alvo.z) * u * u))
            d = e - .90 - at
            if d > 0:
                am *= s.amasso(d, .06, 10, 30)
            p.poe(pt, Quaternion((0, 0, 1), math.pi / 2 * gi), s.amasso(d, .10) if d > 0 else 1)
        s.cx[0].poe(cx, am=am)
        k = suave(t / 2.0)
        s.mira(-16 + 24 * k, 21 - 2 * k, 13.2 - .9 * k, (0, 0, 1.95 - .15 * k), 62, 0, .5, 2.2)

    def tomadaD(s, t):
        """Rente à tela: dá pra ver cada par lá dentro."""
        cx = Vector((0, 0, 0))
        am = 1
        for v, p in enumerate((0, 10, 5, 1, 9, 3, 8)):
            for k in (0, 1):
                m = s.meias[2 * p + k]
                m.rolo()
                c, d = casa(v, k), t - (.30 + .13 * (v - 4) + .06 * k) if v >= 4 else 9
                if d < 0:
                    tq = math.sqrt(2 * 3.4 / 40)
                    if d < -tq:
                        continue
                    m.poe(cx + c + Vector((0, 0, 3.4 - 20 * (d + tq) ** 2)), am=1.08)
                else:
                    if d < 9:
                        am *= s.amasso(d, .03, 10, 30)
                    m.poe(cx + c + Vector((0, 0, max(0, .9 * d - 13 * d * d))), am=s.amasso(d))
        s.cx[0].poe(cx, am=am)
        k = suave((t + .15) / 1.7)
        s.mira(-34 + 50 * k, 13 + 3 * k, 9.3 - .2 * k, (-.55 + 1.0 * k, 0, .66), 62, 0, .75, 2.0)

    def tomadaE(s, t):
        """Vazias, as três deitam em sequência."""
        for i, (y, ti) in enumerate(((-1.45, .62), (0, .80), (1.45, .98))):
            c, d = s.cx[i], t - ti
            u = clamp((t - ti + .26) / .26)
            a = 87.5 * u ** 2.2
            if t < ti - .26:
                a = -7 * math.sin(math.pi * clamp((t - ti + .46) / .20))
            if d > 0:
                a = 87.5 - 9 * math.exp(-d * 9) * abs(math.sin(d * 20))
            pop = B.mola((t + .10 - .05 * i) * 2.4, 5, 1.1) if t < .4 else 1
            c.dobra(a)
            c.poe((-.55, y, 0), am=max(.3, pop))
        tr = sum(.045 * math.exp(-(t - x) * 10) * math.sin((t - x) * 80) for x in (.62, .80, .98) if t > x)
        k = suave(t / 1.5)
        s.mira(-20 + 22 * k, 33 + 5 * k, 17.0 - .5 * k, (0, -.1, .55 + tr), 62, 0, .6, 2.6)

    def tomadaF(s, t):
        """Gaveta arrumada fecha com força, treme... e abre explodindo (emenda no quadro 0)."""
        ts, q = .92, (t + dict(CORTES)["F"]) * FPS - SP
        y, tr, inc = 0, [0, 0, 0], 0
        if q >= 0:
            y = gaveta(q)
        elif t < ts:
            y = FECHA * clamp((t - .60) / (ts - .60)) ** 2.4
        else:
            y = FECHA
            d = t - ts
            tr[1] = .10 * math.exp(-d * 9) * math.cos(d * 32)
            for tb, v in ((1.24, .06), (1.50, .10)):
                e = t - tb
                if e > 0:
                    tr[0] += .8 * v * math.exp(-e * 9) * math.sin(e * 60)
                    tr[2] += v * math.exp(-e * 9) * abs(math.sin(e * 28))
                    inc += .22 * v * math.exp(-e * 8) * math.sin(e * 45)
                    y -= 3.2 * v * math.exp(-e * 10) * abs(math.sin(e * 24))
        tr = tuple(tr)
        s.com.poe(y, tr, inc)
        pulo = sum(v * abs(math.sin((t - x) * 13)) * math.exp(-(t - x) * 7) for x, v in ((ts, .30), (1.24, .14), (1.50, .24)) if t > x)
        for b in (0, 1):
            s.cx[2 + b].poe((0, YT[b], TAMPO + pulo * (1 + .2 * b) + tr[2]), Quaternion((0, 1, 0), inc))
        if q < 0:
            dentro = t < ts + .05
            for b in (0, 1):
                if dentro:
                    s.cx[b].poe((0, y + YC[b], ZG))
            for i, m in enumerate(s.meias):
                g = s.lugar[i]
                m.rolo()
                if not dentro:                                        # escondida, já no lugar de onde sai (senão o borrão risca a gaveta)
                    m.v.location, m.v.rotation_quaternion, m.v.scale = s.fina(0, i).reshape(-1, 3).mean(0), Quaternion(), (1, 1, 1)
                    continue
                c = casa(g["c"], g["k"]) + Vector((0, y + YC[g["b"]], ZG))
                d = t - (.10 + .05 * (g["n"] - 24)) if g["n"] >= 24 else 9
                if d < 0:
                    tq = math.sqrt(2 * 2.6 / 40)
                    if d < -tq:
                        c.z += 2.6
                    else:
                        c.z += 2.6 - 20 * (d + tq) ** 2
                m.poe(c, am=s.amasso(d) if d > 0 else 1.06)
        else:
            for i, m in enumerate(s.meias):
                P = s.fina(q, i)
                c = P.reshape(-1, 3).mean(0)
                m.forma(P - c)
                m.poe(Vector(c))
        e = t - ts
        treme = .06 * math.exp(-e * 9) * math.sin(e * 80) if e > 0 else 0
        k = suave(t / 1.9)
        s.cam_a(1 - k, treme)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
