"""Cena 3D do kit de 3 potes com cesto escorredor (Blender/Cycles, sem janela).
Uso: python cena.py --frames 0-19 --saida out/ [--escala 100] [--spp 64]
Tudo é função do quadro: qualquer pedaço pode ser renderizado em qualquer máquina."""
import argparse
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

FPS = 30
TOTAL = 405
CORTES = [("A", 0.0), ("B", 2.0), ("C", 5.45), ("D", 9.7)]
GRANDE, MEDIO, PEQUENO = (2.4, 1.75, 1.15), (1.95, 1.45, 1.0), (1.55, 1.12, 0.86)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def suave(x):
    x = clamp(x)
    return x * x * x * (x * (6 * x - 15) + 10)


def sai(x, p=3):
    return 1 - (1 - clamp(x)) ** p


def mola(x, amort=5.5, freq=2.2):
    """0 → 1 com uma passadinha do ponto."""
    x = max(0.0, x)
    return 1 - math.exp(-amort * x) * math.cos(freq * math.tau * x) if x < 3 else 1.0


# ---------------------------------------------------------------- malhas
def rr(w, d, r, n=8):
    r = min(r, w / 2 - 1e-3, d / 2 - 1e-3)
    p = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90),
                       (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            p.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return p


def obj(nome, v, f, mat=None, liso=35):
    me = bpy.data.meshes.new(nome)
    me.from_pydata(v, [], f)
    me.validate()
    o = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(o)
    if mat:
        me.materials.append(mat)
    if liso:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(liso))
    return o


def loft(nome, loops, mat, tampa0=True, tampa1=True, fecha=False, liso=35):
    v, f, m = [], [], None
    for w, d, r, z in loops:
        p = rr(w, d, r)
        m = len(p)
        v += [(x, y, z) for x, y in p]
    L = len(loops)
    for i in range(L if fecha else L - 1):
        a, b = i * m, ((i + 1) % L) * m
        f += [(a + j, a + (j + 1) % m, b + (j + 1) % m, b + j) for j in range(m)]
    if tampa0 and not fecha:
        f.append(tuple(reversed(range(m))))
    if tampa1 and not fecha:
        f.append(tuple(range((L - 1) * m, L * m)))
    return obj(nome, v, f, mat, liso)


def capsula(w, h, n=6):
    """Contorno de fenda vertical (ou horizontal se w > h)."""
    p, r = [], min(w, h) / 2
    if h >= w:
        for s, a0 in ((1, 0), (-1, 180)):
            p += [(r * math.cos(math.radians(a0 + 180 * i / n)),
                   s * (h / 2 - r) + r * math.sin(math.radians(a0 + 180 * i / n))) for i in range(n + 1)]
    else:
        for s, a0 in ((1, -90), (-1, 90)):
            p += [(s * (w / 2 - r) + r * math.cos(math.radians(a0 + 180 * i / n)),
                   r * math.sin(math.radians(a0 + 180 * i / n))) for i in range(n + 1)]
    return p


