"""Chapéu de palha vazado, formato absurdo: o sol encosta na praia, o picolé derrete e veste o chapéu. Reusa ../fouet/cena.py e ../luva-silicone (fumaça)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector

AQUI = Path(__file__).resolve().parent


def traz(nome, arq):
    e = importlib.util.spec_from_file_location(nome, arq)
    m = importlib.util.module_from_spec(e)
    e.loader.exec_module(m)
    return m


FO = traz("fouet3d", AQUI.parent / "fouet" / "cena.py")
CH = traz("chapeu", AQUI / "chapeu.py")
H, B, K = FO.H, FO.B, FO.K
clamp, suave, sai, mat, obj, vazio, poe_malha, mola = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha, B.mola
c_, qz, liga_cor, bump = FO.c_, FO.qz, FO.liga_cor, FO.bump

FPS = 30
TOTAL = 378
CORTES = [("A", 0.0), ("B", 1.9), ("C", 3.9), ("D", 5.7), ("E", 7.0), ("F", 8.1), ("G", 10.3)]
P, Q = Vector((-.62, -.28, .34)), Vector((.93, -.05, .34))   # picolé e estaca
IW, ID, IR = 4.1, 2.9, .55                                    # ilha
FRIO, QUENTE = np.array((.034, .046, .185)), np.array((.200, .020, .003))
POUSO = 6.45                                                  # hora em que o chapéu cobre o picolé
PASSOS = ((-1, .0), (.45, .06), (1.35, .14), (2.62, .38), (3.30, .62), (4.50, 1.0))   # cada passo do sol e o calor


def lisa(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def calor(t):
    q = 0
    for ti, c in PASSOS:
        if t > ti:
            q += (c - q) * sai((t - ti) / .28)
    if t > POUSO:
        q *= 1 - suave((t - POUSO) / .9)
    return q


_q = np.array([calor(i / 120) for i in range(int(TOTAL / FPS * 120) + 240)])
_g = np.where(np.arange(len(_q)) / 120 < POUSO, .55 + 1.5 * _q, .10 + .6 * _q)
_fase = np.r_[0, np.cumsum(_g) / 120]
fase = lambda t: float(np.interp(t * 120, np.arange(len(_fase)), _fase))      # relógio dos pingos: corre mais no calor
DER = ((0, .10), (2.6, .24), (3.3, .40), (4.5, .62), (5.6, .93), (POUSO, 1.0), (99, 1.0))
derrete = lambda t: float(np.interp(t, [a for a, _ in DER], [b for _, b in DER]))


def chao(x, y):
    """Altura da areia."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    z = .36 - .30 * lisa(-.62, -1.5, y + .10 * np.sin(1.7 * x + .6))
    return z + .010 * np.sin(5 * x + 2 * np.sin(3 * y)) * np.sin(4.4 * y + 1.3) + .005 * np.sin(13 * x + 3 * y) * np.sin(11 * y - 2 * x)


