"""Porta-joias de tecido bordado (livrinho) em 3D. Produto em livro.py; colares embolados em nos.py (nos.npz)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

AQUI = Path(__file__).resolve().parent
_e = importlib.util.spec_from_file_location("livro3d", AQUI / "livro.py")
L = importlib.util.module_from_spec(_e)
_e.loader.exec_module(L)
H, B, K = L.H, L.B, L.K
clamp, suave, sai, mat, vazio, base = B.clamp, B.suave, B.sai, B.mat, K.vazio, L.base

FPS = 30
TOTAL = 318
CORTES = [("A", 0.0), ("B", 2.1), ("C", 4.6), ("D", 6.3), ("F", 7.4), ("E", 8.6)]
Q0 = 19                                   # quadro da simulação no quadro 0 do vídeo
NO = Vector((.74, -.62, 0))               # onde o nó cai
SAC = [.14 + a - .0 for a in (.70, 1.01, 1.32, 1.64)]


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.118, .042, .098, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .93, .92, 1), .50
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .70, .78), 230
    l["contra"].color, l["lado"].color = (1, .90, .80), (1, .94, .90)
    l["chave"].energy, l["frente"].energy = 560, 260


class Nos:
    """Colares, argolas e pingentes da simulação."""

    def __init__(s, M):
        d = np.load(AQUI / "nos.npz")
        s.S, s.pega = d["no"].astype(float) / 4000, int(d["pega"])
        s.fios, s.o = [], []
        tipos = [("elo", "ouro", .0125), ("bola", "ouro", 0), ("elo", "prata", .011), ("lisa", "ouro", .019), ("elo", "ouro", .011), ("bola", "prata", 0), ("elo", "rose", .012), ("lisa", "rose", .018)]
        for (i0, n, _), (tp, m, e) in zip(d["no_f"], tipos):
            c = L.Corrente(int(n * .05 / (.062 if tp == "elo" else .050 if tp == "bola" else .020)), True, tp, e)
            o = L.obj("colar", np.zeros((c.nv(), 3)), c.faces(), M[m], None, 180, viva=True)
            s.fios.append((i0, n, c, o))
            s.o.append(o)
        s.arg = []
        for (i0, r, tr), m in zip(d["no_a"], ("ouro", "rose", "ouro", "prata", "ouro", "rose")):
            o = L.junta("aro", [(*L.aro((0, 0, 0), r, tr, 56, 12), m)], M, None, 180)
            s.arg.append((int(i0), o))
            s.o.append(o)
        s.pen = []
        for a, b, tp in d["no_p"]:
            p = {0: [(*L.coracao((0, 0, 0), .105, .034), "ouro")], 1: [(*L.bolinha((0, 0, 0), .095, 24), "perola")], 2: [(*L.flor((0, 0, 0), .125, .042, .03), "ouro")], 3: [(*L.estrela((0, 0, 0), .125, .04), "prata")]}[int(tp)]
            p.append((*L.aro((0, .125, 0), .030, .009, 16, 6), "ouro"))
            o = L.junta("ping", p, M, None, 50)
            s.pen.append((int(a), int(b), o))
            s.o.append(o)
        c = L.Corrente(95, False, "elo", .0125)
        s.sobe = L.obj("sobe", c.v(np.array([(0, 0, .05), (0, 0, 5.9)])), c.faces(), M["ouro"], None, 180)
        s.fecho = L.junta("fecho", [(*L.tubo([(.045 * math.cos(a), 0, .01 + .055 * math.sin(a)) for a in np.linspace(0, math.tau, 24, endpoint=False)], .014, 8, True, ref=(0, 1, 0)), "ouro")], M, None, 180)
        s.o += [s.sobe, s.fecho]

    def poe(s, f, loc):
        P = s.S[int(clamp(f, 0, len(s.S) - 1))] + np.array(loc)
        for o in s.o:
            o.hide_render = False
        for i0, n, c, o in s.fios:
            o.data.vertices.foreach_set("co", c.v(P[i0:i0 + n]).astype("f4").ravel())
            o.data.update()
        an = np.linspace(0, math.tau, 18, endpoint=False)
        for i0, o in s.arg:
            q = P[i0:i0 + 18]
            c = q.mean(0)
            a, b = ((q - c) * np.cos(an)[:, None]).sum(0), ((q - c) * np.sin(an)[:, None]).sum(0)
            a /= np.linalg.norm(a)
            o.location = c
            o.rotation_quaternion = base((0, 0, 0), a, Vector(np.cross(a, b)).normalized()).to_quaternion()
        for a, b, o in s.pen:
            y = Vector(P[a] - P[b]).normalized()
            x = y.cross(Vector((0, -1, .001))).normalized()
            o.location, o.rotation_quaternion = P[b], base((0, 0, 0), x, x.cross(y)).to_quaternion()
        s.sobe.location = s.fecho.location = P[s.pega]


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = L.materiais()
        estudio()
        s.cam = B.camera()
        s.luz = {o.name: (o, o.location.copy()) for o in bpy.data.objects if o.type == "LIGHT"}
        s.l = L.Livro(M)
        s.no = Nos(M)
        d = np.load(AQUI / "nos.npz")
        s.C, s.cp = d["cai"].astype(float) / 4000, d["cai_p"][0]
        s.cc = L.Corrente(56, False, "elo", .0115)
        s.co = L.obj("cai", np.zeros((s.cc.nv(), 3)), s.cc.faces(), M["ouro"], None, 180, viva=True)
        s.cping = L.junta("pingc", [(*L.coracao((0, 0, 0), .075, .022), "ouro")], M, None, 50)
        s.tudo = [*s.l.pecas, *s.no.o, s.co, s.cping]

    def pose(s, f):
        bpy.context.scene.cycles.transparent_max_bounces = 48
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        for p in s.l.f:
            p.zip, p.boca0_ = [0, 0, 0], 0
            if p.boca0:
                p.arruma(p.k0, 0.0)
        s.f = f
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=1.6):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def liga(s, l):
        for o in l:
            o.hide_render = False

    # ------------------------------------------------ cenas
    def em_pe(s, t, incl=0.0, z=0.0, giro=0.0, rola=0.0, dx=0.0):
        """Livro fechado em pé, capa pra câmera; inclina em volta da base."""
        a = math.radians(-24 + giro)
        m = base((-WBM, 0, L.HB / 2), (1, 0, 0), (0, -1, 0))       # lombada à esquerda, centro em x=0
        m = Matrix.Translation((0, L.T / 2, 0)) @ m
        R = Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(rola, 4, "Y") @ Matrix.Rotation(incl, 4, "X")
        return Matrix.Translation((-.62 + dx, .55, z)) @ R @ m

    def camA(s, t):
        """Mesma câmera no começo e no fim: t corre de -2 a 2,1."""
        k = clamp((t + 2.0) / 4.1)
        s.mira(-9 + 15 * k, 9 + 2 * k, 10.7 - .5 * k, (.06, 0, 1.68 + .30 * suave(t / 1.0)), 62, 0, .7, 2.2)

    def tomadaA(s, t):
        """Puxa um colar e sobe o nó inteiro."""
        s.liga(s.l.fixas)
        s.no.poe(s.f + Q0, NO)
        inc = .0
        for a in SAC:
            d = t - a
            if d > 0:
                inc += .045 * math.exp(-d * 7) * math.sin(d * 26)
        s.l.poe(s.em_pe(t, -abs(inc)), 0, None, .66, (.10 + .2 * inc, 2.2 * inc))
        s.camA(t)

    HERO = base((0, .62, 0), (0, -1, 0), (0, 0, 1))

    # (folha, bolso, instante, de onde vem)
    CAI = [(3, 1, .16, (.2, -.3, 3.3)), (2, 0, .46, (-.5, -1.1, 2.4)), (3, 2, .78, (.9, -.2, 3.2)), (2, 1, 1.08, (.2, -1.2, 2.4)), (3, 0, 1.40, (-.8, -.3, 3.2)), (2, 2, 1.72, (.5, -1.1, 2.4))]

    def tomadaB(s, t):
        """Livrinho aberto: cada joia cai no seu bolso e o zíper corre."""
        s.liga(s.l.pecas)
        k, bal = [0] * 6, 0
        for fo, b, ti, _ in s.CAI:
            d = t - ti
            if d > 0:
                q = .09 * math.exp(-d * 8) * abs(math.sin(d * 24))
                k[fo] += q if fo == 3 else -q
                if fo == 2:
                    bal += 1.6 * math.exp(-d * 7) * math.sin(d * 24)
        for fo, b, ti, _ in s.CAI:
            s.l.f[fo].zip[b] = 1 - suave((t - ti - .06) / .34)
        s.l.poe(s.HERO, 106 + bal, [1, 1, 1, 0, 0, 0], 0, (.25 + .06 * math.sin(t * 5), .05 * math.sin(t * 4)), k)
        rnd = random.Random(3)
        for fo, b, ti, de in s.CAI:
            o, d = s.l.f[fo].j[b], ti - t
            e = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
            if d <= 0:
                am = 1 - .22 * math.exp(d * 11) * math.cos(d * 32)
                o.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), 1)
                continue
            o.scale = (1, 1, 1)
            T_ = .52
            if d > T_ + .2:
                o.hide_render = True              # escondida, mas já no caminho: senão o borrão sai riscado
            u = d / T_
            R = s.l.f[fo].r.matrix_world.to_3x3()
            n = (R @ Vector((0, 0, 1))) * (1 if fo == 3 else -1)
            off = Vector((de[0] * u, 0, 0)) + Vector((0, 0, de[2])) * (1 - (1 - min(u, 1.4)) ** 2 if u < 1 else u ** .9) + n * (.55 * min(1, u * 4) * (1 if fo == 2 else .2))
            o.location = o.location + R.inverted() @ off
            o.rotation_quaternion = o.rotation_quaternion @ Quaternion(e, 2.6 * u)
        q = suave(t / 2.5)
        s.mira(-24 + 16 * q, 34 - 3 * q, 10.9 - .8 * q, (0, .12, .98), 62, 0, .3, 3.2)

    def tomadaC(s, t):
        """De perto: a corrente escorre pra dentro do bolso e o zíper fecha."""
        s.liga(s.l.pecas)
        p = s.l.f[0]
        fe = suave((t - 1.10) / .36)
        p.zip = [fe, 0, 0]
        p.arruma(0.0, 1 - fe)
        m = base((-.80, .0, L.HB / 2), (1, 0, 0), (0, -1, 0))
        m = Matrix.Rotation(math.radians(-6), 4, "Z") @ m
        tr = .02 * math.exp(-max(0, t - 1.46) * 9) * math.sin((t - 1.46) * 50) if t > 1.46 else 0
        s.l.poe(m, 168, [0] * 6, 0, (0, .1 * math.sin(t * 4)), [tr] * 6)
        p.j[0].hide_render = s.l.f[1].j[0].hide_render = True
        q = (t + .30) * FPS
        i = int(min(q, len(s.C) - 2))
        P = s.C[i] + (s.C[i + 1] - s.C[i]) * min(1, q - i)
        y = P[:, 2] + .425
        h = np.clip((y - (L.ZIP[0] - .10)) / .16, 0, 1)
        W = np.c_[L.XC - .045 + P[:, 0] * .84, y, P[:, 1] * .75 + .105 * h * h * (3 - 2 * h) + .008]
        A = np.array(p.r.matrix_world)
        W = W @ A[:3, :3].T + A[:3, 3]
        n = len(W) - 1
        s.co.hide_render = s.cping.hide_render = False
        s.co.data.vertices.foreach_set("co", s.cc.v(W[:n]).astype("f4").ravel())
        s.co.data.update()
        d = Vector(W[0] - W[1]).normalized()
        zf = (p.r.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
        yv = (-d - zf * (-d).dot(zf)).normalized()
        s.cping.location, s.cping.rotation_quaternion = Vector(W[0]) + d * .06, base((0, 0, 0), yv.cross(zf), zf).to_quaternion()
        k = suave(t / 1.7)
        s.mira(-15 + 20 * k, 9 - 3 * k, 6.0 - .5 * k, (.02, -.4, 1.98), 62, 2 - 2 * k, .1, 2.6)

    def tomadaD(s, t):
        """Folheia e acha as pérolas."""
        s.liga(s.l.pecas)
        v, k = [], []
        for i in range(6):
            a = .02 + .15 * i
            u = clamp((t - a) / .40)
            x = u * u * (3 - 2 * u) if i < 4 else 0
            v.append(x)
            d = t - a - .40
            k.append((-.55 * math.sin(math.pi * u) ** 1.2 if i < 4 and 0 < u < 1 else 0) + (-.10 * math.exp(-d * 8) * abs(math.sin(d * 24)) if d > 0 and i < 4 else 0))
        s.l.poe(s.HERO, 112, v, 0, (.25 + .1 * math.sin(t * 7), .08 * math.sin(t * 5)), k)
        q, z = suave(t / 1.1), suave((t - .55) / .55)
        s.mira(20 - 14 * q, 31 + 8 * z, 10.9 - 2.2 * z, (0 - .0 * z, .12 - .35 * z, .95 - .30 * z), 62, 0, .2, 3.2)

    def tomadaF(s, t):
        """A capa fecha num baque e o zíper dá a volta."""
        s.liga(s.l.fixas)
        ti = .36
        if t < ti:
            a = 112 * (1 - clamp((t + .04) / (ti + .04)) ** 2.0)
            s.liga(s.l.pecas)
        else:
            d = t - ti
            a = 7 * math.exp(-d * 9) * abs(math.sin(d * 17))
            s.liga(s.l.pecas)
        am = 1 - .10 * math.exp(-(t - ti) * 9) * math.cos((t - ti) * 28) if t > ti else 1
        zi = suave((t - ti - .06) / .74)
        m = s.HERO @ Matrix.Diagonal((1 / math.sqrt(am), 1 / math.sqrt(am), am, 1))
        m = Matrix.Rotation(math.radians(-10 + 22 * suave(t / 1.2)), 4, "Z") @ m
        s.l.poe(m, a, [1, 1, 1, 1, 0, 0], zi, (.6 + .2 * math.sin(t * 9) * (t > ti), .5 * math.sin(t * 11) * clamp((t - ti) * 4)))
        k = suave(t / 1.2)
        tr = .05 * math.exp(-max(0, t - ti) * 10) * math.sin((t - ti) * 80) if t > ti else 0
        s.mira(-16 + 30 * k, 36 - 8 * k, 10.3 - .8 * k, (0, -.1, .52 - .10 * k + tr), 62, 0, .5, 1.8)

    def tomadaE(s, t):
        """Pula de pé no lugar do quadro 0; o nó cai de novo e emenda."""
        s.liga(s.l.fixas)
        ti = .30
        tv = s.f / FPS - TOTAL / FPS           # tempo até emendar (negativo)
        if t < ti:
            u = 1 - t / ti
            z, gi, ro = 2.6 * (1 - (1 - u) ** 2), -150 * u, .25 * u
            inc = 0
        else:
            d = t - ti
            z, gi, ro = (max(0, 1.5 * d - 12 * d * d)), 0, .05 * math.exp(-d * 6) * math.sin(d * 22)
            inc = 0
        d = tv + .09
        if d > 0:
            z += max(0, 1.3 * d - 14 * d * d)
        m = s.em_pe(t, inc, z, gi, ro)
        q = t - ti
        s.l.poe(m, 0, None, .66, (.10 + (.5 * math.exp(-q * 3) * math.sin(q * 13) if q > 0 else .4), (.5 * math.exp(-q * 2.5) * math.cos(q * 10) if q > 0 else .5) * clamp(-tv * 2)))
        fs = s.f - TOTAL + Q0
        if fs >= 0:
            s.no.poe(fs, NO)
        s.camA(tv)


WBM = L.WB / 2

if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
