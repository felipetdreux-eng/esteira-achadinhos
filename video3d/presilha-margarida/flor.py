"""Mini presilha (piranha) de margarida, medida na foto. Dobradiça na origem, eixo em x, dentes pra -z, cada metade é uma flor de 5 pétalas virada pra +y ou -y.
2 unidades de largura = 2,5 cm. `poe(loc, q, esc, abre)`: 0 fechada, 32 no batente. A pétala de cima de cada flor é o pegador."""
import math

import bpy
import numpy as np
from mathutils import Quaternion

ZC = -.34                                   # centro da flor abaixo da dobradiça
CORES = dict(rosa=(1, .22, .52), laranja=(1, .20, .02), azul=(.16, .66, .95), amarelo=(1, .72, .03), lilas=(.58, .28, .98), vermelho=(.95, .05, .10), verde=(.42, .86, .30), pink=(.98, .06, .55), claro=(1, .62, .74))


def lado(x, z):
    """Quanto a flor sai pro lado: fecha embaixo, abre em cima. z medido do centro da flor."""
    b, c = np.clip(-z, 0, 2), np.clip(z, 0, 2)
    return .54 - .40 * np.clip(b / .95, 0, 1.2) ** 2.2 + .30 * c ** 1.5 - .16 * np.abs(x) ** 2.2


def petala(a, L=1.0, W=.37, nu=22, nv=13):
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing="ij")
    w = W * np.sin(math.pi * np.clip(u, 0, 1) ** .86 * .985 + .012) ** .72 * (1 - .10 * u)
    r = .05 + (L - .05) * u
    tx, tz = math.cos(a), math.sin(a)
    x, z = r * tx - v * w * tz, r * tz + v * w * tx
    # barquinho: beirada alta, vinco no meio; nasce funda no miolo
    h = .15 * np.abs(v) ** 1.7 * np.sin(math.pi * u ** .8) ** .6 + .10 * np.sin(math.pi * u * .92) - .16 * (1 - u) ** 4 - .035 * np.exp(-(v / .10) ** 2) * np.sin(math.pi * u)
    y = lado(x, z) + h
    return np.stack([x, y, z + ZC], -1)


def _malha(nome, l):
    V, F, b = [], [], 0
    for v, f in l:
        V.append(np.asarray(v, float))
        F += [tuple(int(i) + b for i in q) for q in f]
        b += len(v)
    me = bpy.data.meshes.new(nome)
    me.from_pydata(np.concatenate(V).tolist(), [], F)
    me.validate()
    me.shade_smooth()
    return me


def metade(GA, esp=.045):
    l = []
    for i in range(5):
        P = petala(math.radians(90 + 72 * i), 1.02 if i == 0 else .98, .33 if i == 0 else .37)
        nu, nv = P.shape[:2]
        n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        n *= np.sign(n[..., 1:2].mean())
        g = lambda i, j, k: k * nu * nv + i * nv + j
        F = []
        for a in range(nu - 1):
            for b in range(nv - 1):
                F.append((g(a, b, 0), g(a, b + 1, 0), g(a + 1, b + 1, 0), g(a + 1, b, 0)))
                F.append((g(a, b, 1), g(a + 1, b, 1), g(a + 1, b + 1, 1), g(a, b + 1, 1)))
        V = np.concatenate([(P + n * esp / 2).reshape(-1, 3), (P - n * esp / 2).reshape(-1, 3)])
        l.append((V, F))
        beira = np.concatenate([P[:, 0], P[::-1, -1]])
        beira = GA.catmull(beira[::2], 3)
        l.append(GA.tubo(beira, .040, 10))
    # pente por dentro: varetas que viram dentes
    for i in range(6):
        x = (i - 2.5) * .185 + .046
        z = np.linspace(.42, -.80, 12)
        y = lado(np.full(12, x), z) - .13
        p = [(x, a, b + ZC) for a, b in zip(y, z)] + [(x, .02, -.92 + ZC), (x, -.10, -.90 + ZC)]
        l.append(GA.tubo(GA.catmull(p, 3), .042, 9))
    for z in (.42, -.05, -.62):
        x = np.linspace(-.50, .50, 9)
        l.append(GA.tubo([(a, float(lado(np.array(a), np.array(z))) - .13, z + ZC) for a in x], .042, 9))
    for x in (-.30, .30):                    # orelhas da dobradiça
        l.append(GA.tubo([(x, float(lado(np.array(x), np.array(.42))) - .13, .42 + ZC), (x, .25, .06), (x, .0, .0)], .065, 10))
    return _malha("flor", l)