# ---------------------------------------------------------------- materiais
def mat(nome, cor, rough=0.4, sombra_clara=False, **kw):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = rough
    for k, v in kw.items():
        b.inputs[k.replace("_", " ")].default_value = v
    if sombra_clara:  # plástico claro e água não fazem sombra preta
        lp, tr, mx = (nt.nodes.new(x) for x in ("ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
        tr.inputs[0].default_value = (*[c ** 0.5 * 0.9 for c in cor], 1)
        out = nt.nodes["Material Output"]
        nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
        nt.links.new(b.outputs[0], mx.inputs[1])
        nt.links.new(tr.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
    return m


def materiais():
    M = {}
    M["claro"] = mat("claro", (0.93, 0.975, 1.0), 0.035, True, Transmission_Weight=1.0, IOR=1.4)
    M["tampa"] = mat("tampa", (0.95, 0.98, 1.0), 0.16, True, Transmission_Weight=1.0, IOR=1.35)
    M["branco"] = mat("branco", (0.9, 0.91, 0.92), 0.32, Subsurface_Weight=0.12, Subsurface_Scale=0.05)
    M["veda"] = mat("veda", (0.06, 0.24, 0.85), 0.3, Transmission_Weight=0.25)
    M["agua"] = mat("agua", (0.80, 0.95, 1.0), 0.0, True, Transmission_Weight=1.0, IOR=1.33)
    M["tomate"] = mat("tomate", (0.72, 0.012, 0.008), 0.16, Coat_Weight=0.6, Coat_Roughness=0.06,
                      Subsurface_Weight=0.15, Subsurface_Scale=0.06)
    M["amarelo"] = mat("amarelo", (0.95, 0.30, 0.002), 0.18, Coat_Weight=0.6, Coat_Roughness=0.06,
                       Subsurface_Weight=0.2, Subsurface_Scale=0.06)
    M["cabo"] = mat("cabo", (0.07, 0.22, 0.02), 0.5)
    # folha: nervura clara no meio, verde fundo nas pontas, deixa passar luz
    m = mat("folha", (0.05, 0.25, 0.02), 0.33, Transmission_Weight=0.0, Coat_Weight=0.25, Coat_Roughness=0.2)
    nt = m.node_tree
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "cor"
    b = nt.nodes["Principled BSDF"]
    nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
    tl, mx = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(at.outputs["Color"], tl.inputs[0])
    mx.inputs[0].default_value = 0.3
    nt.links.new(b.outputs[0], mx.inputs[1])
    nt.links.new(tl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
    M["folha"] = m
    return M


# ---------------------------------------------------------------- produto
def pote(M, tam, nome):
    """Caixa clara + cesto branco furado + tampa com vedação azul e 4 travas (medido nas fotos)."""
    W, D, H = tam
    t, r = 0.032, 0.26 * D / 1.75 + 0.04

    def l(k, z, x=0.0):
        return (W * k - x, D * k - x, max(0.05, r - x / 2), z)
    caixa = loft(nome + "_caixa", [
        l(.89, 0, .10), l(.89, .015, .035), l(.89, .05), l(.955, H * .84), l(.97, H * .86), l(.97, H * .885),
        l(.96, H * .90), l(.98, H * .92), l(.98, H * .945), l(1.0, H * .96), l(1.0, H - .01), l(1.0, H, .02),
        l(1.0, H, 2 * t - .01), l(1.0, H - .02, 2 * t), l(.955, H * .83, 2 * t), l(.89, .08, 2 * t),
        l(.89, .035, 2 * t + .1)], M["claro"])
    # cesto
    w0, w1, zb, zt, tc = .845, .915, .075, H * .955, .036
    cesto = loft(nome + "_cesto", [
        l(w0, zb, .09), l(w0, zb + .015, .03), l(w0, zb + .05), l(w1, zt - .05), l(w1 + .012, zt - .04),
        l(w1 + .012, zt - .008), l(w1 + .012, zt, .016), l(w1 + .012, zt, 2 * tc), l(w1, zt - .06, 2 * tc),
        l(w0, zb + .07, 2 * tc), l(w0, zb + .035, 2 * tc + .08)], M["branco"])
    V, F = [], []

    def furo(cont, eixo, u, z, lado, larg):
        k = w0 + (w1 - w0) * (z - zb) / (zt - zb)
        c = (D if eixo == "y" else W) * k / 2 * lado
        n, b = len(cont), len(V)
        for s in (-.13, .13):
            for a, h in cont:
                V.append((u + a, c + s, z + h) if eixo == "y" else (c + s, u + a, z + h))
        q = [tuple(range(b, b + n)), tuple(reversed(range(b + n, b + 2 * n)))]
        q += [(b + j, b + n + j, b + n + (j + 1) % n, b + (j + 1) % n) for j in range(n)]
        F.extend(q)
    fenda = capsula(.052, .118)
    for eixo, comp in (("y", W), ("x", D)):
        lim, passo = comp * w0 / 2 - r * .75, .128
        zs, z, linha = zb + .15, 0, 0
        while zs + linha * .098 < H * .70:
            z = zs + linha * .098
            n = int(lim / passo) + 1
            for i in range(-n, n + 1):
                u = (i + (.5 if linha % 2 else 0)) * passo
                if abs(u) < lim:
                    for lado in (-1, 1):
                        furo(fenda, eixo, u, z, lado, 0)
            linha += 1
    for lado in (-1, 1):
        furo(capsula(D * .40, .10), "x", 0, H * .835, lado, 0)
    cort = obj("corte", V, F, None, 0)
    bpy.context.view_layer.objects.active = cort
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(cort.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(cort.data)
    bm.free()
    bm = bmesh.new()
    bm.from_mesh(cesto.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(cesto.data)
    bm.free()
    md = cesto.modifiers.new("furos", "BOOLEAN")
    md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", cort
    dg = bpy.context.evaluated_depsgraph_get()
    novo = bpy.data.meshes.new_from_object(cesto.evaluated_get(dg))
    cesto.modifiers.clear()
    cesto.data = novo
    novo.shade_smooth()
    novo.set_sharp_from_angle(angle=math.radians(35))
    bpy.data.objects.remove(cort)
    # tampa (origem = altura da borda do pote)
    raiz = bpy.data.objects.new(nome + "_tampa", None)
    bpy.context.collection.objects.link(raiz)
    pe = [loft(nome + "_tp", [
        l(.93, -.06, .06), l(.94, -.02), l(1.03, -.02), l(1.035, .01), l(1.035, .045), l(1.03, .055, .02),
        l(.93, .055), l(.90, .035), l(.72, .040), l(.70, .055), l(.70, .055, .1),
        l(.70, .025, .1), l(.90, .005), l(.91, -.03), l(.91, -.06, .06)], M["tampa"]),
        loft(nome + "_vd", [l(1.0, .050), l(1.0, .078, .01), l(.985, .086), l(.955, .086), l(.94, .078),
                            l(.94, .050)], M["veda"], fecha=True)]
    travas = []
    for ang, dist, comp in ((0, W, D), (90, D, W), (180, W, D), (270, D, W)):
        c = comp * .40
        e = loft(nome + "_tv", [(.022, c - .02, .008, -.21), (.036, c, .012, -.195), (.036, c, .012, -.02),
                                (.05, c, .015, 0), (.036, c, .012, .02)], M["claro"])
        a = math.radians(ang)
        e.location = (math.cos(a) * dist * 1.035 / 2 + math.cos(a) * .022,
                      math.sin(a) * dist * 1.035 / 2 + math.sin(a) * .022, .02)
        e["ang"] = a
        travas.append(e)
    for o in pe + travas:
        o.parent = raiz
    return dict(caixa=caixa, cesto=cesto, tampa=raiz, travas=travas, partes=pe, tam=tam)


def abre_travas(p, k):
    """k=0 fechada, k=1 aberta pra fora."""
    for e in p["travas"]:
        e.rotation_euler = Euler((0, -math.radians(112) * k, e["ang"]), "XYZ")


def mostra(p, vis):
    for o in [p["caixa"], p["cesto"], *p["partes"], *p["travas"]]:
        o.hide_render = not vis


# ---------------------------------------------------------------- comida
def malha_tomate(nome, m, cabo):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=1)
    o = bpy.context.object
    for v in o.data.vertices:
        x, y, z = v.co
        q = math.hypot(x, y)
        z2 = z * .93 - (.22 * math.exp(-(q / .24) ** 2) if z > 0 else -.05 * math.exp(-(q / .2) ** 2))
        k = 1 + .018 * math.cos(5 * math.atan2(y, x))
        v.co = (x * k, y * k, z2)
    o.data.shade_smooth()
    o.data.materials.append(m)
    # cabinho em estrela
    V, F = [], []
    for i in range(5):
        a = math.tau * i / 5 + .2
        b = len(V)
        for s in range(6):
            u = s / 5
            larg = .09 * (1 - u) ** .8 + .004
            rr_, zz = .04 + .5 * u, .73 + .10 * math.sin(u * 3.0) + .06 * u
            for l_ in (-1, 1):
                V.append((rr_ * math.cos(a) - l_ * larg * math.sin(a), rr_ * math.sin(a) + l_ * larg * math.cos(a), zz))
        F += [(b + 2 * s, b + 2 * s + 1, b + 2 * s + 3, b + 2 * s + 2) for s in range(5)]
    c = obj(nome + "_c", V, F, cabo, 180)
    c.modifiers.new("s", "SOLIDIFY").thickness = .03
    dg = bpy.context.evaluated_depsgraph_get()
    cm = bpy.data.meshes.new_from_object(c.evaluated_get(dg))
    me = o.data
    bpy.data.objects.remove(o)
    bpy.data.objects.remove(c)
    return me, cm


def malha_folha(semente, m):
    rnd = random.Random(semente)
    nu, nv = 26, 13
    V, F, C = [], [], []
    curva, torce, onda = rnd.uniform(.5, 1.2), rnd.uniform(-.5, .5), rnd.uniform(0, 6)
    comp, larg = rnd.uniform(1.0, 1.25), rnd.uniform(.36, .46)
    for i in range(nu):
        u = i / (nu - 1)
        talo = u < .26
        wv = .035 + .015 * (1 - u) if talo else larg * math.sin(math.pi * ((u - .26) / .74) ** .62) ** .8 + .02
        for j in range(nv):
            s = 2 * j / (nv - 1) - 1
            x = (u - .5) * comp
            y = s * wv
            borda = abs(s) ** 2
            z = -curva * (u - .45) ** 2 * .55 + .16 * abs(s) * wv * 2 + (0 if talo else
                .045 * borda * math.sin(u * 24 + onda + s) + .014 * math.sin(abs(s) * 9 - u * 34))
            a = torce * (u - .5)
            V.append((x, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)))
            nerv = max(math.exp(-(s * wv / .016) ** 2), .55 * max(0, math.cos(abs(s) * 7 - u * 34)) ** 10 * (not talo))
            if talo:
                nerv = 1
            fundo = np.array((.018, .115, .010)) * rnd.uniform(.9, 1.1)
            clara = np.array((.30, .48, .12))
            c = fundo * (1 - nerv) + clara * nerv
            C.append((*c, 1))
    for i in range(nu - 1):
        for j in range(nv - 1):
            a = i * nv + j
            F.append((a, a + 1, a + nv + 1, a + nv))
    o = obj("folha", V, F, m, 180)
    at = o.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.array(C, dtype=np.float32).ravel())
    o.modifiers.new("sub", "SUBSURF").render_levels = 1
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    return me


def simula(tam, raios, nasce, dur, semente, g=26.0):
    """Bolas caindo no cesto (posição ao longo do tempo). Determinístico, pra todas as máquinas."""
    W, D, H = tam
    rng = np.random.default_rng(semente)
    n = len(raios)
    R = np.array(raios)
    lx, ly = W * .82 / 2, D * .82 / 2
    p = np.c_[rng.uniform(-.7, .7, n) * lx, rng.uniform(-.7, .7, n) * ly, 5.4 + rng.uniform(0, .5, n)]
    v = np.c_[rng.uniform(-.5, .5, (n, 2)), -rng.uniform(4, 6, n)]
    nasce = np.array(nasce)
    sub, dt = 8, 1 / (FPS * 8)
    saida = []
    for q in range(int(dur * FPS) + 1):
        for s in range(sub):
            t = q / FPS + s * dt
            at = t >= nasce
            ant = p.copy()
            v[at, 2] -= g * dt
            v[at] *= .9985
            p[at] += v[at] * dt
            for _ in range(5):
                d = p[:, None] - p[None]
                dist = np.linalg.norm(d, axis=2) + np.eye(n) * 9
                pen = (R[:, None] + R[None]) * .97 - dist
                pen[~at] = 0
                pen[:, ~at] = 0
                pen = np.clip(pen, 0, None)
                p += (d / dist[..., None] * (pen * .42)[..., None]).sum(1)
                dentro = p[:, 2] < 9
                p[dentro, 0] = np.clip(p[dentro, 0], -lx + R[dentro], lx - R[dentro])
                p[dentro, 1] = np.clip(p[dentro, 1], -ly + R[dentro], ly - R[dentro])
                p[:, 2] = np.maximum(p[:, 2], .12 + R)
            nv = (p - ant) / dt
            v[at] = v[at] * .1 + nv[at] * .9
            v[at] = np.clip(v[at], -9, 6)
            lento = np.linalg.norm(v, axis=1) < .5
            v[lento] *= .92
        saida.append(p.copy())
    return np.array(saida)


def acomoda(itens, fim, tam, monte):
    """Empurra (ou encolhe) cada folha e tomate até não atravessar parede, fundo nem tampa."""
    W, D, H = tam
    lx, ly = W * .845 / 2 - .055, D * .845 / 2 - .055
    teto = H * .93 if not monte else 99
    for it, p in zip(itens, fim):
        o = it["o"]
        n = len(o.data.vertices)
        co = np.empty(n * 3, dtype=np.float32)
        o.data.vertices.foreach_get("co", co)
        base = co.reshape(-1, 3) @ np.array(it["q"].to_matrix()).T
        esc, pos = o.scale[0], p.copy()
        for _ in range(14):
            for _ in range(4):
                v = base * esc + pos
                b = v[v[:, 2] < H * 1.0]
                if len(b):
                    for k, l in ((0, lx), (1, ly)):
                        a, c = max(0, b[:, k].max() - l), max(0, -l - b[:, k].min())
                        pos[k] += c - a if not (a and c) else (c - a) / 2
                pos[2] += max(0, .13 - v[:, 2].min()) - max(0, v[:, 2].max() - teto)
            v = base * esc + pos
            b = v[v[:, 2] < H]
            ruim = (len(b) and (abs(b[:, 0]).max() > lx + .012 or abs(b[:, 1]).max() > ly + .012)) or \
                v[:, 2].min() < .118 or v[:, 2].max() > teto + .01
            if not ruim:
                break
            esc *= .93
        o.scale = [float(esc)] * 3
        it["emp"] = Vector((pos - p).tolist())


class Comida:
    def __init__(s, M):
        s.tv, s.tc = malha_tomate("t", M["tomate"], M["cabo"])
        s.av, _ = malha_tomate("a", M["amarelo"], M["cabo"])
        s.folhas = [malha_folha(i, M["folha"]) for i in range(9)]

    def monta(s, tipos, raios, semente):
        rnd, r = random.Random(semente), []
        for tp, ra in zip(tipos, raios):
            if tp == "f":
                o = bpy.data.objects.new("f", rnd.choice(s.folhas))
                o.scale = [ra * 4.6] * 3
                q = Euler((rnd.uniform(-.75, .75), rnd.uniform(-1.0, .5), rnd.uniform(0, 6.3))).to_quaternion()
            else:
                o = bpy.data.objects.new("t", s.tv if tp == "t" else s.av)
                o.scale = [ra] * 3
                q = Euler((rnd.uniform(-1.1, 1.1), rnd.uniform(-1.1, 1.1), rnd.uniform(0, 6.3))).to_quaternion()
                if tp == "t" and rnd.random() < .75:
                    c = bpy.data.objects.new("c", s.tc)
                    bpy.context.collection.objects.link(c)
                    c.parent = o
            bpy.context.collection.objects.link(o)
            o.rotation_mode = "QUATERNION"
            r.append(dict(o=o, q=q, eixo=Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), .2)).normalized(),
                          giro=rnd.uniform(-2.2, 2.2)))
        return r


