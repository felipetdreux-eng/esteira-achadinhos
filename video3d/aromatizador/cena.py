"""Aromatizador redondo: o tênis solta nuvem de chulé, o disco gruda na sapateira e vira jardim. Reusa prateleira, escova-ventilador e gancho-cintos."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("pecas_arom", Path(__file__).resolve().parent / "pecas.py")
Q = importlib.util.module_from_spec(_e)
_e.loader.exec_module(Q)
P, E, H, B, K = Q.P, Q.E, Q.H, Q.B, Q.K
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio
qx, qy, qz, PAREDE = Q.qx, Q.qy, Q.qz, Q.PAREDE
SX, SY, Z0, ZM, ZT = Q.SX, Q.SY, Q.Z0, Q.ZM, Q.ZT

FPS = 30
TOTAL = 354
CORTES = [("A", 0.0), ("B", 2.6), ("C", 4.9), ("D", 6.8), ("E", 7.9), ("F", 8.7), ("G", 9.7)]
TI = 1.5                                   # o disco bate na parede
RD = .41
FUNDO_Y = SY - .065                        # face da parede do fundo
ALVO = Vector((.06, FUNDO_Y, ZM + 1.39))
SALVA = [(.42, "roxo", (1.14, ZM + 1.36)), (.86, "menta", (-1.04, ZM + 1.38))]
PULOS_D = [.20, .42, .64]
QUEDA_E, BATE_F = .40, .36
SUSTO = .95


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.008, .022, .078, 1)
    nt["Roughness"].default_value = .5
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.90, .94, 1, 1), .50
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.45, .62, 1), 300
    l["contra"].color, l["lado"].color = (.86, .92, 1), (.92, .96, 1)
    l["chave"].energy, l["frente"].energy, l["lado"].energy = 660, 620, 340
    for n, dz in (("chave", 1.4), ("lado", 1.4), ("contra", 1.8), ("topo", 1.6), ("frente", 1.0), ("halo", .8)):
        bpy.data.objects[n].location.z += dz
    bpy.data.objects["chave"].location.y -= 1.6
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.visible_camera = False


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = Q.materiais()
        M["olhob"] = mat("olhob", (.92, .93, .88), .12, Coat_Weight=1.0)
        s.gc = Q._mod("gc3d", "gancho-cintos/cena.py")
        M["aco"] = M["inox"]
        estudio()
        s.cam = B.camera()
        s.sap = Q.sapateira(M)
        s.t1 = Q.Tenis(M)
        s.t2 = s.t1.copia()
        s.t3 = Q.Tenis(M, "lona2", "sola2")
        s.t4 = s.t3.copia()
        s.d = {c: Q.Disco(M, c) for c in Q.CORES}
        s.nuv = Q.Nuvem(M, 64)
        s.ch = Q.Chuva(M, 260)
        s.br = Q.Brisa(M)
        s.che = Q.Brisa(M, 7, 30, "cheiro")
        s.mos = Q.Moscas(M, 4)
        s.bq = [Q.Buque(M, 7, 1), Q.Buque(M, 6, 2)]
        rnd = random.Random(7)
        # nuvem principal: bolotas em volta de um centro
        s.bol = []
        for i in range(24):
            z = 1 - 2 * (i + .5) / 24
            a = i * 2.39996
            s.bol.append(dict(p=Vector((math.sqrt(1 - z * z) * math.cos(a) * rnd.uniform(.72, 1.0), math.sqrt(1 - z * z) * math.sin(a) * .42, z * rnd.uniform(.50, .62))), r=rnd.uniform(.34, .50), f=rnd.uniform(0, 6),
                              v=Vector((rnd.uniform(-1, 1), rnd.uniform(-1.6, -.6), rnd.uniform(-.3, 1.0)))))
        s.fio = [dict(k=i % 4, f=(i // 4) / 9 + rnd.uniform(0, .05), x=rnd.uniform(-.14, .14), r=rnd.uniform(.17, .28), g=rnd.uniform(0, 6), v=Vector((rnd.uniform(-1.3, 1.3), rnd.uniform(-2, -.8), rnd.uniform(-.2, 1.2)))) for i in range(36)]
        s.pet = []
        for i in range(260):
            a, b = rnd.uniform(0, math.tau), rnd.random()
            s.pet.append(dict(a=a, b=b, v=rnd.uniform(2.6, 7.5), t=rnd.uniform(0, 1), f=rnd.uniform(0, 6), e=rnd.uniform(.8, 1.35)))
        # armário
        s.arm = [H.caixas("arm", [(0, .55, 3.0, 7.5, .1, 10)], M["madeira"], None)]
        bpy.context.view_layer.update()
        s.varao = K.tubo("varao", [(-3, 0, 4.72), (3, 0, 4.72)], .055, M["ouro_v"] if "ouro_v" in M else M["paraf"], None)
        s.cam_ = []
        for i, (c, x) in enumerate((("azul", -1.62), ("branco", -1.22), ("rosa", -.80), ("branco", -.38))):
            v = vazio("cabide")
            l = s.gc.roupa(M, c, 0, 5 + i, 2.5, v)
            for o in l:
                o.location = (0, 0, -.26)
            s.cam_.append((v, x, l))
        # gaveta
        s.gav = vazio("gav")
        w, dp, a = 3.0, 2.3, 1.0
        s.gp = [Q.bisel(H.caixas("gmad", [t], M["madeira"], s.gav), .018) for t in
                ((0, 0, .04, w, dp, .08), (-w / 2 + .04, 0, a / 2, .08, dp, a), (w / 2 - .04, 0, a / 2, .08, dp, a), (0, dp / 2, a / 2, w, .08, a), (0, -dp / 2 - .05, a / 2 + .02, w + .2, .12, a + .22))]
        k = H.loft("pux", [P.c_(.05, 0), P.c_(.05, .10), P.c_(.13, .13), P.c_(.145, .18), P.c_(.12, .23), P.c_(.03, .245)], M["paraf"], s.gav, liso=60)
        k.location, k.rotation_quaternion, k.rotation_mode = (0, -dp / 2 - .11, .52), (1, 0, 0, 0), "QUATERNION"
        k.rotation_quaternion = qx(math.pi / 2)
        s.gp.append(k)
        s.com = [Q.bisel(H.caixas("com", [t], M["madeira"], None), .02) for t in ((0, 2.35, 2.10, 3.5, 2.4, .14), (-1.68, 2.35, 1.0, .14, 2.4, 2.1), (1.68, 2.35, 1.0, .14, 2.4, 2.1), (0, 1.25, .36, 3.3, .12, .70), (0, 3.45, 1.0, 3.3, .1, 2.1), (0, 2.35, .68, 3.3, 2.3, .06))]
        s.rou = [(Q.dobrada(M, "creme", 1.3, 1.9, 3, .15, 3)[0], (-.70, 0, 0)), (Q.dobrada(M, "branco", 1.3, 1.9, 3, .15, 5, True)[0], (.70, 0, 0))]
        s.vr, s.vp = Q.vaso(M)
        s.todos = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE") and o.name != "fundo"]

    # ------------------------------------------------ quadro
    def pose(s, f):
        t = f / FPS
        bpy.context.scene.cycles.transparent_max_bounces = 96
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.todos:
            o.hide_render = True
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.9, f=2.6):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def sapatos(s, t, arroto=(0, 0, 0, 0)):
        s.liga(s.sap)
        am = [1 + a for a in arroto]
        s.t1.poe((-.62, .02, ZM), math.radians(180 + 34), .70, am[0])
        s.t2.poe((.62, .02, ZM), math.radians(180 + 34), .70, am[1])
        s.t3.poe((-.62, .02, Z0), math.radians(180 - 30), .70, am[2])
        s.t4.poe((.62, .02, Z0), math.radians(180 - 30), .70, am[3])
        return [x.boca() for x in (s.t1, s.t2, s.t3, s.t4)]

    def rajada(s, t, ori, n0, n, forca=1.0, abre=1.15, dura=1.6, tam=1.0, caixa=True):
        """Explosão de pétalas saindo do disco pra fora do nicho."""
        if t <= 0:
            return
        for i in range(n0, n0 + n):
            p = s.pet[i]
            tt = t - .16 * p["t"]
            if tt <= 0 or tt > dura:
                continue
            k = 1.5
            d = p["v"] * forca * (1 - math.exp(-k * tt)) / k
            c = abre * p["b"] ** .6
            x = Vector((math.cos(p["a"]) * math.sin(c), -math.cos(c), math.sin(p["a"]) * math.sin(c) * .9)) * (d + .05)
            l = Vector(ori) + Vector((math.cos(p["a"]), 0, math.sin(p["a"]))) * .32 + x + Vector((.10 * math.sin(tt * 5 + p["f"]), 0, .10 * math.cos(tt * 4 + p["f"]) - .55 * tt * tt))
            if caixa:                                  # dentro do nicho não fura teto nem lado; fora, abre aos poucos
                fo = 2.6 * max(0, -SY - .1 - l.y)
                for e, a, b in ((0, -SX + .12, SX - .12), (2, ori[2] - 1.2, ZT - .12)):
                    d_ = l[e] - ori[e]
                    lim = (abs((b if d_ > 0 else a) - ori[e])) * (.35 + .65 * ((p["f"] * 7.3) % 1)) + fo
                    l[e] = ori[e] + lim * math.tanh(d_ / max(.05, lim))
            s.ch.poe(i, l, tt, tam * p["e"] * clamp(tt / .08) * clamp((dura - tt) / .35))

    # ------------------------------------------------ cenas
    def centro(s, t):
        return Vector((-.42 + .07 * math.sin(t * 2.2), -1.15 - .10 * t, ZM + 1.50 + .16 * suave(t / 1.3) + .03 * math.sin(t * 5)))

    def nuvens(s, t, bocas):
        """Chulé: bolotas que sobem dos 4 tênis e uma nuvem gorda com olhos; em TI + .1 a rajada leva tudo."""
        d = t - TI - .05
        L = []
        C = s.centro(t)
        enche = .80 + .20 * suave((t + .2) / 1.3)
        for b in s.bol:
            p = C + b["p"] * enche + Vector((.03 * math.sin(t * 4 + b["f"]), 0, .03 * math.cos(t * 3.4 + b["f"])))
            r = b["r"] * enche * (1 + .05 * math.sin(t * 6 + b["f"]))
            if d > 0:
                dist = .05 * b["p"].length
                e = max(0, d - dist)
                p += (b["v"] * 2.2 + b["p"] * 4.2 + Vector((0, -2.0, .8))) * (1 - math.exp(-2.6 * e)) / 2.6 * 1.5
                r *= clamp(1 - e / .78) ** .7
            if -.08 < d < .5 and p.y < C.y and abs(p.x - C.x) < .75 and abs(p.z - C.z) < .5:
                p.y += .75 * clamp((d + .08) / .06)       # ninguém na frente dos olhos
            L.append((p, r, .5 * math.sin(t + b["f"]) + 2.5 * max(0, d)))
        for q in s.fio:
            u = (q["f"] + t * .62) % 1
            b = bocas[q["k"]]
            cima = q["k"] < 2
            alvo = C + Vector((q["x"] * 3, .25, -.35)) if cima else Vector((b.x * 1.05 + q["x"] * 2, -1.55, b.z + .62))
            m = Vector((b.x + q["x"], b.y - .15, b.z + .42))
            p = b * (1 - u) ** 2 + m * 2 * u * (1 - u) + alvo * u * u
            r = q["r"] * min(1, .25 + 2.2 * u) * (1 if cima else clamp((1 - u) / .35))
            if d > 0:
                p = p + q["v"] * 2.3 * (1 - math.exp(-2.6 * d)) / 2.6 * 1.6
                r *= clamp(1 - d / .55)
            L.append((p, r, q["g"] + t))
        # linhas de cheiro subindo e moscas em volta
        n, m = s.che.n, s.che.k
        u = np.linspace(0, 1, m)
        X, A = np.zeros((n, m, 3)), np.zeros((n, m))
        for i in range(n):
            x0 = C.x + (i - 3) * .36 if i < 5 else bocas[i - 3].x - .1
            z0, h = (C.z + .30 + .18 * math.cos((i - 2) * .9), .95) if i < 5 else (bocas[i - 3].z, .70)
            y = C.y - .15 if i < 5 else -1.05
            X[i] = np.c_[x0 + .085 * np.sin(u * 9 - t * 7 + i * 1.9) * (.3 + u), np.full(m, y), z0 + u * h]
            A[i] = np.sin(np.pi * u) ** .8 * (.55 + .45 * math.sin(t * 4 + i * 1.3)) * clamp(1 - max(0, d) / .12) * (i < 5)
        s.che.poe(X, A, .060, s.cam.location)
        for i in range(4):
            w = t * (7 + i) * (1 if i % 2 else -1) + i * 1.6
            cx, cy, cz = ((-1.28, -.05, .72), (1.48, -.1, .62), (.62, .1, .98), (-.72, .1, 1.02))[i]
            p = C + Vector((cx + .17 * math.cos(w), cy + .12 * math.sin(w), cz + .10 * math.sin(2 * w)))
            if d > 0:
                p += Vector(((-1) ** i * 3.2, -2.0, 1.4 + .8 * i)) * d * (1 + d)
            s.mos.poe(i, p, w + (math.pi if i % 2 == 0 else 0), t, 1.15 * clamp((.95 - d) / .3))
        s.nuv.poe(L)
        if d < .5:
            e = C + Vector((.04, -.86 * enche, .06))
            susto = clamp((t - TI + .12) / .1)
            if d > 0:
                e += Vector((-.5, -3.4, 1.0)) * d * 1.5 + Vector((0, -.45 * clamp(d / .05), 0))
                L.append((e + Vector((0, .50, -.04)), .50 * clamp((.5 - d) / .3), 0))
                s.nuv.poe(L)
            s.nuv.olhos(e, .165 * (1 + .35 * susto) * clamp((.5 - d) / .2), (.9 * (1 - susto) if t > .25 else 0, .5), 1 - 1.9 * susto, 1, .06)

    def disco_a(s, t):
        """Na frente, mira, toma impulso e dispara na parede do fundo."""
        casa = Vector((.98, -2.05, ZM + .62))
        if t < 1.16:
            k = suave((t - .80) / .34)
            p = casa + Vector((.05 * math.sin(t * 4), -.55 * k, .07 * math.sin(t * 5.2) + .06 * k))
            q = qz(-.36 + .10 * math.sin(t * 3)) @ qx(-.10 - .25 * k) @ PAREDE
            s.d["rosa"].poe(p, q, RD * 1.02, 1 - .18 * k)
        else:
            u = clamp((t - 1.16) / (TI - 1.16))
            de = casa + Vector((.05 * math.sin(1.16 * 4), -.55, .07 * math.sin(1.16 * 5.2) + .06))
            if t < TI:
                w = u ** 1.8
                p = de.lerp(ALVO, w) + Vector((0, 0, .22)) * math.sin(math.pi * w)
                q = qz(-.36 * (1 - w)) @ qx(-.35 * (1 - w)) @ PAREDE @ qz(math.tau * w)
                s.d["rosa"].poe(p, q, RD, .82 + .4 * w)
            else:
                _, _, am = Q.chega(t, TI, de, ALVO)
                s.d["rosa"].poe(ALVO, PAREDE, RD, am)

    def cam_a(s, k, tr=0):
        s.mira(-13 + 11 * k, 9 - 2 * k, 13.9 - 1.0 * k, (0, -.2, 2.48 + tr), 62, 0, 1.3, 2.6)

    def tomadaA(s, t):
        ar = [.055 * math.sin(t * 9 + i * 1.7) * (1 if t < TI else math.exp(-(t - TI) * 6)) for i in range(4)]
        d = t - TI
        if d > 0:
            ar = [a - .12 * math.exp(-d * 8) * math.cos(d * 30) for a in ar]
        b = s.sapatos(t, ar)
        s.nuvens(t, b)
        s.disco_a(t)
        s.rajada(d, ALVO + Vector((0, -.25, 0)), 0, 190, 1.45, 1.0, 1.5)
        s.cam_a(.5 * suave(t / 2.6), .05 * math.exp(-max(0, d) * 9) * math.sin(d * 85) if d > 0 else 0)

    def jardim(s, t, bocas, t0=(0, .2), bal=.05):
        for i, bq in enumerate(s.bq):
            bq.poe(bocas[i] + Vector((0, 0, -.10)), t - t0[i], .64, bal)

    def tomadaB(s, t):
        """Mais discos grudam e os tênis viram vaso de flor."""
        am = 0
        for ti, c, (x, z) in SALVA:
            a = Vector((x, FUNDO_Y, z))
            p, u, k = Q.chega(t, ti, (x * .4 + .8, -5.2, z - .35), a, .34)
            if t > ti - .33:
                s.d[c].poe(p, qx(-.5 * (1 - u)) @ PAREDE @ qz(4 * (1 - u)), RD, k)
            if t > ti:
                am -= .05 * math.exp(-(t - ti) * 8) * math.cos((t - ti) * 30)
                s.rajada(t - ti, a + Vector((0, -.25, 0)), 60 if c == "roxo" else 130, 50, .9, 1.1, 1.3, .9)
        s.d["rosa"].poe(ALVO, PAREDE, RD, 1)
        b = s.sapatos(t, [am + (.10 * math.exp(-(t - .55) * 5) * math.sin((t - .55) * 20) if t > .55 else 0)] + [am + (.10 * math.exp(-(t - 1.0) * 5) * math.sin((t - 1.0) * 20) if t > 1.0 else 0)] + [am] * 2)
        s.jardim(t, b, (.55, 1.0))
        k = suave(t / 2.3)
        s.mira(15 - 22 * k, 11 - 3 * k, 9.3 - .9 * k, (0, -.1, ZM + .98), 62, 0, .6, 2.2)

    def tomadaC(s, t):
        """De perto: brisa e pétalas saindo dos furinhos."""
        s.liga(s.arm)
        y = .50
        puff = sum(math.exp(-max(0, t - a) * 7) * math.sin(max(0, t - a) * 26) * (t > a) for a in (.16, .72, 1.28))
        c = Vector((0, y, 3.7))
        gi = .25 * t
        s.d["rosa"].poe(c, PAREDE @ qz(gi), 1.0, 1 + .10 * puff)
        k = suave(t / 1.9)
        s.mira(-34 + 24 * k, 8 + 8 * k, 8.2 - .6 * k, (0, y - .5, 3.7), 62, 0, .35, 2.4)
        cam = s.cam.location
        R = np.array((PAREDE @ qz(gi)).to_matrix())
        n, m = s.br.n, s.br.k
        u = np.linspace(0, 1, m)
        X, A = np.zeros((n, m, 3)), np.zeros((n, m))
        for i, a in enumerate(Q.ANG):
            di = np.array([math.cos(a), math.sin(a), 0])
            comp = 1.7 + .35 * math.sin(i * 2.1)
            r = Q.RF + .95 * u ** 1.5 * comp * .62
            z = Q.ZF + comp * .80 * u ** .85
            tw = a + .30 * u * math.sin(i * .7 + 1) + .035 * u * np.sin(u * 6 - t * 8 + i)
            X[i] = np.c_[r * np.cos(tw), r * np.sin(tw), z] @ R.T + np.array(c)
            fr = (t * 1.25 + (i * .618) % 1) % 1.5                # onda de força correndo na fita
            A[i] = np.exp(-((u - fr + .1) / .28) ** 2) * np.sin(np.pi * np.clip(u, 0, 1)) ** .5
        s.br.poe(X, A * clamp(t / .15 + .5), .075, cam)
        for i in range(95):
            p = s.pet[i]
            T = 1.15
            fa = (t / T + p["t"] + 1) % 1
            a = Q.ANG[(i * 7) % 36]
            tw = a + .5 * fa * math.sin(p["f"])
            r = Q.RF + 1.5 * fa ** 1.5 * (.5 + .8 * p["b"])
            z = Q.ZF - .02 + 2.3 * fa ** 1.1 * (.5 + .6 * p["b"])
            l = Vector((r * math.cos(tw), r * math.sin(tw), z))
            s.ch.poe(i, c + (PAREDE @ qz(gi)) @ l, t + p["f"], 1.1 * p["e"] * clamp(fa / .45) ** 1.3 * clamp((1 - fa) / .15))

    def tomadaD(s, t):
        """Armário: três discos grudam na madeira do lado das camisas."""
        s.liga([*s.arm, s.varao])
        tr = 0
        for i, (ti, c, x, z) in enumerate(zip(PULOS_D, ("menta", "roxo", "azul"), (.62, 1.16, .66), (3.75, 2.98, 2.22))):
            a = Vector((x - .05, .50, z))
            p, u, k = Q.chega(t, ti, (x + .8, -5, z + .3), a, .30, (0, 0, .2))
            if t > ti - .29:
                s.d[c].poe(p, qx(-.5 * (1 - u)) @ PAREDE @ qz(4 * (1 - u)), .40, k)
            if t > ti:
                tr += math.exp(-(t - ti) * 5) * math.sin((t - ti) * 17)
                s.rajada(t - ti, a + Vector((0, -.2, 0)), 80 * i, 22, 1.0, 1.35, 1.0, .85, False)
        for j, (v, x, l) in enumerate(s.cam_):
            s.liga(l)
            v.location = (x, -.10, 4.72 - .0)
            v.rotation_quaternion = qy(.045 * tr + .01 * math.sin(t * 3 + j)) @ qz(.5)
        k = suave(t / 1.1)
        s.mira(13 - 9 * k, 4, 10.6 - .6 * k, (-.05, 0, 3.32), 62, 0, .2, 3.0)

    def tomadaE(s, t):
        """Gaveta abre e o disco cai no tricô."""
        ab = sai(t / .30, 2.5)
        y = 2.3 * (1 - ab)
        s.liga([*s.gp, *s.com])
        s.gav.location = (0, y, .74)
        d = t - QUEDA_E
        am = 1 - .10 * math.exp(-d * 9) * math.cos(d * 30) if d > 0 else 1
        for i, (it, (x, yy, z)) in enumerate(s.rou):
            s.liga(it.pecas())
            it.r.location, it.r.rotation_quaternion = (x, yy + y, .83 + z * (am if x < 0 else 1)), Quaternion()
            it.r.scale = (1, 1, (am if x < 0 else 1))
        zt = .83 + .46 * .98
        ponto = Vector((-.62, -.12, zt - .012))
        if d < 0:
            h = 3.4 * (1 - clamp((t - QUEDA_E + .34) / .34) ** 2)
            s.d["rosa"].poe(ponto + Vector((0, 0, h)), qx(.5 * h) @ qz(h), .44, 1.05)
        else:
            s.d["rosa"].poe(ponto + Vector((0, 0, -.02 * math.exp(-d * 9))), qx(.02), .44, 1 - .34 * math.exp(-d * 10) * math.cos(d * 34))
            for i in range(46):
                p = s.pet[i + 100]
                tt = d - .1 * p["t"]
                if tt > 0:
                    r = .3 + p["v"] * .30 * (1 - math.exp(-2.5 * tt))
                    s.ch.poe(i + 100, ponto + Vector((math.cos(p["a"]) * r, math.sin(p["a"]) * r, .25 + (1.0 + 1.6 * p["b"]) * (1 - math.exp(-3 * tt)) - .3 * tt)), tt, p["e"] * clamp(tt / .08))
        s.d["menta"].poe((.80, .42 + y, .83 + .46), qz(.4), .44, 1)
        k = suave(t / .8)
        s.mira(-15 + 8 * k, 40 - 3 * k, 10.2 - .7 * k, (0, .2, 1.30), 62, 0, .2, 3.0)

    def tomadaF(s, t):
        """Banheiro: gruda na caixa da privada."""
        s.liga(s.vp)
        s.vr.location = (0, .3, 0)
        d = t - BATE_F
        am = 1 - .035 * math.exp(-d * 9) * math.cos(d * 34) if d > 0 else 1
        s.vr.scale, s.vr.rotation_quaternion = (1 / math.sqrt(am), 1 / math.sqrt(am), am), qz(-.52)
        R = qz(-.52)
        a = R @ Vector((.02, .62 - .405, 2.42)) + Vector((0, .3, 0))
        a.z *= am
        n = R @ Vector((0, -1, 0))
        p, u, k_ = Q.chega(t, BATE_F, a + n * 5 + Vector((1.2, 0, .6)), a, .34, (0, 0, .2))
        if t > BATE_F - .33:
            s.d["roxo"].poe(p, R @ qx(-.5 * (1 - u)) @ qx(-.045) @ PAREDE @ qz(4 * (1 - u)), .42, k_)
        b = R @ Vector((.54, .62, 3.17)) + Vector((0, .3, 0))
        s.d["rosa"].poe(Vector((b.x, b.y, 3.168 * am)), qz(.3), .36, 1)
        if d > 0:
            s.rajada(d, a + n * .2, 0, 60, .95, 1.2, 1.1, .95, False)
        k = suave(t / 1.0)
        s.mira(-14 + 10 * k, 15 - 2 * k, 11.4 - .6 * k, (0, 0, 1.78), 62, 0, .3, 3.0)

    def tomadaG(s, t):
        """De volta: o chulé espia, leva uma soprada e foge."""
        t_ = t
        ar = .10 * math.sin(clamp((t - .30) / .28) * math.pi) + (.06 * math.exp(-(t - SUSTO) * 6) * math.sin((t - SUSTO) * 26) if t > SUSTO else 0)
        b = s.sapatos(t, [0, ar, 0, 0])
        s.jardim(t + 3, b, (0, 0), .06)
        s.d["rosa"].poe(ALVO, PAREDE, RD, 1 + (.30 * math.exp(-(t - SUSTO + .05) * 9) * math.sin((t - SUSTO + .05) * 30) if t > SUSTO - .05 else -.14 * suave((t - SUSTO + .30) / .25)))
        for ti, c, (x, z) in SALVA:
            s.d[c].poe((x, FUNDO_Y, z), PAREDE, RD, 1)
        # nuvenzinha sai do tênis azul de baixo
        L, o = [], b[3] + Vector((0, 0, .02))
        d = t - SUSTO
        if t > .28:
            u = B.mola((t - .28) * 1.3, 5, 1.1)
            C = o + Vector((.02, -.30 * min(1, u), .36 * u))
            f = 1.0
            if d > 0:
                C += Vector((1.0, -3.2, 1.0)) * (d + 1.8 * d * d)
                f = clamp(1 - d / .62) ** .6
            for i in range(9):
                x = s.bol[i * 2]["p"]
                L.append((C + x * .36 * u * f, s.bol[i * 2]["r"] * .50 * u * f, t * 2 + i))
            s.nuv.olhos(C + Vector((0, -.30 * u * f, .06)), max(.01, .088 * u * f) * (1.35 if d > -.08 else 1), (.3 * math.sin(t * 7), .9), -.9 if d > -.08 else .7, 1, 0)
        s.nuv.poe(L)
        if d > -.05:
            for i in range(90):
                p = s.pet[i]
                tt = d + .05 - .35 * p["t"]
                if tt > 0:
                    q = Vector((.25 + .9 * math.cos(p["a"]), 0, .8 * math.sin(p["a"]))) * (.2 + p["b"])
                    g = ALVO + Vector((0, -.25, 0)) + Vector((q.x * 1.6, -p["v"] * .55, q.z * 1.6 - .25)) * (1 - math.exp(-1.5 * tt)) / 1.0
                    if g.y > -SY - .1:
                        g.z = clamp(g.z, ZM + .15, ZT - .1)
                    s.ch.poe(i, g + Vector((.08 * math.sin(tt * 5 + p["f"]), 0, -.35 * tt * tt)), tt, p["e"] * clamp(tt / .1))
        k = suave(t / 2.1)
        s.cam_a(.95 - .95 * k)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
