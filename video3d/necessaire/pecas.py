"""Peças da necessaire transparente (formato absurdo): Necessaire (abre e fecha o zíper), Tote (bolsa que engole, incha e regurgita),
Buraco (disco de luz girando na boca), Funil (qualquer malha espremida pra dentro da boca), sofá, lua e maquiagem."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector, noise

_e = importlib.util.spec_from_file_location("alho3d", Path(__file__).resolve().parents[1] / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K = H.B, H.K
clamp, suave, sai, mat, obj, vazio, poe_malha, mola = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha, B.mola
c_ = lambda r, z: (2 * r, 2 * r, r, z)


def grade(nl, nc, fecha=True):
    """Faces de uma grade nl x nc (fecha = dá a volta nas colunas)."""
    i, j = np.meshgrid(np.arange(nl - 1), np.arange(nc if fecha else nc - 1), indexing="ij")
    k = (j + 1) % nc
    return np.stack([i * nc + j, i * nc + k, (i + 1) * nc + k, (i + 1) * nc + j], -1).reshape(-1, 4)


class Viva:
    """Malha fixa em faces cujos vértices mudam a cada quadro."""

    def __init__(s, nome, n, F, m, pai=None, liso=True, cor=False):
        me = bpy.data.meshes.new("agua_" + nome)
        me.from_pydata([(0, 0, 0)] * n, [], [tuple(map(int, f)) for f in F])
        me.materials.append(m)
        if liso:
            me.shade_smooth()
        s.o = bpy.data.objects.new("agua_" + nome, me)
        bpy.context.collection.objects.link(s.o)
        s.o.parent = pai
        if cor:
            me.color_attributes.new("cor", "FLOAT_COLOR", "POINT")

    def poe(s, V, C=None):
        me = s.o.data
        me.vertices.foreach_set("co", np.asarray(V, "f4").ravel())
        if C is not None:
            me.color_attributes["cor"].data.foreach_set("color", np.asarray(C, "f4").ravel())
        me.update()


# ---------------------------------------------------------------- materiais
def materiais():
    M = {}
    M["creme"] = mat("creme", (.70, .545, .42), .42, Coat_Weight=.25, Coat_Roughness=.3)
    M["fitaz"] = mat("fitaz", (.50, .36, .26), .7)
    M["ouro"] = mat("ouro", (.80, .50, .20), .24, Metallic=.9)
    M["preto"] = mat("preto", (.012, .011, .013), .22, Coat_Weight=.8, Coat_Roughness=.06)
    M["rubro"] = mat("rubro", (.60, .006, .030), .26, Coat_Weight=.6, Coat_Roughness=.12)
    M["branco"] = mat("branco", (.86, .85, .83), .32, Coat_Weight=.4)
    M["verde"] = mat("verdev", (.012, .075, .030), .06, Coat_Weight=1.0, Coat_Roughness=.03)
    M["cobre"] = mat("cobre", (.72, .33, .20), .22, Metallic=.9)
    M["po"] = mat("po", (.78, .50, .36), .34, Coat_Weight=.6)
    M["couro"] = mat("couro", (.105, .036, .014), .42, Coat_Weight=.35, Coat_Roughness=.25)
    M["forro"] = mat("forro", (.010, .006, .012), .9)
    M["veludo"] = mat("veludo", (.62, .055, .15), .75, Sheen_Weight=.7, Sheen_Roughness=.4)
    M["pe"] = mat("pesofa", (.35, .17, .07), .4)
    # janela: some quase toda, sobra o reflexo
    m = bpy.data.materials.new("janela")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    tr, gl, mx, fr, no, bu, ad = (nt.nodes.new(x) for x in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeMixShader", "ShaderNodeFresnel", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeMath"))
    tr.inputs[0].default_value = (.965, .97, .975, 1)
    gl.inputs["Roughness"].default_value = .04
    fr.inputs["IOR"].default_value = 1.35
    no.inputs["Scale"].default_value = 1.6
    co = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(co.outputs["Object"], no.inputs["Vector"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .35, .10
    nt.links.new(no.outputs[0], bu.inputs["Height"])
    nt.links.new(bu.outputs[0], gl.inputs["Normal"])
    nt.links.new(bu.outputs[0], fr.inputs["Normal"])
    ad.operation, ad.inputs[1].default_value = "ADD", .06
    nt.links.new(fr.outputs[0], ad.inputs[0])
    nt.links.new(ad.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
    M["janela"] = m
    # palha trançada: xadrez a 45 graus, cada quadradinho com fios num sentido
    m = mat("trama", (.46, .235, .085), .62, Sheen_Weight=.15)
    nt, L = m.node_tree, m.node_tree.links.new
    p = nt.nodes["Principled BSDF"]
    uv, mp, ch, mi, bu, co = (nt.nodes.new(x) for x in ("ShaderNodeUVMap", "ShaderNodeMapping", "ShaderNodeTexChecker", "ShaderNodeMix", "ShaderNodeBump", "ShaderNodeMix"))
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(45))
    L(uv.outputs[0], mp.inputs[0])
    ch.inputs["Scale"].default_value = 7.0
    L(mp.outputs[0], ch.inputs["Vector"])
    w = []
    for d in "XY":
        x = nt.nodes.new("ShaderNodeTexWave")
        x.bands_direction = d
        x.inputs["Scale"].default_value = 7.0 * 3 * math.pi / 20 / 1.5
        L(mp.outputs[0], x.inputs["Vector"])
        w.append(x)
    L(ch.outputs["Fac"], mi.inputs[0])
    L(w[0].outputs["Fac"], mi.inputs[2])
    L(w[1].outputs["Fac"], mi.inputs[3])
    L(mi.outputs[0], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .55, .03
    L(bu.outputs[0], p.inputs["Normal"])
    co.data_type = "RGBA"
    co.inputs[6].default_value, co.inputs[7].default_value = (.27, .115, .036, 1), (.50, .26, .10, 1)
    ad = nt.nodes.new("ShaderNodeMath")
    ad.operation = "MULTIPLY_ADD"
    ad.inputs[1].default_value, ad.inputs[2].default_value = .65, .0
    L(mi.outputs[0], ad.inputs[0])
    a2 = nt.nodes.new("ShaderNodeMath")
    a2.operation = "MULTIPLY_ADD"
    a2.inputs[1].default_value = .30
    L(ch.outputs["Fac"], a2.inputs[0])
    L(ad.outputs[0], a2.inputs[2])
    L(a2.outputs[0], co.inputs[0])
    L(co.outputs[2], p.inputs["Base Color"])
    p.inputs["Emission Color"].default_value = (1, .52, .16, 1)
    p.inputs["Emission Strength"].default_value = 0
    M["trama"] = m
    # lua
    m = mat("lua", (.7, .68, .6), .9)
    nt = m.node_tree
    a, p = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes["Principled BSDF"]
    a.layer_name = "cor"
    nt.links.new(a.outputs[0], p.inputs["Base Color"])
    nt.links.new(a.outputs[0], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = .28
    M["lua"] = m
    # luz do buraco: cor e transparência por vértice
    m = bpy.data.materials.new("disco")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    a, em, tr, mx = (nt.nodes.new(x) for x in ("ShaderNodeAttribute", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    a.attribute_name = "cor"
    em.inputs[1].default_value = 1.35
    nt.links.new(a.outputs["Color"], em.inputs[0])
    nt.links.new(a.outputs["Alpha"], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
    M["disco"] = m
    return M


# ---------------------------------------------------------------- maquiagem
class Item:
    def __init__(s, nome):
        s.r = vazio(nome)

    def fecha(s):
        s.pecas = [o for o in s.r.children_recursive if o.type == "MESH"]
        return s


def batom(M):
    it = Item("batom")
    H.loft("base", [c_(.115, 0), c_(.13, .012), c_(.13, .36), c_(.122, .372)], M["preto"], it.r, liso=30)
    H.loft("anel", [c_(.126, .355), c_(.130, .362), c_(.130, .405), c_(.112, .412)], M["ouro"], it.r, liso=30)
    H.loft("miolo", [c_(.105, .40), c_(.105, .56), c_(.098, .568)], M["ouro"], it.r, liso=30)
    o = H.loft("bala", [c_(.088, .55), c_(.088, .70), c_(.087, .78), c_(.080, .835), c_(.062, .868), c_(.034, .884), c_(.008, .888)], M["rubro"], it.r, liso=60)
    for v in o.data.vertices:
        if v.co.z > .60:
            v.co.z += v.co.x * 1.25 * clamp((v.co.z - .60) / .22)
    return it.fecha()


def creme(M):
    it = Item("creme")
    H.loft("tampa", [c_(.17, 0), c_(.185, .015), c_(.185, .20), c_(.175, .215)], M["preto"], it.r, liso=30)
    H.loft("bisnaga", [c_(.165, .21), (.42, .40, .20, .235), (.44, .38, .19, .45), (.47, .30, .15, .75), (.49, .16, .08, 1.02), (.50, .05, .024, 1.14), (.50, .04, .019, 1.24)], M["branco"], it.r, liso=50)
    o = H.loft("faixa", [(.446, .374, .186, .47), (.452, .374, .186, .475), (.462, .345, .171, .575), (.456, .34, .17, .58)], M["po"], it.r, liso=50)
    o.scale = (1.012, 1.02, 1)
    return it.fecha()


def frasco(M):
    it = Item("frasco")
    H.loft("vidro", [c_(.17, 0), c_(.205, .02), c_(.21, .06), c_(.21, .50), c_(.195, .57), c_(.13, .63), c_(.10, .65)], M["verde"], it.r, liso=60)
    H.loft("rotulo", [c_(.2115, .17), c_(.213, .172), c_(.213, .42), c_(.2115, .422)], M["branco"], it.r, liso=30)
    H.loft("gola", [c_(.112, .62), c_(.118, .628), c_(.118, .79), c_(.108, .80)], M["cobre"], it.r, liso=30)
    H.loft("pera", [c_(.07, .79), c_(.075, .82), c_(.082, .92), c_(.078, 1.00), c_(.055, 1.05), c_(.012, 1.068)], M["preto"], it.r, liso=60)
    return it.fecha()


def compacto(M):
    it = Item("compacto")

    def placa(nome, w, y0, y1, m, r=.16, ch=.02):
        V, n = [], 0
        for q, y in ((ch, y0), (0, y0 + ch), (0, y1 - ch), (ch, y1)):
            p = B.rr(w - 2 * q, w - 2 * q, r - q, 10)
            n = len(p)
            V += [(x, y, z + .34) for x, z in p]
        F = [tuple(f) for f in grade(4, n)] + [tuple(range(n)), tuple(reversed(range(3 * n, 4 * n)))]
        obj(nome, V, F, m, 40).parent = it.r
    placa("aro", .68, -.085, .085, M["ouro"])
    placa("tampaf", .625, -.108, .0, M["po"], .14)
    placa("tampat", .625, .0, .108, M["preto"], .14)
    return it.fecha()


# ---------------------------------------------------------------- necessaire
class Necessaire:
    """Base em z=0, frente pra -y. `poe(aberto, corre)`: aberto 0..1 = quanto a boca abre; corre 0..1 = onde está o cursor (1 = fechado)."""
    W, A, D, R = 2.5, 1.62, .82, .40
    ZIP = .285
    N = 260

    def __init__(s, M):
        s.r = vazio("nec")
        W, A, D, R, N = s.W, s.A, s.D, s.R, s.N
        p = np.array(B.rr(W, A, R, 24))
        p = np.r_[p, p[:1]]
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        # volta inteira começando no meio da base, subindo pela direita
        base = d[-1] * 0
        q = np.linspace(0, d[-1], 4001)
        P = np.c_[np.interp(q, d, p[:, 0]), np.interp(q, d, p[:, 1])]
        k0 = np.argmin(np.abs(P[:, 0]) + 9 * (P[:, 1] > 0))
        P = np.roll(P[:-1], -k0, axis=0)
        u = np.linspace(0, 4000, N, endpoint=False).astype(int)
        s.P = P[u]
        t = np.roll(P, -8, axis=0) - np.roll(P, 8, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        s.T, s.f = t[u], u / 4000
        s.Nn = np.c_[s.T[:, 1], -s.T[:, 0]]
        s.nv = 9
        s.meias = [Viva("lat", N * s.nv, grade(s.nv, N), M["creme"], s.r) for _ in (0, 1)]
        for v in s.meias:
            v.o.modifiers.new("s", "SOLIDIFY").thickness = .022
        s.fitas = [Viva("fitaz", N * 2, [f for f in grade(2, N) if abs(s.f[f[0]] - .5) < s.ZIP], M["fitaz"], s.r) for _ in (0, 1)]
        for v in s.fitas:
            v.o.modifiers.new("s", "SOLIDIFY").thickness = .012
        s.fd = np.linspace(.5 - s.ZIP, .5 + s.ZIP, 96)
        cubo = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        s.dentes = Viva("dentes", 96 * 2 * 8, [tuple(b * 8 + q for q in f) for b in range(192) for f in cubo], M["ouro"], s.r, False)
        fixos = []
        for l in (-1, 1):
            for nome, perfil in (("viva1", [(.005 + .036 * math.cos(a), l * (D / 2 + .012) + .036 * math.sin(a)) for a in np.linspace(0, math.tau, 12, endpoint=False)]),
                                 ("debrum", [(.078 + .058 * math.cos(a), l * (D / 2 + .004) + .026 * math.sin(a)) for a in np.linspace(0, math.tau, 14, endpoint=False)])):
                V, n = [], 0
                for q_, y in perfil:
                    c = B.rr(W - 2 * q_, A - 2 * q_, R - q_, 16)
                    n = len(c)
                    V += [(x, y, z + A / 2) for x, z in c]
                m_ = len(perfil)
                F = [(i * n + j, i * n + (j + 1) % n, ((i + 1) % m_) * n + (j + 1) % n, ((i + 1) % m_) * n + j) for i in range(m_) for j in range(n)]
                o = obj(nome, V, F, M["creme"], 180)
                o.parent = s.r
                fixos.append(o)
            V, n, an = [], 0, [1, .96, .9, .8, .66, .5, .32, .15]
            for q_ in an:
                e = .11 + (1 - q_) * (A / 2 - .11)
                c = B.rr(W - 2 * e, A - 2 * e, max(.02, R - e * .95), 16)
                n = len(c)
                V += [(x, l * (D / 2 + .004 + .045 * (1 - q_ ** 3)), z + A / 2) for x, z in c]
            o = obj("janela", V, [tuple(f) for f in grade(len(an), n)] + [tuple(range((len(an) - 1) * n, len(an) * n))], M["janela"], 180)
            o.parent, o.visible_shadow = s.r, False
            fixos.append(o)
        # cursor com pingente de tirinhas
        s.cur = vazio("cur", s.r)
        for o in (H.loft("cursor", [(.13, .10, .03, -.02), (.15, .12, .04, .0), (.15, .12, .04, .04), (.11, .08, .03, .06)], M["ouro"], s.cur, liso=40),
                  K.tubo("argola", [(.0, .055 * math.sin(a), .075 + .055 * math.cos(a)) for a in np.linspace(0, math.tau, 20)], .014, M["ouro"], s.cur)):
            fixos.append(o)
        s.pin = vazio("pin", s.r)
        for k, (x, y, a) in enumerate(((-.030, -.02, -.10), (.0, .02, .02), (.032, -.015, .12))):
            V, F = [], []
            for i in range(13):
                h = i / 12
                w = .020 + .030 * suave(h * 1.6)
                cx = x * (.4 + h) + a * h * h * .30
                V += [(cx - w, y - .008, -.05 - .56 * h), (cx + w, y - .008, -.05 - .56 * h), (cx + w, y + .008, -.05 - .56 * h), (cx - w, y + .008, -.05 - .56 * h)]
            F = [tuple(f) for f in grade(13, 4)] + [(3, 2, 1, 0), (48, 49, 50, 51)]
            o = obj("tira", V, F, M["creme"], 30)
            o.parent = s.pin
            fixos.append(o)
        o = H.loft("no", [c_(.035, -.15), c_(.048, -.13), c_(.048, -.09), c_(.035, -.07)], M["creme"], s.pin, liso=40)
        fixos.append(o)
        s.pecas = [*fixos, *[v.o for v in s.meias + s.fitas], s.dentes.o]
        s.poe(0, 1)

    def em(s, f):
        i = f * s.N
        a, b, k = int(i) % s.N, (int(i) + 1) % s.N, i - int(i)
        return s.P[a] * (1 - k) + s.P[b] * k, s.T[a] * (1 - k) + s.T[b] * k, s.Nn[a] * (1 - k) + s.Nn[b] * k

    def poe(s, aberto, corre, pend=0.0, pendy=0.0):
        fc = .5 - s.ZIP + 2 * s.ZIP * corre            # cursor anda da direita pra esquerda
        F1 = .5 + s.ZIP

        def vao(f):
            u = np.clip((f - fc) / max(1e-4, F1 - fc), 0, 1)
            return aberto * .30 * np.clip(np.sin(np.pi * u), 0, 1) ** .55 * clamp((F1 - fc) / .12)
        g = vao(s.f)
        for l, m, z in ((-1, s.meias[0], s.fitas[0]), (1, s.meias[1], s.fitas[1])):
            V = []
            zr = np.abs(s.f - .5) < s.ZIP
            fim = g + np.where(zr, .052, 0.0)
            for k in range(s.nv):
                h = k / (s.nv - 1)
                y = (s.D / 2) * (1 - h) + fim * h
                alt = .030 * (1 - (y / (s.D / 2)) ** 2) + g * .10 * h
                V.append(np.c_[s.P[:, 0] + s.Nn[:, 0] * alt, l * y, s.P[:, 1] + s.Nn[:, 1] * alt + s.A / 2])
            m.poe(np.concatenate(V))
            a, b = V[-1].copy(), V[-1].copy()
            a[:, 1] = l * (g + .070)
            b[:, 1] = l * (g + .008)
            for q in (a, b):
                q[:, 0] -= s.Nn[:, 0] * .010
                q[:, 2] -= s.Nn[:, 1] * .010
            z.poe(np.concatenate([a, b]))
        i = s.fd * s.N
        a, k = i.astype(int) % s.N, (i % 1)[:, None]
        b = (a + 1) % s.N
        P, T, Nn = (X[a] * (1 - k) + X[b] * k for X in (s.P, s.T, s.Nn))
        gd, V = vao(s.fd), []
        for l in (-1, 1):
            for st in (-1, 1):
                for sy in (-1, 1):
                    for sn in (-1, 1):
                        y = l * (gd + .012) + sy * .024
                        q = P + T * (st * .0075 + l * .004) + Nn * (.030 + gd[:, None] * .10 + sn * .014)
                        V.append(np.c_[q[:, 0], y, q[:, 1] + s.A / 2])
        V = np.array(V).reshape(2, 8, 96, 3).transpose(0, 2, 1, 3).reshape(-1, 3)
        s.dentes.poe(V)
        p, t, n = s.em(fc)
        s.cur.location = (p[0] + n[0] * .035, 0, p[1] + n[1] * .035 + s.A / 2)
        s.cur.rotation_quaternion = Quaternion((0, 1, 0), math.atan2(n[0], n[1]))
        s.pin.location = (p[0] + n[0] * .15, -.02, p[1] + n[1] * .15 + s.A / 2)
        s.pin.rotation_quaternion = Quaternion((0, 1, 0), pend) @ Quaternion((1, 0, 0), pendy)


# ---------------------------------------------------------------- bolsa
class Tote:
    """Bolsa de palha com alças de couro. Base no z=0, centro em `eixo` (x, y). Tudo por parâmetro, pra engolir e inchar."""
    NU, NV, ALT = 176, 44, 1.95

    def __init__(s, M, eixo=(0, 0)):
        s.eixo = eixo
        U, NV = s.NU, s.NV
        s.fora = Viva("tote", (U + 1) * NV, grade(NV, U + 1, False), M["trama"])
        uv = s.fora.o.data.uv_layers.new(name="UVMap")
        vi = np.empty(len(s.fora.o.data.loops), int)
        s.fora.o.data.loops.foreach_get("vertex_index", vi)
        uv.data.foreach_set("uv", np.c_[(vi % (U + 1)) / U * 5.9 / .99, (vi // (U + 1)) / (NV - 1) * s.ALT].astype("f4").ravel())
        s.den = Viva("forro", U * 16 + 1, [tuple(f) for f in grade(16, U)] + [(15 * U + j, 15 * U + (j + 1) % U, 16 * U) for j in range(U)], M["forro"])
        s.aro = Viva("aro", U * 10, [(i * U + j, i * U + (j + 1) % U, ((i + 1) % 10) * U + (j + 1) % U, ((i + 1) % 10) * U + j) for i in range(10) for j in range(U)], M["couro"])
        s.pe = Viva("petote", U * 5, grade(5, U), M["couro"])
        s.alc = [Viva("alca", 49 * 10, [*grade(49, 10), tuple(range(10)), tuple(range(480, 490))], M["couro"]) for _ in (0, 1)]
        s.chapa = [Viva("chapa", 4 * 26, [], M["couro"]) for _ in ()]
        s.pecas = [s.fora.o, s.den.o, s.aro.o, s.pe.o, *[a.o for a in s.alc]]

    def sup(s, th, v, fol=0.0):
        """Ponto da superfície: th = volta (0..2pi), v = altura (0..1)."""
        q = s.q
        c, n = np.cos(th), np.sin(th)
        e = .50 + .34 * v ** 2
        cx, cy = np.sign(c) * np.abs(c) ** e, np.sign(n) * np.abs(n) ** e
        bar = q["barriga"] * np.clip(np.sin(np.pi * np.clip(.13 + .80 * v, 0, 1)), 0, 1) ** 1.5
        gul = q["gole"] * np.exp(-((v - q["zg"]) / .13) ** 2)
        rim = 1 + (q["boca"] - 1) * np.clip((v - .55) / .45, 0, 1) ** 2
        a = (.98 + .16 * v) * (1 + .42 * bar + .22 * gul) * rim + fol
        b = (.44 + .10 * v + .20 * v ** 3) * (1 + 1.15 * bar + .55 * gul) * rim + fol
        # com a barriga cheia a seção fica redonda
        k = np.clip(bar, 0, 1) * .75
        cx, cy = cx * (1 - k) + c * 1.04 * k, cy * (1 - k) + n * 1.10 * k
        z = s.ALT * v * q["alt"] + q["onda"] * np.cos(2 * th) * v ** 4
        z = z - q["murcha"] * v ** 2 * (.22 + .20 * np.cos(3 * th + 1))
        x = a * cx + q["lx"] * v ** 1.5 + .014 * np.sin(5 * th + 6 * v)
        y = b * cy + q["ly"] * v ** 1.5
        return np.stack([x + s.eixo[0], y + s.eixo[1], z + q["pulo"]], -1)

    def poe(s, barriga=0, gole=0, zg=.5, boca=1.0, alt=1.0, onda=0, murcha=0, lx=0, ly=0, pulo=0, alca=(0.0, 0.0), bal=0.0):
        s.q = dict(barriga=barriga, gole=gole, zg=zg, boca=boca, alt=alt, onda=onda, murcha=murcha, lx=lx, ly=ly, pulo=pulo)
        U = s.NU
        # voltas igualmente espaçadas em comprimento
        t0 = np.linspace(0, math.tau, 1400)
        p = s.sup(t0, np.full_like(t0, .5))[:, :2]
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        th = np.interp(np.linspace(0, d[-1], U + 1), d, t0)
        v = np.linspace(0, 1, s.NV)
        T, VV = np.meshgrid(th, v)
        s.fora.poe(s.sup(T, VV).reshape(-1, 3))
        th = th[:-1]
        vi = np.linspace(1, .10, 16)
        T, VV = np.meshgrid(th, vi)
        D = s.sup(T, VV, -.035)
        D[..., 2] = np.maximum(D[..., 2], .05)
        s.den.poe(np.r_[D.reshape(-1, 3), D[-1].mean(0)[None]])
        topo, baixo = s.sup(th, np.ones_like(th), -.015), s.sup(th, np.full_like(th, .965), -.015)
        cen = (topo + baixo) / 2 + (0, 0, .015)
        n = cen - cen.mean(0)
        n[:, 2] = 0
        n /= np.linalg.norm(n, axis=1)[:, None]
        s.aro.poe(np.concatenate([cen + n * (.036 * math.cos(a)) + np.array((0, 0, .066 * math.sin(a))) for a in np.linspace(0, math.tau, 10, endpoint=False)]))
        s.pe.poe(np.concatenate([s.sup(th, np.full_like(th, x), f) + (0, 0, dz) for x, f, dz in ((.0, -.06, .0), (.0, .012, .012), (.03, .018, 0), (.085, .018, 0), (.09, .002, 0))]))
        for l, al, A in zip((-1, 1), alca, s.alc):
            u = np.linspace(0, 1, 49)
            x0 = .56 * boca
            x = -x0 + 2 * x0 * u
            h = 1.02 * (4 * u * (1 - u)) ** .55 * (1 + .0 * u)
            x = x * (1 + .10 * np.sin(np.pi * np.abs(2 * u - 1)))
            tg = -math.acos(clamp(x0 / 1.2)) if l < 0 else math.acos(clamp(x0 / 1.2))
            b0 = s.sup(np.array([tg]), np.array([.93]))[0]
            y = np.full(49, 0.0)
            dz, dy = -np.cos(al) * h, np.sin(al) * h
            z = b0[2] + dz
            # encosta por fora da barriga
            vz = np.clip((z - s.q["pulo"]) / (s.ALT * alt), 0, 1)
            fr = s.sup(np.full(49, l * math.pi / 2), vz)[:, 1] - s.eixo[1]
            y0 = np.abs(fr) + .055
            y = l * np.maximum(np.where(z < b0[2] + .02, y0, 0), abs(b0[1] - s.eixo[1]) + .03 + dy)
            C = np.c_[x + s.eixo[0] + lx * vz ** 1.5 + bal * h, y + s.eixo[1], z]
            # suaviza e varre a seção chata
            for _ in range(3):
                C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4
            tt = np.gradient(C, axis=0)
            tt /= np.linalg.norm(tt, axis=1)[:, None]
            nn = np.tile(np.array((0, math.cos(al), math.sin(al)) if True else 0.0) * (1, l, 1), (49, 1))
            nn -= tt * (nn * tt).sum(1)[:, None]
            nn /= np.linalg.norm(nn, axis=1)[:, None]
            bb = np.cross(tt, nn)
            A.poe(np.concatenate([[C[i] + bb[i] * .062 * math.cos(a) + nn[i] * .024 * math.sin(a) for a in np.linspace(0, math.tau, 10, endpoint=False)] for i in range(49)]))

    def boca_z(s):
        return s.ALT * s.q["alt"] + s.q["pulo"]


# ---------------------------------------------------------------- buraco negro
class Buraco:
    """Disco de luz que gira na boca + poeira brilhante caindo em espiral."""
    NA, NR, NP = 260, 30, 240

    def __init__(s, M):
        s.d = Viva("disco", s.NA * s.NR, grade(s.NR, s.NA), M["disco"], cor=True)
        s.p = Viva("faisca", s.NP * 12, [(12 * k + 2 * i, 12 * k + 2 * i + 1, 12 * k + 2 * i + 3, 12 * k + 2 * i + 2) for k in range(s.NP) for i in range(5)], M["disco"], cor=True)
        for o in (s.d.o, s.p.o):
            o.visible_shadow = False
        s.rn = np.random.default_rng(8).random((s.NP, 6))
        l = bpy.data.lights.new("buraco", "POINT")
        l.color, l.shadow_soft_size = (1, .42, .20), .5
        s.l = bpy.data.objects.new("buraco", l)
        bpy.context.collection.objects.link(s.l)
        s.pecas = [s.d.o, s.p.o]

    @staticmethod
    def cor(q):
        """q 0 (perto da boca) a 1 (fora): branco quente, laranja, rosa, violeta."""
        X = [0, .16, .42, .72, 1]
        return np.stack([np.interp(q, X, c) for c in ((1.0, 1.0, 1.0, .75, .30), (.88, .62, .22, .06, .04), (.60, .16, .06, .30, .55))], -1)

    def poe(s, t, centro, forca, cam, rx=1.02, ry=.66):
        s.d.o.hide_render = s.p.o.hide_render = forca <= .01
        s.l.data.energy = 170 * forca
        s.l.location = Vector(centro) + Vector((0, -.25, .45))
        if forca <= .01:
            return
        c = np.array(centro)
        q, a = np.meshgrid(np.linspace(0, 1, s.NR), np.linspace(0, math.tau, s.NA, endpoint=False), indexing="ij")
        larg = .25 + .95 * forca
        r = 1 + q * larg
        fa = a + 3.2 * np.log(r) * 1.6 + 7.5 * t / (1 + .5 * q)
        nu = .55 + .30 * np.sin(3 * fa) + .22 * np.sin(5 * fa + 9 * q) + .16 * np.sin(11 * fa - 14 * q)
        al = np.clip(nu, .05, 1) * (1 - q) ** 1.25 * np.clip(q / .05, 0, 1) * min(1, forca * 1.1)
        z = .05 * np.sin(2 * a + 5 * t) * q + .02 * np.sin(7 * a - 8 * t) * q
        V = np.stack([c[0] + rx * r * np.cos(a), c[1] + (ry * r + .10 * q) * np.sin(a), c[2] + z + .10 * q], -1)
        C = np.concatenate([s.cor(q) * (.7 + .8 * nu[..., None]), np.clip(al, 0, .96)[..., None]], -1)
        s.d.poe(V.reshape(-1, 3), C.reshape(-1, 4))
        # poeira
        R, vida = s.rn, .55 + .7 * s.rn[:, 0]
        ff = t / vida + R[:, 1]
        u = ff % 1
        k = np.floor(ff)
        a0 = math.tau * ((R[:, 2] + k * .37) % 1)

        def onde(u):
            rr = 1.0 + (1.6 + 1.0 * R[:, 3]) * (1 - u) ** 1.5 - .55 * np.clip((u - .8) / .2, 0, 1)
            an = a0 + 5.0 * u ** 1.7
            h = (.15 + 2.0 * R[:, 4] ** 3) * (1 - u) ** 1.6 - .35 * np.clip((u - .85) / .15, 0, 1)
            return np.stack([c[0] + rx * rr * np.cos(an), c[1] + ry * rr * np.sin(an), c[2] + .05 + h], -1)
        vis = np.array(cam.rotation_quaternion @ Vector((0, 0, 1)))
        w = (.006 + .012 * R[:, 5] ** 2)[:, None]
        X = np.stack([onde(np.clip(u - .075 * (1 - i / 5), 0, 1)) for i in range(6)], 1)
        n = np.cross(np.gradient(X, axis=1), vis)
        n /= np.maximum(np.linalg.norm(n, axis=2), 1e-6)[..., None]
        fo = np.array((.05, .45, .8, 1, .85, .25))[None, :, None]
        V = np.stack([X - n * w[:, None] * fo, X + n * w[:, None] * fo], 2)
        al = np.clip(u / .15, 0, 1) * forca * (.45 + .55 * R[:, 5])
        co = s.cor(np.clip((1 - u) * .8, 0, 1)) * 1.4
        AL = al[:, None] * np.array((0, .15, .4, .75, 1, 1))
        C = np.concatenate([np.repeat(co[:, None], 12, 1), np.repeat(AL, 2, 1)[..., None]], -1)
        s.p.poe(V.reshape(-1, 3), C.reshape(-1, 4))


class Funil:
    """Malha grande que se espreme pra passar na boca: `poe(centro, q, esc, zb, eixo, aperta)`."""

    def __init__(s, objs, nome):
        s.v = []
        for o in objs:
            me = o.data
            n = len(me.vertices)
            co = np.empty(n * 3, "f4")
            me.vertices.foreach_get("co", co)
            mw = np.array(o.matrix_world)
            s.v.append((o, co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]))
            o.parent = None
            o.matrix_world = Matrix.Identity(4)
            o.name = "agua_" + nome
        s.pecas = [o for o, _ in s.v]
        s.raio = max(np.abs(v[:, :2]).max() for _, v in s.v)

    def poe(s, centro, q, esc, zb, eixo, rm=.60, alto=1.9, gira=1.4, est=1.0, fundo=.35):
        R, c = np.array(q.to_matrix()), np.array(centro)
        ex = np.array((*eixo, 0))
        w0 = min(1, rm / (s.raio * esc))
        dentro = True
        for o, v in s.v:
            p = v * esc @ R.T
            p[:, 2] *= est
            p = p + c
            h = np.clip((p[:, 2] - zb) / alto, 0, 1)
            w = w0 + (1 - w0) * (h * h * (3 - 2 * h))
            d = p - ex
            an = gira * (1 - w)
            x = (d[:, 0] * np.cos(an) - d[:, 1] * np.sin(an)) * w
            y = (d[:, 0] * np.sin(an) + d[:, 1] * np.cos(an)) * w * (1 - .12 * (1 - h))
            # quem passou da boca some no escuro
            z = np.where(p[:, 2] < zb, np.maximum(zb - (zb - p[:, 2]) * .6, fundo), p[:, 2])
            f = np.where(p[:, 2] < zb, np.clip(1 - (zb - p[:, 2]) * .25, .45, 1), 1)
            o.data.vertices.foreach_set("co", np.c_[x * f + ex[0], y * f + ex[1], z].astype("f4").ravel())
            o.data.update()
            dentro &= bool(p[:, 2].max() < zb + .02)
            o.hide_render = False
        if dentro:
            for o in s.pecas:
                o.hide_render = True
        return dentro


def _denso(o, nivel):
    m = o.modifiers.new("b", "BEVEL")
    m.width, m.segments = .09, 4
    m = o.modifiers.new("s", "SUBSURF")
    m.subdivision_type, m.levels, m.render_levels = "SIMPLE", nivel, nivel
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear()
    o.data = me
    me.shade_smooth()


def sofa(M):
    """Sofá de dois lugares, centro na origem, ~2,7 de largura."""
    def almofada(nome, cx, cy, cz, sx, sy, sz, fofo=.05, r=.13):
        V, n, nz = [], 0, 15
        for i in range(nz):
            a = -1 + 2 * i / (nz - 1)
            e = (1 - abs(a) ** 4) ** .5
            q = r * (1 - e)
            p = B.rr(sx - 2 * q, sy - 2 * q, max(.03, r - q * .3), 9)
            pp = []
            for j in range(len(p)):
                (x0, y0), (x1, y1) = p[j], p[(j + 1) % len(p)]
                m = max(1, int(math.hypot(x1 - x0, y1 - y0) / .09))
                pp += [(x0 + (x1 - x0) * k / m, y0 + (y1 - y0) * k / m) for k in range(m)]
            n = len(pp)
            V += [(x + cx, y + cy, a * sz / 2 + cz) for x, y in pp]
        for lado in (0, 1):               # tampas com barriga
            b = V[lado * (nz - 1) * n:][:n]
            for k in range(1, 7):
                f = 1 - k / 6.5
                V += [(cx + (x - cx) * f, cy + (y - cy) * f, z + (1 if lado else -1) * fofo * (1 - f * f)) for x, y, z in b]
        F = [tuple(f) for f in grade(nz, n)]
        for lado in (0, 1):
            ini, b0 = lado * (nz - 1) * n, nz * n + lado * 6 * n
            an = [ini] + [b0 + k * n for k in range(6)]
            for a, b in zip(an, an[1:]):
                F += [(a + j, a + (j + 1) % n, b + (j + 1) % n, b + j) if lado else (b + j, b + (j + 1) % n, a + (j + 1) % n, a + j) for j in range(n)]
            F.append(tuple(an[-1] + j for j in (range(n) if lado else reversed(range(n)))))
        return obj(nome, V, F, M["veludo"], 180)
    L = [almofada("sbase", 0, 0, -.30, 2.5, 1.05, .34, .0), almofada("senc", 0, .42, .20, 2.5, .34, 1.05, .05, .15)]
    for l in (-1, 1):
        L += [almofada("sbra", l * 1.24, -.03, -.08, .34, 1.10, .80, .06, .15), almofada("sass", l * .54, -.10, -.02, 1.02, .82, .26, .05, .12), almofada("salm", l * .54, .20, .36, .98, .24, .60, .03, .11)]
        for y in (-.4, .4):
            o = H.loft("spe", [c_(.035, -.70), c_(.06, -.46)], M["pe"], None)
            o.location = (l * 1.12, y, 0)
            L.append(o)
    bpy.context.view_layer.update()
    return Funil(L, "sofa")


def lua(M):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=8, radius=1)
    o = bpy.context.object
    me, n = o.data, len(o.data.vertices)
    co = np.empty(n * 3, "f4")
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    rnd = random.Random(12)
    alt, esc = np.zeros(n), np.zeros(n)
    for k in range(70):
        v = np.array(Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized())
        r = .07 + .27 * rnd.random() ** 3
        d = np.arccos(np.clip(co @ v, -1, 1)) / r
        alt += r * .085 * (np.where(d < 1, d ** 2 - 1, 0) * .75 + .42 * np.exp(-((d - 1.02) / .16) ** 2))
        esc += .30 * np.clip((1.02 - d) / .14, 0, 1) - .20 * np.exp(-((d - 1.05) / .14) ** 2)
    ru = np.array([noise.noise(Vector(p) * 1.5) + .5 * noise.noise(Vector(p) * 3.7) for p in co.tolist()])
    fi = np.array([noise.noise(Vector(p) * 11) for p in co.tolist()])
    co = co * (1 + alt + .006 * fi)[:, None]
    me.vertices.foreach_set("co", co.astype("f4").ravel())
    k = np.clip(.86 - .42 * np.clip(ru * 1.6, 0, 1) - .55 * np.clip(esc, -.3, .8) + .10 * fi, .15, 1.1)
    C = np.c_[k ** 1.25 * .56, k ** 1.25 * .50, k ** 1.25 * .39, np.ones(n)]
    me.color_attributes.new("cor", "FLOAT_COLOR", "POINT").data.foreach_set("color", C.astype("f4").ravel())
    me.materials.append(M["lua"])
    me.shade_smooth()
    return Funil([o], "lua")