def recheio(tam, qual, semente):
    rnd = random.Random(semente)
    if qual in ("verde", "cheio"):
        tipos = (["f"] * 26 + ["t"] * 11 + ["f"] * 14 + ["t"] * 9) if qual == "verde" else (
            ["f"] * 34 + ["t"] * 16 + ["f"] * 22 + ["t"] * 13)
        raios = [rnd.uniform(.155, .185) if t == "f" else rnd.uniform(.15, .17) for t in tipos]
    else:
        n = 33 if qual == "a" else 21
        tipos = [qual] * n
        raios = [rnd.uniform(.148, .172) for _ in tipos]
    return tipos, raios


# ---------------------------------------------------------------- água
def agua_malha(M, tam):
    """Volume de água dentro do pote; a superfície é mexida por quadro."""
    W, D, H = tam
    n_an, per = 30, len(rr(1, 1, .2))
    o = bpy.data.objects.new("agua", bpy.data.meshes.new("agua"))
    bpy.context.collection.objects.link(o)
    o.data.materials.append(M["agua"])

    def forma(t, nivel, forca):
        r = .24
        V, F = [], []
        k = .89 + (.955 - .89) * nivel / (H * .84)
        topo = rr(W * k - .075, D * k - .075, r)
        for i in range(1, n_an + 1):
            f = i / n_an
            for x, y in topo:
                X, Y = x * f, y * f
                q = math.hypot(X, Y)
                z = forca * (.055 * math.sin(q * 11 - t * 13) * math.exp(-q * .7) +
                             .030 * math.sin(X * 7 + t * 9) * math.cos(Y * 8 - t * 7) +
                             .018 * math.sin(X * 15 - t * 12 + 1) * math.sin(Y * 13 + t * 10))
                V.append((X, Y, nivel + z))
        c = len(V)
        V.append((0, 0, nivel + forca * .055 * math.sin(-t * 13)))
        for i in range(n_an - 1):
            a, b = i * per, (i + 1) * per
            F += [(a + j, b + j, b + (j + 1) % per, a + (j + 1) % per) for j in range(per)]
        F += [(c, j, (j + 1) % per) for j in range(per)]
        base = len(V)
        for kz, z in ((.905, .12), (.89, .06)):
            V += [(x, y, z) for x, y in rr(W * kz - .075 - (.08 if z < .1 else 0), D * kz - .075 - (.08 if z < .1 else 0), r)]
        a = (n_an - 1) * per
        F += [(a + j, base + j, base + (j + 1) % per, a + (j + 1) % per) for j in range(per)]
        F += [(base + j, base + per + j, base + per + (j + 1) % per, base + (j + 1) % per) for j in range(per)]
        F.append(tuple(base + per + j for j in reversed(range(per))))
        me = o.data
        me.clear_geometry()
        me.from_pydata(V, [], F)
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(50))
        me.update()
    return o, forma


