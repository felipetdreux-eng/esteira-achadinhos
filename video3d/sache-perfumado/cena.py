"""Sachê de guarda-roupa (formato absurdo): a camisa usada volta pro armário, as outras desmaiam, o armário passa mal. Reusa aromatizador e panos.npz."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

_e = importlib.util.spec_from_file_location("pecas_sache", Path(__file__).resolve().parent / "pecas.py")
X = importlib.util.module_from_spec(_e)
_e.loader.exec_module(X)
Q, S, P, E, H, B, K = X.Q, X.S, X.P, X.E, X.H, X.B, X.K
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio
qx, qy, qz = Q.qx, Q.qy, Q.qz
VARAO, PISO = X.VARAO, X.PISO

FPS = 30
TOTAL = 396
CORTES = [("A", 0.0), ("B", 2.6), ("C", 5.2), ("D", 7.6), ("E", 8.9), ("F", 10.1)]
EXPLODE = 1.75                                  # em C
ENGATA = [.34, .62, .90]                        # em D
CASA = [(-.10, "lemon"), (.14, "ocean"), (.38, "rose")]     # no varão, de trás pra frente (quem chega depois não atravessa)
FORA = [(-1.76, -2.62, "lavender"), (-1.20, -2.73, "jasmine"), (-.64, -2.84, "lily")]
DIR = [(.64, -2.84), (1.20, -2.73), (1.76, -2.62)]
YS = .47                                        # giro dos sachês no varão
SLAM = 2.20                                     # em F
VOLTA = [.02, .15, .28]                         # em E: cada camiseta começa a subir


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.145, .006, .057, 1)
    nt["Roughness"].default_value = .5
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .92, .95, 1), .50
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .45, .65), 300
    l["contra"].color, l["lado"].color = (1, .90, .92), (1, .96, .94)
    l["chave"].energy, l["frente"].energy, l["lado"].energy, l["topo"].energy = 820, 900, 420, 420
    for n, dz in (("chave", 2.0), ("lado", 1.8), ("contra", 2.6), ("topo", 2.4), ("frente", 1.6), ("halo", 1.4)):
        bpy.data.objects[n].location.z += dz
    bpy.data.objects["chave"].location.y -= 2.8
    bpy.data.objects["frente"].location.y -= 1.5
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.visible_camera = False


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = X.materiais()
        estudio()
        s.cam = B.camera()
        s.arm = X.Armario(M)
        s.cs = X.Camisas(M)
        s.sa = {n: X.Sache(M, n) for n in X.NOMES}
        s.che = Q.Brisa(M, 11, 34, "cheiro")
        s.bri = Q.Brisa(M, 16, 30)
        s.mos = Q.Moscas(M, 4)
        s.ch = Q.Chuva(M, 230)
        s.meia = X.Meia(M)
        s.mv, s.mp = X.mala(M)
        s.mv.rotation_mode = "QUATERNION"
        s.pil = [Q.dobrada(M, c, 1.18, 1.16, 3, .15, i)[0] for i, c in enumerate(("creme", "lilas"))]
        rnd = random.Random(9)
        ms = s.cs.recortes(M, ("coral", "onda", "verde", "sol", "listra"), 15)
        s.voo = []
        for i in range(64):
            o = K.poe_malha("pano", ms[i % 15], None, None)
            o.rotation_mode = "QUATERNION"
            a = rnd.uniform(-1, 1)
            s.voo.append(dict(o=o, x=rnd.uniform(-.8, .8), z=rnd.uniform(1.5, 3.7), t=.62 * (i / 64) ** 1.1, v=Vector((a * 4.2, -rnd.uniform(11, 19), rnd.uniform(.5, 6.5))), e=Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(),
                              w=rnd.uniform(-9, 9), q=Quaternion((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)), rnd.uniform(0, 6)), k=rnd.uniform(.72, 1.0)))
        s.pet = [dict(a=rnd.uniform(0, math.tau), b=rnd.random(), v=rnd.uniform(1.6, 5.0), t=rnd.random(), f=rnd.uniform(0, 6), e=rnd.uniform(.8, 1.3)) for _ in range(230)]
        s.todos = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE") and o.name != "fundo"]

    def pose(s, f):
        t = f / FPS
        bpy.context.scene.cycles.transparent_max_bounces = 64
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.todos:
            o.hide_render = True
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=1.0, f=3.0):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    # ------------------------------------------------ fedor
    def fedor(s, t, c, forca=1.0, alcance=None):
        """Fitas verdes subindo da camisa; `alcance` = [(alvo x, força)] manda um fio até a vizinha."""
        n, m = s.che.n, s.che.k
        u = np.linspace(0, 1, m)
        L, A = np.zeros((n, m, 3)), np.zeros((n, m))
        for i in range(8):
            x0 = c[0] - .62 + 1.24 * i / 7
            z0 = c[2] + (-.25, .35, .05, .45, .45, .05, .35, -.25)[i]
            h = 1.0 + .25 * math.sin(i * 2.1)
            L[i] = np.c_[x0 + .09 * np.sin(u * 10 - t * 8 + i * 1.9) * (.3 + u), np.full(m, c[1] - .48), z0 + u * h]
            A[i] = np.sin(np.pi * u) ** .8 * (.60 + .40 * math.sin(t * 4 + i * 1.3)) * forca
        for k, (ax, az, fo) in enumerate(alcance or []):
            a, b = np.array((c[0] - .35, c[1] - .62, c[2] - .05)), np.array((ax, -.95, az))
            p = a + (b - a) * u[:, None]
            p[:, 2] += .10 * np.sin(u * 13 - t * 11) * np.sin(np.pi * u) + .22 * np.sin(np.pi * u)
            L[8 + k] = p
            A[8 + k] = np.sin(np.pi * np.clip(u, .02, .98)) ** .5 * np.clip((fo * 1.5 - u) / .3, 0, 1) * clamp((1.9 - fo) / .5)
        s.che.poe(L, A, .070, s.cam.location)

    def moscas(s, t, c, d=-1):
        for i in range(4):
            w = t * (6 + i) * (1 if i % 2 else -1) + i * 1.6
            a = ((-.62, -.55, .55), (.55, -.6, .95), (.15, -.7, 1.12), (.62, -.6, -.2))[i]
            p = Vector(c) + Vector((a[0] + .17 * math.cos(w), a[1] + .12 * math.sin(w), a[2] + .10 * math.sin(2 * w)))
            if d > 0:
                p += Vector(((-1) ** i * 2.4, -2.2, 1.6 + .6 * i)) * d * (1 + d)
            s.mos.poe(i, p, w + (math.pi if i % 2 == 0 else 0), t, 1.15 * clamp((1.0 - d) / .3))

    # ------------------------------------------------ sachês
    def plateia(s, t, quem="ed", medo=1.0, pula=None, abaixa=0.0):
        """Os seis em pé na frente do armário, encolhidos com o cheiro."""
        for k in range(3):
            for lado, (x, y), n in (("e", FORA[k][:2], FORA[k][2]), ("d", DIR[k], CASA[k][1])):
                if lado not in quem:
                    continue
                i = k + (3 if lado == "d" else 0)
                tr = .05 * math.sin(t * 31 + i * 2) * medo
                do = -(.30 + .10 * math.sin(t * 3 + i)) * medo + tr - abaixa * .9
                h = am = 0
                if pula:
                    h, am = pula(i)
                s.sa[n].poe((x, y, .012 + h), qz((.22 if lado == "e" else -.22) + .06 * math.sin(t * 2.3 + i)), 1.08, do, .12 * math.sin(t * 2.7 + i), True, 1 + am + .02 * math.sin(t * 9 + i) * medo)

    def no_varao(s, k, t, am=0.0):
        x, n = CASA[k]
        g = .55 * math.exp(-max(0, t) * 2.3) * math.cos(max(0, t) * 9) + .03 * math.sin(t * 2.4 + k)
        s.sa[n].poe((x - .04 * math.exp(-max(0, t) * 7) * math.cos(t * 30), 0, VARAO + .012), qz(YS) @ qy(g), 1.12)

    def estouro(s, t, c, n0, n, forca=1.0, dura=1.5, tam=1.0):
        if t <= 0:
            return
        for i in range(n0, n0 + n):
            p = s.pet[i]
            tt = t - .12 * p["t"]
            if not 0 < tt < dura:
                continue
            d = p["v"] * forca * (1 - math.exp(-2.2 * tt)) / 2.2
            b = 1.15 * p["b"] ** .6
            l = Vector(c) + Vector((math.cos(p["a"]) * math.sin(b), -math.cos(b) * .8, math.sin(p["a"]) * math.sin(b))) * (d + .1)
            l += Vector((.10 * math.sin(tt * 5 + p["f"]), 0, .08 * math.cos(tt * 4 + p["f"]) - .50 * tt * tt))
            if l.y > -.9:
                l.x, l.z = clamp(l.x, -1.38, 1.38), clamp(l.z, PISO + .1, 4.55)
            s.ch.poe(i, l, tt, tam * p["e"] * clamp(tt / .08) * clamp((dura - tt) / .35))

    def perfume(s, t, c, forca=1.0):
        """Ondas claras saindo dos sachês."""
        n, m = s.bri.n, s.bri.k
        u = np.linspace(0, 1, m)
        L, A = np.zeros((n, m, 3)), np.zeros((n, m))
        for i in range(n):
            a = math.tau * i / n + .3
            r = .30 + 1.15 * u ** .9
            tw = a + .5 * u * math.sin(i * 1.7) + .05 * np.sin(u * 8 - t * 7 + i)
            L[i] = np.c_[c[0] + r * np.cos(tw) * .95, np.full(m, c[1]) - .5 * u, c[2] + r * np.sin(tw)]
            fr = (t * 1.3 + (i * .618) % 1) % 1.5
            A[i] = np.exp(-((u - fr + .1) / .28) ** 2) * np.sin(np.pi * u) ** .5
        s.bri.poe(L, A * forca, .06, s.cam.location)

    # ------------------------------------------------ cenas
    def geral(s, k, tr=0.0, ap=0.0):
        s.mira(-4 + 6 * k, 5.5, 17.7 - ap, (.02, 0, 2.43 + tr), 62, 0, 1.5, 4.0)

    def tomadaA(s, t):
        """A camisa usada chega voando e engata no varão; as outras recuam e os sachês se encolhem."""
        d = t - S.TPOUSA
        k = suave(t / 2.6)
        s.geral(.5 * k, .05 * math.exp(-max(0, d) * 9) * math.sin(d * 80) if d > 0 else 0, 1.0 * k)
        s.arm.poe()
        s.cs.poe(t)
        c = Vector(S.cabide(3, t)[0]) + Vector((0, 0, -.9))
        s.fedor(t, c, 1, [(-.18, 3.6, clamp((t - .9) / .9) * 1.25)] if t > .9 else None)
        s.moscas(t, c)
        s.plateia(t, medo=.55 + .45 * clamp(d / .3))

    def tomadaB(s, t):
        """Um fio de fedor toca cada camiseta e ela desmaia."""
        T = t + 2.6
        k = suave(t / 2.6)
        tr = sum(.04 * math.exp(-(T - f - .5) * 9) * math.sin((T - f - .5) * 70) for f in S.FALHA if T > f + .5)
        s.mira(9 - 13 * k, 5 + 3 * k, 11.6 + 1.1 * k, (.0, 0, 2.95 - .45 * k + tr), 62, 0, .9, 3.4)
        s.arm.poe()
        s.cs.poe(T)
        c = Vector(S.cabide(3, T)[0]) + Vector((0, 0, -.9))
        al = [(x, 3.55, (T - f + .62) / .55) for f, x in zip(S.FALHA, S.X1)]
        s.fedor(T, c, 1, [(x, z, clamp(v, 0, 1.9)) if v > 0 else (x, z, 0) for x, z, v in al])
        s.moscas(T, c)

    def tomadaC(s, t):
        """O armário fecha, enjoa, incha e vomita roupa."""
        e = t - EXPLODE
        ab = 111 * (1 - clamp(t / .15) ** 1.6) + 7 * math.exp(-max(0, t - .15) * 9) * abs(math.sin((t - .15) * 24)) * (t > .15)
        vd = clamp((t - .25) / .8)
        bx = .34 * math.sin((t - .2) * 6.2) * clamp((t - .2) / .3) * clamp((1.25 - t) / .25)
        by, inc, zi, am = 0, 0, 2.2, 1.0
        for g0, f in ((.62, .6), (1.06, .85)):              # ânsias
            u = (t - g0) / .36
            if 0 < u < 1:
                inc += .20 * f * math.sin(math.pi * u)
                zi = 1.2 + 2.4 * u
                am += .07 * f * math.sin(math.pi * 2 * u)
                ab += 9 * f * max(0, math.sin(math.pi * 1.4 * (u - .28)))
        u = clamp((t - 1.42) / (EXPLODE - 1.42))
        if u > 0 and e < 0:                                 # puxa o ar
            by, inc, am, zi = .55 * suave(u), .26 * suave(u), 1 + .07 * suave(u), 2.7
        if e > 0:
            m = math.exp(-e * 3)
            by = -.62 * (1 - math.exp(-e * 16)) * (.45 + .55 * m) + .03 * math.sin(e * 46)
            inc = .26 * math.exp(-e * 14) + .05 * math.sin(e * 38) * m
            am = 1 - .05 * math.sin(e * 40) * m
            ab = 118 * sai(e / .12, 2)
            zi = 2.7
        if t < .15:
            s.cs.poe(5.5)
        s.arm.poe((ab, ab), vd, am=am, bx=bx, by=by, inc=inc, zi=zi)
        for p in s.voo:
            tt = e - p["t"] + .02
            if tt < 0:
                continue
            l = Vector((p["x"] * .9, -.1, p["z"])) + p["v"] * tt - Vector((0, 0, 6.5 * tt * tt))
            if l.y < -12.5 or l.z < .1:
                continue
            p["o"].hide_render = False
            p["o"].location, p["o"].rotation_quaternion, p["o"].scale = l, Quaternion(p["e"], p["w"] * tt) @ p["q"], (p["k"] * clamp(.35 + tt * 6),) * 3
        n, m = s.che.n, s.che.k                              # fedor saindo pela fresta
        w = np.linspace(0, 1, m)
        L, A = np.zeros((n, m, 3)), np.zeros((n, m))
        for i in range(n):
            a = (i / (n - 1) - .5) * 2
            L[i] = np.c_[a * 1.5 + bx * .9 + .10 * np.sin(w * 9 - t * 8 + i * 2) * (.3 + w), np.full(m, .1 * (i % 2)), 4.62 + .1 * (i % 3) + w * 1.1]
            A[i] = np.sin(np.pi * w) ** .8 * clamp((t - .3) / .4) * (.6 + .4 * math.sin(t * 5 + i)) * clamp(1 - e / .1)
        s.che.poe(L, A, .075, s.cam.location)
        s.plateia(t, "ed", 1.0, lambda i: (.34 * max(0, math.sin(math.pi * clamp((t - .15) / .26))) * (1 if t > .15 else 0), 0), clamp((e + .08) / .08))
        k = suave(t / 2.0)
        tr = .07 * math.exp(-(t - .15) * 10) * math.sin((t - .15) * 80) if t > .15 else 0
        if e > 0:
            tr += .09 * math.exp(-e * 3) * math.sin(e * 75)
        s.mira(5 - 7 * k, 5, 17.4 - 1.2 * k, (.02, 0, 2.46 + tr), 62, 0, 1.2, 4.0)

    def tomadaD(s, t):
        """De perto: três sachês pulam e engatam no varão, clac, clac, clac."""
        k = suave(t / 1.3)
        u = sum(.03 * math.exp(-(t - a) * 11) * math.sin((t - a) * 75) for a in ENGATA if t > a)
        s.mira(17 - 15 * k, 3 + 2 * k, 9.3 - .7 * k, (.16, 0, 3.55 + u), 62, 0, .5, 2.6)
        s.arm.poe()
        s.cs.poe(5.5)
        for i in range(3):
            bal = sum(.16 * math.exp(-(t - a) * 4) * math.sin((t - a) * 15 + i) for a in ENGATA if t > a)
            p, g, _ = S.cabide(i, 9.0)
            s.cs.cab[i].poe((p, g, bal), True)
        c = Vector(S.cabide(3, 5.5)[0]) + Vector((0, 0, -.9))
        s.fedor(t + 5, c, clamp(1 - (t - .34) / .7))
        for j, a in enumerate(ENGATA):
            d = t - a
            x, n = CASA[j]
            if d < -.30:
                continue
            if d < 0:
                w = clamp(1 + d / .30)
                de, ate = Vector((x - .2, -5.2, 2.2)), Vector((x, 0, VARAO + .012))
                p = de.lerp(ate, w ** 1.25) + Vector((0, 0, .75)) * math.sin(math.pi * w)
                s.sa[n].poe(p, qz(YS * w - 1.2 * (1 - w)) @ qy(.55 * w ** 3) @ qx(-1.0 * (1 - w)), 1.12, -.5 * (1 - w))
            else:
                s.no_varao(j, d)
                s.estouro(d, (x, -.30, VARAO - 1.15), 60 * j, 30, 1.2, .95, .8)
        s.perfume(t, (.27, -.45, 3.55), clamp((t - ENGATA[0]) / .4))

    def tomadaE(s, t):
        """As camisetas desdesmaiam: o pano cai ao contrário e volta pro cabide."""
        k = suave(t / 1.2)
        s.geral(.5 + .2 * k, 0, 2.6 - 1.9 * k)
        s.arm.poe()
        s.cs.poe(5.5, (3,))
        for m in range(3):
            d = t - VOLTA[2 - m]
            f = S.FALHA[m]
            u = clamp(d / .42)
            T = f + 1.0 - u ** 1.15 * .98
            V = s.cs.em(m, T if d > 0 else 5.5)
            z = d - .36
            if z > 0:
                w = B.mola(z * 1.5, 5.0, 1.4)
                V = V * (1 - w) + s.cs.calma[m] * w
                V = V + np.outer(np.clip((VARAO - .3 - V[:, 2]) / 2, 0, 1), (.10 * math.exp(-z * 2.5) * math.sin(z * 11 + m), 0, 0))
            s.cs.v[m].poe(V)
            p, g, tb = S.cabide(m, 9.0)
            s.cs.cab[m].poe((p, g, .10 * math.exp(-max(0, z) * 4) * math.sin(z * 18) if z > 0 else 0), d < .25)
        for j in range(3):
            s.no_varao(j, t + .5 + .3 * (2 - j))
        s.estouro(t + .12, (.0, -.5, 2.7), 0, 120, 1.45, 1.3, 1.0)
        s.perfume(t + 1.3, (.2, -.6, 3.2), clamp(1.2 - t))
        s.pilhas(t - .50)
        s.plateia(t, "e", 0, lambda i: s.pulo(t - .12 - .11 * i, .38, .55))

    def pilhas(s, t):
        """Roupa que o armário devolveu, já dobrada."""
        for i, it in enumerate(s.pil):
            d = t - .13 * i
            if d <= 0:
                continue
            for o in it.pecas():
                o.hide_render = False
            k = B.mola(d * 1.5, 5, 1.3)
            it.r.location, it.r.scale = (-.74 + 1.48 * i, -.02, PISO - .015), (min(1.04, .4 + .6 * k),) * 2 + (max(.02, k),)

    @staticmethod
    def pulo(d, dur, h):
        """Pulinho: (altura, amasso)."""
        if d < 0:
            return 0, 0
        if d < dur:
            u = d / dur
            return h * 4 * u * (1 - u), .10 * math.sin(math.pi * u)
        return 0, -.16 * math.exp(-(d - dur) * 10) * math.cos((d - dur) * 32)

    def arrumado(s, t):
        for m in range(3):
            V = s.cs.calma[m]
            s.cs.v[m].poe(V + np.outer(np.clip((VARAO - .3 - V[:, 2]) / 2, 0, 1), (.018 * math.sin(t * 2.2 + m), 0, 0)))
            p, g, tb = S.cabide(m, 9.0)
            s.cs.cab[m].poe((p, g, 0))
        s.cs.poe(5.5, (3,))
        for j in range(3):
            s.no_varao(j, t + 2)

    def tomadaF(s, t):
        """A meia suja chega de mala; a porta fecha na cara dela."""
        d = t - SLAM
        tr = .07 * math.exp(-d * 8) * math.sin(d * 80) if d > 0 else 0
        k = suave(t / 3.1)
        s.geral(.7 - .7 * k, tr, .7 - .7 * k)
        u = clamp(1 + d / .17) ** 1.7
        ab = 111 * (1 - u) + (6 * math.exp(-d * 9) * abs(math.sin(d * 24)) if d > 0 else 0)
        am = 1 - .035 * math.exp(-max(0, d) * 8) * math.cos(d * 32) if d > 0 else 1
        s.arm.poe((ab, ab), 0, am=am)
        if d < .03:
            s.arrumado(t)
            s.pilhas(5)
        # meia: quatro pulos, espicha pra espiar, leva o vento da porta e murcha
        xs = [3.30, 2.60, 1.98, 1.44, 1.02]
        dp, h, sq, x = .40, 0, 0, xs[0]
        for i in range(4):
            q = t - .02 - .40 * i
            if q > 0:
                w = clamp(q / .30)
                x = xs[i] + (xs[i + 1] - xs[i]) * w
                h = .50 * 4 * w * (1 - w)
                sq = .10 * math.sin(math.pi * w) if w < 1 else -.20 * math.exp(-(q - .30) * 9) * math.cos((q - .30) * 26)
        esp = suave((t - 1.72) / .25) * (1 - clamp((d + .05) / .07))
        inc = .05 * math.sin(t * 7) - .24 * esp
        alt = 1 + sq + .22 * esp
        cai = .06 * math.sin(t * 9) - .10 * esp
        mu = 0
        if d > -.02:
            b = max(0, d)
            inc += .62 * math.exp(-b * 4.5) * clamp((b + .02) / .05) * math.cos(b * 9)
            x += .14 * (1 - math.exp(-b * 9))
            mu = suave((b - .28) / .55)
            cai += 1.05 * mu
            alt -= .20 * mu
            inc += .30 * mu
        y = -2.72
        s.meia.poe((x, y, h + .01), .30, inc, alt, cai, 1.28, .25 * mu)
        c = (x - .25, y + .30, 1.45 + h)
        s.fedor(t, c, .9 * (1 - .5 * mu))
        for i in range(2):
            w = t * (6 + i) * (1 if i else -1) + i * 1.6
            s.mos.poe(i, Vector((x - .1 + .55 * math.cos(w), y - .1 + .3 * math.sin(w), 2.25 + h * .6 - .35 * mu + .1 * math.sin(2 * w))), w + (math.pi if not i else 0), t, 1.0)
        # mala vem quicando atrás e tomba com a batida
        for o in s.mp:
            o.hide_render = False
        hm = 0
        for i in range(4):
            q = t - .10 - .40 * i
            if 0 < q < .30:
                hm = .26 * 4 * (q / .3) * (1 - q / .3)
        xm = x + .55 - (.14 * (1 - math.exp(-d * 9)) if d > 0 else 0)
        tb = -math.pi / 2 * clamp((d - .06) / .26) ** 2 if d > .06 else .12 * math.sin(t * 15) * (hm > 0)
        e = 1.0
        q = qz(.25) @ qy(-tb)
        piv = Vector((xm + .26 * e, y + .25, hm))
        s.mv.location = piv + q @ Vector((-.26 * e, 0, .465 * e))
        s.mv.rotation_quaternion, s.mv.scale = q, (e,) * 3
        s.plateia(t, "e", .55 * clamp((t - .5) / .5) * clamp(1 - (d + .1) / .1), lambda i: s.pulo(d - .02 - .05 * i, .34, .42) if d > 0 else (0, 0))


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
