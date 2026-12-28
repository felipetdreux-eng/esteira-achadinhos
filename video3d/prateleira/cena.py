"""Prateleira de metal expansível em 3D. Reusa ../alho/cena.py (que traz manga, cereja e potes)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
from mathutils import Euler, Quaternion, Vector

_e = importlib.util.spec_from_file_location("alho3d", Path(__file__).resolve().parents[1] / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K, G = H.B, H.K, H.G
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio

FPS = 30
TOTAL = 366
CORTES = [("A", 0.0), ("B", 3.4), ("C", 5.4), ("D", 7.8)]
PROF, ALTP, PAINEL = 1.10, .90, 1.80     # 27 cm de fundo, 22 de altura; cada metade
c_ = lambda r, z: (2 * r, 2 * r, r, z)


def bump(m, escala, forca, dist, faixas=False):
    nt = m.node_tree
    co, tx, bu = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexWave" if faixas else "ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tx.inputs["Scale"].default_value = escala
    if faixas:
        tx.inputs["Distortion"].default_value = 1.2
    nt.links.new(co.outputs["Object"], tx.inputs["Vector"])
    nt.links.new(tx.outputs[1] if faixas else tx.outputs[0], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = forca, dist
    nt.links.new(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m


def materiais():
    M = {}
    M["metal"] = mat("metal", (.012, .012, .014), .34, Metallic=.35, Coat_Weight=.5, Coat_Roughness=.18)
    M["paraf"] = mat("paraf", (.55, .56, .58), .25, Metallic=1.0)
    m = mat("madeira", (.62, .37, .17), .42, Coat_Weight=.15, Coat_Roughness=.25)
    nt = m.node_tree
    co, mp, no, rp = (nt.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeValToRGB"))
    mp.inputs["Scale"].default_value = (1.2, 1.2, 14)
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 2.2, 6
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .32, .70
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (.47, .25, .105, 1), (.68, .43, .21, 1)
    nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs[0], no.inputs["Vector"])
    nt.links.new(no.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    M["madeira"] = m
    for n, c in dict(creme=(.86, .74, .56), terra=(.62, .17, .07), verde=(.20, .34, .19), rosa=(.84, .36, .34), azul=(.05, .13, .30), branco=(.88, .87, .84)).items():
        M["r_" + n] = bump(mat("r_" + n, c, .92, Sheen_Weight=.35), 26, .35, .012, True)
        M["l_" + n] = mat("l_" + n, c, .14, Coat_Weight=.9, Coat_Roughness=.05)
    M["palha"] = mat("palha", (.66, .40, .15), .7)
    M["inox"] = mat("inox", (.68, .69, .71), .2, Metallic=1.0)
    M["terra"] = mat("terrav", (.06, .035, .02), .95)
    M["folha"], M["nerv"] = mat("folhap", (.04, .24, .05), .35, Coat_Weight=.4), mat("nervp", (.20, .42, .12), .4)
    return M


class Prateleira:
    def __init__(s, M):
        s.r = vazio("prat")
        s.r.rotation_mode = "QUATERNION"
        s.lados = []
        for l in (-1, 1):
            v = vazio("lado", s.r)
            z = ALTP - (.0 if l < 0 else .034)
            x1 = PAINEL * (1 if l < 0 else -1)          # vai da ponta (0) pra dentro
            xs, ys = sorted((0, x1)), PROF / 2
            b = .045
            H.caixas("moldura", [((xs[0] + xs[1]) / 2, -ys + b / 2, z, PAINEL, b, .032), ((xs[0] + xs[1]) / 2, ys - b / 2, z, PAINEL, b, .032),
                                 (xs[0] + b / 2, 0, z, b, PROF, .032), (xs[1] - b / 2, 0, z, b, PROF, .032)], M["metal"], v)
            nx, ny, ps = 24, 15, .013
            H.caixas("tela", [(xs[0] + PAINEL * i / nx, 0, z, ps, PROF - .04, ps) for i in range(1, nx)] +
                     [((xs[0] + xs[1]) / 2, -ys + PROF * j / ny, z, PAINEL - .04, ps, ps) for j in range(1, ny)], M["metal"], v)
            px = -l * .035
            H.caixas("pe", [(px, -ys + .035, z / 2 - .016, .070, .040, z - .03), (px, ys - .035, z / 2 - .016, .070, .040, z - .03), (px, 0, .018, .070, PROF - .05, .036)], M["metal"], v)
            for y in (-1, 1):
                H.loft("paraf", [c_(.026, z + .014), c_(.026, z + .024), c_(.018, z + .032)], M["paraf"], v, liso=30).location = (-l * .075, y * (ys - .075), 0)
            s.lados.append(v)
        s.larg(2.0)

    def larg(s, w):
        s.lados[0].location.x, s.lados[1].location.x = -w / 2, w / 2

    def pecas(s):
        return [o for o in s.r.children_recursive if o.type == "MESH"]


class Item:
    """Coisa que cai no lugar: base em z=0."""

    def __init__(s, nome):
        s.r = vazio(nome)
        s.r.rotation_mode = "QUATERNION"

    def pecas(s):
        return [o for o in s.r.children_recursive if o.type == "MESH"]

    def poe(s, t, t0, loc, giro=0, h=3.2, g=30.0, esc=1.0):
        """Cai de h e chega em t0, com amasso e um quique."""
        tq = math.sqrt(2 * h / g)
        d = t - t0
        vis = d > -tq
        for o in s.pecas():
            o.hide_render = not vis
        z, am = 0, 1
        if d < 0:
            z, am = g / 2 * (tq + d) * -(tq + d) + h, 1.05
        else:
            am = 1 - .20 * math.exp(-d * 11) * math.cos(d * 34)
            z = max(0, .9 * d - 13 * d * d) if d < .08 else 0
        s.r.location = Vector(loc) + Vector((0, 0, z))
        s.r.scale = (esc / math.sqrt(am), esc / math.sqrt(am), esc * am)
        s.r.rotation_quaternion = Quaternion((0, 0, 1), giro + (.5 * min(0, d) if d < 0 else 0))


def roupa(M, cor, w=.98, d=.80, sem=0):
    it, rnd = Item("roupa"), random.Random(sem)
    f1, f2, f3 = (rnd.uniform(0, 6) for _ in range(3))
    for k in range(2):
        z0, e = .088 * k, .096
        L = []
        for i in range(9):
            a = math.pi * i / 8
            ins = .045 * (1 - math.sin(a) ** .6)
            L.append((w - 2 * ins - .015 * k, d - 2 * ins - .02 * k, .10, z0 + e / 2 - e / 2 * math.cos(a)))
        o = H.loft("dobra", L, M["r_" + cor], it.r, liso=180)
        for v in o.data.vertices:
            x, y, z = v.co
            v.co.z += .010 * math.sin(x * 5 + f1 + k) * math.sin(y * 6 + f2)
            v.co.x += .012 * math.sin(y * 7 + f3 + 2 * k)
            v.co.y += .014 * math.sin(x * 6 + f1) - (.012 if k else 0)
    return it


def louca(M, qual, cor):
    it = Item(qual)
    m = M["l_" + cor]
    if qual == "panela":
        H.loft("corpo", [c_(.36, 0), c_(.42, .03), c_(.44, .10), c_(.44, .40), c_(.455, .42), c_(.42, .43), c_(.41, .12), c_(.34, .05)], m, it.r, liso=50)
        H.loft("tampa", [c_(.45, .425), c_(.452, .445), c_(.36, .50), c_(.18, .535), c_(.05, .54), c_(.045, .57), c_(.075, .60), c_(.07, .635), c_(.02, .645)], m, it.r, liso=50)
        for l in (-1, 1):
            K.tubo("alca", [(l * (.43 + .11 * math.sin(math.pi * k / 10)), -.13 + .26 * k / 10, .32) for k in range(11)], .024, m, it.r)
    elif qual == "caneca":
        H.loft("corpo", [c_(.13, 0), c_(.155, .015), c_(.165, .05), c_(.165, .33), c_(.158, .34), c_(.150, .33), c_(.150, .05), c_(.12, .03)], m, it.r, liso=50)
        K.tubo("asa", [(.155 + .11 * math.sin(math.pi * k / 12), 0, .07 + .20 * k / 12) for k in range(13)], .022, m, it.r)
    elif qual in ("pratos", "tigelas"):
        for k in range(5 if qual == "pratos" else 3):
            if qual == "pratos":
                p, z = [c_(.20, 0), c_(.25, .012), c_(.40, .055), c_(.405, .066), c_(.39, .066), c_(.25, .028), c_(.18, .024)], .042 * k
            else:
                p, z = [c_(.13, 0), c_(.15, .02), c_(.25, .10), c_(.30, .21), c_(.295, .218), c_(.28, .21), c_(.23, .11), c_(.13, .04)], .085 * k
            H.loft(qual, p, M["l_" + (cor if k % 2 == 0 else "branco")], it.r, liso=60).location.z = z
    elif qual == "cesto":
        n, nl, V = 96, 40, []
        for j in range(nl + 1):
            z = .52 * j / nl
            for i in range(n):
                a = math.tau * i / n
                r = (.37 + .05 * z) * (1 + .030 * math.sin(16 * a + math.pi * (j // 4)) * abs(math.sin(math.pi * j / 4)) ** .5)
                V.append((r * 1.25 * math.cos(a), r * math.sin(a), z))
        F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(nl) for i in range(n)] + [tuple(reversed(range(n)))]
        o = obj("cesto", V, F, M["palha"], 180)
        o.modifiers.new("s", "SOLIDIFY").thickness = -.03
        o.parent = it.r
        K.tubo("borda", [(.395 * 1.25 * math.cos(math.tau * k / 48), .395 * math.sin(math.tau * k / 48), .52) for k in range(49)], .030, M["palha"], it.r)
        H.loft("pano", [(.86, .68, .3, .40), (.84, .66, .3, .52), (.62, .48, .22, .585), (.2, .15, .07, .60)], M["r_branco"], it.r, liso=180)
    elif qual == "planta":
        H.loft("vaso", [c_(.15, 0), c_(.17, .02), c_(.21, .30), c_(.225, .31), c_(.225, .36), c_(.195, .36), c_(.19, .31)], m, it.r, liso=50)
        H.loft("terra", [c_(.19, .30), c_(.19, .325)], M["terra"], it.r)
        rnd = random.Random(3)
        for k in range(15):
            f = G.folha(M, rnd.uniform(.38, .58), .10, k)
            f.parent = it.r
            f.rotation_mode = "QUATERNION"
            f.location = (0, 0, .33)
            f.rotation_quaternion = Quaternion((0, 0, 1), k * 2.4) @ Quaternion((0, 1, 0), -rnd.uniform(.35, 1.25))
    return it


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.040, .098, .070, 1)
    nt["Roughness"].default_value = .4
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .96, .88, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .92, .62), 300
    l["contra"].color, l["lado"].color = (1, .90, .76), (1, .95, .90)
    l["chave"].energy, l["frente"].energy = 560, 330


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.p = Prateleira(M)
        # armário aberto (vão de 3,5 x 2,65)
        s.arm = vazio("arm")
        W, A, P, e = 3.5, 2.72, 1.55, .13
        s.am = [H.caixas("arm", [t], M["madeira"], s.arm) for t in ((-W / 2 - e / 2, 0, A / 2, e, P, A + 2 * e), (W / 2 + e / 2, 0, A / 2, e, P, A + 2 * e), (0, 0, -e / 2, W, P, e), (0, 0, A + e / 2, W, P, e), (0, P / 2 - .03, A / 2, W, .05, A))]
        for o in s.am:
            b = o.modifiers.new("b", "BEVEL")
            b.width, b.segments = .02, 3
        s.arm.location = (0, 0, .62)
        s.pes = [H.loft("pearm", [c_(.05, 0), c_(.075, .5)], M["metal"], None) for _ in range(4)]
        for o, (x, y) in zip(s.pes, ((-1.6, -.6), (1.6, -.6), (-1.6, .6), (1.6, .6))):
            o.location = (x, y, 0)
        cores = ["creme", "terra", "verde", "rosa", "azul", "branco"]
        s.baixo = [(roupa(M, c, sem=i), (-.92, -.05, .165 * i)) for i, c in enumerate(("azul", "creme", "terra"))] + \
                  [(roupa(M, c, sem=9 + i), (.12, -.05, .165 * i)) for i, c in enumerate(("branco", "verde", "rosa", "creme"))]
        s.cesto = louca(M, "cesto", "creme")
        s.cima = [(roupa(M, c, sem=20 + i), (-1.0, -.05, .175 * i)) for i, c in enumerate(("rosa", "branco", "verde", "creme", "terra"))] + \
                 [(roupa(M, c, sem=30 + i), (.08, -.05, .175 * i)) for i, c in enumerate(("creme", "azul", "rosa", "branco"))]
        s.planta = louca(M, "planta", "branco")
        s.coz = [(louca(M, "panela", "terra"), (-.62, 0, 0)), (louca(M, "tigelas", "verde"), (.45, -.05, 0)), (louca(M, "pratos", "rosa"), (-.72, 0, ALTP + .02)),
                 (louca(M, "caneca", "azul"), (.02, -.22, ALTP + .02)), (louca(M, "caneca", "creme"), (.10, .26, ALTP + .02)), (louca(M, "caneca", "terra"), (.44, -.20, ALTP + .02)),
                 (louca(M, "planta", "verde"), (.98, .05, ALTP - .01))]
        s.itens = [i for i, _ in s.baixo + s.cima + s.coz] + [s.cesto, s.planta]

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in [*s.p.pecas(), *s.am, *s.pes, *[o for i in s.itens for o in i.pecas()]]:
            o.hide_render = True
        s.p.r.location, s.p.r.rotation_quaternion, s.p.r.scale = (0, 0, 0), Quaternion(), (1, 1, 1)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=1.6):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def tomadaA(s, t):
        """Armário com metade vazia; a prateleira cai e nasce um andar novo."""
        z0, ti = .62, .62
        s.liga([*s.am, *s.pes, *s.p.pecas()])
        for i, (x, y, z) in s.baixo:
            i.poe(9, 0, (x, y, z0 + z))
        s.cesto.poe(9, 0, (1.18, -.02, z0), .1, esc=.92)
        s.p.larg(3.3)
        if t < ti:
            q = clamp((t - .30) / (ti - .30))
            z = 1.05 * (1 - q * q) + .04 * math.sin(t * 9) * (1 - q)
            rot = Euler((math.radians(-9) * (1 - q), math.radians(4) * (1 - q), 0)).to_quaternion()
        else:
            d = t - ti
            z = max(0, 1.3 * d - 13 * d * d) if d < .1 else 0
            rot = Quaternion()
        s.p.r.location, s.p.r.rotation_quaternion = (0, -.03, z0 + z), rot
        topo = z0 + ALTP + .02
        for k, (i, (x, y, z)) in enumerate(s.cima):
            i.poe(t, 1.05 + .17 * k + (.10 if k > 4 else 0), (x, y, topo + z), h=1.75 - z)
        s.planta.poe(t, 2.75, (1.12, .02, topo), h=1.2, esc=1.15)
        k = suave(t / 3.4)
        tr = .05 * math.exp(-max(0, t - ti) * 10) * math.sin((t - ti) * 80) if t > ti else 0
        s.mira(-15 + 24 * k, 9 - 2 * k, 13.9 - 1.3 * k, (0, 0, 2.12 - .10 * k + tr), 62)

    def tomadaB(s, t):
        """Cai no chão, firme, e gira mostrando a tela de metal."""
        s.liga(s.p.pecas())
        s.p.larg(2.35)
        ti = .24
        d = t - ti
        z = 2.4 * (1 - clamp(t / ti) ** 2) if t < ti else max(0, 1.9 * d - 13 * d * d) if d < .146 else 0
        s.p.r.location = (0, 0, z)
        s.p.r.rotation_quaternion = Quaternion((0, 0, 1), -.75 + .75 * t)
        k = suave(t / 2)
        tr = .06 * math.exp(-max(0, d) * 10) * math.sin(d * 85) if d > 0 else 0
        s.mira(-6 + 10 * k, 30 - 13 * k, 8.8 - 1.0 * k, (0, 0, .62 + tr), 62, 3 - 3 * k, .5, 1.0)

    LARG = ((.0, 2.0), (.22, 3.4), (.95, 2.25), (1.45, 2.9), (1.9, 3.4))

    def largura(s, t):
        w = s.LARG[0][1]
        for (ta, a), (tb, b) in zip(s.LARG, s.LARG[1:]):
            if t >= tb:
                w = a + (b - a) * B.mola((t - tb) * 1.7, 6, 1.2)
        return w

    def tomadaC(s, t):
        """Estica e encolhe."""
        s.liga(s.p.pecas())
        s.p.larg(max(1.9, s.largura(t)))
        k = suave(t / 2.4)
        s.mira(-20 + 26 * k, 27 - 3 * k, 11.5 - .3 * k, (0, 0, .55), 62, 0, .4, 2.0)

    def tomadaD(s, t):
        """Na cozinha: tudo cai no lugar no ritmo."""
        s.liga(s.p.pecas())
        s.p.larg(2.72)
        pulo = 0
        d = t - 2.75
        if 0 < d < .42:
            pulo = .32 * math.sin(math.pi * d / .42)
        s.p.r.location = (0, 0, pulo)
        for k, (i, (x, y, z)) in enumerate(s.coz):
            i.poe(t, .12 + .26 * k, (x, y, z), giro=.4 * k, h=3.0)
            if d > 0:
                e = d - (.05 if z > .5 else .02)
                a = .52 if z > .5 else .34
                p = a * math.sin(math.pi * clamp(e / .5)) if 0 < e < .5 else 0
                i.r.location.z += p
                q = 1 - .13 * math.exp(-(e - .5) * 11) * math.cos((e - .5) * 34) if e > .5 else 1
                i.r.scale = (1 / math.sqrt(q), 1 / math.sqrt(q), q)
        k = sai(t / 4.4, 1.4)
        s.mira(24 - 40 * k, 17 - 3 * k, 9.9 - .7 * k, (0, 0, .92), 62)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