def gotas_obj(M, n):
    mb = bpy.data.metaballs.new("gotas")
    mb.resolution = mb.render_resolution = .026
    mb.threshold = .5
    mb.materials.append(M["agua"])
    o = bpy.data.objects.new("gotas", mb)
    bpy.context.collection.objects.link(o)
    for _ in range(n):
        mb.elements.new(type="ELLIPSOID")
    return o, mb


def poe_gotas(mb, lista):
    for i, e in enumerate(mb.elements):
        if i < len(lista):
            (x, y, z), r, *k = lista[i]
            e.co, e.radius = (x, y, z), max(.012, r)
            e.size_x = e.size_y = 1
            e.size_z = k[0] if k else 1
        else:
            e.co, e.radius = (0, 0, -30), .02


# ---------------------------------------------------------------- estúdio
def estudio():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.05, .20, .24, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = .55
    # fundo infinito
    V, F, N = [], [], 24
    perfil = [(-9, 0), (4.2, 0)] + [(4.2 + 3 * math.sin(a), 3 - 3 * math.cos(a)) for a in
                                    [math.pi / 2 * i / 14 for i in range(1, 15)]] + [(7.2, 14)]
    for y, z in perfil:
        V += [(-16, y, z), (16, y, z)]
    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(perfil) - 1)]
    m = mat("fundo", (.006, .125, .150), .48, Specular_IOR_Level=.07)
    obj("fundo", V, F, m, 180)

    def area(nome, pos, alvo, tx, ty, forca, cor=(1, 1, 1)):
        l = bpy.data.lights.new(nome, "AREA")
        l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", tx, ty, forca, cor
        o = bpy.data.objects.new(nome, l)
        o.location = pos
        o.rotation_euler = (Vector(alvo) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(o)
        return o
    area("chave", (-4.2, -3.6, 6.0), (0, 0, .8), 3.4, 3.4, 620, (1, .965, .92))
    area("lado", (5.2, -1.2, 2.8), (0, 0, .9), 1.2, 4.6, 330, (.86, .95, 1))
    area("contra", (-2.4, 4.0, 4.6), (0, 0, 1.0), 4.5, 1.2, 420, (.8, .95, 1))
    area("topo", (1.0, .8, 7.2), (0, 0, 0), 3.5, 3.5, 260)
    area("frente", (.8, -8.5, 2.6), (0, 0, .8), 5, 3, 210, (1, .98, .96))
    halo = area("halo", (0, 3.6, 2.4), (0, 9, 3.6), 3.5, 3.5, 330, (.40, .95, 1))
    halo.visible_camera = False


def camera():
    c = bpy.data.cameras.new("cam")
    o = bpy.data.objects.new("cam", c)
    bpy.context.collection.objects.link(o)
    c.lens, c.sensor_fit, c.sensor_height = 62, "VERTICAL", 36
    c.dof.use_dof, c.dof.aperture_fstop = True, .55
    bpy.context.scene.camera = o
    return o


def mira(cam, az, el, dist, alvo, lente=62, rolo=0.0):
    a, e = math.radians(az), math.radians(el)
    al = Vector(alvo)
    p = al + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    cam.location = p
    q = (al - p).to_track_quat("-Z", "Y")
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = q @ Quaternion((0, 0, 1), math.radians(rolo))
    cam.data.lens = lente
    cam.data.dof.focus_distance = dist - .75


# ---------------------------------------------------------------- filme
class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = materiais()
        estudio()
        s.cam = camera()
        s.G, s.Md, s.P = pote(s.M, GRANDE, "g"), pote(s.M, MEDIO, "m"), pote(s.M, PEQUENO, "p")
        s.com = Comida(s.M)
        s.rec = {}
        for nome, tam, qual, sem in (("g", GRANDE, "verde", 3), ("h", GRANDE, "cheio", 4), ("m", MEDIO, "a", 5), ("p", PEQUENO, "t", 7)):
            tipos, raios = recheio(tam, qual, sem)
            rnd = random.Random(sem)
            nasce = [1.05 * i / len(tipos) + rnd.uniform(0, .04) for i in range(len(tipos))]
            itens, traj = s.com.monta(tipos, raios, sem), simula(tam, raios, nasce, 3.0, sem)
            acomoda(itens, traj[-1], tam, nome == "h")
            s.rec[nome] = (itens, traj, nasce)
        s.agua, s.forma = agua_malha(s.M, GRANDE)
        s.gobj, s.mb = gotas_obj(s.M, 520)
        rnd = random.Random(11)
        s.jatos = [dict(x=rnd.uniform(-.92, .92), y=rnd.uniform(-.62, .62), f=rnd.random(), r=rnd.uniform(.07, .15),
                        v=rnd.uniform(.7, 1.15), g=rnd.random() ** 2) for _ in range(300)]
        for j in s.jatos:  # junta em fios, como na foto
            if rnd.random() < .72:
                k = rnd.choice(s.jatos[:9])
                j["x"], j["y"] = k["x"] + rnd.gauss(0, .035), k["y"] + rnd.gauss(0, .035)
        s.resp = [dict(a=rnd.uniform(0, math.tau), q=rnd.uniform(.25, .95), vz=rnd.uniform(2.4, 6.2),
                       vr=rnd.uniform(.4, 1.9), r=rnd.uniform(.035, .125) , t0=rnd.uniform(-.55, .35)) for _ in range(190)]

    # poses
    def poe_recheio(s, nome, base, t=None, some=False, incl=None):
        itens, traj, nasce = s.rec[nome]
        q_ = len(traj) - 1 if t is None else clamp(t * FPS, 0, len(traj) - 1)
        a = int(q_)
        b = min(a + 1, len(traj) - 1)
        P = traj[a] * (1 - (q_ - a)) + traj[b] * (q_ - a)
        for it, p, tn in zip(itens, P, nasce):
            o = it["o"]
            o.hide_render = bool(some or (t is not None and t < tn + .02))
            for c in o.children:
                c.hide_render = o.hide_render
            loc = Vector(p)
            q = it["q"]
            if t is not None:
                alt = max(0.0, p[2] - 1.5)
                q = Quaternion(it["eixo"], it["giro"] * alt) @ q
            loc += it["emp"] * clamp((2.3 - p[2]) / .8)
            if t is None:
                loc = Vector(p) + it["emp"]
            if incl:
                loc, q = incl @ loc, incl @ q
            o.location = loc + Vector(base)
            o.rotation_quaternion = q

    def poe(s, p, base, cesto=0.0, tampa=None, trava=0.0, incl=None, rot=0.0):
        b = Vector(base)
        for o in (p["caixa"], p["cesto"], p["tampa"]):
            o.rotation_mode = "QUATERNION"
        q0 = Quaternion((0, 0, 1), rot)
        p["caixa"].location, p["caixa"].rotation_quaternion = b, q0
        p["cesto"].location = b + Vector((0, 0, cesto))
        p["cesto"].rotation_quaternion = (incl or Quaternion()) @ q0
        vis = tampa is not None
        for o in p["partes"] + p["travas"]:
            o.hide_render = not vis
        if vis:
            p["tampa"].location = b + Vector((0, 0, p["tam"][2] + tampa))
            p["tampa"].rotation_quaternion = q0
            abre_travas(p, trava)

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        t0 = dict(CORTES)[nome]
        for p in (s.G, s.Md, s.P):
            mostra(p, False)
        for n in "ghmp":
            s.poe_recheio(n, (0, 0, 0), some=True)
        s.agua.hide_render = s.gobj.hide_render = True
        getattr(s, "tomada" + nome)(t - t0)

    def tomadaA(s, t):
        """O cesto explode pra fora da água."""
        z = .80 + .84 * sai(t / 1.7, 2.4)
        inc = Euler((math.radians(-4 + 5 * t), math.radians(5 - 5 * t), 0)).to_quaternion()
        mostra(s.G, True)
        s.poe(s.G, (0, 0, 0), cesto=z, incl=inc)
        s.poe_recheio("h", (0, 0, z), incl=inc)
        s.agua.hide_render = False
        s.forma(t + 1, .66, 1.25 * math.exp(-t * .55))
        L = []
        g = 9.0
        for j in s.jatos:
            # cada fio cai do fundo do cesto até a água, em ciclo; vai rareando
            cai = max(.08, z + .08 - .66)
            T = math.sqrt(2 * cai / g)
            ph = (j["f"] + t * j["v"] / T) % 1
            if j["g"] > 1.15 - t * .42:
                continue
            zz = z + .08 - .5 * g * (ph * T) ** 2
            L.append(((j["x"] * (1 - .06 * ph), j["y"], zz), j["r"] * (1 - .35 * ph) * .72, 1.4 + 2.6 * ph))
        for r in s.resp:
            tt = t - r["t0"]
            if tt < 0:
                continue
            zz = .66 + r["vz"] * tt - 4.5 * tt * tt
            q = r["q"] + r["vr"] * tt
            if zz > .02:
                L.append(((math.cos(r["a"]) * q * 1.05, math.sin(r["a"]) * q * .8, zz), r["r"]))
        s.gobj.hide_render = False
        poe_gotas(s.mb, L)
        k = suave(t / 2)
        mira(s.cam, -24 + 13 * k, 15 + 5 * k, 9.3 - .8 * k, (0, 0, 1.42 + .10 * k), 58, 2 - 2 * k)

    def tomadaB(s, t):
        """Os 3 potes caem na mesa; o grande abre no ar em camadas."""
        def cai(t1, alt=4.0):
            u = (t - t1) / .34
            if u < 1:
                return alt * (1 - clamp(u) ** 2)
            b = u - 1
            return .16 * abs(math.sin(b * 3.6)) * math.exp(-b * 2.6)
        abre = suave((t - 1.55) / .75)
        giro = math.radians(12 * abre + 12 * max(0, t - 1.6))
        px = [(0, .75), (-.80, -1.05), (.98, -1.15)]
        for (p, n), (x, y), t1 in zip(((s.G, "g"), (s.Md, "m"), (s.P, "p")), px, (-.22, .02, .24)):
            mostra(p, True)
            z = cai(t1)
            lado = 2.9 * suave((t - 1.38) / .75) * (0 if n == "g" else (-1 if n == "m" else 1))
            gira = 0 if n == "g" else math.radians(14 if n == "m" else -16)
            if n == "g":
                fl = .06 * math.sin(t * 3) * abre
                bz = z + .12 * abre
                s.poe(p, (x, y, bz), cesto=1.02 * abre + fl, tampa=1.98 * abre + fl * 1.6, trava=.85 * suave((t - 1.3) / .35),
                      rot=giro)
                s.poe_recheio(n, (x, y, bz + 1.02 * abre + fl), incl=Quaternion((0, 0, 1), giro))
            else:
                s.poe(p, (x + lado, y, z), tampa=0, rot=gira)
                s.poe_recheio(n, (x + lado, y, z), incl=Quaternion((0, 0, 1), gira))
        k, q = suave(t / 1.4), suave((t - 1.4) / 1.4)
        mira(s.cam, 24 - 20 * k - 20 * q, 30 - 4 * k - 12 * q, 12.2 - .7 * k - 1.0 * q, (0, -.2 + .9 * q, .55 + .95 * q), 58)

    def tomadaC(s, t):
        """Lava: verdura e água caem no cesto. Tampa: encaixa e trava. Guarda: empilha."""
        dc = 1.18  # cesto desce
        z = 1.25 * (1 - suave((t - dc) / .24)) + (.03 * math.sin(t * 5) if t < dc else 0)
        mostra(s.G, True)
        fecha = t - 1.40
        tampa = None if t < 1.02 else (3.0 * (1 - clamp((t - 1.02) / .38) ** 2) if fecha < 0 else .05 * math.exp(-fecha * 9) * abs(math.cos(fecha * 24)))
        trava = 1 - clamp((t - 1.52) / .14)
        amassa = 0
        s.poe(s.G, (0, 0, 0), cesto=z, tampa=tampa, trava=trava)
        s.poe_recheio("g", (0, 0, z), t=t + .74 + .9 * suave((t - .95) / .42))
        L = []
        if t < 1.02:  # chuveiro
            for i, j in enumerate(s.jatos):
                ph = (j["f"] + t * 1.5 * j["v"]) % 1
                alto = 3.6 - ph * 3.3
                if i % 3 and alto > z + .75 and t > .02:
                    L.append(((j["x"] * .8 + .02 * math.sin(i), j["y"] * .8, alto), j["r"] * .5, 3.2))
                elif not i % 3 and t > .12:
                    zz = z + .08 - (ph ** 2) * max(.05, z)
                    L.append(((j["x"], j["y"], zz), j["r"] * .55, 2.4))
        if L:
            s.gobj.hide_render = False
            poe_gotas(s.mb, L)
        # os outros dois caem em cima
        topo = GRANDE[2] + .086
        for p, n, t1, zf in ((s.Md, "m", 2.05, topo), (s.P, "p", 2.42, topo + MEDIO[2] + .086)):
            if t < t1:
                continue
            u = (t - t1) / .30
            h = 3.4 * (1 - clamp(u) ** 2) if u < 1 else .10 * abs(math.sin((u - 1) * 4.2)) * math.exp(-(u - 1) * 3)
            mostra(p, True)
            s.poe(p, (0, 0, zf + h), tampa=0)
            s.poe_recheio(n, (0, 0, zf + h))
        k, q = suave(t / 1.4), suave((t - 1.75) / 1.1)
        r = suave((t - 1.9) / 2.4)
        tremor = .035 * math.exp(-max(0, t - 1.40) * 12) * math.sin(t * 90) if t > 1.40 else 0
        mira(s.cam, 26 - 10 * k - 34 * r, 30 - 10 * k - 6 * q, 9.6 - .9 * k + 2.4 * q, (0, 0, 1.45 - .45 * k + .85 * q + tremor), 58)

    def tomadaD(s, t):
        """Final: pilha fechada atrás, abertos na frente com comida."""
        topo = GRANDE[2] + .086
        mostra(s.G, True)
        mostra(s.Md, True)
        mostra(s.P, True)
        # tomate e verdura chovem nos três; a cena assenta antes do "segue a página"
        c = t + .55
        s.poe(s.G, (0, .55, 0))
        s.poe_recheio("h", (0, .55, 0), t=c)
        for p, n, (x, y), a in ((s.Md, "m", (-.86, -1.25), 14), (s.P, "p", (.98, -1.32), -16)):
            s.poe(p, (x, y, 0), rot=math.radians(a))
            s.poe_recheio(n, (x, y, 0), t=c - (.12 if n == "m" else .28), incl=Quaternion((0, 0, 1), math.radians(a)))
        k = sai(t / 3.8, 1.35)
        mira(s.cam, -34 + 46 * k, 36 - 9 * k, 12.6 - .9 * k, (.06, -.35, .85 - .25 * k), 56)


# ---------------------------------------------------------------- render
def prepara(escala, spp, saida):
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, escala
    r.fps = FPS
    sc.cycles.device = "CPU"
    sc.cycles.samples = spp
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = .04
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces, sc.cycles.transmission_bounces = 14, 12
    sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces, sc.cycles.transparent_max_bounces = 3, 5, 12
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.cycles.sample_clamp_indirect = 6
    sc.cycles.seed = 7
    sc.view_settings.view_transform = "Khronos PBR Neutral"
    sc.view_settings.exposure = .1
    r.image_settings.file_format = "PNG"
    r.use_persistent_data = False
    r.use_motion_blur = True
    r.motion_blur_shutter = .45


def grava(objs, f):
    for o in objs:
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_quaternion" if o.rotation_mode == "QUATERNION" else "rotation_euler", frame=f)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--frames", default="0-0")
    a.add_argument("--saida", default="out")
    a.add_argument("--escala", type=int, default=100)
    a.add_argument("--spp", type=int, default=64)
    a = a.parse_args()
    fs = []
    for p in a.frames.split(","):
        i, _, j = p.partition("-")
        fs += range(int(i), int(j or i) + 1)
    Path(a.saida).mkdir(parents=True, exist_ok=True)
    filme = Filme()
    prepara(a.escala, a.spp, a.saida)
    sc = bpy.context.scene
    moveis = [o for o in bpy.data.objects if o.type in {"MESH", "EMPTY", "CAMERA"} and o.name != "fundo" and not o.name.startswith("agua")]
    limites = {math.ceil(t * FPS - 1e-6) for _, t in CORTES}  # primeiro quadro de cada cena
    for f in fs:
        if f >= TOTAL:
            continue
        destino = Path(a.saida) / f"{f:04d}.png"
        if destino.exists():
            continue
        for o in moveis:
            o.animation_data_clear()
        # posição antes e depois, pro borrão de movimento (sem atravessar corte)
        for d in (-1, 1, 0):
            g = f + d
            if (d == -1 and f in limites) or (d == 1 and g in limites) or g < 0:
                g = f
            filme.pose(g)
            grava(moveis, 100 + d)
        filme.pose(f)
        for ac in bpy.data.actions:
            for cv in [c for ly in ac.layers for st in ly.strips for cb in st.channelbags for c in cb.fcurves]:
                for kp in cv.keyframe_points:
                    kp.interpolation = "LINEAR"
        sc.frame_set(100)
        sc.render.filepath = str(destino.resolve())
        import time
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        for ac in list(bpy.data.actions):
            bpy.data.actions.remove(ac)
        print("quadro", f, round(time.time() - t0, 1), flush=True)


if __name__ == "__main__":
    main()
