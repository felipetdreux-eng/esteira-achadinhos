"""Garra grande de acrílico (tartaruga), medida na foto. Eixo comprido em x (2 unidades), pegador em trevo pra +z, dentes compridos pra -z, dobradiça na origem.
Tubos fundidos por voxel numa malha só (vira garra.npz): `python3 garrao.py` refaz. `Garrao.poe(loc, q, esc, abre)`: 0 fechada, 34 no batente."""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

AQUI = Path(__file__).resolve().parent
ND = 6
XD = np.array([(i - 2.5) * .305 + .0762 for i in range(ND)])      # dentes da metade A; os da B caem no meio


def catmull(p, n):
    p = np.array(p, float)
    p = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    r = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.arange(n) / n:
            r.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(r + [p[-2]])


def tubo(P, r, n=14, achata=1.0):
    """Tubo com raio por ponto; achata < 1 afina na direção que mais aponta pra y."""
    P = np.array(P, float)
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    V = []
    w = np.linspace(0, math.tau, n, endpoint=False)
    u = np.cross(t[0], (.02, .97, .2))
    for p, a, q in zip(P, t, r):
        u = u - a * (u @ a)
        u = u / np.linalg.norm(u)
        v = np.cross(a, u)
        V.append(p + q * (np.cos(w)[:, None] * u + achata * np.sin(w)[:, None] * v))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(P) - 1) for j in range(n)]
    F += [tuple(reversed(range(n))), tuple(range((len(P) - 1) * n, len(P) * n))]
    return np.concatenate(V), F


def junta(l):
    V, F, b = [], [], 0
    for v, f in l:
        V.append(np.asarray(v))
        F += [tuple(int(i) + b for i in q) for q in f]
        b += len(v)
    return np.concatenate(V), F


def metade():
    l = []
    # lombada: arco grosso que desce nas pontas
    x = np.linspace(XD[0], XD[-1], 40)
    zs = lambda q: -.06 - .26 * np.abs(q) ** 2.2
    ys = lambda q: .17 - .03 * np.abs(q) ** 2
    l.append(tubo(np.stack([x, ys(x), zs(x)], -1), .088, 16))
    # dedos: saem da lombada, abrem a barriga e se fecham na ponta
    for i, a in enumerate(XD):
        k = 1 + .05 * abs(a)
        z0 = float(zs(a))
        h = 1.0 + .03 * abs(a)
        p = [(a, .15, z0 + .01), (a * 1.01, .29, z0 - .07), (a * 1.03, .415, -.33 + .35 * z0), (a * 1.05, .435, -.55 + .15 * z0), (a * 1.065, .36, -.77), (a * 1.075, .20, -.93 * h), (a * 1.08, .02, -.995 * h), (a * 1.08, -.10, -.985 * h)]
        c = catmull(p, 7)
        s = np.linspace(0, 1, len(c))
        r = (.083 - .030 * s ** 1.5) * np.sqrt(np.clip(1 - (1 - np.clip((1 - s) / .07, 0, 1)) ** 2, .05, 1))
        l.append(tubo(c, r, 14))
    # pegador: laço em trevo + arco de dentro
    yp = lambda z: .17 + .62 * np.maximum(z, 0) ** 1.1
    la = np.array([(-.31, -.06), (-.40, .10), (-.46, .27), (-.41, .44), (-.26, .50), (-.13, .505), (0, .545), (.13, .505), (.26, .50), (.41, .44), (.46, .27), (.40, .10), (.31, -.06)])
    c = catmull(np.stack([la[:, 0], yp(la[:, 1]), la[:, 1]], -1), 6)
    l.append(tubo(c, .060, 14))
    lb = la * (.80, .84)
    c = catmull(np.stack([lb[:, 0], yp(lb[:, 1]), lb[:, 1]], -1), 6)
    l.append(tubo(c, .055, 14))
    lc = np.array([(-.19, -.05), (-.20, .12), (-.13, .26), (0, .31), (.13, .26), (.20, .12), (.19, -.05)])
    c = catmull(np.stack([lc[:, 0], yp(lc[:, 1]), lc[:, 1]], -1), 6)
    l.append(tubo(c, .042, 12))
    # alto do trevo cheio entre os laços
    x = np.linspace(-.30, .30, 12)
    for z in (.36, .41):
        l.append(tubo(np.stack([x, yp(z) + 0 * x, z + 0 * x], -1), .045, 10))
    return l


def orelhas(k):
    """Da lombada até o pino; uma metade encaixa por dentro da outra."""
    x0 = .36 if k == 0 else .27
    return [tubo(catmull([(s * x0, .17, -.05), (s * x0, .09, -.01), (s * x0, -.01, .0)], 4), .046, 12) for s in (-1, 1)]


