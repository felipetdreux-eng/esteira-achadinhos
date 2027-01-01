"""Escova de frestas, formato absurdo: ligaram o ventilador, a poeira vira deserto, aparece um camelo, a escova limpa a grade e ele pede demissão. Peças em pecas.py."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("pecas_esc", Path(__file__).resolve().parent / "pecas.py")
P = importlib.util.module_from_spec(_e)
_e.loader.exec_module(P)
B, H, K = P.B, P.H, P.K
clamp, suave, sai, mola, sm = B.clamp, B.suave, B.sai, B.mola, P.sm
TAU = math.tau

FPS = 30
TOTAL = 399
CORTES = [("A", 0.0), ("B", 2.6), ("C", 4.9), ("D", 7.2), ("E", 8.5), ("F", 9.3), ("G", 10.8)]
VX = -.32                                  # x do ventilador
HC = P.HC + np.array((VX, 0, 0))
LUGAR = Vector((1.34, -.35, 0))            # onde a escova fica em pé
MONTE = np.array((VX + .42, -.80, 0))
qx, qy, qz = (lambda a, e=e: Quaternion(e, a) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
EM_PE = qz(math.pi + .42)                  # cerdas viradas pro ventilador, um tico pra câmera
SE = .86
ROL = .55                                 # a escova vai tombada, arrastando as cerdas


def prog(T):
    """Quanto da volta já foi limpo no tempo T do filme."""
    return float(np.interp(T, [8.5, 9.3], [0, .105])) if T < 9.3 else .105 + .895 * (lambda u: u * u * (3 - 2 * u) * .75 + u * .25)(clamp((T - 9.3) / 1.02))


_T = np.linspace(8.5, 10.5, 400)
_PG = np.array([prog(x) for x in _T])


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.0, .150, .165, 1)
    nt["Roughness"].default_value = .5
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .95, .88, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .80, .50), 300
    l["contra"].color, l["lado"].color = (1, .86, .66), (1, .95, .90)
    l["chave"].energy, l["contra"].energy, l["frente"].energy = 680, 620, 150
    l["lado"].energy = 210


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = P.materiais()
        estudio()
        s.cam = B.camera()
        s.v, s.e = P.Ventilador(M), P.Escova(M)
        s.po = P.PoGrade(M, s.v.cab)
        s.v.r.location = (VX, 0, 0)
        s.d = P.Dunas(M)
        s.c = P.Camelo(M)
        s.sf = P.sofa(M)
        s.jt = P.Tufos(M, "jato", 190, 90, 7, sem=2, mat_="pog", raio=.0030)
        s.mi = P.Tufos(M, "miudo", 900, 3, 5, sem=5, mat_="pog")
        s.mo = P.Tufos(M, "monte", 260, 110, 8, sem=7, mat_="pog", raio=.0030)
        s.ro = P.Tufos(M, "rola", 2, 2600, 9, sem=9)
        s.bf = P.Baforada(M)
        s.mala, s.mp = P.mala(M)
        g = np.random.default_rng(21)
        # monte no chão: cone fofo
        n = s.mo.n
        u = np.arange(n) / n
        h = (1 - u) ** .9
        rr, a = .74 * np.sqrt(g.random(n)) * (1 - .80 * u), g.uniform(0, TAU, n)
        s.mfim = MONTE + np.c_[rr * np.cos(a) * 1.15, rr * np.sin(a) * .85, .035 + .44 * u * (1 - .5 * rr / .74)]
        s.mraio = g.uniform(.075, .125, n)
        # soltura de cada bolinha na varrida
        s.mg = np.clip(u ** 1.15 * .86 + g.uniform(0, .07, n), .004, .95)
        s.mc = g.uniform(.008, .11, n) * (1 - .6 * u)
        s.mr = .32 + .74 * g.random(n) ** .8
        s.mv = np.c_[g.uniform(.5, 1.5, n), g.uniform(.5, 1.8, n), g.normal(0, .5, n), g.uniform(4.6, 7.0, n)]
        s.some = [*s.v.pecas, *s.e.pecas, *s.po.pecas, *s.d.pecas, *s.c.pecas, *s.sf.pecas, *s.jt.pecas, *s.mi.pecas, *s.mo.pecas, *s.ro.pecas, *s.bf.pecas, *s.mp]

    def pose(s, f):
        bpy.context.scene.cycles.transparent_max_bounces = 48
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.some:
            o.hide_render = True
        s.v.cab.rotation_quaternion = Quaternion()
        s.bafos = []
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])
        s.bf.poe(s.bafos, s.cam)

    def liga(s, *l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.3, f=2.0):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def quarto(s, ang, po=0.0, sopro=0.0, t=0.0, tem_po=True):
        s.liga(*s.v.pecas)
        s.v.gira(ang)
        if tem_po:
            s.liga(*s.po.pecas)
            s.po.poe(po, sopro, t)
        q = qz(.24)
        s.sf.poe((-1.12, 2.35, .67), q, .90, -9, (0, 0), rm=9)

    def sopra(s, t, ini, forca=1.0, alcance=6.5, piso=None, n=None, vida=1.5):
        """Jato de poeira que sai da grade pra frente. t em segundos desde ini (negativo: já vinha)."""
        for o, e0, e1 in ((s.jt, .045, .125), (s.mi, .03, .07)):
            s.liga(*o.pecas)
            g = o.g
            ciclo = t / vida + g[:, 0]
            a = (ciclo % 1) * vida
            nasc = t - a
            k = np.floor(ciclo)
            r1, r2, r3, r4 = ((g[:, i] + k * q) % 1 for i, q in ((1, .37), (2, .61), (3, .23), (4, .47)))
            viv = (nasc > ini) & (r4 < forca)
            an, rr = r1 * TAU, 1.0 * np.sqrt(r2)
            q = (1 - np.exp(-1.15 * a)) / 1.15
            x = HC[0] + rr * np.cos(an) * (1 + 1.25 * q) + .10 * np.sin(a * 5 + r3 * 9)
            z = HC[2] + rr * np.sin(an) * (1 + 1.0 * q) + .10 * np.sin(a * 6 + r1 * 9) - .22 * a * a
            y = -.35 - alcance * (.35 + .9 * r3) * q
            E = (e0 + (e1 - e0) * g[:, 5]) * np.clip(a / .12, 0, 1) * np.clip((vida - a) / .25, 0, 1) * viv
            pz = .05 if piso is None else P.Dunas.z(x, y, piso) + .03
            z = np.maximum(z, pz)
            p = np.c_[x, y, z]
            # nada colado na lente
            E = np.where(np.linalg.norm(p - np.array(s.cam.location), axis=1) < 3.2, 0, E)
            o.poe(p, E, a * (4 + 6 * r1))

    def nuvem(s, t, ini, forca, n=16, vida=1.3, tam=1.5, alcance=3.6, sem=0):
        for i in range(n):
            c = t / vida + i / n
            a = (c % 1) * vida
            if t - a < ini:
                continue
            r = [(math.sin((i + 7 * math.floor(c) + sem) * k) * 43758.5) % 1 for k in (12.9, 78.2, 39.4, 51.7)]
            q = (1 - math.exp(-1.2 * a)) / 1.2
            p = (HC[0] + (r[0] - .5) * 2.0 * (1 + q), -.5 - alcance * (.4 + .8 * r[1]) * q, HC[2] + (r[2] - .5) * 1.9 * (1 + .8 * q) - .3 * a * a)
            s.bafos.append((p, tam * (.45 + 1.0 * a / vida) * (.7 + .6 * r[3]), forca * clamp(a / .12) * (1 - a / vida) ** 1.2, r[0]))

    def lente(s, k, sem=0.0):
        """Nuvem na cara da câmera (troca de cena)."""
        if k <= 0:
            return
        q = s.cam.rotation_quaternion
        for i in range(12):
            r = [(math.sin((i + 3 + sem) * m) * 43758.5) % 1 for m in (12.9, 78.2, 39.4)]
            p = s.cam.location + q @ Vector(((r[0] - .5) * 1.5, (r[1] - .5) * 2.6, -4.2 - .12 * i))
            s.bafos.append((p, 1.9 + 1.0 * r[2], 1.15 * k, r[2]))

    def em_pe(s, t, medo=0.0, z=0.0, incl=0.0, vento=0.0, giro=0.0, esc=1.18):
        s.liga(*s.e.pecas)
        s.e.dobra(.0, .012 * vento, t, 0, .006 * vento)
        q = qy(incl + .012 * medo * math.sin(t * 52)) @ EM_PE @ qz(giro)
        s.e.poe(LUGAR + Vector((0, 0, z)), q, esc)

    # ------------------------------------------------------------ 
    def tomadaA(s, t):
        """Ligaram o ventilador: a grade peluda cospe poeira."""
        ang = -(5.0 * t + 9 * t * t) if t < 1.2 else -(6 + 12.96 + 26.6 * (t - 1.2))
        f = .45 + .55 * clamp(t / 1.3)
        s.mira(-9 + 13 * suave(t / 2.6), 5.5, 13.3 - 1.0 * suave(t / 2.6), (.05, 0, 1.42), 62, 1.2 * math.sin(t * 2))
        s.quarto(ang, 0, .35 + .65 * f, t)
        tr = .010 * f
        s.v.cab.rotation_quaternion = qx(tr * math.sin(t * 47)) @ qz(tr * math.sin(t * 39))
        s.sopra(t, -1.2, f)
        s.nuvem(t, -1.0, .30 + .45 * f)
        k = suave(t / 1.0)
        s.em_pe(t, k, .02 * abs(math.sin(t * 19)) * k, .07 + .17 * k, .4 + .6 * k)
        s.lente(clamp((t - 2.12) / .45) ** 1.5)

    def deserto(s, k, t, z0=0.0):
        s.d.poe(k, t)

    def tomadaB(s, t):
        """A sala vira deserto; passa uma bola de mato."""
        k = 1.0 * mola(clamp((t + .12) / 1.35) * 1.0, 3.6, .55) if t < 1.23 else 1.0 * mola(1.0 + (t - 1.23) / 1.35, 3.6, .55)
        u = suave(t / 2.3)
        s.mira(6 - 13 * u, 6 + 3.5 * u, 11.6 + 2.0 * u, (.05, 0, 1.55 - .10 * u), 62, -1 + u)
        s.quarto(-26 * t, 0, .8, t)
        s.d.poe(k, t * .35)
        s.sopra(t + 2.6, -9, .55 - .25 * u, piso=k)
        s.nuvem(t + 3, -9, .55 * (1 - .55 * u), 14)
        zb = float(P.Dunas.z(LUGAR.x, LUGAR.y, k))
        s.em_pe(t, .25, max(0, zb - .50), .20 - .06 * u, .35)
        # bola de mato
        x = -2.6 + 2.75 * t
        r = .30
        q = abs(math.sin(t * 4.4)) * .30
        y = -1.55
        s.liga(*s.ro.pecas)
        s.ro.poe(np.array([(x, y, float(P.Dunas.z(x, y, k)) + r * .85 + q), (0, 0, -50)]), [r, 0], [x / r, 0])
        s.lente(clamp(1 - t / .40) ** 1.5, 5)

    def tomadaC(s, t):
        """Apareceu um camelo: entra, para, olha pra câmera e mastiga."""
        u = suave(t / 2.3)
        s.mira(-4 - 9 * u, 7.5 - 1.0 * u, 13.4 - 2.5 * u, (.05 + .15 * u, 0, 1.50 + .05 * u), 62, 0, 1.6)
        s.quarto(-26 * t, 0, .5, t)
        s.d.poe(1, t * .35 + .8)
        s.sopra(t + 5, -9, .16, piso=1)
        zb = float(P.Dunas.z(LUGAR.x, LUGAR.y, 1))
        s.em_pe(t, .0, zb - .50, .14, .2)
        esc, ta = .88, 1.25
        q = t / ta
        x = -2.75 + 2.66 * (q - .22 * max(0, q - .55) ** 2 / .45 * 1.0 if q < 1 else 1 - .22 * .45)
        anda = 1 - suave((t - ta + .25) / .35)
        y = -1.45
        z = float(P.Dunas.z(x, y, 1)) - .02
        fase = x / (1.60 * esc) * TAU
        ol = suave((t - 1.15) / .40)
        pis = .70 + .22 * ol
        for tb in (1.72, 1.98):
            pis = min(pis, clamp(abs(t - tb) / .07))
        s.liga(*s.c.pecas)
        s.c.poe((x, y, z), .10, t, fase, max(0, anda), esc, vira=-1.72 * ol, baixa=.10 * math.sin(fase * 2) * anda, pesc=.06 * math.sin(fase * 2 + 1) * anda - .05 * ol, masca=max(0, t - 1.3) * 11, pisca=pis)

    # ------------------------------------------------------------ escova em ação
    def na_grade(s, pg, sobe=0.0, esc=SE):
        ph = math.pi / 2 - TAU * pg
        er = Vector((math.cos(ph), 0, math.sin(ph)))
        tg = Vector((math.sin(ph), 0, -math.cos(ph)))
        X, Z = Vector((0, math.cos(ROL), 0)) - tg * math.sin(ROL), -er
        Y = Z.cross(X)
        q = Matrix((X, Y, Z)).transposed().to_quaternion()
        loc = Vector(HC) + er * (.27 + P.LE * esc) + Vector((0, -.415 - sobe, 0))
        return loc, q

    def varrida(s, T, pg, fundo=True):
        """Bolinhas que a escova empurra, soltam e caem no monte."""
        o = s.mo
        s.liga(*o.pecas)
        k0 = s.mg
        solta = np.minimum(k0 + s.mc, .995)
        ts = np.interp(solta, _PG, _T)
        d = T - ts
        ph = math.pi / 2 - TAU * np.minimum(pg + .012, solta + .012)
        phs = math.pi / 2 - TAU * (solta + .012)
        er = np.c_[np.cos(ph), ph * 0, np.sin(ph)]
        ers = np.c_[np.cos(phs), ph * 0, np.sin(phs)]
        tg = np.c_[np.sin(phs), ph * 0, -np.cos(phs)]
        j = s.mr[:, None]
        pos = HC + er * j + np.c_[ph * 0, P.sup(s.mr) - .07 - .10 * o.g[:, 1], ph * 0]
        P0 = HC + ers * j + np.c_[ph * 0, P.sup(s.mr) - .07 - .10 * o.g[:, 1], ph * 0]
        v0 = tg * s.mv[:, :1] * 1.5 + np.c_[s.mv[:, 2] * .5, -s.mv[:, 1], ph * 0 + .3]
        tau, vt = .34, s.mv[:, 3]
        dd = np.maximum(d, 0)
        q = tau * (1 - np.exp(-dd / tau))
        L = P0 + v0 * q[:, None]
        L[:, 2] -= vt * (dd - q)
        # puxa pro monte conforme cai
        alt = np.clip((L[:, 2] - s.mfim[:, 2]) / np.maximum(P0[:, 2] - s.mfim[:, 2], .2), 0, 1)
        w = (1 - alt)[:, None] ** 1.3
        L[:, :2] = L[:, :2] * (1 - w) + s.mfim[:, :2] * w
        pousou = L[:, 2] <= s.mfim[:, 2]
        L[:, 2] = np.maximum(L[:, 2], s.mfim[:, 2])
        pos = np.where((d > 0)[:, None], L, pos)
        E = s.mraio * np.clip((pg - k0) / .012, 0, 1)
        o.poe(pos, E, np.where(pousou, 3 + o.g[:, 2] * 6, dd * (3 + 5 * o.g[:, 2]) + pg * 20 * (d <= 0) + o.g[:, 2] * 6 * (d <= 0)))

    def plateia(s, t, k, T):
        """O camelo, lá atrás, vendo o deserto ir embora."""
        esc, x, y = .74, 1.12, 1.55
        z = float(P.Dunas.z(x, y, k)) if k > 0 else 0
        s.liga(*s.c.pecas)
        pis = clamp(abs((T % 1.1) - .5) / .06) * .95
        s.c.poe((x, y, max(0, z)), -.25, T, 0, 0, esc, vira=-.95 + .25 * math.sin(T * 1.6), baixa=.05, masca=T * 8 if T < 8.3 else 0, pisca=pis)

    def tomadaD(s, t):
        """A escova se arranca da areia, gira no ar e encosta na grade."""
        T = 7.2 + t
        u = suave(t / 1.3)
        s.mira(3 - 3 * u, 7 - 2 * u, 13.5 - 1.2 * u, (.08 - .13 * u, 0, 1.95 + .13 * u), 62, 0, .6)
        s.quarto(-26 * min(t, .5) + 13 * max(0, min(t, .5) - .2) ** 2 * 3, 0, .4 * (1 - u), t)
        s.d.poe(1, 1.5 + .2 * t)
        s.plateia(t, 1, T)
        zb = float(P.Dunas.z(LUGAR.x, LUGAR.y, 1))
        p0 = LUGAR + Vector((0, 0, zb - .50))
        p1, q1 = s.na_grade(0, .0)
        s.liga(*s.e.pecas)
        tp = .34
        if t < tp:
            a = clamp(t / tp)
            p, q, e = p0 + Vector((0, 0, -.05 * math.sin(a * math.pi) + .02 * math.sin(t * 70))), qy(.14 + .05 * math.sin(t * 55) * a) @ EM_PE, 1.18
        else:
            a = clamp((t - tp) / .72)
            b = suave(a) * .6 + a * .4
            m = Vector((.75, -1.9, 3.5))
            c0, c1 = Vector(p0) + Vector((0, 0, .95)), None
            # anda pelo meio da escova: gira em torno do centro dela
            q0 = qy(.14) @ EM_PE
            q = q0.slerp(q1, suave(a)) if q0.dot(q1) > 0 else q0.slerp(-q1, suave(a))
            q = qy(TAU * sai(a, 1.8)) @ q
            e = 1.18 + (SE - 1.18) * a
            c0 = p0 + q0 @ Vector((0, 0, .95 * 1.18))
            cf = p1 + q1 @ Vector((0, 0, .95 * SE)) + Vector((0, -.5 * (1 - clamp((t - 1.06) / .2)) ** 2 if t > 1.06 else -.5, 0))
            c = c0 * (1 - b) ** 2 + m * 2 * b * (1 - b) + cf * b * b
            c.x -= .52 * math.sin(math.pi * clamp(a / .45)) ** 2           # senão o cabo sai da tela no giro
            p = c - q @ Vector((0, 0, .95 * e))
        s.e.dobra(.05 * math.sin(t * 30) * math.exp(-max(0, t - tp) * 3) if t > tp else 0)
        s.e.poe(p, q, e)
        # areia que espirra quando ela sai
        d = t - tp
        s.liga(*s.mi.pecas, *s.jt.pecas)
        for o, mx in ((s.mi, .05), (s.jt, .10)):
            g = o.g
            an, vr = g[:, 0] * TAU, .3 + 1.5 * g[:, 1]
            dd = max(0, d + .03)
            x, y = p0.x + np.cos(an) * (.08 + vr * dd), p0.y + np.sin(an) * (.08 + vr * dd)
            z0 = P.Dunas.z(x, y, 1)
            z = zb + (1.6 + 3.2 * g[:, 2]) * dd - 5.2 * dd * dd
            E = mx * (.5 + .7 * g[:, 3]) * (g[:, 4] < (.5 if o is s.mi else .22)) * (d > -.03) * np.clip((z - z0) / .05 + .5, 0, 1)
            o.poe(np.c_[x, y, np.maximum(z, z0)], E, dd * 9 * g[:, 5])
        if d > 0:
            for i in range(5):
                s.bafos.append(((p0.x + .3 * math.sin(i * 2.4) * (1 + 2 * d), p0.y - .1, zb + .15 + .5 * d + .08 * i), .6 + 1.3 * d, .7 * math.exp(-d * 3.2), .17 * i))

    def limpando(s, T):
        pg = prog(T)
        v = (prog(T + .02) - prog(T - .02)) / .04
        s.po.poe(pg)
        loc, q = s.na_grade(pg)
        z = s.e.z
        ativo = clamp(v * 8)
        s.liga(*s.e.pecas)
        s.e.dobra(-.085 * ativo, 0, T, .02 + .05 * ativo, .020 * ativo)
        s.e.poe(loc, q, SE)
        s.varrida(T, pg)
        return pg

    def tomadaE(s, t):
        """De perto: as cerdas entram entre os arames e a poeira desgruda."""
        T = 8.5 + t
        u = t / .8
        pg = prog(T)
        ph = math.pi / 2 - TAU * pg * .75 - .10
        al = HC + np.array((math.cos(ph) * .74, -.25, math.sin(ph) * .74 + .22))
        s.mira(-46 + 10 * u, 14, 5.0 - .2 * u, tuple(al), 62, 6 - 5 * u, .05, 4.5)
        s.liga(*s.v.pecas)
        s.v.gira(-7.3)
        s.liga(*s.po.pecas)
        s.d.poe(1, 1.8)
        s.limpando(T)

    def tomadaF(s, t):
        """A volta inteira: a grade fica branca e o deserto baixa até sobrar um montinho."""
        T = 9.3 + t
        u = suave(t / 1.5)
        s.mira(0 - 5 * u, 5 + 1.5 * u, 13.3 - .5 * u, (-.14, 0, 2.08 - .30 * u), 62, 0, .6)
        s.quarto(-7.3)
        pg = s.limpando(T)
        k = 1 - sm((pg - .10) / .85)
        k = float(k)
        s.d.poe(k if k > .004 else 0, 1.8 + t * .5)
        s.plateia(t, k, T)
        if t > 1.02:
            # terminou: dá um passo pra trás e sacode
            d = t - 1.02
            loc, q = s.na_grade(1, .55 * suave(d / .3))
            s.e.dobra(.06 * math.exp(-d * 6) * math.cos(d * 40))
            s.e.poe(loc, q, SE)
        for i in range(5):
            s.bafos.append(((MONTE[0] + .5 * math.sin(i * 2.2), MONTE[1], .15 + .07 * i), .8 + .5 * t, .30 * math.sin(math.pi * clamp(t / 1.5)), .13 * i))

    def tomadaG(s, t):
        """Ventilador limpo, montinho no chão, e o camelo indo embora de mala."""
        u = suave(t / 2.5)
        s.mira(5 - 14 * u, 5.5, 12.6 + .7 * u, (.05, 0, 1.42), 62)
        s.quarto(-25 * t, tem_po=False)
        d = t
        am = .05 * math.exp(-d * 7) * math.cos(d * 26)
        s.em_pe(t, 0, 0, .05 * math.sin(t * 2.2), 0)
        s.e.dobra(.02 * math.sin(t * 5))
        o = s.mo
        s.liga(*o.pecas)
        o.poe(s.mfim * (1, 1, 1), s.mraio, 3 + o.g[:, 2] * 6)
        esc = .72
        x = .88 - .92 * t
        y = -1.95
        fase = -x / (1.60 * esc) * TAU
        ol = suave((t - .25) / .35) * (1 - suave((t - 1.45) / .4))
        pis = .72
        pis = min(pis, clamp(abs(t - .95) / .08))
        s.liga(*s.c.pecas, *s.mp)
        s.c.poe((x, y, 0), math.pi + .06, t, fase, 1, esc, vira=1.15 * ol, baixa=.16 + .06 * math.sin(fase * 2), pesc=.12 + .04 * math.sin(fase * 2 + 1), masca=0, pisca=pis, amp=.40)
        s.mala.location = s.c.boca()
        s.mala.rotation_quaternion = qz(.06 + .55 * ol) @ qy(.20 * math.sin(fase * 1 + .6)) @ qx(.10 * math.sin(fase * 2))
        s.mala.scale = (1.15 * esc,) * 3


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
