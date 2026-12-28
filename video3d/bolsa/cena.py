"""Bolsa impermeável de praia em 3D. Reusa ../alho/cena.py (que traz manga, cereja e potes)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
from mathutils import Euler, Quaternion, Vector

_e = importlib.util.spec_from_file_location("alho3d", Path(__file__).resolve().parents[1] / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K = H.B, H.K
clamp, suave, sai, mat, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 426
CORTES = [("A", 0.0), ("B", 2.6), ("C", 5.4), ("D", 7.2), ("E", 10.1)]
CORES = dict(rosa=(.95, .10, .42), laranja=(1, .20, .01), preto=(.03, .03, .035), roxo=(.22, .05, .75), ciano=(.02, .50, .90), amarelo=(1, .62, .0), verde=(.22, .85, .02), azul=(.01, .07, .85))
AGUA = (3.1, 1.9, 2.75)
NIVEL = 2.42


def alfa(nome, cor, a, rough=.12):
    return mat(nome, cor, rough, Alpha=a, Coat_Weight=1.0, Coat_Roughness=.05)


def materiais():
    M = {}
    for n, c in CORES.items():
        k = .62 if n == "preto" else .40
        M["f_" + n], M["b_" + n] = alfa("f_" + n, c, k), alfa("b_" + n, c, min(.95, k + .40))
    M["fita"] = mat("fita", (.012, .012, .014), .75, Sheen_Weight=.3)
    M["plast"] = mat("plast", (.015, .015, .018), .3, Coat_Weight=.5)
    M["corpo"] = mat("corpo", (.03, .035, .05), .22, Metallic=.6, Coat_Weight=.6)
    m = mat("tela", (0, 0, 0), .05, Coat_Weight=1.0)
    nt = m.node_tree
    co, sp, rp, p = (nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB"), nt.nodes["Principled BSDF"])
    ad = nt.nodes.new("ShaderNodeMath")
    ad.operation, ad.inputs[1].default_value = "ADD", .5
    nt.links.new(co.outputs["Object"], sp.inputs[0])
    nt.links.new(sp.outputs[0], ad.inputs[0])
    nt.links.new(ad.outputs[0], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].color, e[1].color = (.02, .10, .90, 1), (1, .30, .10, 1)
    e.new(.5).color = (.55, .06, .85, 1)
    nt.links.new(rp.outputs[0], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = 1.5
    M["tela"] = m
    M["icone"] = mat("icone", (1, 1, 1), .4, Emission_Color=(1, 1, 1, 1), Emission_Strength=2.2)
    M["metal"] = mat("metalk", (.80, .56, .22), .2, Metallic=1.0)
    M["cartao"] = mat("cartao", (.02, .30, .28), .25, Coat_Weight=.6)
    M["ouro"] = mat("ouro", (.95, .70, .25), .2, Metallic=1.0)
    M["agua"] = mat("agua", (.70, .95, 1.0), .0, True, Transmission_Weight=1.0, IOR=1.33)
    M["bolha"] = mat("bolha", (1, 1, 1), .02, Alpha=.32, Coat_Weight=1.0)
    M["areia"] = mat("areia", (.80, .52, .24), .95)
    return M


def deitado(nome, w, h, r, y0, y1, m, pai, ch=.02):
    """Placa arredondada em pé (plano xz), de y0 a y1."""
    V, F, n = [], [], 0
    for q, y in ((ch, y0), (0, y0 + ch), (0, y1 - ch), (ch, y1)):
        p = B.rr(w - 2 * q, h - 2 * q, max(.004, r - q), 10)
        n = len(p)
        V += [(x, y, z) for x, z in p]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(3) for j in range(n)]
    F += [tuple(range(n)), tuple(reversed(range(3 * n, 4 * n)))]
    o = obj(nome, V, F, m, 40)
    o.parent = pai
    bpy.context.view_layer.objects.active = o
    return o


def fita(nome, pts, larg, m, pai, eixo=(0, 0, 1)):
    V, F, e = [], [], Vector(eixo or (0, 0, 1)) * larg / 2
    for k, p in enumerate(pts):
        if eixo is None:  # largura no plano da frente, perpendicular ao caminho
            d = Vector(pts[min(k + 1, len(pts) - 1)]) - Vector(pts[max(k - 1, 0)])
            e = Vector((-d.z, 0, d.x)).normalized() * larg / 2
        V += [tuple(Vector(p) - e), tuple(Vector(p) + e)]
    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)]
    o = obj(nome, V, F, m, 180)
    o.modifiers.new("s", "SOLIDIFY").thickness = .022
    o.parent = pai
    return o


def celular(M, pai):
    r = vazio("cel", pai)
    r.rotation_mode = "QUATERNION"
    deitado("corpo", 1.18, .60, .10, -.036, .036, M["corpo"], r)
    deitado("tela", 1.12, .54, .075, -.041, -.030, M["tela"], r, .003)
    deitado("ilha", .035, .15, .017, -.044, -.038, M["corpo"], r, .001).location.x = -.50
    for i in range(3):
        deitado("ic", .10, .10, .03, -.045, -.040, M["icone"], r, .001).location = (.44, 0, -.16 + .16 * i)
    deitado("hora", .11, .26, .02, -.045, -.040, M["icone"], r, .001).location = (-.20, 0, 0)
    return r


def chave(M, pai):
    r = vazio("chave", pai)
    r.rotation_mode = "QUATERNION"
    K.tubo("aro", [(.13 * math.cos(math.tau * k / 32), 0, .13 * math.sin(math.tau * k / 32)) for k in range(33)], .034, M["metal"], r)
    K.tubo("haste", [(0, 0, -.13), (0, 0, -.52)], .028, M["metal"], r)
    H.caixas("dentes", [(.055, 0, -.36, .09, .035, .045), (.045, 0, -.44, .07, .035, .04), (.06, 0, -.50, .10, .035, .04)], M["metal"], r)
    return r


def cartao(M, pai):
    r = vazio("cartao", pai)
    r.rotation_mode = "QUATERNION"
    deitado("card", .74, .47, .05, -.012, .012, M["cartao"], r, .004)
    deitado("chip", .12, .09, .02, -.017, -.010, M["ouro"], r, .001).location = (-.22, 0, .04)
    deitado("faixa", .40, .03, .012, -.016, -.010, M["icone"], r, .001).location = (.05, 0, -.13)
    return r


class Bolsa:
    """Centro na origem, frente pra -y."""
    W, A = 2.35, 1.62

    def __init__(s, M, cor="rosa", coisas=True, alca="baixo", tampa=True):
        s.r = vazio("bolsa")
        s.r.rotation_mode = "QUATERNION"
        f, b = M["f_" + cor], M["b_" + cor]
        # almofada: anéis do contorno até o meio, frente e costas
        aneis = [1, .985, .955, .93, .88, .80, .68, .52, .34, .16]
        for l in (-1, 1):
            V, F, n = [], [], 0
            for q in aneis:
                pw, pa = s.W - s.A * (1 - q), s.A * q
                p = B.rr(max(.05, pw), max(.05, pa), .13 * q + .02, 12)
                n = len(p)
                for x, z in p:
                    g = .0 if q > .94 else (1 - ((q - 0) / .94) ** 5)
                    alto = clamp((.50 - z) / .40) * .75 + .25
                    V.append((x, l * (.010 + .150 * g * alto + .004 * math.sin(x * 9 + z * 5) * g), z))
            F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(aneis) - 1) for j in range(n)]
            F.append(tuple(range((len(aneis) - 1) * n, len(aneis) * n)))
            if l > 0:
                F = [tuple(reversed(x)) for x in F]
            obj("pele", V, F, f, 180).parent = s.r
        # costura e bordas mais grossas
        P = [(x, 0, z) for x, z in B.rr(s.W - .03, s.A - .03, .13, 12)]
        K.tubo("borda", P + P[:1], .026, b, s.r)
        # fecho: três trilhos e a dobra
        s.fecho = vazio("fecho", s.r)
        for k, z in enumerate((.50, .59, .68)):
            K.tubo("trilho", [(-s.W / 2 + .10, -.035, z), (s.W / 2 - .10, -.035, z)], .021, b, s.r)
        if tampa:
            deitado("dobra", s.W - .55, .15, .07, -.115, -.055, b, s.fecho).location.z = .355
        # orelhas e argolas
        for l in (-1, 1):
            V = [(l * (s.W / 2 - .02), -.02, .66), (l * (s.W / 2 + .20), -.02, .56), (l * (s.W / 2 + .20), -.02, .26), (l * (s.W / 2 - .02), -.02, .10)]
            V += [(x, .02, z) for x, _, z in V]
            F = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
            o = obj("orelha", V, F, b, 0)
            o.parent = s.r
            m = o.modifiers.new("b", "BEVEL")
            m.width, m.segments = .015, 2
            x = l * (s.W / 2 + .26)
            q = [(x - l * .06, 0, .27), (x + l * .06, 0, .27), (x + l * .06, 0, .55), (x - l * .06, 0, .55), (x - l * .06, 0, .27)]
            K.tubo("argola", q, .024, M["plast"], s.r)
        x = s.W / 2 + .30
        if alca == "baixo":
            for l in (-1, 1):
                fita("alca", K.bez((l * x, .0, .41), (l * (x + .42), .10, .02), (l * (x - .22), .30, -.52), 22), .15, M["fita"], s.r, (l * .25, 0, .97))
        elif alca == "cima":
            fita("alca", [(-x * math.cos(math.pi * k / 40) * (1 + .10 * math.sin(math.pi * k / 40)), .0, .41 + 2.6 * math.sin(math.pi * k / 40)) for k in range(41)], .12, M["fita"], s.r, None)
            for l in (-1, 1):
                H.caixas("regul", [(l * x * .985, 0, 1.15, .06, .20, .16)], M["plast"], s.r)
        s.it = {}
        if coisas:
            s.it = dict(cel=celular(M, s.r), chave=chave(M, s.r), cartao=cartao(M, s.r))
            s.lugar()
        s.pecas_ = [o for o in s.r.children_recursive if o.type == "MESH"]

    CASA = dict(cel=((-.44, -.03, -.36), 0), cartao=((.62, .05, -.02), .10), chave=((.70, -.06, -.10), .35))

    def lugar(s):
        for k, (p, a) in s.CASA.items():
            s.it[k].location, s.it[k].rotation_quaternion = p, Quaternion((0, 1, 0), a)

    def pecas(s):
        return s.pecas_


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.006, .235, .33, 1)
    nt["Roughness"].default_value = .5
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.80, .93, 1, 1), .55
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.45, .95, 1), 420
    l["contra"].color, l["lado"].color = (1, .97, .90), (.90, .97, 1)
    l["chave"].energy = 560


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.b, s.bc = Bolsa(M), Bolsa(M, alca="cima")
        s.agua, s.forma = B.agua_malha(M, AGUA)
        rnd = random.Random(4)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1)
        o = bpy.context.object
        bola = o.data
        bola.shade_smooth()
        bpy.data.objects.remove(o)
        def esfera(nome, m):
            me = bola.copy()
            me.materials.append(m)
            return me
        ga, bo = esfera("g", M["agua"]), esfera("b", M["bolha"])
        s.gotas = []
        for i in range(230):
            o = poe_malha("gota", ga, None, None)
            a, e = rnd.uniform(0, math.tau), rnd.random()
            s.gotas.append(dict(o=o, a=a, r0=rnd.uniform(.35, 1.15), v=rnd.uniform(.6, 3.0), vz=rnd.uniform(2.2, 7.6) * (1 - .25 * e), r=rnd.uniform(.018, .062) * (1 if i % 9 else 1.6), t=rnd.uniform(0, .07)))
        s.bolhas = []
        for i in range(120):
            o = poe_malha("bolha", bo, None, None)
            s.bolhas.append(dict(o=o, x=rnd.uniform(-1.15, 1.15), y=rnd.uniform(-.62, .62), z=rnd.uniform(.2, 1.5), v=rnd.uniform(.7, 1.8), r=rnd.uniform(.012, .045), f=rnd.uniform(0, 6), t=rnd.uniform(0, .5)))
        # pingos escorrendo na cena C
        s.pingos = []
        for i in range(70):
            o = poe_malha("pingo", ga, None, None)
            s.pingos.append(dict(o=o, x=rnd.uniform(-1.1, 1.1), t=rnd.uniform(-.7, 1.7), r=rnd.uniform(.016, .036), y=rnd.uniform(-.12, .12)))
        s.varias = [Bolsa(M, c, coisas=c == "rosa") for c in ("laranja", "ciano", "verde", "roxo", "rosa", "amarelo", "azul", "preto")]

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in [s.agua, *s.b.pecas(), *s.bc.pecas(), *[g["o"] for g in s.gotas + s.bolhas + s.pingos], *[o for b in s.varias for o in b.pecas()]]:
            o.hide_render = True
        s.b.lugar()
        s.b.fecho.rotation_euler = (0, 0, 0)
        s.b.fecho.location = (0, 0, 0)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.5, f=1.8):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    TI = .55   # instante em que toca a água

    def mergulho(s, t):
        """Altura e inclinação da bolsa: cai, afunda, sobe e fica boiando."""
        ti = s.TI
        if t < ti:
            u = clamp((t - .12) / (ti - .12))
            return 4.35 - (4.35 - NIVEL - .55) * u * u, .16 * (1 - u), 0
        d = t - ti
        z = 1.30 + (NIVEL + .55 - 1.30) * math.exp(-d * 6.5) - .34 * math.exp(-d * 1.9) * math.sin(d * 5.2) + .04 * math.sin(d * 2.4)
        return z, -.20 * math.exp(-d * 1.4) * math.sin(d * 4.2), .10 * math.sin(d * 1.7)

    def agua_em(s, t):
        s.agua.hide_render = False
        d = t - s.TI
        s.forma(t, NIVEL, .16 if d < 0 else .22 + 2.3 * math.exp(-d * 2.0) * clamp(d * 14))

    def tomadaA(s, t):
        """Bolsa com o celular cai no cubo de água."""
        s.liga(s.b.pecas())
        s.agua_em(t)
        z, inc, gi = s.mergulho(t)
        s.b.r.location = (0, 0, z)
        s.b.r.rotation_quaternion = Quaternion((0, 0, 1), gi) @ Quaternion((0, 1, 0), inc) @ Quaternion((1, 0, 0), .12 * inc)
        s.b.r.scale = (.98,) * 3
        d = t - s.TI
        for g in s.gotas:
            q = d - g["t"]
            if q < 0:
                continue
            h = NIVEL + .05 + g["vz"] * q - 8.5 * q * q
            r = g["r0"] + g["v"] * q * .55
            x, y = r * math.cos(g["a"]) * 1.15, r * math.sin(g["a"]) * .72
            dentro = abs(x) < AGUA[0] * .47 and abs(y) < AGUA[1] * .47
            if h < (NIVEL if dentro else .03):
                if dentro or q > 2.0:
                    continue
                h = .012
                esc = (g["r"] * 1.7, g["r"] * 1.7, g["r"] * .35)
            else:
                esc = (g["r"],) * 3
            g["o"].hide_render = False
            g["o"].location, g["o"].scale = (x, y, h), esc
        s.solta_bolhas(d, 1.0)
        k = suave(t / 2.6)
        tr = .05 * math.exp(-max(0, d) * 8) * math.sin(d * 80) if d > 0 else 0
        s.mira(-20 + 20 * k, 13 - 4 * k, 15.0 - 3.4 * k, (0, 0, 3.20 - 1.50 * k + tr), 62, 0, .9, 2.4)

    def solta_bolhas(s, d, q):
        for b in s.bolhas:
            e = d - b["t"] * .4
            if e < 0:
                continue
            z = b["z"] + (b["v"] * e) % 2.0
            if z > NIVEL - .12 or (d > 1.4 and b["r"] > .03):
                continue
            b["o"].hide_render = False
            b["o"].location = (b["x"] + .05 * math.sin(e * 6 + b["f"]), b["y"] - .25, z)
            b["o"].scale = (b["r"], b["r"], b["r"] * .85)

    def tomadaB(s, t):
        """De perto, debaixo d'água: tela acesa e tudo seco."""
        s.liga(s.b.pecas())
        s.agua_em(t + 2.6)
        z, inc, gi = s.mergulho(t + 2.6)
        s.b.r.location = (0, -.12, z)
        s.b.r.rotation_quaternion = Quaternion((0, 0, 1), gi + .16 * math.sin(t * 1.5)) @ Quaternion((0, 1, 0), inc)
        s.b.r.scale = (.98,) * 3
        s.solta_bolhas(t + 1.0, .6)
        k = suave(t / 2.4)
        s.mira(15 - 27 * k, 5 + 3 * k, 11.2 - 1.5 * k, (0, 0, 1.30), 62, 2 - 3 * k, .9, 2.4)

    def tomadaC(s, t):
        """Pendurada na alça, balançando e pingando."""
        s.liga(s.bc.pecas())
        topo = Vector((0, 0, 5.1))
        a = .42 * math.exp(-t * .75) * math.cos(t * 4.6)
        q = Quaternion((0, 1, 0), a) @ Quaternion((0, 0, 1), -.45 + .45 * t)
        s.bc.r.location = topo + Quaternion((0, 1, 0), a) @ Vector((0, 0, -3.05))
        s.bc.r.rotation_quaternion = q
        s.bc.r.scale = (1, 1, 1)
        for p in s.pingos:
            e = t - p["t"]
            if e < 0:
                continue
            z = s.bc.r.location.z - .80 - 8.5 * e * e
            if z < .02:
                continue
            p["o"].hide_render = False
            p["o"].location = (p["x"] + s.bc.r.location.x, p["y"], z)
            p["o"].scale = (p["r"], p["r"], p["r"] * (1 + min(1.4, e * 3)))
        k = suave(t / 2)
        s.mira(-12 + 20 * k, 7, 13.0 - .8 * k, (0, 0, 3.05), 62, 0, .5, 1.6)

    def tomadaD(s, t):
        """Celular, chave e cartão caem dentro; o fecho corre."""
        s.liga(s.b.pecas())
        am, z = 1, 0
        for k, (n, ti) in enumerate((("cel", .55), ("chave", 1.20), ("cartao", 1.62))):
            p, a = s.b.CASA[n]
            d = t - ti
            if d < 0:
                h = 2.7 * (1 - clamp((t - ti + .36) / .36) ** 2)
                v = t > ti - .36
            else:
                h, v = max(0, .8 * d - 12 * d * d), True
                am -= .07 * math.exp(-d * 9) * math.cos(d * 30)
            s.b.it[n].location = Vector(p) + Vector((0, 0, h))
            s.b.it[n].rotation_quaternion = Quaternion((0, 1, 0), a + .9 * h * (.3 if n == "cel" else 1))
            for o in s.b.it[n].children_recursive:
                o.hide_render = not v
        ab = 1 - suave((t - 2.05) / .30)
        s.b.fecho.location = (0, -.25 * ab, .75 * ab)
        d = t - 2.35
        if d > 0:
            am -= .09 * math.exp(-d * 9) * math.cos(d * 30)
        s.b.r.scale = (1 / math.sqrt(am), 1, am)
        s.b.r.location = (0, 0, .86)
        s.b.r.rotation_quaternion = Quaternion((1, 0, 0), -.13)
        k = suave(t / 2.8)
        s.mira(-15 + 26 * k, 14 - 4 * k, 11.4 - .7 * k, (0, 0, 1.35 - .15 * k), 62, 0, .4, 1.4)

    def tomadaE(s, t):
        """As cores pipocam numa parede de bolsas."""
        for k, b in enumerate(s.varias):
            t0 = .06 + .10 * k
            u = B.mola(max(0, t - t0) * 1.5, 5.5, 1.3) if t > t0 else 0
            for o in b.pecas():
                o.hide_render = u <= 0
            c, l = k % 2, k // 2
            pulso = 1 + .05 * math.sin(max(0, t - 1.2) * 6 - k * .8) * clamp((t - 1.2) / .3)
            b.r.scale = (max(.01, .50 * u * pulso),) * 3
            b.r.location = (-.83 + 1.66 * c, .25 * math.sin(k * 2.1), 4.35 - 1.12 * l + .05 * math.sin(t * 3 + k))
            b.r.rotation_quaternion = Quaternion((0, 0, 1), .25 * math.sin(t * 2.2 + k * 1.3)) @ Quaternion((0, 1, 0), (-1) ** k * .10 + .05 * math.sin(t * 2.6 + k))
        k = sai(t / 4.1, 1.4)
        s.mira(14 - 24 * k, 5, 11.6 - .7 * k, (0, 0, 2.62), 62, 0, .3, 2.0)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