def materiais():
    M = {}
    M["palha"] = bump(liga_cor(mat("palha", (.4, .2, .1), .60, Sheen_Weight=.15)), 60, .35, .006)
    M["miolo"] = mat("miolo", (.13, .052, .018), .9)
    M["cordao"], M["conta"] = liga_cor(mat("cordao", (.3, .1, .1), .5)), mat("conta", (.035, .012, .006), .25, Coat_Weight=.6)
    m = mat("areia", (.62, .40, .19), .95)
    nt = m.node_tree
    co, n1, n2, rp, bu = (nt.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeBump"))
    n1.inputs["Scale"].default_value, n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 75, 9, 6
    e = rp.color_ramp.elements
    e[0].position, e[1].position, e[0].color, e[1].color = .30, .66, (.40, .225, .085, 1), (.70, .455, .215, 1)
    nt.links.new(co.outputs["Object"], n1.inputs["Vector"])
    nt.links.new(co.outputs["Object"], n2.inputs["Vector"])
    nt.links.new(n1.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    ad = nt.nodes.new("ShaderNodeMath")
    nt.links.new(n1.outputs[0], ad.inputs[0])
    nt.links.new(n2.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .55, .03
    nt.links.new(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    M["areia"] = m
    M["mar"] = liga_cor(mat("mar", (.02, .3, .35), .08, Coat_Weight=.8, Coat_Roughness=.03))
    M["gelo"] = liga_cor(mat("gelo", (.8, .05, .1), .16, Coat_Weight=.8, Coat_Roughness=.05, Subsurface_Weight=.22, Subsurface_Scale=.07))
    M["calda"] = mat("calda", (.62, .030, .060), .07, Coat_Weight=1.0, Coat_Roughness=.03)
    M["semente"] = mat("semente", (.012, .006, .006), .2, Coat_Weight=.6)
    M["pau"] = M["faia"] = bump(mat("pau", (.62, .37, .16), .55), 22, .3, .01)
    M["estaca"] = bump(mat("estaca", (.27, .135, .055), .75), 14, .6, .03)
    M["branco"], M["vermelho"] = mat("branco", (.86, .83, .76), .55), mat("vermelho", (.70, .030, .028), .5)
    M["azul"], M["amarelo"] = mat("azul", (.02, .16, .55), .22, Coat_Weight=.5), mat("amarelo", (.92, .48, .015), .22, Coat_Weight=.5)
    M["bbranco"], M["bverm"] = mat("bbranco", (.88, .87, .83), .2, Coat_Weight=.6), mat("bverm", (.75, .025, .03), .2, Coat_Weight=.6)
    M["estrela"] = bump(mat("estrela", (.80, .22, .06), .7), 24, .6, .02)
    # sol: brilha por conta própria, mais laranja na beirada
    for nome, a, b, f in (("sol", (1, .53, .002), (1, .22, .0), .80), ("raio", (1, .25, .002), (1, .12, .0), .72)):
        m = mat(nome, tuple(.13 * x for x in a), .55, Coat_Weight=.12)
        nt = m.node_tree
        lw, mx, p = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMix"), nt.nodes["Principled BSDF"]
        mx.data_type = "RGBA"
        lw.inputs[0].default_value = .45
        mx.inputs[6].default_value, mx.inputs[7].default_value = (*a, 1), (*b, 1)
        nt.links.new(lw.outputs[1], mx.inputs[0])
        nt.links.new(mx.outputs[2], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = f
        M[nome] = m
    M["couro"], M["courinho"] = bump(mat("couro", (.20, .055, .022), .42, Coat_Weight=.25), 40, .3, .01), mat("courinho", (.50, .24, .07), .45)
    M["latao"] = mat("latao", (.80, .52, .17), .25, Metallic=.9)
    M["lente"], M["aro"] = mat("lente", (.004, .004, .008), .42, Specular_IOR_Level=.25), mat("aro", (.02, .02, .024), .2, Coat_Weight=1.0)
    # fumaça (plaquinhas), igual à da luva
    m = bpy.data.materials.new("fumo")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    at, sp, em, tr, mx, out = (nt.nodes.new(x) for x in ("ShaderNodeVertexColor", "ShaderNodeSeparateColor", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    at.layer_name = "fu"
    em.inputs[0].default_value, em.inputs[1].default_value = (.95, .80, .68, 1), .62
    cb, le, mr, mu, no, m2 = (nt.nodes.new(x) for x in ("ShaderNodeCombineXYZ", "ShaderNodeVectorMath", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeTexNoise", "ShaderNodeMath"))
    le.operation, mu.operation, m2.operation = "DISTANCE", "MULTIPLY", "MULTIPLY"
    le.inputs[1].default_value = (.5, .5, 0)
    nt.links.new(at.outputs[0], sp.inputs[0])
    nt.links.new(sp.outputs[0], cb.inputs[0])
    nt.links.new(sp.outputs[1], cb.inputs[1])
    nt.links.new(cb.outputs[0], le.inputs[0])
    mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = .5, .05, 0, 1
    mr.interpolation_type = "SMOOTHSTEP"
    nt.links.new(le.outputs["Value"], mr.inputs[0])
    no.inputs["Scale"].default_value = 3.2
    nt.links.new(cb.outputs[0], no.inputs["Vector"])
    nt.links.new(mr.outputs[0], mu.inputs[0])
    nt.links.new(no.outputs[0], mu.inputs[1])
    nt.links.new(mu.outputs[0], m2.inputs[0])
    nt.links.new(sp.outputs[2], m2.inputs[1])
    nt.links.new(m2.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    M["fumo"] = m
    return M


def pinta(o, C):
    C = np.asarray(C, "f4").reshape(-1, 3)
    me = o.data
    at = me.color_attributes.get("cor") or me.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.c_[C, np.ones(len(C), "f4")].astype("f4").ravel())


def grade(nl, nc, fecha=True):
    m = nc if fecha else nc - 1
    return [(i * nc + j, i * nc + (j + 1) % nc, (i + 1) * nc + (j + 1) % nc, (i + 1) * nc + j) for i in range(nl - 1) for j in range(m)]


def move(o, V):
    o.data.vertices.foreach_set("co", np.asarray(V, "f4").ravel())
    o.data.update()


class Ilha:
    def __init__(s, M):
        ks = np.r_[np.linspace(.004, .97, 62), .985, .994, 1.0, 1.0, .995]
        V, n = [], 0
        for i, k in enumerate(ks):
            p = np.array(B.rr(IW * k, ID * k, max(.002, IR * k), 40))
            n = len(p)
            z = chao(p[:, 0], p[:, 1])
            z = z - {63: .008, 64: .03}.get(i, 0)
            if i == 65:
                z = z * 0 + .02
            if i == 66:
                z = z * 0
            V += [(x, y, w) for (x, y), w in zip(p, z)]
        s.o = obj("ilha", V, grade(len(ks), n), M["areia"], 60)
        # mar: grade só na frente, seguindo o contorno
        s.nx, s.ny = 150, 46
        y = -ID / 2 + (ID / 2 - .40) * (1 - np.cos(np.linspace(0, math.pi / 2, s.ny)))
        cy = np.clip(-ID / 2 + IR - y, 0, IR)
        X = IW / 2 - IR + np.sqrt(np.maximum(IR ** 2 - cy ** 2, 0))
        s.X, s.Y = X[:, None] * np.linspace(-1, 1, s.nx), np.repeat(y[:, None], s.nx, 1)
        s.zs = chao(s.X, s.Y)
        # contorno (lados e frente) pra descer a parede
        s.cont = [(j, 0) for j in range(s.ny - 1, 0, -1)] + [(0, i) for i in range(s.nx)] + [(j, s.nx - 1) for j in range(1, s.ny)]
        a = s.nx * s.ny
        F = grade(s.ny, s.nx, False)
        cid = [j * s.nx + i for j, i in s.cont]
        F += [(cid[k], a + k, a + k + 1, cid[k + 1]) for k in range(len(cid) - 1)]
        s.mar = obj("agua_mar", [(k * .01, 0, 0) for k in range(a + len(cid))], F, M["mar"], 60)
        s.mar.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")

    def poe(s, t, nivel, ferve=0.0):
        X, Y = s.X, s.Y
        nivel = nivel + .012 * math.sin(t * 2.1)
        z = nivel + .010 * np.sin(3.2 * X + 7 * Y + 2.4 * t) + .006 * np.sin(9 * X - 5 * Y - 3 * t) + ferve * .022 * np.sin(23 * X + 31 * t) * np.sin(27 * Y - 26 * t + 5 * np.sin(6 * X))
        d = z - s.zs
        fora = np.where(d > .004, .006, -.012)
        lado = np.zeros_like(X)
        lado[:, 0], lado[:, -1] = -1, 1
        V = np.stack((X + lado * fora, Y, z), -1)
        V[0, :, 1] -= np.where(d[0] > .004, .006, -.012)
        W = np.array([V[j, i] for j, i in s.cont])
        W[:, 2] = np.where(np.array([d[j, i] for j, i in s.cont]) > .004, .004, W[:, 2] - .01)
        move(s.mar, np.concatenate((V.reshape(-1, 3), W)))
        u = lisa(.0, .17, d)[..., None]
        C = np.array((.16, .56, .52)) * (1 - u) + np.array((.0, .150, .215)) * u
        rr = .016 + .012 * np.sin(7 * X + 2 * np.sin(4 * X + t)) + .006 * np.sin(23 * X + 2 * t)
        e = np.maximum(lisa(rr + .012, rr, d), .75 * lisa(.010, .004, np.abs(d - .055 - .6 * rr)))[..., None]
        C = C * (1 - e) + np.array((.90, .93, .92)) * e
        W = np.array([C[j, i] for j, i in s.cont])
        pinta(s.mar, np.concatenate((C.reshape(-1, 3), W * .8)))


class Picole:
    """Picolé de melancia que derrete. m = 0 inteiro, 1 = toco. Malha por quadro, base do palito em z=0."""
    NZ, NA = 90, 200
    ALT, MEIA, ESP, PE = 1.62, .445, .215, .50

    def __init__(s, M):
        s.r = vazio("picole")
        s.r.location = P
        a = np.arange(s.NA) * math.tau / s.NA
        s.a = a
        ca, sa = np.cos(a), np.sin(a)
        s.cx, s.cy = np.sign(ca) * np.abs(ca) ** .62, np.sign(sa) * np.abs(sa) ** .62
        s.o = obj("agua_gelo", [(k * .001, 0, 0) for k in range(s.NZ * s.NA)], grade(s.NZ, s.NA) + [tuple(range((s.NZ - 1) * s.NA, s.NZ * s.NA))], M["gelo"], 180)
        s.o.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
        s.o.parent = s.r
        o = H.loft("palito", [(.20, .07, .03, -.15), (.20, .07, .03, 1.0)], M["pau"], s.r, liso=40)
        s.palito = o
        rnd = random.Random(4)
        s.pg = [dict(a=x, p=rnd.uniform(.75, 1.25), f=rnd.random(), l=rnd.uniform(.7, 1.25), w=rnd.uniform(.085, .13)) for x in (.15, .75, 1.25, 1.75, 2.4, 3.1, 3.55, 3.95, 4.32, 4.68, 5.05, 5.42, 5.9)]
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1)
        o = bpy.context.object
        s.bola = o.data
        s.bola.shade_smooth()
        bpy.data.objects.remove(o)
        g = s.bola.copy()
        g.materials.append(M["calda"])
        s.gota = g
        s.gotas = [poe_malha("pingo", g, None, s.r) for _ in s.pg]
        se = s.bola.copy()
        se.materials.append(M["semente"])
        s.sem = []
        for i, (x, z) in enumerate(((-.27, .62), (.02, .50), (.27, .66), (-.13, .80), (.15, .87), (-.30, .97), (.30, 1.06), (.0, 1.10), (-.18, 1.24), (.17, 1.33))):
            s.sem.append(dict(o=poe_malha("semente", se, None, s.r), x=x, z=z / 1.62, r=rnd.uniform(-.4, .4)))
        # poça
        s.nr, s.na = 16, 120
        s.poca = obj("agua_poca", [(k * .001, 0, 0) for k in range(s.nr * s.na)], grade(s.nr, s.na), M["calda"], 180)
        s.pecas = [s.o, s.palito, s.poca, *s.gotas, *[x["o"] for x in s.sem]]

    def perfil(s, m, u):
        """u = 0 topo, 1 embaixo -> meia largura, meia espessura, z."""
        alt = s.ALT * (1 - .21 * m)
        z = alt * (1 - u)
        d = np.clip(1 - (alt - z) / (.43 - .05 * m), 0, 1)
        arco = np.sqrt(np.maximum(1 - d ** 2.2, 0))
        larg = s.MEIA * (1 - .05 * m) * arco * (1 + .16 * m * lisa(.45, .98, u))
        esp = s.ESP * (1 - .10 * m) * np.sqrt(np.maximum(1 - d ** 3.0, 0)) * (1 + .42 * m * lisa(.35, .95, u))
        return larg, esp, z

    def alt(s, m):
        return s.PE - .12 * m + s.ALT * (1 - .21 * m)

    def poe(s, m, f, t, am=1.0, inc=0.0, poca=.4):
        """f = relógio dos pingos; am = amasso; inc = inclinação (rad, + pra direita)."""
        s.r.rotation_quaternion = Quaternion((0, 1, 0), inc)
        pe = s.PE - .12 * m
        u = np.concatenate((1 - np.cos(np.linspace(0, math.pi / 2, 34)) , np.zeros(0))) * .36
        u = np.r_[u, np.linspace(.36, 1, 47)[1:]]
        larg, esp, z = s.perfil(m, u)
        X, Y, Z = larg[:, None] * s.cx, esp[:, None] * s.cy, np.repeat(z[:, None], s.NA, 1)
        # sulcos do molde, que somem derretendo
        fr = np.abs(np.sin(s.a)) ** .5
        for x0 in (-.165, .165):
            Y = Y * (1 - (.24 * (1 - .75 * m)) * np.exp(-((X - x0) / .05) ** 2) * fr * (lisa(.10, .30, u) * lisa(.95, .80, u))[:, None])
        # escorridos
        fl = f * .35
        w = np.sin(s.a[None] * 7 + 1.7 * np.sin(3 * s.a)[None] + .8 * np.sin(5 * u[:, None] - fl)) * .6 + .4 * np.sin(s.a[None] * 13 + 2.1 + np.sin(9 * u[:, None] - 2 * fl))
        k = 1 + (.035 + .055 * m) * w * lisa(.12, .55, u)[:, None]
        X, Y = X * k, Y * (1 + (k - 1) * 1.8)
        # franja de pingos embaixo
        L = np.zeros(s.NA)
        for g, o in zip(s.pg, s.gotas):
            fa = f * g["p"] + g["f"]
            q = fa % 1
            comp = (.045 + .20 * q ** 1.7 * g["l"]) * (.45 + .75 * m)
            if q < .16:
                comp = max(comp, (.045 + .20 * g["l"]) * (.45 + .75 * m) * (1 - q / .16) * .75)
            da = (s.a - g["a"] + math.pi) % math.tau - math.pi
            L = np.maximum(L, comp * np.exp(-np.abs(da / (1.2 * g["w"])) ** 3))
        fr_ = lisa(.86, 1.0, u)[:, None]
        Z = Z - fr_ * (L + .015)
        fino = 1 - .10 * fr_ * np.clip(L / .2, 0, 1)
        X, Y = X * fino, Y * fino
        # fecha por baixo: sobe pro palito
        fim = []
        for q_, dz in ((.96, -.012), (.88, -.012), (.74, .02), (.62, .07), (.50, .10), (.42, .11), (.34, .115), (.28, .118), (.22, .12), (.15, .12)):
            fim.append(np.stack((X[-1] * q_, Y[-1] * q_, Z[-1] * (q_ - .15) / .85 + (1 - (q_ - .15) / .85) * .10 + dz * .3), -1))
        V = np.concatenate((np.stack((X, Y, Z), -1), np.stack(fim)), 0)
        V[..., 2] = V[..., 2] * am + pe
        V[..., :2] /= math.sqrt(am)
        move(s.o, V)
        # cor: melancia
        zz = (V[..., 2] - pe) / (s.ALT * (1 - .21 * m)) + .018 * np.sin(5 * s.a)[None] + .03 * m * w.mean(0)[None] + .135 * m
        verm, bran, verd = np.array((.78, .040, .062)), np.array((.84, .70, .52)), np.array((.105, .33, .045))
        a, b = lisa(.235, .205, zz)[..., None], lisa(.165, .140, zz)[..., None]
        C = (verm * (1 - a) + bran * a) * (1 - b) + verd * b
        pinta(s.o, C)
        # pingos caindo
        piso = .03
        dfdt = (fase(t + .02) - fase(t - .02)) / .04 if t > .02 else 1.0
        for g, o in zip(s.pg, s.gotas):
            q = ((f * g["p"] + g["f"]) % 1) / max(.05, dfdt * g["p"])
            i = int(round(g["a"] / math.tau * s.NA)) % s.NA
            zt = pe - (.05 + .20 * g["l"]) * (.45 + .75 * m) * am
            zq = zt - 8 * q * q
            o.hide_render = zq < piso - .02 or f * g["p"] + g["f"] < 1
            o.location = (X[-1][i], Y[-1][i], max(zq, piso))
            e = .036 * g["l"]
            o.scale = (e, e, e * (1 + min(.8, 3 * q)))
        for x in s.sem:
            uu = 1 - x["z"]
            lz, ez, zz_ = (float(v[0]) for v in s.perfil(m, np.array([uu])))
            y = -ez * (1 - min(1, abs(x["x"]) / max(lz, .01)) ** 3.2) ** .31
            sul = 1 - sum((.24 * (1 - .75 * m)) * math.exp(-((x["x"] - x0) / .05) ** 2) for x0 in (-.165, .165))
            x["o"].location = (x["x"] / math.sqrt(am), y * sul / math.sqrt(am) + .004, pe + zz_ * am)
            x["o"].scale = (.024, .016, .038)
            x["o"].rotation_euler = (0, x["r"], 0)
            x["o"].hide_render = abs(x["x"]) > lz * .85
        # poça na areia
        R = poca * (1 + .16 * np.sin(3 * s.a[: 1] * 0 + 0))
        a = np.arange(s.na) * math.tau / s.na
        R = poca * (1 + .13 * np.sin(3 * a + 1) + .09 * np.sin(5 * a + 2.2) + .05 * np.sin(9 * a))
        q = np.linspace(0, 1, s.nr) ** .7
        X, Y = P.x + (q[:, None] * R) * np.cos(a) * 1.12, P.y + (q[:, None] * R) * np.sin(a) * .74
        Zp = chao(X, Y) + .030 * np.sqrt(np.maximum(1 - q ** 4, 0))[:, None] - .010
        move(s.poca, np.stack((X, Y, Zp), -1))


class Sol:
    def __init__(s, M):
        s.r = vazio("sol")
        bpy.ops.mesh.primitive_uv_sphere_add(segments=72, ring_count=40, radius=1)
        o = bpy.context.object
        o.data.shade_smooth()
        o.data.materials.append(M["sol"])
        o.name, o.parent = "bolasol", s.r
        s.bola = o
        s.raios = []
        for i in range(14):
            g = i % 2
            r = H.loft("raio", [c_(.02, 0), c_(.150, .01), c_(.162, .05), c_(.135, .20), c_(.088, .38 + .12 * g), c_(.045, .50 + .16 * g), c_(.012, .535 + .17 * g)], M["raio"], s.r, liso=80)
            r.rotation_mode = "QUATERNION"
            s.raios.append(r)
        # óculos escuros
        s.oc = vazio("oculos", s.r)
        s.op = []
        for l in (-1, 1):
            for nome, k, y0, m in (("aro", 1.0, 0, M["aro"]), ("lente", .86, -.03, M["lente"])):
                p = [(l * (.36 + k * (.30 * math.cos(a) * (1 + .06 * math.sin(a)))), k * (.23 * math.sin(a) - .05 * math.sin(a) ** 2)) for a in [math.tau * i / 40 for i in range(40)]]
                V = [(x, y0, z) for x, z in p] + [(x, y0 + .07, z) for x, z in p]
                F = [(i, (i + 1) % 40, 40 + (i + 1) % 40, 40 + i) for i in range(40)] + [tuple(range(40)), tuple(reversed(range(40, 80)))]
                x = obj(nome, V, F, m, 40)
                x.parent = s.oc
                b = x.modifiers.new("b", "BEVEL")
                b.width, b.segments = .018, 3
                s.op.append(x)
        s.op.append(K.tubo("ponte", [(-.12, .02, .07), (0, .0, .11), (.12, .02, .07)], .032, M["aro"], s.oc))
        for l in (-1, 1):
            s.op.append(K.tubo("haste", [(l * .62, .03, .06), (l * .80, .20, .07), (l * .93, .62, .05)], .03, M["aro"], s.oc))
        # mala de viagem, pendurada pela alça (origem na mão)
        s.mala = vazio("mala")
        s.mp = []
        a = H.caixas("mala", [(0, 0, -.42, .86, .30, .56)], M["couro"], s.mala)
        b = a.modifiers.new("b", "BEVEL")
        b.width, b.segments = .05, 4
        s.mp.append(a)
        for x in (-.26, .26):
            s.mp.append(H.caixas("cinta", [(x, 0, -.42, .075, .325, .585)], M["courinho"], s.mala))
            s.mp.append(H.caixas("fivela", [(x, -.165, -.34, .10, .03, .08)], M["latao"], s.mala))
        for x in (-.41, .41):
            for z in (-.17, -.67):
                k = H.caixas("canto", [(x, 0, z, .10, .32, .10)], M["latao"], s.mala)
                b = k.modifiers.new("b", "BEVEL")
                b.width, b.segments = .03, 3
                s.mp.append(k)
        s.mp.append(K.tubo("alca", [(.17 * math.cos(math.pi * i / 14), 0, -.15 + .15 * math.sin(math.pi * i / 14)) for i in range(15)], .026, M["courinho"], s.mala))
        # adesivo de viagem: solzinho de praia e faixa
        s.mp.append(H.caixas("adesivo", [(.02, -.152, -.46, .24, .012, .17)], M["branco"], s.mala))
        s.mp.append(H.caixas("adesivo2", [(.02, -.160, -.505, .24, .012, .05)], M["azul"], s.mala))
        s.pecas = [s.bola, *s.raios]
        for o in [*s.pecas, *s.op]:
            o.visible_shadow = False
        l = bpy.data.lights.new("luzsol", "AREA")
        l.shape, l.size, l.color = "DISK", 1.0, (1, .62, .28)
        s.luz = bpy.data.objects.new("luzsol", l)
        bpy.context.collection.objects.link(s.luz)
        s.luz.visible_camera = False

    def poe(s, loc, r, giro=0.0, espeta=1.0, murcha=0.0, am=1.0, vira=0.0, alvo=None, forca=0.0):
        s.r.location = loc
        s.r.scale = (r / math.sqrt(am), r / math.sqrt(am), r * am)
        s.r.rotation_quaternion = qz(vira)
        n = len(s.raios)
        for i, x in enumerate(s.raios):
            a = giro + math.tau * i / n
            d = Vector((math.cos(a), 0, math.sin(a)))
            x.location = d * .90
            m = (d + Vector((0, 0, -1.25 * murcha))).normalized() if murcha > 0 else d
            x.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(m)
            x.scale = (1, 1, max(.05, espeta * (1 - .18 * murcha)))
        if alvo is not None:
            p = Vector(loc)
            d = (Vector(alvo) - p).normalized()
            s.luz.location = p + d * r * .6
            s.luz.rotation_mode = "QUATERNION"
            s.luz.rotation_quaternion = d.to_track_quat("-Z", "Y")
            s.luz.data.size, s.luz.data.energy = max(.35, r * .9), forca


class Guarda:
    """Guarda-sol que murcha igual flor. k = 0 aberto, 1 caído."""
    NU, NA = 18, 160

    def __init__(s, M):
        s.base = Vector((-1.12, .78, .30))
        s.n, s.la = 40, 10
        s.haste = obj("agua_haste", [(k * .001, 0, 0) for k in range(s.n * s.la)], grade(s.n, s.la), M["branco"], 180)
        s.topo = obj("agua_lona", [(k * .001, 0, 0) for k in range(s.NU * s.NA)], grade(s.NU, s.NA), M["vermelho"], 180)
        s.topo.data.materials.append(M["branco"])
        for i, p in enumerate(s.topo.data.polygons):
            p.material_index = (i % s.NA) // 20 % 2
        m = s.topo.modifiers.new("s", "SOLIDIFY")
        m.thickness = .018
        s.pecas = [s.haste, s.topo]

    def poe(s, k, treme=0.0):
        L, fi = 2.95, math.radians(158) * k + treme
        u = np.linspace(0, 1, s.n)
        an = fi * lisa(.38, .92, u) - .06 * (1 - k)
        d = np.stack((-np.sin(an), np.zeros(s.n), np.cos(an)), -1)
        c = np.array(s.base) + np.r_[np.zeros((1, 3)), np.cumsum((d[1:] + d[:-1]) / 2, 0)] * L / (s.n - 1)
        e1, e2 = np.stack((np.cos(an), np.zeros(s.n), np.sin(an)), -1), np.array((0, 1, 0))
        a = np.arange(s.la) * math.tau / s.la
        move(s.haste, c[:, None] + .035 * (e1[:, None] * np.cos(a)[:, None] + e2 * np.sin(a)[:, None]))
        a = np.arange(s.NA) * math.tau / s.NA
        q = np.linspace(0, 1, s.NU)[:, None]
        entre = np.abs(np.sin(4 * a))[None]                 # 0 na vareta, 1 no meio do gomo
        r = (.92 * np.sin(q * 1.2) / math.sin(1.2)) * (1 - k) + (.10 + .30 * q ** .8) * q ** .3 * k
        r = r * (1 - (.035 * (1 - k) + .30 * k) * entre * q)
        z = -(.36 * q ** 2 * (1 - k) + .80 * q * k) - .045 * entre * q ** 2 * (1 - k) + .05 * entre * q ** 6 * k
        x, y = r * np.cos(a), r * np.sin(a)
        p, t, n1 = c[-1], d[-1], e1[-1]
        V = p + x[..., None] * n1 + y[..., None] * e2 + (z[..., None] + .03) * t
        move(s.topo, V)


class Castelo:
    """Castelo de areia que escorre feito cera. m = 0 em pé, 1 = montinho."""

    def __init__(s, M):
        s.c = np.array((.66, .82, .33))
        V, F = [], []

        def torre(x, y, r, h, n=7):
            zs = np.linspace(0, h, 14)
            L = [(r * (1.10 - .16 * z / h), z) for z in zs] + [(r * 1.10, h), (r * 1.10, h + r * .26), (r * .92, h + r * .26), (r * .5, h + r * .26), (.004, h + r * .26)]
            na, b = 84, len(V)
            for i, (rr, z) in enumerate(L):
                for j in range(na):
                    a = math.tau * j / na
                    k = i >= len(L) - 4 and i < len(L) - 2 and (j * n * 2 // na) % 2
                    V.append((x + rr * math.cos(a), y + rr * math.sin(a), z - (0 if not k else 0) + (.30 * r if (i in (15, 16)) and not k else 0)))
            F.extend(tuple(b + q for q in f) for f in grade(len(L), na))
        torre(0, 0, .30, .80)
        for x, y in ((-.42, -.20), (.42, -.20), (-.36, .28), (.38, .26)):
            torre(x, y, .19, .46, 6)
        for x0, x1, y in ((-.42, .42, -.20),):              # muro da frente
            b = len(V)
            nx, nz = 50, 8
            for sy in (-1, 1):
                for i in range(nx + 1):
                    for j in range(nz + 1):
                        V.append((x0 + (x1 - x0) * i / nx, y + sy * .07, .32 * j / nz))
            m = (nx + 1) * (nz + 1)
            for i in range(nx):
                for j in range(nz):
                    q = b + i * (nz + 1) + j
                    F.append((q, q + nz + 1, q + nz + 2, q + 1))
                    F.append((m + q, m + q + 1, m + q + nz + 2, m + q + nz + 1))
                q = b + i * (nz + 1) + nz
                F.append((q, q + nz + 1, m + q + nz + 1, m + q))
        s.v = np.array(V)
        s.o = obj("agua_castelo", V, F, M["areia"], 50)
        s.porta = None
        s.band = vazio("bandeira")
        a = K.tubo("mastro", [(0, 0, -.1), (0, 0, .42)], .014, M["pau"], s.band)
        b = obj("pano", [(0, 0, .40), (.27, -.03, .31), (0, 0, .20)], [(0, 1, 2)], M["vermelho"], 0)
        b.modifiers.new("s", "SOLIDIFY").thickness = .012
        b.parent = s.band
        s.pecas = [s.o, a, b]

    def poe(s, m):
        v = s.v.copy()
        z = v[:, 2] / 1.0
        q = lisa(0, 1, m)
        a = np.arctan2(v[:, 1], v[:, 0])
        esc = 1 + q * .42 * (1 - np.clip(z, 0, 1)) ** 1.5 + .05 * q * np.sin(9 * a + 11 * z)
        v[:, 0] = v[:, 0] * esc + q * .10 * np.sin(5 * z + 1) * z
        v[:, 1] *= esc
        v[:, 2] = v[:, 2] * (1 - .70 * q) - q * .05 * np.sin(6 * a + 2) * z
        move(s.o, v + s.c)
        s.band.location = Vector(s.c) + Vector((q * .10 * math.sin(6) * .9, 0, .86 * (1 - .70 * q)))
        s.band.rotation_quaternion = Quaternion((0, 1, 0), 1.25 * q ** 2)


class BolaPraia:
    def __init__(s, M):
        s.p = Vector((-1.62, -.62, .355))
        s.r = vazio("bolap")
        bpy.ops.mesh.primitive_uv_sphere_add(segments=60, ring_count=30, radius=1)
        o = bpy.context.object
        me = o.data
        me.shade_smooth()
        for n in ("bbranco", "bverm", "amarelo", "azul"):
            me.materials.append(M[n])
        for p in me.polygons:
            a = math.atan2(p.center.y, p.center.x) % math.tau
            k = int(a / math.tau * 6)
            p.material_index = 0 if abs(p.center.z) > .95 or k % 2 == 0 else (1, 2, 3)[k // 2]
        o.parent = s.r
        s.o = o
        rnd = random.Random(7)
        s.cac = []
        for i in range(26):
            w, h = rnd.uniform(.08, .17), rnd.uniform(.08, .20)
            V = [(w * (-1 + 2 * a / 4), h * (-1 + 2 * b / 4), -.6 * (w * w * (-1 + 2 * a / 4) ** 2 + h * h * (-1 + 2 * b / 4) ** 2) / .4 + rnd.uniform(-.01, .01)) for a in range(5) for b in range(5)]
            c = obj("caco", V, [(a * 5 + b, a * 5 + b + 1, a * 5 + b + 6, a * 5 + b + 5) for a in range(4) for b in range(4)], M[("bbranco", "bverm", "amarelo", "azul")[i % 4]], 180)
            c.modifiers.new("s", "SOLIDIFY").thickness = .012
            c.rotation_mode = "QUATERNION"
            d = Vector((rnd.gauss(0, 1), rnd.gauss(-.3, .8), rnd.gauss(.5, .8))).normalized()
            s.cac.append(dict(o=c, d=d, v=rnd.uniform(2.2, 4.6), e=Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), w=rnd.uniform(-14, 14), q=Vector((0, 0, 1)).rotation_difference(d)))
        s.pecas = [s.o, *[c["o"] for c in s.cac]]

    def poe(s, r, estoura, treme=0.0):
        if estoura < 0:
            s.o.hide_render = False
            s.r.location = s.p + Vector((treme, 0, r))
            s.r.scale = (r, r, r)
            s.r.rotation_quaternion = Euler((.5, .5, .3)).to_quaternion()
            return
        c0 = s.p + Vector((0, 0, r))
        for c in s.cac:
            t = estoura
            x = c0 + c["d"] * (r * .8 + c["v"] * (1 - math.exp(-2.6 * t)) / 2.6) - Vector((0, 0, 3.4 * t * t))
            piso = float(chao(x.x, x.y)) + .02
            dentro = abs(x.x) < IW / 2 and abs(x.y) < ID / 2
            if not dentro and x.z < .3 or t > 1.3:
                continue
            c["o"].hide_render = False
            c["o"].location = (x.x, x.y, max(x.z, piso))
            c["o"].rotation_quaternion = Quaternion(c["e"], c["w"] * min(t, .5)) @ c["q"]


def estrela(M):
    V, F, n = [], [], 60
    for i, k in enumerate((1.0, 1.02, .8, .5, .2, .01)):
        for j in range(n):
            a = math.tau * j / n
            r = .085 + .115 * (.5 + .5 * math.cos(5 * a)) ** 1.5
            V.append((k * r * math.cos(a), k * r * math.sin(a), (0, .02, .05, .065, .072, .075)[i] * (.6 + .4 * (r < .15))))
    o = obj("estrela", V, grade(6, n), M["estrela"], 180)
    o.location = (.42, -.62, float(chao(.42, -.62)) - .01)
    o.rotation_euler = (.1, 0, .5)
    return o


class Fumaca:
    """Baforadas que sobem (veio de ../luva-silicone)."""

    def __init__(s, M, nome, n, sem):
        r = np.random.default_rng(sem)
        s.n, s.r = n, r.random((n, 8))
        s.o = bpy.data.objects.new("agua_fumo" + nome, bpy.data.meshes.new("agua_fumo" + nome))
        bpy.context.collection.objects.link(s.o)
        s.o.data.materials.append(M["fumo"])
        s.o.visible_shadow = False

    def poe(s, t, cam, fonte, abre, forca=.5, sobe=1.2, vida=1.2, tam=.8, desde=-9.0, ate=99.0):
        q = cam.rotation_quaternion
        cx, cy = np.array(q @ Vector((1, 0, 0))), np.array(q @ Vector((0, 1, 0)))
        V, C = [], []
        for i in range(s.n):
            r = s.r[i]
            fa = t / vida + i / s.n
            a = (fa % 1) * vida
            if not desde < t - a < ate:
                continue
            r = (r + math.floor(fa) * np.array((.37, .61, .23, .47, .11, .73, .29, 0))) % 1
            p = np.array(fonte) + np.array(((r[0] - .5) * abre[0] * 2, (r[1] - .5) * abre[1] * 2, 0))
            p += np.array((.12 * math.sin(a * 3.2 + r[2] * 6) * a, .08 * math.sin(a * 2.7 + r[3] * 6) * a, sobe * (.75 + .5 * r[4]) * a * (1 - .22 * a / vida)))
            T = tam * (.22 + .85 * (a / vida) ** .8) * (.7 + .6 * r[5])
            al, an = forca * clamp(a / .14) * (1 - a / vida) ** 1.3, r[6] * 6 + a * .7
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                V.append(p + (cx * (sx * math.cos(an) - sy * math.sin(an)) + cy * (sx * math.sin(an) + sy * math.cos(an))) * T / 2)
                C.append(((sx + 1) / 2, (sy + 1) / 2, al, r[6]))
        me = s.o.data
        me.clear_geometry()
        s.o.hide_render = not V
        if V:
            me.from_pydata([tuple(v) for v in V], [], [tuple(range(k, k + 4)) for k in range(0, len(V), 4)])
            me.color_attributes.new("fu", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.array(C, "f4").ravel())


class Filme:
    CAM0 = (-7, 11, 13.2, (.04, 0, 1.78))

    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        B.estudio()
        bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .5
        s.cam = B.camera()
        s.ilha, s.pic, s.sol = Ilha(M), Picole(M), Sol(M)
        s.gs, s.cas, s.bola = Guarda(M), Castelo(M), BolaPraia(M)
        s.est = estrela(M)
        s.ch = vazio("chapeu")
        s.chp = CH.chapeu(M, s.ch)
        s.jug = CH.Jugular(M, s.ch)
        s.chp += [s.jug.o, s.jug.conta]
        s.estaca = H.loft("estaca", [c_(.075, -.2), c_(.070, .4), c_(.062, 1.0), c_(.072, 1.32), c_(.095, 1.38), c_(.105, 1.44), c_(.085, 1.50), c_(.02, 1.53)], M["estaca"], None, liso=60)
        s.estaca.location = Q
        rnd = random.Random(3)
        s.gt = [dict(o=poe_malha("resp", s.pic.gota, None, None), a=rnd.uniform(0, math.tau), v=rnd.uniform(.5, 1.7), vz=rnd.uniform(1.0, 3.4), r=rnd.uniform(.014, .036), z=rnd.random()) for _ in range(44)]
        s.fum = [Fumaca(M, str(i), n, i) for i, n in enumerate((16, 12))]
        s.some = [s.est, s.estaca, s.ilha.o, s.ilha.mar, *s.pic.pecas, *s.sol.pecas, *s.sol.op, *s.sol.mp, *s.gs.pecas, *s.cas.pecas, *s.bola.pecas, *s.chp, *[g["o"] for g in s.gt], *[f.o for f in s.fum]]

    def pose(s, f):
        t = f / FPS
        bpy.context.scene.cycles.transparent_max_bounces = 64
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.some:
            o.hide_render = True
        s.praia(t)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome], t)

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, rolo=0, perto=.4, f=2.2):
        B.mira(s.cam, az, el, dist, alvo, 62, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def tranco(s, t, forca=1.0):
        """Tremida de cada passo do sol."""
        k = 0
        for ti, c in PASSOS[1:]:
            d = t - ti - .13
            if d > 0:
                k += (.035 + .09 * c) * math.exp(-d * 9) * math.sin(d * 78)
        return k * forca

    # ------------------------------------------------------------ mundo
    def praia(s, t):
        """Tudo que só depende do relógio: areia, mar, calor, luz do estúdio."""
        q = calor(t)
        s.liga([s.ilha.o, s.ilha.mar, s.est, s.estaca, s.pic.o, s.pic.palito, s.pic.poca, *s.gs.pecas, *s.cas.pecas, *s.chp, *s.sol.pecas])
        seca = float(np.interp(t, (2.7, 3.6, 4.5, 5.3, POUSO + .3, 9.0), (0, .25, .4, 1, 1, .25)))
        s.ilha.poe(t, .265 - .155 * seca, clamp((q - .3) / .5) * (1 - .6 * seca))
        g = float(np.interp(t, (0, 2.62, 3.0, 3.30, 3.75, 4.5, 5.1), (0, 0, .10, .14, .34, .42, 1)))
        s.gs.poe((suave(g) if g < 1 else 1) * (1 if t < 11.0 else 1 - mola((t - 11.0) * 1.3, 4.5, 1.1)), .5 * s.tranco(t) + .02 * math.sin(3 * t))
        s.cas.poe(float(np.interp(t, (0, 3.35, 4.5, 5.6), (0, .02, .22, 1))))
        # bola: estufa a cada passo e estoura
        r = .235
        for ti, a in ((2.72, .045), (3.40, .055), (4.2, .02)):
            r += a * mola(max(0, t - ti) * 1.8, 5, 1.6) if t > ti else 0
        s.bola.poe(r, t - 4.63, .012 * math.sin(t * 80) * (t > 4.2))
        c = FRIO * (1 - q) + QUENTE * q
        bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1)
        w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
        w[0].default_value, w[1].default_value = (.90 + .1 * q, .92 - .25 * q, 1 - .62 * q, 1), .5
        l = bpy.data.lights
        mist = lambda a, b: tuple(x * (1 - q) + y * q for x, y in zip(a, b))
        l["halo"].color, l["halo"].energy = mist((.62, .70, 1), (1, .42, .08)), 330 + 300 * q
        l["chave"].color, l["chave"].energy = mist((1, .96, .90), (1, .66, .36)), 520 + 90 * q
        l["contra"].color, l["contra"].energy = mist((.9, .95, 1), (1, .55, .2)), 420 + 300 * q
        l["lado"].color, l["lado"].energy = mist((.92, .95, 1), (1, .62, .32)), 320
        l["frente"].color, l["frente"].energy = mist((1, .98, .95), (1, .78, .55)), 260
        l["topo"].color = mist((1, .97, .92), (1, .6, .3))

    def picole(s, t, am=1.0, inc=0.0):
        m = derrete(t)
        s.pic.poe(m, fase(t), t, am, inc, .22 + .55 * m)
        return m

    def no_picole(s, t, am=1.0, inc=0.0, rola=0.0, giro=-.38, sobe=0.0, sway=(0, 0)):
        """Chapéu na cabeça do picolé."""
        m = derrete(t)
        z = s.pic.PE - .20 * m + s.pic.ALT * (1 - .21 * m) * am
        q = Quaternion((0, 1, 0), inc)
        s.ch.location = P + q @ Vector((0, 0, z - .555 + sobe))
        s.ch.rotation_quaternion = q @ Quaternion((0, 1, 0), rola) @ Quaternion((1, 0, 0), -.03) @ qz(giro)
        s.jug.poe(*sway)

    def na_estaca(s, t, pulo=0.0, olha=0.0):
        k = s.tranco(t)
        s.ch.location = Q + Vector((0, 0, 1.53 - .665 + pulo + abs(k) * .5))
        s.ch.rotation_quaternion = Quaternion((0, 1, 0), .07 + 1.1 * k) @ Quaternion((1, 0, 0), -.05 - olha) @ qz(.42)
        s.jug.poe(.05 * math.sin(t * 3) - 1.4 * k, .04 * math.sin(t * 2.3))

    # caminho do sol: (hora, x, y, z, raio)
    SOL = ((-1, .98, 2.6, 3.42, .42), (.45, .94, 2.5, 3.42, .50), (1.35, .90, 2.5, 3.44, .64), (2.62, .80, 2.4, 3.95, .84), (3.30, .62, 2.3, 4.0, 1.22), (4.50, .30, 2.2, 4.42, 1.95))

    def sol_vem(s, t):
        v = np.array(s.SOL[0][1:], float)
        am, esp = 1.0, 1.0
        for p in s.SOL[1:]:
            d = t - p[0]
            if d > 0:
                v = v + (np.array(p[1:]) - v) * mola(d * 1.9, 5.5, 1.25)
                am -= .10 * math.exp(-(d) * 8) * math.cos(d * 30)
                esp += .55 * math.exp(-d * 5) * math.sin(min(d * 9, 3.1)) + .05
            elif d > -.22:                         # toma impulso
                am -= .10 * math.sin(math.pi * (d + .22) / .22)
        q = calor(t)
        s.sol.poe(tuple(v[:3]), v[3], .16 + .55 * t, (esp + .07 * math.sin(t * 9)) * (1 - .30 * clamp((v[3] - .8) / 1.2)), 0, am, 0, (P.x + .5, 0, 1.0), 40 + 520 * q)

    # ------------------------------------------------------------ cenas
    def tomadaA(s, t, T):
        s.sol_vem(T)
        s.picole(T)
        s.na_estaca(T)
        k = suave(t / 1.9)
        az, el, di, al = s.CAM0
        s.mira(az + 6 * k, el + 1.5 * k, di - .1 * k, (al[0], 0, al[2] + s.tranco(T)))

    def tomadaB(s, t, T):
        """O sol dá dois passos; a praia começa a murchar."""
        s.sol_vem(T)
        s.picole(T)
        s.na_estaca(T, 0, .10 * suave((T - 3.3) / .3))
        s.fum[0].poe(T, s.cam, (.2, -1.0, .24), (1.6, .25), .35, 1.1, 1.2, .7, 2.75)
        k = suave(t / 2)
        s.mira(9 - 7 * k, 6 + 2 * k, 13.5 + .3 * k, (.0, 0, 2.08 + s.tranco(T)), -1.5 + 1.5 * k)

    def tomadaC(s, t, T):
        """Encostou: a bola estoura, o castelo escorre, o guarda-sol cai, o picolé vira toco."""
        s.sol_vem(T)
        s.picole(T)
        d = T - 5.32
        s.na_estaca(T, .20 * math.sin(math.pi * clamp(d / .24)) + .0, .12 + .06 * math.sin(T * 30) * clamp((T - 4.6) / .2))
        s.fum[0].poe(T, s.cam, (.2, -1.0, .24), (1.7, .25), .45, 1.3, 1.2, .8, 2.75)
        s.fum[1].poe(T, s.cam, (.66, .6, .7), (.5, .2), .35, 1.2, 1.1, .7, 4.6)
        k = suave(t / 1.8)
        s.mira(-5 + 9 * k, 7 + 2 * k, 14.0 - .9 * k, (.0, 0, 2.35 - .15 * k + 1.3 * s.tranco(T)))

    def tomadaD(s, t, T):
        """O chapéu salta da estaca, vira no ar e veste o picolé."""
        s.sol_vem(min(T, POUSO))
        t0, t1 = 5.76, POUSO
        d = T - t1
        am = 1.0
        if d > 0:
            am = 1 - .17 * math.exp(-d * 8) * math.cos(d * 30)
        s.picole(T, am)
        if d < 0:
            m = derrete(t1)
            a = Q + Vector((0, 0, 1.53 - .665))
            b = P + Vector((0, 0, s.pic.alt(m) - .555))
            u = clamp((T - t0) / (t1 - t0))
            agacha = -.05 * math.sin(math.pi * clamp(t / .06))
            p = a.lerp(b, u) + Vector((0, -.35 * math.sin(math.pi * u), 4 * 1.75 * u * (1 - u) + agacha))
            s.ch.location = p
            r = suave(u * 1.08)
            s.ch.rotation_quaternion = Quaternion((0, 1, 0), .07 * (1 - u) - math.tau * r) @ Quaternion((1, 0, 0), -.10 * (1 - u) - .03 * u + .5 * math.sin(math.pi * u)) @ qz(.42 - .80 * u)
            s.jug.poe(.45 * math.sin(math.pi * u), .20 * math.sin(math.tau * u))
        else:
            s.no_picole(T, am, .05 * math.exp(-d * 5) * math.sin(d * 22), .06 * math.exp(-d * 4) * math.sin(d * 18), sobe=max(0, .6 * d - 10 * d * d), sway=(-.4 * math.exp(-d * 4) * math.cos(d * 14), .1 * math.exp(-d * 4) * math.sin(d * 12)))
            # sol leva um susto
            u = sai(d / .4)
            pul = mola(d * 1.5, 5, 1.2)
            s.sol.poe((.30 + .5 * pul, 2.4, 4.42 + .10 * pul), 1.95 - .95 * pul, .16 + .55 * POUSO + 2.0 * u, 1 + .7 * math.exp(-d * 5), 0, 1 + .2 * math.exp(-d * 7) * math.cos(d * 26), 0, P + Vector((0, 0, 1.2)), 500 - 250 * u)
            for g in s.gt:
                h = d - .01
                z = .55 + .5 * g["z"] + g["vz"] * h - 7 * h * h
                x, y = P.x + math.cos(g["a"]) * (.42 + g["v"] * h), P.y + math.sin(g["a"]) * (.30 + g["v"] * h * .8)
                if h <= 0 or z < .38 or h > .6:
                    continue
                g["o"].hide_render = False
                g["o"].location, g["o"].scale = (x, y, z), (g["r"],) * 3
        s.fum[0].poe(T, s.cam, (.2, -1.0, .24), (1.7, .25), .45, 1.3, 1.2, .8, 2.75, POUSO)
        k = suave(t / 1.3)
        tr = .06 * math.exp(-max(0, d) * 9) * math.sin(d * 80) if d > 0 else 0
        s.mira(4 - 9 * k, 9 + 1 * k, 13.1 - 1.3 * k, (-.10 * k, 0, 2.20 - .18 * k + tr))

    def tomadaE(s, t, T):
        """De perto: a palha vazada e a sombra no picolé."""
        s.picole(T)
        s.no_picole(T, 1, 0, .015 * math.sin(T * 4), sway=(.05 * math.sin(T * 5), .03 * math.sin(T * 4)))
        for o in s.sol.pecas:
            o.hide_render = True
        s.sol.poe(P + Vector((-1.2, -.6, 4.6)), .8, 0, 1, 0, 1, 0, P + Vector((0, 0, 1.0)), 200)
        k = suave(t / 1.1) * .6 + .4 * t / 1.1
        s.mira(-38 + 40 * k, 25 - 13 * k, 7.6 - .5 * k, (P.x, P.y, 1.32), 3 - 3 * k, .45, 3.2)

    def tomadaF(s, t, T):
        """O sol tenta pela esquerda, pula, tenta pela direita. A aba tampa os dois."""
        C = Vector((P.x + .0, P.y, 1.50))
        L1, L2 = 1.30, 1.36
        a1, a2, a3 = .22, 1.02, 1.62
        inc = 0
        if t < a2:
            x, z = C.x - L1, C.z + .20 + 2.6 * (1 - sai(t / .42, 2.5))
        else:
            u = suave((t - a2) / .40)
            x, z = C.x - L1 + (L1 + L2) * u, C.z + .20 + 1.75 * math.sin(math.pi * u) ** .9
        inc = -.20 * mola(max(0, t - .34) * 1.7, 5, 1.2)
        if t > a2 + .20:
            inc += .42 * mola((t - a2 - .20) * 1.7, 5, 1.2)
        esp = 1 + .55 * math.exp(-max(0, t - .46) * 6) * (t > .46) + .55 * math.exp(-max(0, t - a2 - .42) * 6) * (t > a2 + .42)
        mu = suave((t - a3 - .05) / .45)
        am = 1 - .14 * math.exp(-max(0, t - .42) * 8) * math.cos((t - .42) * 28) * (t > .42) - .14 * math.exp(-max(0, t - a2 - .40) * 8) * math.cos((t - a2 - .4) * 28) * (t > a2 + .4)
        s.sol.poe((x, P.y + .1, z - .06 * mu), .40, .3 + 1.6 * t, esp + .05 * math.sin(t * 12), mu, am - .08 * mu, 0, C, 55 * (1 - .6 * mu))
        s.picole(T, 1, inc)
        s.no_picole(T, 1, inc, .55 * inc, -.38 + .5 * inc, sway=(-1.2 * inc, .03))
        k = suave(t / 2.2)
        s.mira(-3 + 6 * k, 8, 11.9 - .3 * k, (C.x + .02, 0, 1.62))

    def tomadaG(s, t, T):
        """Mala, óculos e férias."""
        dur = TOTAL / FPS - dict(CORTES)["G"]
        s.liga([*s.sol.mp])
        a, vai = .16, 1.12
        x0, z0 = .98, 3.0
        d = t - vai
        x, z, am, gi = x0, z0, 1.0, 0
        if d > 0:                                  # vai embora quicando
            v = 1.25
            x = x0 + v * d + .25 * d * d
            h = (d / .36) % 1
            z = z0 + .34 * 4 * h * (1 - h)
            am = 1 - .12 * math.exp(-h * 6) + .04
            gi = -.45 * d
        else:
            z += .05 * math.sin(t * 6) - .10 * (1 - suave(t / .3))
        oc = t - a
        mu = (1 - suave((t - .05) / .3)) * 1.0
        s.sol.poe((x, 1.0, z), .52, .2 + gi, 1 + .35 * math.exp(-max(0, oc - .16) * 6) * (oc > .16) + .04 * math.sin(t * 8), mu, am, .45 * suave((t - .75) / .3), P + Vector((0, 0, 1)), 90)
        if oc > 0:
            s.liga(s.sol.op)
            y = 1.6 * (1 - clamp(oc / .16)) ** 1.5 + (max(0, .9 * (oc - .16) - 9 * (oc - .16) ** 2) if oc > .16 else 0)
            s.sol.oc.location = (0, -1.0, .10 + y)
            s.sol.oc.rotation_quaternion = Quaternion((0, 1, 0), .10)
        ba = .16 * math.sin(t * 7) + (.35 * math.sin((d / .36) * math.tau) if d > 0 else 0) * .6
        s.sol.mala.location = (x + .30, .42, z - .62)
        s.sol.mala.scale = (.84,) * 3
        s.sol.mala.rotation_quaternion = Quaternion((0, 1, 0), ba)
        inc = .20 * (1 - suave(t / .35)) + .10 * suave((t - 1.1) / .5) - .13 * suave((t - 1.95) / .3)
        s.picole(T, 1 - .05 * math.sin(math.pi * clamp((t - 1.55) / .3)), inc)
        s.no_picole(T, 1 - .05 * math.sin(math.pi * clamp((t - 1.55) / .3)), inc, .5 * inc, -.38 + .35 * suave((t - 1.0) / .5), sway=(-.6 * inc + .04 * math.sin(4 * t), .02))
        az, el, di, al = s.CAM0
        k = 1 - suave(t / dur)
        s.mira(az + 6 * k, el - 1 * k, di - 1.0 * k, (al[0], 0, al[2]))


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