def funde(l, vox=.0125):
    V, F = junta(l)
    me = bpy.data.meshes.new("t")
    me.from_pydata(V.tolist(), [], F)
    o = bpy.data.objects.new("t", me)
    bpy.context.collection.objects.link(o)
    m = o.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size = "VOXEL", vox
    m = o.modifiers.new("s", "SMOOTH")
    m.factor, m.iterations = .5, 16
    e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    v = np.empty(len(e.vertices) * 3, "f4")
    e.vertices.foreach_get("co", v)
    f = np.array([tuple(p.vertices) for p in e.polygons], "i4")
    bpy.data.objects.remove(o)
    return v.reshape(-1, 3), f


def mola():
    a = np.linspace(0, math.tau * 11, 260)
    c = np.stack([np.linspace(-.22, .22, 260), .060 * np.cos(a), .060 * np.sin(a)], -1)
    return junta([tubo(c, .0135, 8), tubo([(-.42, 0, 0), (-.41, 0, 0), (.41, 0, 0), (.42, 0, 0)], .024, 12)])


def _no(nt, t, **k):
    n = nt.nodes.new("ShaderNode" + t)
    for a, b in k.items():
        setattr(n, a, b)
    return n


def tartaruga(mat, nome, claro, escuro, passa, luz, corte=(.40, .62)):
    """Acrílico tartaruga: manchas escuras dentro de um âmbar que deixa luz passar."""
    m = mat(nome, claro, .045, True, Transmission_Weight=passa, IOR=1.42, Coat_Weight=1.0, Coat_Roughness=.02)
    nt, L = m.node_tree, m.node_tree.links.new
    b = nt.nodes["Principled BSDF"]
    co, no, r = _no(nt, "TexCoord"), _no(nt, "TexNoise"), _no(nt, "ValToRGB")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 2.1, 1.5, .9
    L(co.outputs["Object"], no.inputs["Vector"])
    L(no.outputs[0], r.inputs[0])
    e = r.color_ramp.elements
    e[0].position, e[1].position = corte
    e[0].color, e[1].color = (*escuro, 1), (*claro, 1)
    L(r.outputs[0], b.inputs["Base Color"])
    L(r.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = luz
    return m


def materiais(mat):
    return dict(caramelo=tartaruga(mat, "g_caramelo", (.70, .235, .016), (.060, .012, .004), .60, .13, (.42, .66)),
                vinho=tartaruga(mat, "g_vinho", (.34, .026, .012), (.050, .005, .004), .55, .10, (.38, .64)),
                preto=mat("g_preto", (.006, .006, .007), .07, Coat_Weight=1.0, Coat_Roughness=.02),
                mola=mat("g_mola", (.10, .085, .075), .22, Metallic=1.0))


def _obj(nome, me):
    o = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(o)
    o.rotation_mode = "QUATERNION"
    return o


def _malha(nome, V, F, m):
    me = bpy.data.meshes.new(nome)
    me.from_pydata(np.asarray(V).tolist(), [], [tuple(int(i) for i in f) for f in F])
    me.materials.append(m)
    me.shade_smooth()
    return me


class Garrao:
    def __init__(s, M, cor="caramelo"):
        d = np.load(AQUI / "garra.npz")
        s.r = bpy.data.objects.new("garrao", None)
        bpy.context.collection.objects.link(s.r)
        s.r.rotation_mode = "QUATERNION"
        s.m = []
        for k in range(2):
            o = _obj("g_met", _malha("g_met", d[f"v{k}"], d[f"f{k}"], M[cor]))
            o.parent = s.r
            s.m.append(o)
        o = _obj("g_mola", _malha("g_mola", *mola(), M["mola"]))
        o.parent = s.r
        s.p = [*s.m, o]

    def poe(s, loc, q=Quaternion(), esc=1.0, abre=0.0):
        s.r.location, s.r.rotation_quaternion = loc, q
        s.r.scale = esc if hasattr(esc, "__len__") else (esc,) * 3
        for k, e in enumerate(s.m):
            e.rotation_quaternion = Quaternion((0, 0, 1), math.pi * k) @ Quaternion((1, 0, 0), math.radians(abre))
        for o in s.p:
            o.hide_render = False

    def some(s):
        for o in s.p:
            o.hide_render = True


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    r = {}
    for k in range(2):
        r[f"v{k}"], r[f"f{k}"] = funde(metade() + orelhas(k))
        print(k, r[f"v{k}"].shape, r[f"f{k}"].shape)
    np.savez_compressed(AQUI / "garra.npz", **r)
