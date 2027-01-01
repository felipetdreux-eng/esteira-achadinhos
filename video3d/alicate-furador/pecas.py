"""Peças do alicate furador: Alicate (duas metades que abrem), Tira (couro com furos de verdade), Calca/corpo (jeans que cai e empilha) e Cinta."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("cintos3d", Path(__file__).resolve().parents[1] / "gancho-cintos" / "cena.py")
C = importlib.util.module_from_spec(_e)
_e.loader.exec_module(C)
P, H, B, K = C.P, C.H, C.B, C.K
clamp, suave, sai, mat, obj, vazio, caixas = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, H.caixas
qx, qy, qz, nrm = C.qx, C.qy, C.qz, C.nrm
ABRE = 13.0                     # graus de cada metade, aberto (medido na foto)
COURO, LINHA = (.315, .120, .034), (.86, .66, .40)


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- materiais
def escovado(nome, esc=(2.2, 30, 60)):
    m = mat(nome, (.42, .43, .45), .30, Metallic=.80)
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    p = nt.nodes["Principled BSDF"]
    co, mp, no, mr, bu, rp = (N(x) for x in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeBump", "ShaderNodeValToRGB"))
    mp.inputs["Scale"].default_value = esc
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 2.0, 5
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = .26, .48
    e = rp.color_ramp.elements
    e[0].position, e[1].position = .3, .7
    e[0].color, e[1].color = (.36, .37, .39, 1), (.60, .61, .63, 1)
    L(co.outputs["Object"], mp.inputs[0])
    L(mp.outputs[0], no.inputs["Vector"])
    L(no.outputs[0], mr.inputs[0])
    L(mr.outputs[0], p.inputs["Roughness"])
    L(no.outputs[0], rp.inputs[0])
    L(rp.outputs[0], p.inputs["Base Color"])
    L(no.outputs[0], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .12, .004
    L(bu.outputs[0], p.inputs["Normal"])
    return m


def imagem(nome, A):
    """A (h, w, 3) linear, linha 0 embaixo."""
    h, w = A.shape[:2]
    im = bpy.data.images.new(nome, w, h, float_buffer=True)
    im.colorspace_settings.name = "Linear Rec.709"
    X = np.ones((h, w, 4), np.float32)
    X[..., :3] = A
    im.pixels.foreach_set(X.ravel())
    im.pack()
    return im


def com_imagem(nome, A, rough, sarja=0.0, **kw):
    m = mat(nome, (1, 1, 1), rough, **kw)
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    p, uv, tx = nt.nodes["Principled BSDF"], N("ShaderNodeUVMap"), N("ShaderNodeTexImage")
    uv.uv_map = "uv"
    tx.image = imagem(nome, A)
    L(uv.outputs[0], tx.inputs[0])
    L(tx.outputs[0], p.inputs["Base Color"])
    if sarja:
        sp, a, b, c, s, bu = N("ShaderNodeSeparateXYZ"), N("ShaderNodeMath"), N("ShaderNodeMath"), N("ShaderNodeMath"), N("ShaderNodeMath"), N("ShaderNodeBump")
        L(uv.outputs[0], sp.inputs[0])
        a.operation = b.operation = "MULTIPLY"
        a.inputs[1].default_value, b.inputs[1].default_value = 1500, 1900
        L(sp.outputs[0], a.inputs[0])
        L(sp.outputs[1], b.inputs[0])
        c.operation, s.operation = "ADD", "SINE"
        L(a.outputs[0], c.inputs[0])
        L(b.outputs[0], c.inputs[1])
        L(c.outputs[0], s.inputs[0])
        L(s.outputs[0], bu.inputs["Height"])
        bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = sarja, .004
        L(bu.outputs[0], p.inputs["Normal"])
    return m


def ruido(h, w, cy, cx, rng):
    """Ruído macio (interpolado) com cy x cx células; fecha na horizontal."""
    g = rng.standard_normal((cy + 1, cx))
    y, x = np.linspace(0, cy, h, endpoint=False), np.linspace(0, cx, w, endpoint=False)
    iy, ix = y.astype(int), x.astype(int)
    fy, fx = sm(y - iy)[:, None], sm(x - ix)[None]
    a, b = g[iy][:, ix], g[iy][:, (ix + 1) % cx]
    c, d = g[iy + 1][:, ix], g[iy + 1][:, (ix + 1) % cx]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


# ---------------------------------------------------------------- alicate
def chapa(nome, pts, y0, y1, m, pai, bis=.014):
    """Polígono no plano xz com espessura em y e quina quebrada."""
    n = len(pts)
    V = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    ar = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    F = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    if ar < 0:
        F = [tuple(reversed(f)) for f in F]
    o = obj(nome, V, F, m, 30)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method, b.angle_limit = bis, 3, "ANGLE", math.radians(25)
    o.parent = pai
    return o


def cano(nome, pts, raios, m, pai, achata=1.0, n=28):
    """Tubo no plano xz com raio por ponto."""
    q = np.array([(x, z) for x, z in pts], float)
    T = nrm(np.gradient(q, axis=0))
    V = []
    for (x, z), (tx, tz), r in zip(q, T, raios):
        for i in range(n):
            a = math.tau * i / n
            V.append((x - tz * r * math.cos(a), r * achata * math.sin(a), z + tx * r * math.cos(a)))
    k = len(q)
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k - 1) for j in range(n)]
    F += [tuple(range(n)), tuple(reversed(range((k - 1) * n, k * n)))]
    o = obj(nome, V, F, m, 60)
    o.parent = pai
    return o


def disco(nome, r, y0, y1, m, pai, n=64, x=0, z=0):
    return chapa(nome, [(x + r * math.cos(math.tau * i / n), z + r * math.sin(math.tau * i / n)) for i in range(n)], y0, y1, m, pai, .010)


class Alicate:
    """Origem no pino, plano xz, boca em -x, cabos em +x. 1 unidade = 3,64 cm; comprimento 3,7."""
    FURO = (-.59, 0, .05)        # centro do furo com a boca fechada

    def __init__(s, M):
        s.r = vazio("alicate")
        s.m = []
        g = .145
        for k, sg in ((0, 1), (1, -1)):           # 0: boca de cima (atrás, com a matriz); 1: boca de baixo (na frente, com o punção)
            v = vazio("metade", s.r)
            f = lambda L: [(x, sg * z) for x, z in L]
            y0, y1 = ((.002, g) if k == 0 else (-g, -.002))
            A = M["aco_esc"]
            chapa("boca", f([(-.75, .085), (-.75, .185), (-.70, .235), (-.305, .30), (-.305, .085)]), -g, g, A, v)
            chapa("ombro", f([(-.33, .088), (-.33, .292), (-.16, .27), (0, .20), (0, -.10), (-.20, .06)]), y0, y1, A, v)
            disco("cabeca", .268, y0, y1, A, v)
            chapa("ombro2", f([(0, .10), (.10, -.05), (.34, -.06), (.34, -.262), (.12, -.25), (0, -.20)]), y0, y1, A, v)
            chapa("cabo", f([(.305, -.055), (.305, -.265), (.58, -.255), (.70, -.215), (.70, -.045)]), -g, g, A, v)
            c = C.liso([(.66, -.12, 0), (.80, -.165, 0), (1.15, -.285, 0), (1.70, -.385, 0), (2.28, -.375, 0), (2.76, -.265, 0), (2.95, -.205, 0)], 66)
            c = [(x, sg * z) for x, z, _ in c]
            cano("gargalo", c[:12], [.074] * 12, M["preto"], v, 1.25)
            q = c[7:]
            n = len(q)
            ra = [(.118 + .028 * math.sin(math.pi * min(1, i / n * 1.15)) - .008 * i / n) * min(1, math.sqrt(max(.03, 1 - (1 - min(1, (i + .6) / 3)) ** 2))) * math.sqrt(max(.02, 1 - (1 - min(1, (n - 1 - i + .15) / 7)) ** 2)) for i in range(n)]
            cano("capa", q, ra, M["amarelo"], v, 1.02)
            s.m.append(v)
        disco("pino", .158, -g - .012, -g + .02, M["aco_liso"], s.m[1])
        disco("pino", .158, g - .02, g + .012, M["aco_liso"], s.m[0])
        x0 = s.FURO[0]
        rd = lambda r0, r1, z0, z1, m, v: H.loft("punc", [(2 * r, 2 * r, r, z) for r, z in ((r0, z0), (r1, z0 + .012), (r1, z1 - .012), (r1 - .012, z1))], m, v, liso=40)
        rd(.10, .10, -.10, .018, M["preto"], s.m[1]).location.x = x0
        rd(.055, .055, .0, .125, M["preto"], s.m[1]).location.x = x0
        H.loft("matriz", [(2 * r, 2 * r, r, z) for r, z in ((.062, .0835), (.062, .30))], M["escuro"], s.m[0]).location.x = x0
        # mola entre os cabos, altura 1
        s.mola = K.tubo("mola", [(.44 + .068 * math.cos(a), .068 * math.sin(a), a / (math.tau * 6) - .5) for a in np.linspace(0, math.tau * 6, 150)], .015, M["preto"], s.r)
        s.p = [o for o in s.r.children_recursive if o.type == "MESH"]
        s.abre(1)

    def abre(s, k):
        a = math.radians(ABRE * k)
        s.m[0].rotation_quaternion, s.m[1].rotation_quaternion = qy(a), qy(-a)       # boca de cima sobe
        s.mola.scale = (1, 1, 2 * (.05 + .44 * math.sin(a) + .02))

    def poe(s, loc, q=Quaternion(), esc=1.0):
        s.r.location, s.r.rotation_quaternion = loc, q
        s.r.scale = esc if isinstance(esc, tuple) else (esc,) * 3


# ---------------------------------------------------------------- couro com furo de verdade
class Tira:
    """Tira de couro plana: u no comprimento, v na largura, w na espessura. forma(f) leva (u, v, w) -> mundo."""

    def __init__(s, nome, comp, larg, esp, furos, rf, m, borda, ponta=False, passo=.12):
        c = rf * 2.6
        us = {0.0, comp}
        for f in furos:
            us |= {f - c / 2, f + c / 2}
        us = sorted(us)
        U = []
        for a, b in zip(us, us[1:]):
            dentro = any(abs((a + b) / 2 - f) < c / 2 for f in furos)
            n = 1 if dentro else max(1, int(round((b - a) / passo)))
            U += [(a + (b - a) * i / n, dentro) for i in range(n)]
        U.append((comp, False))
        hl, e, bi = larg / 2, esp / 2, .016 * larg / .6
        # perfil: de baixo pra cima dos dois lados
        vs = [-hl, -hl + bi, -hl * .5, -c / 2, c / 2, hl * .5, hl - bi, hl]
        V, F, MI = [], [], []
        L = len(vs)
        for u, _ in U:
            for w in (1, -1):
                for j, v in enumerate(vs):
                    V.append((u, v, w * (e if 0 < j < L - 1 else e - bi * .9)))
        for i in range(len(U) - 1):
            a, b = i * 2 * L, (i + 1) * 2 * L
            for j in range(L - 1):
                if U[i][1] and j == 3:
                    continue
                F.append((a + j, b + j, b + j + 1, a + j + 1))
                F.append((a + L + j + 1, b + L + j + 1, b + L + j, a + L + j))
                MI += [0, 0]
            F += [(a, a + L, b + L, b), (b + L - 1, b + 2 * L - 1, a + 2 * L - 1, a + L - 1)]
            MI += [1, 1]
        for i in (0, len(U) - 1):
            a = i * 2 * L
            for j in range(L - 1):
                f = (a + j, a + j + 1, a + L + j + 1, a + L + j)
                F.append(f if i == 0 else tuple(reversed(f)))
                MI.append(1)
        n = 32
        for f in furos:
            for w in (1, -1):
                b = len(V)
                for i in range(n):
                    t = math.tau * (i + .5) / n
                    q = c / 2 / max(abs(math.cos(t)), abs(math.sin(t)))
                    V.append((f + q * math.cos(t), q * math.sin(t), w * e))
                V += [(f + rf * 1.10 * math.cos(math.tau * (i + .5) / n), rf * 1.10 * math.sin(math.tau * (i + .5) / n), w * e) for i in range(n)]
                V += [(f + rf * math.cos(math.tau * (i + .5) / n), rf * math.sin(math.tau * (i + .5) / n), w * (e - .008)) for i in range(n)]
                for i in range(n):
                    k = (i + 1) % n
                    for d in (0, n):
                        q = (b + d + i, b + d + k, b + d + n + k, b + d + n + i)
                        F.append(tuple(reversed(q)) if w < 0 else q)
                        MI.append(0)
                # cantos do quadrado
                for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                    V.append((f + sx * c / 2, sy * c / 2, w * e))
                    ang = math.atan2(sy, sx) % math.tau
                    i = int(ang / math.tau * n - .5)
                    q = (b + i, len(V) - 1, b + (i + 1) % n)
                    F.append(q if w > 0 else tuple(reversed(q)))
                    MI.append(0)
                if w > 0:
                    topo = b + 2 * n
                else:
                    bx = b + 2 * n
            for i in range(n):
                k = (i + 1) % n
                F.append((topo + k, bx + k, bx + i, topo + i))
                MI.append(2)
        s.base = np.array(V, float)
        if ponta:                       # ponta arredondada no fim do comprimento
            q = np.clip((s.base[:, 0] - (comp - hl * .9)) / (hl * .9), 0, 1)
            s.base[:, 1] *= np.sqrt(np.maximum(1 - q ** 2.4, .0)) * .97 + .03
        me = bpy.data.meshes.new(nome)
        me.from_pydata([tuple(p) for p in s.base], [], F)
        uv = me.uv_layers.new(name="uv")
        es = larg / .225
        co = np.array([(3.2 + s.base[l.vertex_index][0] / es, s.base[l.vertex_index][1] / hl) for l in me.loops], np.float32)
        uv.data.foreach_set("uv", co.ravel())
        for x in (m, borda, borda):
            me.materials.append(x)
        me.polygons.foreach_set("material_index", MI)
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(35))
        s.o = bpy.data.objects.new(nome, me)
        bpy.context.collection.objects.link(s.o)

    def forma(s, fn):
        V = fn(s.base[:, 0], s.base[:, 1], s.base[:, 2])
        s.o.data.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
        s.o.data.update()


# ---------------------------------------------------------------- corpo, cueca e calça (mesma topologia)
ZC = 2.05
NT, NI = 96, 15
_a = np.array([(0, .46), (.6, .47), (1.1, .50), (1.6, .57), (2.05, .645), (2.35, .66), (2.7, .565), (2.95, .50), (3.3, .53)])
_b = np.array([(0, .20), (.6, .20), (1.1, .24), (1.6, .33), (2.05, .44), (2.35, .47), (2.7, .405), (2.95, .365), (3.3, .375)])
_r = np.array([(0, .100), (.25, .105), (.6, .155), (.85, .165), (1.1, .175), (1.5, .235), (1.9, .305), (2.05, .322)])
_c = np.array([(0, .27), (1.1, .285), (2.05, .325)])
_j = np.array([(0, .215), (.7, .212), (1.1, .220), (1.5, .262), (1.9, .318), (2.05, .325)])       # raio da perna da calça


def curva_(T, z):
    """Interpolação macia (média móvel de três linear)."""
    z = np.asarray(z, float)
    return sum(np.interp(z + d, T[:, 0], T[:, 1]) * p for d, p in ((-.12, .2), (-.06, .2), (0, .2), (.06, .2), (.12, .2)))


class Malha:
    def __init__(s, nome, h0, h1, kt, kl, m, esp=0.0):
        ht, hl = np.linspace(h1, ZC, kt), np.linspace(ZC, h0, kl)[1:]
        tip, lado, j, h, F, uv = [], [], [], [], [], []
        for z in ht:
            tip += [0] * NT
            lado += [1] * NT
            j += list(range(NT))
            h += [z] * NT
        for k in range(kt - 1):
            for i in range(NT):
                i2 = (i + 1) % NT
                F.append(((k + 1) * NT + i, (k + 1) * NT + i2, k * NT + i2, k * NT + i))
                u0, u1 = i / NT, (i + 1) / NT
                uv += [(u0, ht[k + 1]), (u1, ht[k + 1]), (u1, ht[k]), (u0, ht[k])]
        meio = len(tip)
        tip += [2] * NI
        lado += [1] * NI
        j += list(range(49, 49 + NI))
        h += [ZC] * NI
        for sg in (1, -1):
            n = 49 + NI
            ant = [(kt - 1) * NT + (i * sg) % NT for i in range(49)] + [meio + i for i in range(NI)]
            hv = ZC
            for z in hl:
                b = len(tip)
                tip += [1] * 49 + [2] * NI
                lado += [sg] * n
                j += list(range(n))
                h += [z] * n
                for i in range(n):
                    i2 = (i + 1) % n
                    q = (b + i, b + i2, ant[i2], ant[i])
                    u0, u1 = (.0 if sg > 0 else .5) + i / n / 2, (.0 if sg > 0 else .5) + (i + 1) / n / 2
                    w = [(u0, z), (u1, z), (u1, hv), (u0, hv)]
                    F.append(q if sg > 0 else tuple(reversed(q)))
                    uv += w if sg > 0 else w[::-1]
                ant, hv = list(range(b, b + n)), z
        s.tip, s.lado, s.j, s.h = np.array(tip), np.array(lado, float), np.array(j, float), np.array(h)
        me = bpy.data.meshes.new(nome)
        me.from_pydata([(0, 0, 0)] * len(tip), [], F)
        l = me.uv_layers.new(name="uv")
        U = np.array(uv, np.float32)
        perna = np.array([all(tip[v] or h[v] <= ZC + 1e-6 for v in f) for f in F]).repeat(4)
        U[:, 1] = np.where(perna, U[:, 1] / ZC * .60, .60 + (U[:, 1] - ZC) / 1.05 * .40)
        l.data.foreach_set("uv", U.ravel())
        me.materials.append(m)
        me.shade_smooth()
        s.o = bpy.data.objects.new(nome, me)
        bpy.context.collection.objects.link(s.o)
        if esp:
            d = s.o.modifiers.new("s", "SOLIDIFY")
            d.thickness, d.offset = esp, -1

    def forma(s, off=0.0, zp=None, calca=False, caido=None, folga=0.0, onda=None):
        h, zp = s.h, s.h if zp is None else zp
        k = np.zeros_like(h) if caido is None else caido
        a, b = curva_(_a, zp) + off, curva_(_b, zp) + off
        r, c = curva_(_r, zp) + off, curva_(_c, zp)
        if calca:
            a = np.maximum(a, (curva_(_a, h) + off) * (1 + .10 * k)) + folga
            b = np.maximum(b, (curva_(_b, h) + off) * (1 - .10 * k)) + folga
            r = np.maximum(r, curva_(_j, h) * (1 + .22 * k))
            c = np.maximum(curva_(_c, h), c)
        if onda is not None:
            a, b, r = a + onda, b + onda, r + onda
        fi = s.j / 48 * np.pi                          # 0 frente, pi costas
        ex = .88
        se = lambda v: np.sign(v) * np.abs(v) ** ex
        xd, yd = a * se(np.sin(fi)) * s.lado, -b * se(np.cos(fi))
        d2 = s.tip == 2
        t = (s.j - 48) / (NI + 1)
        xd, yd = np.where(d2, 0, xd), np.where(d2, b * (1 - 2 * t), yd)
        al = .7
        ps = np.where(d2, np.pi + al + (np.pi - 2 * al) * t, -al + (np.pi + 2 * al) * s.j / 48)
        xc = np.maximum(.006, c + r * np.sin(ps)) * s.lado
        yc = -r * np.cos(ps)
        w = np.where(s.tip == 0, 0, sm((ZC - h) / .42))
        V = np.stack([xd * (1 - w) + xc * w, yd * (1 - w) + yc * w, zp], 1)
        return V

    def grava(s, V):
        s.o.data.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
        s.o.data.update()


def jeans(N=3072):
    """Pinta a calça: cós, costuras, bolsos, braguilha, bainha, desgaste."""
    rng = np.random.default_rng(3)
    v, u = (np.arange(N) + .5) / N, (np.arange(N) + .5) / N
    fio = .5 * ruido(N, N, N // 3, 60, rng) + .5 * ruido(N, N, 90, N // 3, rng)
    nuv = ruido(N, N, 14, 12, rng)
    br = 1 + .13 * fio + .10 * nuv
    desg = np.zeros((N, N))
    cost = np.zeros((N, N))
    esc = np.zeros((N, N))
    K0 = int(.60 * N)
    # quadril
    h = ZC + (v[K0:] - .60) / .40 * 1.05
    fi = (u * 2 * np.pi + np.pi) % (2 * np.pi) - np.pi
    X, Y = np.meshgrid(fi * .56, h)

    def ponto(reg, d, ao_longo, larg=.0052, passo=.045):
        cost[reg] = np.maximum(cost[reg], (np.abs(d) < larg) * ((ao_longo / passo) % 1 < .66))
    T = slice(K0, N)
    for z in (2.846, 3.030):
        ponto(T, Y - z, X)
    esc[T] = np.maximum(esc[T], np.exp(-((Y - 2.828) / .010) ** 2))
    abaixo = Y < 2.828
    for sg in (1, -1):                                   # bolso da frente
        c = np.clip((sg * X - .20) / .55, 0, 1)
        zb = 2.83 - .30 * c ** .55
        d = (Y - zb) / np.sqrt(1 + (.165 * np.maximum(c, .05) ** -.45 / .55) ** 2)
        ok = abaixo & (sg * X > .20) & (sg * X < .86)
        esc[T] = np.maximum(esc[T], ok * np.exp(-(d / .008) ** 2))
        for q in (.018, .042):
            ponto(T, np.where(ok, d + q, 9), X + Y)
    z0 = 2.36
    jx = np.where(Y > z0 + .12, .115, .115 * np.sqrt(np.clip(1 - ((z0 + .12 - Y) / .12) ** 2, 0, 1)))
    for q in (0, -.022):                                 # braguilha em J
        ponto(T, np.where(abaixo & (Y > z0), X - jx - q, 9), Y)
    esc[T] = np.maximum(esc[T], abaixo * np.exp(-(X / .007) ** 2))
    for sg in (1, -1):
        d = X - sg * np.pi / 2 * .56
        esc[T] = np.maximum(esc[T], abaixo * np.exp(-(d / .008) ** 2))
        ponto(T, np.where(abaixo, d - sg * .02, 9), Y)
    d = np.abs(np.abs(X) - np.pi * .56)
    esc[T] = np.maximum(esc[T], abaixo * np.exp(-(d / .008) ** 2))
    desg[T] = .5 * np.exp(-((np.abs(X) - .38) / .22) ** 2) * np.clip((2.5 - Y) / .4, 0, 1)
    # pernas
    h = v[:K0] / .60 * ZC
    jj = (u * 2 % 1) * 64
    X, Y = np.meshgrid(jj, h)
    R = slice(0, K0)
    ds = (X - 24) * .030
    esc[R] = np.maximum(esc[R], np.exp(-(ds / .008) ** 2))
    for q in (.02,):
        ponto(R, ds + q, Y)
    esc[R] = np.maximum(esc[R], np.exp(-((X - 56) * .03 / .008) ** 2))
    ponto(R, Y - .165, X * .03)
    esc[R] = np.maximum(esc[R], np.exp(-((Y - .18) / .008) ** 2))
    fr = np.exp(-((np.minimum(X, 64 - X) - 2) / 8.5) ** 2)
    desg[R] = fr * (.9 * np.exp(-((Y - 1.35) / .45) ** 2) + .35)
    desg *= 1 + .5 * nuv + .5 * fio
    A = np.array([.020, .048, .135])[None, None] * br[..., None]
    A += np.array([.085, .125, .190]) * (np.clip(desg, 0, 1.4) * .8)[..., None]
    A *= (1 - .62 * esc)[..., None]
    A = A * (1 - cost[..., None]) + np.array([.72, .30, .055]) * cost[..., None]
    return np.clip(A, 0, 1).astype(np.float32)


def coracoes(N=2048):
    """Cueca vermelha de coração, cós branco."""
    A = np.zeros((N, N, 3), np.float32)
    A[:] = (.62, .016, .030)
    v, u = (np.arange(N) + .5) / N, (np.arange(N) + .5) / N
    K0 = int(.60 * N)

    def pinta(reg, X, Y, px, pz, t):
        ln = np.floor(Y / pz)
        x = ((X / px + .5 * (ln % 2)) % 1 - .5) * px / t
        y = ((Y / pz) % 1 - .5) * pz / t
        y = y + .15
        q = (x * x + y * y - .33) ** 3 - x * x * y ** 3 * 1.25
        A[reg][q < 0] = (.93, .88, .84)
    h = ZC + (v[K0:] - .60) / .40 * 1.05
    X, Y = np.meshgrid(u * 2 * np.pi * .575, h)
    pinta(slice(K0, N), X, Y, 2 * np.pi * .575 / 14, .215, .150)
    A[K0:][Y > 2.79] = (.90, .88, .85)
    A[K0:][np.abs(Y - 2.845) < .012] = (.62, .016, .030)
    h = v[:K0] / .60 * ZC
    X, Y = np.meshgrid((u * 2 % 1) * 64 * .030, h)
    pinta(slice(0, K0), X, Y, 64 * .030 / 8, .215, .150)
    A[:K0][Y < 1.60] = (.90, .88, .85)
    return A


H0, H1 = .10, 3.045
QUEDA = 2.40


class Boneco:
    """Manequim da cintura pra baixo, cueca de coração, calça jeans e cinto. calca(d, folga): d = quanto caiu."""

    def __init__(s, M):
        s.r = vazio("boneco")
        s.corpo = Malha("corpo", .07, 3.26, 26, 40, M["boneco"])
        s.corpo.grava(s.corpo.forma())
        s.cueca = Malha("cueca", 1.56, 2.90, 34, 22, com_imagem("cueca", coracoes(), .62, Sheen_Weight=.3), .018)
        s.cueca.grava(s.cueca.forma(.014, calca=False, onda=.004 * np.sin(s.cueca.j * .9 + s.cueca.h * 9)))
        s.calca = Malha("agua_calca", H0, H1, 46, 120, com_imagem("jeans", jeans(), .78, .22, Sheen_Weight=.25), .026)
        s.fix = [s.corpo.o, s.cueca.o]
        # tampa de madeira em cima e pés
        def oval(nome, L, m):
            V, n = [], 72
            for a, b, z in L:
                V += [(a * math.cos(math.tau * i / n), b * math.sin(math.tau * i / n), z) for i in range(n)]
            F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(L) - 1) for i in range(n)]
            F += [tuple(reversed(range(n))), tuple(range((len(L) - 1) * n, len(L) * n))]
            o = obj(nome, V, F, m, 40)
            s.fix.append(o)
            return o
        oval("tampo", [(.50, .345, 3.24), (.555, .40, 3.25), (.565, .41, 3.275), (.555, .40, 3.305), (.52, .37, 3.318)], M["madeira"])
        oval("pinho", [(.05, .05, 3.31), (.05, .05, 3.37), (.10, .10, 3.39), (.115, .115, 3.44), (.09, .09, 3.49), (.03, .03, 3.505)], M["ouro"])
        for l in (-1, 1):
            o = oval("sola", [(.135, .285, .0), (.145, .295, .015), (.145, .295, .065), (.137, .287, .075)], M["sola"])
            o.location = (l * .275, -.13, 0)
            o = oval("tenis", [(.130, .280, .07), (.128, .272, .12), (.118, .235, .165), (.105, .165, .205), (.098, .13, .24)], M["tenis"])
            for v in o.data.vertices:
                v.co.y += .55 * max(0, v.co.z - .07)
            o.location = (l * .275, -.13, 0)
        for o in s.fix:
            o.parent = s.r
        s.calca.o.parent = s.r
        s.cinta = Cinta(M, s.r)
        s.pass_ = [caixas("agua_pass", [(0, -.012, 0, .062, .020, .285)], M["passante"], s.r) for _ in range(6)]
        for o in s.pass_:
            o.rotation_mode = "QUATERNION"
            b = o.modifiers.new("b", "BEVEL")
            b.width, b.segments = .008, 2
        s.p = [*s.fix, s.calca.o, *s.cinta.p, *s.pass_]

    @staticmethod
    def monte(h):
        return np.where(h < ZC, .035 + (h - H0) / (ZC - H0) * .30, .335 + (h - ZC) / (H1 - ZC) * .27)

    def veste(s, d, folga=0.0, aperto=0.0, bamba=0.0, cauda=.62):
        """d: queda (0..QUEDA). folga: sobra na cintura. bamba: fase das rugas."""
        c = s.calca
        h, mo = c.h, s.monte(c.h)
        zp = np.maximum(mo, h - d)
        perto = 1 - sm((h - d - mo + .05) / .40) if d > 0 else np.zeros_like(h)
        perto = np.where(h < H0 + .02, perto * .6, perto)
        an = c.j / 48 * np.pi * c.lado
        fase = np.where(h < ZC, (h - H0) * 2 * np.pi * 2.9, (h - ZC) * 2 * np.pi * 1.9) + 1.1 * np.sin(an + .6) + .7 * np.sin(2 * an + c.lado)
        rug = .010 * np.sin(h * 21 + 1.6 * np.sin(an * 2) + c.lado * .8 + bamba) * np.clip((.75 - h) / .5, 0, 1)
        rug = rug + .007 * np.sin(h * 30 + 3 * np.sin(an * 1.5)) * np.exp(-((h - 1.12) / .16) ** 2)
        rug = rug + .009 * np.sin(an * 7 + 2 * np.sin(h * 5)) * np.exp(-((h - 2.62) / .20) ** 2) * (1 if aperto else .5)
        onda = rug * (1 - perto) + perto * (.060 * np.sin(fase) + .020 * np.sin(5 * an + 3 * h))
        zp = zp + perto * (.030 * np.cos(fase) + .030 * np.sin(an * 2 + 1) * sm((h - ZC) / .6) + .016 * np.sin(3 * an))
        zp = np.maximum(zp, .018)
        fk = sm((h - 2.45) / .45)
        onda = np.maximum(onda, -.008)
        V = c.forma(.050, zp, True, perto, folga * fk - aperto * fk, onda)
        V[:, 1] -= folga * .55 * fk                          # pende pra frente
        c.grava(V)
        # linha da cintura (h = 2.935) vira o caminho do cinto
        k = int(np.argmin(np.abs(np.linspace(H1, ZC, 46) - 2.935)))
        anel = V[k * NT:(k + 1) * NT]
        s.cinta.poe(anel, cauda)
        cima, baixo = V[max(0, k - 5) * NT:][:NT], V[(k + 5) * NT:][:NT]
        ce = anel.mean(0)
        for o, i in zip(s.pass_, (13, 83, 30, 66, 44, 52)):
            z = nrm(cima[i] - baixo[i])
            x = nrm(np.cross(np.array([0, 0, 1.0]), anel[i] - ce))
            y = np.cross(z, x)
            x = np.cross(y, z)
            o.matrix_local = Matrix.LocRotScale(Vector(anel[i] - y * .050), Matrix(np.stack([x, y, z], 1).tolist()).to_quaternion(), None)


class Cinta:
    """Cinto em volta de um anel de pontos, com fivela na frente."""
    LARG, E = .205, .034

    def __init__(s, M, pai, n=170):
        s.n = n
        s.perfil = np.array([(-1, -.55), (-.90, -1), (.90, -1), (1, -.55), (1, .55), (.90, 1), (-.90, 1), (-1, .55)])
        F = [(k * 8 + j, k * 8 + (j + 1) % 8, (k + 1) * 8 + (j + 1) % 8, (k + 1) * 8 + j) for k in range(n - 1) for j in range(8)]
        F += [tuple(reversed(range(8))), tuple(range((n - 1) * 8, n * 8))]
        me = bpy.data.meshes.new("agua_cinta")
        me.from_pydata([(0, 0, 0)] * (n * 8), [], F)
        s.uv = me.uv_layers.new(name="uv")
        s.lv = np.array([l.vertex_index for l in me.loops])
        me.materials.append(M["couro"])
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(50))
        s.o = bpy.data.objects.new("agua_cinta", me)
        bpy.context.collection.objects.link(s.o)
        s.o.parent = pai
        s.f = vazio("agua_fiv", pai)
        q = [(x, 0, z) for x, z in B.rr(.25, .30, .05, 6)]
        K.tubo("agua_aro", q + q[:2], .021, M["aco"], s.f)
        K.tubo("agua_pin", [(.115, -.002, 0), (.06, -.030, 0), (-.06, -.034, 0), (-.140, -.020, 0)], .014, M["aco"], s.f, .010)
        s.p = [s.o, *s.f.children]

    def poe(s, anel, cauda):
        c = anel.mean(0)
        A = np.vstack([anel, anel, anel[:1]])
        rad = A - c
        rad[:, 2] = 0
        A = A + nrm(rad) * .026
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]
        volta = d[NT]
        S = np.linspace(-.02, volta + cauda, s.n)
        em = lambda u: np.stack([np.interp(u % volta if np.ndim(u) == 0 else np.where(u < 0, u + volta, u), d, A[:, k]) for k in range(3)], -1)
        q = em(S)
        T = nrm(em(S + .03) - em(S - .03))
        up = np.array([0, 0, 1.0])
        W = nrm(up - (T @ up)[:, None] * T)
        N = np.cross(T, W)
        q = q + N * (.040 * sm((S - volta + .30) / .22))[:, None]
        fim = np.clip((volta + cauda - S) / .09, 0, 1)
        lg = s.LARG / 2 * np.sqrt(np.maximum(1 - (1 - fim) ** 2, .02))
        V = q[:, None] + s.perfil[None, :, :1] * (lg[:, None, None] * W[:, None]) + s.perfil[None, :, 1:] * (s.E / 2 * N[:, None])
        s.o.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
        u = 2.22 - (volta + cauda - S) / .91
        co = np.stack([u[s.lv // 8], s.perfil[s.lv % 8, 0]], 1).astype(np.float32)
        s.uv.data.foreach_set("uv", co.ravel())
        s.o.data.update()
        k = int(np.argmin(np.abs(S - volta + .01)))
        s.f.matrix_local = Matrix.LocRotScale(Vector(q[k] + N[k] * .018), Matrix(np.stack([T[k], -N[k], W[k]], 1).tolist()).to_quaternion(), None)


def materiais():
    M = C.materiais()
    M["couro"] = C.couro("couro", COURO, LINHA)
    M["rodela"] = mat("rodela", (.60, .33, .15), .6)
    M["couroliso"] = mat("couroliso", tuple(c * .8 for c in COURO), .42, Coat_Weight=.3, Coat_Roughness=.28)
    M["borda"] = mat("borda", (.100, .034, .012), .6)
    M["furo"] = mat("furo", (.14, .050, .018), .8)
    M["aco_esc"] = escovado("aco_esc")
    M["aco_liso"] = escovado("aco_liso", (14, 14, 14))
    M["preto"] = mat("pretoa", (.014, .014, .016), .36, Metallic=.3, Coat_Weight=.3)
    M["escuro"] = mat("escuroa", (.006, .006, .007), .8)
    M["amarelo"] = mat("amareloa", (.86, .50, .004), .30, Coat_Weight=.55, Coat_Roughness=.16)
    M["boneco"] = mat("boneco", (.72, .69, .66), .30, Coat_Weight=.35, Coat_Roughness=.2)
    M["passante"] = mat("passante", (.024, .055, .150), .8, Sheen_Weight=.25)
    M["sola"] = mat("sola", (.85, .83, .78), .5)
    M["tenis"] = mat("tenis", (.030, .030, .036), .5, Coat_Weight=.3)
    return M
