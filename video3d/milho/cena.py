"""Debulhador de milho em 3D. Reusa ../alho/cena.py (que traz manga, cereja e potes)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector

_e = importlib.util.spec_from_file_location("alho3d", Path(__file__).resolve().parents[1] / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K, G = H.B, H.K, H.G
clamp, suave, sai, mat, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 360
CORTES = [("A", 0.0), ("B", 3.75), ("C", 5.75), ("D", 7.9)]
NC, NL, ALT = 18, 31, 3.95      # colunas, linhas, altura da espiga
RS = .44                        # raio do sabugo
FAIXA = math.radians(49)


def perfil(z):
    u = z / ALT
    return (.90 + .10 * suave(u / .25)) * (1 - .68 * clamp((u - .52) / .48) ** 2.3)


def materiais():
    M = {}
    for i, c in enumerate(((.92, .50, .012), (.95, .58, .03), (.88, .43, .006))):
        M[f"grao{i}"] = mat(f"grao{i}", c, .24, Coat_Weight=.6, Coat_Roughness=.08, Subsurface_Weight=.25, Subsurface_Scale=.06)
    M["sabugo"] = mat("sabugo", (.86, .66, .33), .7, Subsurface_Weight=.2, Subsurface_Scale=.05)
    M["aco"] = mat("aco", (.66, .68, .71), .19, Metallic=1.0)
    M["escovado"] = mat("escovado", (.60, .62, .65), .30, Metallic=1.0, Anisotropic=.6)
    M["louca"] = mat("louca", (.90, .90, .88), .12, Coat_Weight=1.0, Coat_Roughness=.03)
    return M


class Ferramenta:
    """Origem = meio da lâmina. A lâmina abraça a espiga (eixo z em y=+RL); o cabo sobe pra frente (-y)."""

    def __init__(s, M):
        s.r = vazio("ferr")
        s.r.rotation_mode = "QUATERNION"
        am = math.radians(54)
        # lâmina em arco, com dentinhos embaixo
        n, V, F = 72, [], []
        for i in range(n + 1):
            a = -am + 2 * am * i / n
            d = -.028 * abs(((i / 4) % 2) - 1)
            for r, z in ((.475, d - .035), (.475, .085), (.505, .085), (.500, d - .02)):
                V.append((r * math.sin(a), -r * math.cos(a), z))
        for i in range(n):
            for k in range(4):
                b = i * 4
                F.append((b + k, b + (k + 1) % 4, b + 4 + (k + 1) % 4, b + 4 + k))
        F += [(3, 2, 1, 0), tuple(n * 4 + k for k in range(4))]
        obj("lamina", V, F, M["aco"], 30).parent = s.r
        # chapa: arco largo embaixo, afina até o pescoço
        nu, nv, V = 40, 36, []
        topo = Vector((0, -1.12, 1.12))
        for j in range(nv + 1):
            v = j / nv
            e = v ** .62
            for i in range(nu + 1):
                u = 2 * i / nu - 1
                a = u * am
                rb = .74 + .02 * math.cos(u * 3)
                p0 = Vector((rb * math.sin(a), -rb * math.cos(a), .16 + .10 * (1 - u * u)))
                b = u * math.pi / 2
                p1 = topo + Vector((.135 * math.sin(b), -.10 * math.cos(b) + .05, 0))
                x = p0.x + (p1.x - p0.x) * (1 - (1 - e) ** 1.25)
                q = p0.lerp(p1, v)
                V.append((x, q.y, q.z))
        F = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
        o = obj("chapa", V, F, M["aco"], 180)
        o.parent = s.r
        so = o.modifiers.new("s", "SOLIDIFY")
        so.thickness, so.offset = .03, 0
        # abas que ligam lâmina e chapa
        for l in (-1, 1):
            a = l * am
            K.tubo("aba", [((.485 + .26 * k / 6) * math.sin(a), -(.485 + .26 * k / 6) * math.cos(a), .03 + .14 * k / 6) for k in range(7)], .034, M["aco"], s.r)
            K.tubo("ponta", [((.485 - .03 * k) * math.sin(a * (1 + .05 * k)), -(.485 - .03 * k) * math.cos(a * (1 + .05 * k)), .02 - .05 * k) for k in range(4)], .034, M["aco"], s.r, .012)
        # cabo
        d = Vector((0, -.50, .866)).normalized()
        cabo = vazio("cabo", s.r)
        cabo.rotation_mode = "QUATERNION"
        cabo.location = topo - d * .06
        cabo.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
        c = lambda r, z: (2 * r, 2 * r, r, z)
        H.loft("tubo", [c(.10, 0), c(.150, .02), c(.165, .05), c(.165, .13), c(.150, .15), c(.150, .18), c(.165, .20), c(.168, .24), c(.168, 1.60), c(.160, 1.65), c(.13, 1.68)], M["escovado"], cabo, liso=30)
        P = [(.085 * math.cos(a) * (1.25 if 0 < a < math.pi else 1), 0, 1.86 + .15 * math.sin(a)) for a in [math.pi * (-.5 + 2 * k / 28) for k in range(29)]]
        K.tubo("argola", P, .026, M["aco"], cabo)

    def pecas(s):
        return [o for o in s.r.children_recursive if o.type == "MESH"]


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.012, .17, .42, 1)
    nt["Roughness"].default_value = .38
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.62, .80, .98, 1), .55
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.35, .85, 1), 560
    l["contra"].color, l["lado"].color = (1, .92, .78), (.95, .97, 1)
    l["chave"].energy = 620


def voa(p, v, t, g=17.0, piso=.07):
    """Balística com dois quiques. Devolve posição e quanto tempo ficou girando."""
    p, v = Vector(p), Vector(v)
    ar = 0
    for k in range(3):
        tc = (v.z + math.sqrt(max(0, v.z ** 2 + 2 * g * max(0, p.z - piso)))) / g
        if t < tc:
            return Vector((p.x + v.x * t, p.y + v.y * t, max(piso, p.z + v.z * t - g / 2 * t * t))), ar + t
        p = Vector((p.x + v.x * tc, p.y + v.y * tc, piso))
        vz = abs(v.z - g * tc)
        v = Vector((v.x * .5, v.y * .5, vz * (.36 if k == 0 else .22)))
        t -= tc
        ar += tc
    return p, ar


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.f = Ferramenta(M)
        rnd = random.Random(11)
        # malha dos grãos
        s.mg = []
        for k in range(9):
            bpy.ops.mesh.primitive_cube_add(size=1)
            o = bpy.context.object
            for v in o.data.vertices:
                f = 1.0 if v.co.y < 0 else .74          # -y = lado de fora, mais largo
                v.co = Vector((v.co.x * f * rnd.uniform(.94, 1.04), v.co.y, v.co.z * f * rnd.uniform(.94, 1.04)))
            o.data.materials.append(M[f"grao{k % 3}"])
            b = o.modifiers.new("b", "BEVEL")
            b.width, b.segments = .24, 4
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            me.shade_smooth()
            s.mg.append(me)
            bpy.data.objects.remove(o)
        # espiga: sabugo com encaixes + grãos
        s.esp = vazio("espiga")
        s.esp.rotation_mode = "QUATERNION"
        na, nz, V = NC * 6, NL * 5, []
        for j in range(nz + 1):
            z = ALT * j / nz
            for i in range(na):
                a = math.tau * i / na
                r = RS * perfil(z) * (1 + .035 * math.cos(NC * a) * math.cos(math.tau * NL * z / ALT) - .02 * math.cos(NC * a))
                V.append((r * math.cos(a), r * math.sin(a), z))
        F = [(j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i) for j in range(nz) for i in range(na)]
        F += [tuple(reversed(range(na))), tuple(range(nz * na, (nz + 1) * na))]
        s.sab = obj("sabugo", V, F, M["sabugo"], 60)
        s.sab.parent = s.esp
        s.graos = []
        for i in range(NC):
            for j in range(NL + 1):
                z = ALT * (j + .5) / NL
                if j == NL:
                    if i % 3:
                        continue
                    z = ALT + .02
                pf = perfil(min(z, ALT))
                o = poe_malha("grao", rnd.choice(s.mg), None, None)
                o.rotation_mode = "QUATERNION"
                esc = Vector((.178 * pf ** .9, .20 * (.75 + .25 * pf), ALT / NL * .985))
                an, e1 = rnd.uniform(-.7, .7), rnd.random()
                s.graos.append(dict(o=o, a=math.tau * i / NC + rnd.gauss(0, .008), z=z, r=RS * pf + .072 * (.6 + .4 * pf), esc=esc, tip=j == NL,
                                    v=(1.0 + 2.2 * e1, an, rnd.uniform(-.4, 2.6)), eixo=Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), w=rnd.uniform(4, 13), at=rnd.uniform(-.02, .02)))
        s.passA = [dict(t0=-.45, t1=.95, z0=3.75, z1=.10, phi=0), dict(t0=1.45, t1=2.25, z0=3.75, z1=.10, phi=math.radians(97)),
                   dict(t0=2.75, t1=3.55, z0=3.75, z1=.10, phi=math.radians(194))]
        s.passC = [dict(t0=-.35, t1=2.5, z0=3.45, z1=.6, phi=0)]
        s.batA, s.batC = s.bate(s.passA), s.bate(s.passC)
        # tigela cheia
        c = lambda r, z: (2 * r, 2 * r, r, z)
        s.tig = vazio("tigela")
        s.tm = [H.loft("tig", [c(.62, 0), c(.70, .03), c(1.10, .26), c(1.42, .62), c(1.56, .98), c(1.60, 1.0), c(1.585, 1.03), c(1.54, 1.02), c(1.40, .68), c(1.06, .32), c(.66, .12)], M["louca"], s.tig, liso=60),
                H.loft("monte", [c(1.35, .55), c(1.38, .70), c(1.10, .84), c(.70, .95), c(.05, 1.0)], M["grao2"], s.tig, liso=60)]
        s.enche = []
        N = 560
        for i in range(N):
            o = poe_malha("gt", rnd.choice(s.mg), None, None)
            o.rotation_mode = "QUATERNION"
            r, a = 1.40 * math.sqrt(rnd.random()), rnd.uniform(0, math.tau)
            z = .80 + .34 * (1 - (r / 1.45) ** 2) + .15 * i / N
            s.enche.append(dict(o=o, p=Vector((r * math.cos(a), r * math.sin(a), z)), t=-.9 + 2.5 * i / N + rnd.uniform(0, .1), q=Quaternion((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(),
                                eixo=Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), w=rnd.uniform(-9, 9), dx=rnd.gauss(0, .25), dy=rnd.gauss(0, .25)))
        # grãos boiando em volta da ferramenta (cena B)
        s.boia = []
        for i in range(34):
            o = poe_malha("gb", rnd.choice(s.mg), None, None)
            o.rotation_mode = "QUATERNION"
            s.boia.append(dict(o=o, a=rnd.uniform(0, math.tau), r=rnd.uniform(1.0, 2.3), z=rnd.uniform(-2.1, 2.3), w=rnd.uniform(.4, .9), e=rnd.uniform(.8, 1.35), eixo=Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), g=rnd.uniform(1, 3)))

    def bate(s, passes):
        """Em qual passada e quando cada grão solta."""
        r = []
        for g in s.graos:
            h = None
            for p in passes:
                d = (g["a"] + p["phi"] + math.pi / 2 + math.pi) % math.tau - math.pi
                if abs(d) < FAIXA and p["z1"] <= g["z"] <= p["z0"] + .4:
                    u = clamp((p["z0"] - g["z"]) / (p["z0"] - p["z1"]))
                    h = (p["t0"] + (p["t1"] - p["t0"]) * u + g["at"], g["a"] + p["phi"])
                    break
            r.append(h)
        return r

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in [*s.f.pecas(), s.sab, *s.tm, *[g["o"] for g in s.graos], *[g["o"] for g in s.enche], *[g["o"] for g in s.boia]]:
            o.hide_render = True
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=1.2):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def espiga(s, t, phi, bat):
        s.sab.hide_render = False
        s.esp.rotation_quaternion = Quaternion((0, 0, 1), phi)
        for g, h in zip(s.graos, bat):
            o = g["o"]
            o.hide_render, o.scale = False, g["esc"]
            if h is None or t < h[0]:
                a = g["a"] + phi
                o.location = (0, 0, g["z"]) if g["tip"] and False else (g["r"] * math.cos(a) * (.6 if g["tip"] else 1), g["r"] * math.sin(a) * (.6 if g["tip"] else 1), g["z"])
                o.rotation_quaternion = Quaternion((0, 0, 1), a + math.pi / 2)
                continue
            a, d = h[1], t - h[0]
            v = g["v"]
            p0 = Vector((g["r"] * math.cos(a), g["r"] * math.sin(a), g["z"]))
            dirv = a + v[1]
            p, ar = voa(p0, (v[0] * math.cos(dirv), v[0] * math.sin(dirv), v[2]), d)
            o.location = p
            o.rotation_quaternion = Quaternion(g["eixo"], g["w"] * ar) @ Quaternion((0, 0, 1), a + math.pi / 2)

    def ferramenta(s, loc, q=None):
        for o in s.f.pecas():
            o.hide_render = False
        s.f.r.location, s.f.r.rotation_quaternion = loc, q or Quaternion()
        s.f.r.scale = (1, 1, 1)

    def tomadaA(s, t):
        """Três passadas: a espiga gira e cada descida arranca uma faixa."""
        P = s.passA
        phi = 0
        for a, b in zip(P, P[1:]):
            phi += (b["phi"] - a["phi"]) * suave((t - a["t1"] - .05) / (b["t0"] - a["t1"] - .12))
        i = max(k for k, p in enumerate(P) if k == 0 or t >= P[k - 1]["t1"])
        p = P[i]
        if t >= p["t0"]:
            u = clamp((t - p["t0"]) / (p["t1"] - p["t0"]))
            z, y = p["z0"] + (p["z1"] - p["z0"]) * u, 0
        else:
            u = clamp((t - P[i - 1]["t1"]) / (p["t0"] - P[i - 1]["t1"]))
            z = P[i - 1]["z1"] + (p["z0"] - P[i - 1]["z1"]) * suave(u)
            y = -.95 * math.sin(math.pi * u) ** .8
        s.espiga(t, phi, s.batA)
        s.ferramenta((0, y, z), Quaternion((1, 0, 0), .10 * y))
        k = suave(t / 3.75)
        s.mira(38 - 16 * k, 14 - 2 * k, 13.6 - 1.9 * k, (0, -.35, 2.85 - .45 * k), 60, 0)

    def tomadaB(s, t):
        """A peça de inox girando no ar com grãos em volta."""
        c = Vector((0, 0, 4.6))
        g = -2.2 + 1.55 * t + .9 * (1 - math.exp(-t * 3))
        q = Quaternion((0, 1, 0), .42) @ Quaternion((0, 0, 1), g) @ Quaternion((1, 0, 0), -.52)
        meio = Vector((0, -1.35, 1.25))
        s.ferramenta(c - q @ meio, q)
        for b in s.boia:
            o = b["o"]
            o.hide_render = False
            a = b["a"] + b["w"] * t
            o.location = c + Vector((b["r"] * math.cos(a), b["r"] * math.sin(a), b["z"] + .15 * math.sin(t * 2 + b["a"])))
            o.scale = (.178 * b["e"], .20 * b["e"], .135 * b["e"])
            o.rotation_quaternion = Quaternion(b["eixo"], b["g"] * t + b["a"])
        k = suave(t / 2)
        s.mira(-8 + 16 * k, 6, 9.6 - .7 * k, c, 60, 4 - 6 * k)

    def tomadaC(s, t):
        """De perto, câmera acompanhando a lâmina."""
        p = s.passC[0]
        z = p["z0"] + (p["z1"] - p["z0"]) * (t - p["t0"]) / (p["t1"] - p["t0"])
        s.espiga(t, 0, s.batC)
        s.ferramenta((0, 0, z))
        k = suave(t / 2.15)
        s.mira(50 - 26 * k, 4 + 8 * k, 6.7 - .5 * k, (0, -.35, z + .12), 60, -4 + 6 * k, .7, 1.8)

    def tomadaD(s, t):
        """Tigela enchendo; a ferramenta cai espetada em cima."""
        for o in s.tm:
            o.hide_render = False
        for g in s.enche:
            o, tt = g["o"], t - g["t"]
            if tt < 0:
                continue
            o.hide_render = False
            o.scale = (.178, .20, .135)
            h = 5.2
            tq = math.sqrt(2 * h / 17)
            if tt < tq:
                r = 1 - tt / tq
                o.location = g["p"] + Vector((g["dx"] * r, g["dy"] * r, h - 8.5 * tt * tt))
            else:
                b = tt - tq
                o.location = g["p"] + Vector((0, 0, max(0, 1.5 * b - 8.5 * b * b)))
            o.rotation_quaternion = Quaternion(g["eixo"], g["w"] * min(tt, tq + .15)) @ g["q"]
        # ferramenta
        ti = 2.05
        if t > ti - .45:
            u = clamp((t - ti + .45) / .45)
            z = 5.0 * (1 - u ** 2)
            b = .10 * math.exp(-(t - ti) * 7) * math.cos((t - ti) * 26) if t > ti else 0
            q = Quaternion((0, 0, 1), .95) @ Quaternion((1, 0, 0), .12 + b)
            s.ferramenta(Vector((-.55, .25, 1.12 + z)), q)
        k = sai(t / 4, 1.4)
        s.mira(-20 + 28 * k, 26 - 5 * k, 11.6 - 1.0 * k, (0, 0, 1.75), 58)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