_c = {}


class Flor:
    def __init__(s, GA, vazio, mats, cor, mola):
        if "m" not in _c or _c.get("s") is not bpy.context.scene.as_pointer():
            _c["m"], _c["s"] = metade(GA), bpy.context.scene.as_pointer()
            a = np.linspace(0, math.tau * 6, 130)
            _c["mola"] = _malha("mola", [GA.tubo(np.stack([np.linspace(-.22, .22, 130), .075 * np.cos(a), .075 * np.sin(a)], -1), .020, 7),
                                         GA.tubo([(-.40, 0, 0), (-.39, 0, 0), (.39, 0, 0), (.40, 0, 0)], .045, 12)])
            _c["mola"].materials.append(mola)
        if cor not in _c or _c[cor].name not in bpy.data.meshes:
            _c[cor] = _c["m"].copy()
            _c[cor].materials.append(mats[cor])
        s.cor = cor
        s.r = vazio("florz")
        s.r.rotation_mode = "QUATERNION"
        s.m, s.p = [], []
        for k in range(2):
            o = bpy.data.objects.new("flor", _c[cor])
            bpy.context.collection.objects.link(o)
            o.rotation_mode = "QUATERNION"
            o.parent = s.r
            s.m.append(o)
        o = bpy.data.objects.new("mola", _c["mola"])
        bpy.context.collection.objects.link(o)
        o.parent = s.r
        s.p = [*s.m, o]

    def poe(s, loc, q, esc, abre=0.0, vis=True):
        s.r.location, s.r.rotation_quaternion = loc, q
        s.r.scale = esc if hasattr(esc, "__len__") else (esc,) * 3
        for k, e in enumerate(s.m):
            e.rotation_quaternion = Quaternion((0, 0, 1), math.pi * k) @ Quaternion((1, 0, 0), math.radians(abre))
        for o in s.p:
            o.hide_render = not vis

    def some(s):
        for o in s.p:
            o.hide_render = True


def plastico(nome, cor):
    """Acrílico colorido: deixa ver através tingido, beirada forte, brilho por cima. Sem refração (leve)."""
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    b = nt.nodes["Principled BSDF"]
    c = np.array(cor)
    b.inputs["Base Color"].default_value = (*(c * .80), 1)
    b.inputs["Roughness"].default_value = .06
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 1.0, .02
    b.inputs["Specular IOR Level"].default_value = .9
    b.inputs["Emission Color"].default_value = (*c, 1)
    b.inputs["Emission Strength"].default_value = .10
    tr, mx, lw, rp = N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader"), N("ShaderNodeLayerWeight"), N("ShaderNodeMapRange")
    tr.inputs[0].default_value = (*(1 - (1 - c) * .42), 1)
    lw.inputs["Blend"].default_value = .45
    rp.inputs["To Min"].default_value, rp.inputs["To Max"].default_value = .22, .88
    L(lw.outputs["Facing"], rp.inputs["Value"])
    L(rp.outputs[0], mx.inputs[0])
    L(tr.outputs[0], mx.inputs[1])
    L(b.outputs[0], mx.inputs[2])
    lp, t2, m2 = N("ShaderNodeLightPath"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader")
    t2.inputs[0].default_value = (*(1 - (1 - c) * .5) * .92, 1)
    L(lp.outputs["Is Shadow Ray"], m2.inputs[0])
    L(mx.outputs[0], m2.inputs[1])
    L(t2.outputs[0], m2.inputs[2])
    L(m2.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m


def vidro(mat, nome, cor):
    c = np.array(cor)
    return mat(nome, tuple(1 - (1 - c) * .62), .03, True, Transmission_Weight=1.0, IOR=1.42, Coat_Weight=.6, Coat_Roughness=.02)
