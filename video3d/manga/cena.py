"""Esponja de maquiagem em formato de manga, em 3D. Reusa ../potes/cena.py (estúdio) e ../cereja/cena.py (peças)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("cereja3d", Path(__file__).resolve().parents[1] / "cereja" / "cena.py")
K = importlib.util.module_from_spec(_e)
_e.loader.exec_module(K)
B = K.B
clamp, suave, sai, mat, loft, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.loft, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 360
CORTES = [("A", 0.0), ("B", 2.0), ("C", 3.8), ("D", 6.4), ("E", 7.7)]
FUNDO = -.80  # ponto mais baixo da manga em pé


def catmull(p, n):
    p, r = [np.array(x, float) for x in p], []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]
        for k in range(n):
            u = k / n
            r.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3))
    return r + [p[-1]]


def manga(m, nome="manga"):
    est = [(-.80, .02, 0), (-.775, .20, 0), (-.68, .37, .01), (-.50, .50, .02), (-.25, .565, .025), (0, .545, .01),
           (.24, .46, -.03), (.46, .345, -.10), (.64, .245, -.175), (.76, .175, -.225), (.825, .10, -.25), (.845, .02, -.26)]
    L, n = catmull(est, 7), 56
    V, F = [], []
    for z, r, x in L:
        r = max(r, .004)
        for i in range(n):
            a = math.tau * i / n
            V.append((x + r * math.cos(a), .90 * r * math.sin(a), z))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(L) - 1) for j in range(n)]
    F += [tuple(reversed(range(n))), tuple(range((len(L) - 1) * n, len(L) * n))]
    o = obj(nome, V, F, m, 180)
    me = o.data
    bpy.data.objects.remove(o)
    return me


def materiais():
    M = {}
    m = mat("esponja", (1.0, .60, .0), .80, Sheen_Weight=.0, Subsurface_Weight=.03, Subsurface_Scale=.05)
    nt = m.node_tree
    co, no, vo, su, bu = (nt.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeTexVoronoi", "ShaderNodeMath", "ShaderNodeBump"))
    no.inputs["Scale"].default_value, vo.inputs["Scale"].default_value = 70, 62
    nt.links.new(co.outputs["Object"], no.inputs["Vector"])
    nt.links.new(co.outputs["Object"], vo.inputs["Vector"])
    su.operation = "ADD"
    nt.links.new(no.outputs[0], su.inputs[0])
    nt.links.new(vo.outputs["Distance"], su.inputs[1])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .32, .012
    nt.links.new(su.outputs[0], bu.inputs["Height"])
    nt.links.new(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    M["esponja"] = m
    M["base"] = mat("base", (.70, .36, .20), .12, Coat_Weight=1.0, Coat_Roughness=.05, Subsurface_Weight=.2, Subsurface_Scale=.05)
    M["po"] = mat("po", (.90, .55, .42), .95, Sheen_Weight=.3)
    M["ouro"] = mat("ouro", (.95, .62, .24), .18, Metallic=1.0)
    M["folha"] = mat("folha", (.03, .22, .03), .3, Coat_Weight=.6, Coat_Roughness=.1)
    M["nerv"] = mat("nerv", (.25, .45, .10), .4)
    return M


def folha(M, comp, larg, sem):
    rnd = random.Random(sem)
    c, v0 = rnd.uniform(.25, .5), rnd.uniform(-.2, .2)
    V, nu, nv = [], 30, 11
    for i in range(nu + 1):
        u = i / nu
        w = larg * math.sin(math.pi * u ** .75) ** .9 + .004
        for j in range(nv):
            s = 2 * j / (nv - 1) - 1
            V.append(((u) * comp, s * w, .35 * abs(s) * w + c * u * (1 - u) * comp * .8 + .012 * math.sin(u * 40 + abs(s) * 6) * abs(s) + v0 * s * w))
    F = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(nu) for j in range(nv - 1)]
    o = obj("folhona", V, F, M["folha"], 180)
    o.modifiers.new("s", "SOLIDIFY").thickness = .012
    r = vazio("fo")
    o.parent = r
    t = K.tubo("ner", [V[i * nv + nv // 2] for i in range(nu + 1)], .014, M["nerv"], r, .004)
    t.location.z = .010
    return r


class Mole:
    """Manga que deforma de verdade ao encostar no chão: amassa embaixo e estufa pros lados."""

    def __init__(s, me, nome):
        s.me = me.copy()
        s.o = bpy.data.objects.new(nome, s.me)
        bpy.context.collection.objects.link(s.o)
        n = len(me.vertices)
        s.co = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", s.co)
        s.co = s.co.reshape(-1, 3)

    def poe(s, loc, q, esc=1.0, estica=1.0, piso=0.0):
        """loc = centro. O que passaria do piso vira amasso."""
        v = (s.co * esc) @ np.array(q.to_matrix()).T
        v[:, 2] *= estica
        v[:, :2] /= math.sqrt(estica)
        z = v[:, 2] + loc[2] - piso
        d = max(0.0, -float(z.min()))
        if d > 0:
            alt = float(z.max()) + d
            u = (z + d) / alt                       # 0 embaixo, 1 no topo
            z = np.where(u < 1, (alt - d) * (u + (1 - u) ** 6 * 0) , z)
            chato = .055 * min(1, d / .1)
            z = np.maximum(z - chato * np.exp(-u * 9), .001)
            k = 1 + 1.15 * d / alt * np.exp(-((u - .28) / .42) ** 2) + .5 * d / alt * np.exp(-u * 7)
            c = v[:, :2].mean(0)
            v[:, :2] = c + (v[:, :2] - c) * k[:, None]
        v[:, 2] = z
        s.me.vertices.foreach_set("co", v.astype(np.float32).ravel())
        s.me.update()
        s.o.location = (loc[0], loc[1], piso)


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.26, .115, .62, 1)
    nt["Roughness"].default_value = .38
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.55, .42, .86, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .42, .80), 620
    l["contra"].color, l["lado"].color = (1, .75, .92), (.92, .86, 1)
    l["chave"].energy = 600


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.me = manga(M["esponja"])
        s.h, s.h2 = Mole(s.me, "agua"), Mole(s.me, "fundo2")  # nome "agua": fica fora do borrão (malha muda por quadro)
        s.h2.o.name = "agua.001"
        rnd = random.Random(8)
        s.folhas = []
        for i, (x, y, a, c) in enumerate(((-.35, .55, 155, 1.9), (.45, .60, 35, 1.8), (.55, .2, -12, 1.5), (-.6, .15, 195, 1.55), (.1, .85, 95, 1.7))):
            f = folha(M, c, .27, i)
            f.location, f.rotation_quaternion = (x, y, .03), Euler((0, -.12, math.radians(a))).to_quaternion()
            s.folhas.append(f)
        s.flor = [poe_malha("fl", s.me, None, None) for _ in range(6)]
        for o in s.flor:
            o.rotation_mode = "QUATERNION"
        # base líquida: gota e rastro
        V, n = [], 48
        L = [(math.cos(a) ** .8 if a < math.pi / 2 - 1e-6 else .004, math.sin(a)) for a in [math.pi / 2 * i / 12 for i in range(13)]]
        for r, z in [(.93, 0)] + L:
            V += [(r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), z + (.10 if z else 0) * 0) for i in range(n)]
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(13) for j in range(n)]
        s.gota = obj("gota", V, F, M["base"], 180)
        s.rastro = bpy.data.objects.new("agua.002", bpy.data.meshes.new("rastro"))
        bpy.context.collection.objects.link(s.rastro)
        s.rastro.data.materials.append(M["base"])
        # pó compacto
        s.lata = [loft("lata", [(2.3, 2.3, 1.15, 0), (2.5, 2.5, 1.25, .03), (2.5, 2.5, 1.25, .24), (2.44, 2.44, 1.22, .28), (2.32, 2.32, 1.16, .28),
                                (2.30, 2.30, 1.15, .20)], M["ouro"], tampa1=False, liso=40),
                  loft("disco", [(2.31, 2.31, 1.15, .1), (2.31, 2.31, 1.15, .205), (2.2, 2.2, 1.1, .225)], M["po"], liso=40)]
        ms = []
        for k in range(3):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1)
            o = bpy.context.object
            for v in o.data.vertices:
                v.co *= rnd.uniform(.65, 1.3)
            o.data.materials.append(M["po"])
            ms.append(o.data)
            bpy.data.objects.remove(o)
        s.graos = []
        for i in range(1500):
            o = poe_malha("gr", rnd.choice(ms), None, None)
            o.rotation_mode = "QUATERNION"
            a, e = rnd.uniform(0, math.tau), rnd.betavariate(1.6, 1.3) * 1.35 + .1
            sp = rnd.uniform(1.2, 9.5)
            s.graos.append(dict(o=o, d=Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))), v=sp,
                                r=(rnd.uniform(.006, .016) if rnd.random() < .85 else rnd.uniform(.018, .040)), a=a, p0=rnd.uniform(.25, .6), gi=rnd.uniform(-9, 9)))
        # chuva
        nn = 17
        s.esc = [rnd.uniform(.56, .68) for _ in range(nn)]
        raios = [.60 * e for e in s.esc]
        s.nasce = [1.55 * i / nn + rnd.uniform(0, .05) for i in range(nn)]
        s.traj = B.simula((4.9, 3.0, 9), raios, s.nasce, 4.2, 12)
        s.chuva = []
        for i in range(nn):
            v = vazio("mv")
            o = poe_malha("mc", s.me, None, v)
            o.scale = (s.esc[i],) * 3
            o.rotation_euler = Euler((math.radians(90 + rnd.uniform(-22, 22)), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28)))
            z = s.traj[:, i, 2]
            q = next((k for k in range(int(s.nasce[i] * FPS) + 1, len(z)) if z[k] < z[k + 1 if k + 1 < len(z) else k] + 1e-4 or z[k] < raios[i] + .2), len(z) - 1)
            s.chuva.append(dict(v=v, o=o, t1=q / FPS, eixo=Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), .1)).normalized(), giro=rnd.uniform(-1.3, 1.3)))

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in [s.h.o, s.h2.o, s.gota, s.rastro, *s.flor, *s.lata, *[g["o"] for g in s.graos], *[c["o"] for c in s.chuva],
                  *[c for fo in s.folhas for c in fo.children]]:
            o.hide_render = True
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.5):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = .8

    @staticmethod
    def quique(t, alt, g=26.0):
        """Altura da base e esticada, caindo de alt com 3 quiques."""
        t1 = math.sqrt(2 * alt / g)
        if t < t1:
            return alt - .5 * g * t * t, 1 + .16 * clamp(t / t1)
        t -= t1
        for h, am in ((.62, .52), (.20, .30), (.05, .14)):
            c = .17   # tempo amassada
            if t < c:
                return -am * math.sin(math.pi * t / c), 1.0
            t -= c
            v = math.sqrt(2 * h * g)
            if t < 2 * v / g:
                return v * t - .5 * g * t * t, 1 + .12 * abs(1 - t * g / v) * am * 2
            t -= 2 * v / g
        return -.035 * math.exp(-t * 6) * math.sin(t * 26), 1.0

    def tomadaA(s, t):
        """'Isso não é uma manga': parece fruta em cima das folhas, cai e esmaga feito gelatina."""
        for fo in s.folhas:
            for c in fo.children:
                c.hide_render = False
        s.h.o.hide_render = False
        # já no ar no quadro 0
        z, e = s.quique(t + .26, 2.9)
        q = Euler((0, math.radians(-9), math.radians(-12))).to_quaternion()
        s.h.poe((0, -.25, .845 + z), q, 1.0, e)
        k = suave(t / 2)
        s.mira(-22 + 26 * k, 15 - 4 * k, 8.6 - 2.3 * k, (0, 0, 1.75 - .62 * k), 60, 2 - 2 * k)

    def tomadaB(s, t):
        """Seis esponjas entram girando e formam a flor da foto."""
        c = Vector((0, 0, 3.6))
        for i, o in enumerate(s.flor):
            o.hide_render = False
            u = B.mola(max(0, t - .035 * i) * 1.5, 5, 1.15)
            sai_ = clamp((t - 1.55) / .25) ** 2
            r = .98 + 3.4 * (1 - u) + 4.5 * sai_ + .05 * math.sin(t * 7 - i)
            a = math.tau * i / 6 + 1.9 * (1 - u) + .55 * t
            d = Vector((math.sin(a), 0, math.cos(a)))
            o.location = c + d * r
            o.rotation_quaternion = Quaternion((0, 1, 0), a + math.pi) @ Quaternion((0, 0, 1), .25 * math.sin(t * 5 + i))
            o.scale = (.92,) * 3
        k = suave(t / 1.8)
        s.mira(-16 + 28 * k, 9 - 6 * k, 12.4 - .7 * k, c + Vector((0, 0, -.1)), 60, -8 + 12 * k)

    def tomadaC(s, t):
        """Aperta na base líquida, arrasta e deixa a faixa lisinha."""
        x0, x1 = -.95, 1.02
        ta, tb, tc, td = .42, .72, 1.75, 2.0
        s.h.o.hide_render = s.gota.hide_render = False
        inc = math.radians(38)
        if t < ta:
            z, p, x = 2.6 * (1 - clamp(t / ta) ** 2), 0, x0
        elif t < tb:
            u = (t - ta) / (tb - ta)
            z, p, x = 0, .34 * math.sin(math.pi / 2 * min(1, u * 1.6)) + .05 * math.sin(u * 9), x0
        elif t < tc:
            u = suave((t - tb) / (tc - tb))
            z, p, x = 0, .34 - .06 * u, x0 + (x1 - x0) * u
        else:
            u = clamp((t - tc) / .5)
            z, p, x = 1.5 * suave(u * 1.1), .28 * (1 - clamp(u * 3)), x1 + .25 * u
        q = Euler((math.radians(-14), inc * (1 if t < tb else 1 + .25 * math.sin((t - tb) * 3)), math.radians(8))).to_quaternion()
        v = (s.h.co) @ np.array(q.to_matrix()).T
        s.h.poe((x, 0, -float(v[:, 2].min()) + z - p), q, 1.0, 1.0)
        k = suave((t - ta) / .2)
        s.gota.location = (x0, 0, 0)
        s.gota.scale = (.50 + .16 * k, .46 + .10 * k, .30 - .255 * k)
        if t > ta + .05:
            s.rastro.hide_render = False
            nu, nv, V = 90, 30, []
            fim = min(x, x1) + .10
            for i in range(nu + 1):
                xx = x0 - .1 + (fim - x0 + .1) * i / nu
                u = (xx - x0) / (x1 - x0)
                w = (.50 - .07 * u + .018 * math.sin(xx * 9) + .010 * math.sin(xx * 23)) * min(1, .55 + 3 * max(0, (fim - xx) / .5)) ** .5
                for j in range(nv + 1):
                    b = 2 * j / nv - 1
                    h = (.034 - .012 * u) * max(0, 1 - abs(b) ** 7) + .0045 * math.sin(b * 17 + math.sin(xx * 2)) * (1 - b * b) + .010 * math.exp(-((abs(b) - .93) / .06) ** 2)
                    V.append((xx, b * w, max(.002, h)))
            F = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
            me = s.rastro.data
            me.clear_geometry()
            me.from_pydata(V, [], F)
            me.shade_smooth()
            me.update()
        k = suave(t / 2.4)
        s.mira(20 - 32 * k, 30 - 5 * k, 9.6 - .5 * k, (-.10 + .2 * k, 0, .75), 58)

    def tomadaD(s, t):
        """Bate no pó compacto: explosão de pó."""
        ti = .20
        piso = .225
        s.h.o.hide_render = False
        for o in s.lata:
            o.hide_render = False
        q = Euler((math.radians(8), math.radians(14), math.radians(20))).to_quaternion()
        if t < ti:
            z = 3.0 * (1 - clamp(t / ti)) + 0
            e = 1.12
        else:
            tt = t - ti
            z = -.46 * math.sin(math.pi * clamp(tt / .20)) if tt < .2 else .42 * math.sin(math.pi * clamp((tt - .2) / .5)) if tt < .7 else -.05 * math.sin((tt - .7) * 20) * math.exp(-(tt - .7) * 6)
            e = 1.0
        s.h.poe((0, 0, piso + .80 + z), q, 1.0, e, piso)
        for g in s.graos:
            tt = t - ti
            g["o"].hide_render = tt <= 0
            tt = max(0, tt)
            r = g["v"] * (1 - math.exp(-tt * 3.1)) / 3.1
            pos = Vector((math.cos(g["a"]) * g["p0"], math.sin(g["a"]) * g["p0"], piso)) + g["d"] * r
            pos.z += -.55 * tt * tt * (1 + 18 * g["r"]) + .05 * math.sin(tt * 4 + g["gi"])
            pos.x += .10 * math.sin(tt * 3 + g["gi"] * 2) * tt
            pos.z = max(pos.z, .004 if math.hypot(pos.x, pos.y) > 1.25 else piso + .004)
            g["o"].location = pos
            g["o"].scale = (g["r"],) * 3
            g["o"].rotation_quaternion = Quaternion((.3, .5, .8), g["gi"] * tt)
        k = suave(t / 1.3)
        tr = .05 * math.exp(-max(0, t - ti) * 9) * math.sin(t * 95) if t > ti else 0
        s.mira(-14 + 16 * k, 17 - 2 * k, 7.6 - .4 * k, (0, 0, 1.15 + tr), 58)

    def tomadaE(s, t):
        """Chuva de esponjas quicando em volta da maior."""
        s.h.o.hide_render = False
        c = t + .5
        treme = sum(.10 * math.exp(-(c - x["t1"]) * 7) * math.sin((c - x["t1"]) * 24) for x in s.chuva if c > x["t1"]) * .5
        a = -.35 + .5 * t
        s.h.poe((0, 1.15, 1.25 * .80 - .03 - .10 * max(-.4, min(.9, treme))), Euler((0, 0, a)).to_quaternion(), 1.25, 1 + .10 * max(-1, min(1, treme)))
        q_ = clamp(c * FPS, 0, len(s.traj) - 1)
        i0 = int(q_)
        P = s.traj[i0] * (1 - (q_ - i0)) + s.traj[min(i0 + 1, len(s.traj) - 1)] * (q_ - i0)
        for x, p, tn, e in zip(s.chuva, P, s.nasce, s.esc):
            x["o"].hide_render = bool(c < tn + .02)
            d = c - x["t1"]
            am = 1 - .34 * math.exp(-d * 6) * math.cos(d * 21) if d > 0 else 1.08
            x["v"].location = (p[0], p[1] - 1.25, p[2] - .12 - (1 - am) * .25 - .02)
            x["v"].scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)
            x["v"].rotation_quaternion = Quaternion()
            x["o"].rotation_mode = "XYZ"
        k = sai(t / 4.3, 1.4)
        s.mira(26 - 44 * k, 18 - 3 * k, 11.2 - 1.3 * k, (0, -.1, 1.35), 58)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
