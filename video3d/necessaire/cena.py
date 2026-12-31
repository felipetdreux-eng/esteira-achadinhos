"""Necessaire transparente, formato absurdo: a bolsa virou buraco negro e engole batom, sofá e a Lua. Peças em pecas.py."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector

_e = importlib.util.spec_from_file_location("pecas_nec", Path(__file__).resolve().parent / "pecas.py")
P = importlib.util.module_from_spec(_e)
_e.loader.exec_module(P)
B, H, K = P.B, P.H, P.K
clamp, suave, sai, mola = B.clamp, B.suave, B.sai, B.mola

FPS = 30
TOTAL = 384
CORTES = [("A", 0.0), ("B", 2.3), ("C", 4.1), ("D", 6.2), ("E", 8.9), ("F", 10.6)]
EIXO = (-.30, .55)                     # centro da bolsa
VAGA = dict(creme=-.82, frasco=-.295, batom=.14, compacto=.705)     # lugar de cada um na necessaire
TAM = dict(creme=1.10, frasco=1.10, batom=1.25, compacto=1.10)
CHAO = .075
qz = lambda a: Quaternion((0, 0, 1), a)
qx = lambda a: Quaternion((1, 0, 0), a)
qy = lambda a: Quaternion((0, 1, 0), a)


def batida(d, a=.13, k=9, w=28):
    """Amasso com volta depois de um impacto em d=0."""
    return a * math.exp(-d * k) * math.cos(d * w) if d > 0 else 0.0


def morro(t, t0, l):
    """Sobe e desce em volta de t0."""
    return math.exp(-((t - t0) / l) ** 2)


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.0, .085, .105, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.80, .93, 1, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.30, .85, 1), 330
    l["contra"].color, l["lado"].color = (1, .90, .80), (1, .95, .92)
    l["chave"].energy = 600


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = P.materiais()
        estudio()
        s.cam = B.camera()
        s.n, s.t, s.b = P.Necessaire(M), P.Tote(M, EIXO), P.Buraco(M)
        s.it = dict(creme=P.creme(M), frasco=P.frasco(M), batom=P.batom(M), compacto=P.compacto(M))
        s.sofa, s.lua = P.sofa(M), P.lua(M)
        l = bpy.data.lights
        s.luz = {n: l[n].energy for n in ("chave", "lado", "contra", "topo", "frente", "halo")}
        s.fundo = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs["Base Color"]
        s.some = [*s.n.pecas, *s.t.pecas, *s.b.pecas, *s.sofa.pecas, *s.lua.pecas, *[o for i in s.it.values() for o in i.pecas]]

    def pose(s, f):
        bpy.context.scene.cycles.transparent_max_bounces = 40
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.some:
            o.hide_render = True
        s.n.r.scale, s.n.r.rotation_quaternion = (1, 1, 1), Quaternion()
        s.clima(0)
        s.brilho(0)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def clima(s, k):
        """k=1: o estúdio escurece e puxa pro roxo."""
        for n, e in s.luz.items():
            bpy.data.lights[n].energy = e * (1 - .50 * k)
        a, b = np.array((.0, .085, .105)), np.array((.018, .020, .075))
        s.fundo.default_value = (*(a * (1 - k) + b * k), 1)

    def brilho(s, k):
        s.M["trama"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = k

    def liga(s, *l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.8, f=2.2):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def necessaire(s, loc, esc=1.0, giro=0.0, incl=0.0, tomba=0.0, am=1.0, aberto=0, corre=1, pend=0, pendy=0, dentro=()):
        """Coloca a necessaire e o que já está guardado nela."""
        s.liga(*s.n.pecas)
        q = qz(giro) @ qy(incl) @ qx(tomba)
        s.n.poe(aberto, corre, pend, pendy)
        s.n.r.location, s.n.r.rotation_quaternion = loc, q
        s.n.r.scale = (esc / math.sqrt(am), esc / math.sqrt(am), esc * am)
        for k in dentro:
            s.guardado(k, loc, q, esc, am)

    def guardado(s, k, loc, q, esc, am, sobe=0.0, vira=None, em=None):
        i = s.it[k]
        s.liga(*i.pecas)
        p = Vector((VAGA[k], 0, CHAO + sobe)) if em is None else em
        i.r.location = Vector(loc) + q @ Vector((p.x * esc / math.sqrt(am), p.y * esc, p.z * esc * am))
        i.r.rotation_quaternion = q @ (vira or Quaternion())
        i.r.scale = (esc * TAM[k],) * 3

    # ------------------------------------------------------------ 
    PEQ, LN = .62, Vector((1.0, -.75, 0))        # necessaire pequena, no canto

    def assustada(s, t, puxa, dentro=(), empurra=0.0):
        """No canto, tremendo e sendo puxada pro buraco."""
        tr = .010 * math.sin(t * 61) * puxa
        s.necessaire(s.LN + Vector((tr + .04 * empurra, -.45 * empurra, .015 * abs(math.sin(t * 23)) * puxa)), s.PEQ, -.16 + .05 * math.sin(t * 3), -.10 * puxa, 0, 1,
                     pend=1.15 * puxa + .16 * math.sin(t * 13) * puxa, pendy=-.35 * puxa, dentro=dentro)

    def tomadaA(s, t):
        """Maquiagem em espiral pra dentro da bolsa; o batom é o último, estica e some."""
        forca = .55 + .35 * suave(t / .9) - .25 * suave((t - 1.75) / .3)
        s.clima(.30 * forca)
        entra = dict(compacto=.34, frasco=.62, creme=.95, batom=1.62)
        gole = [(a, morro(t, a + .16, .09), 1.0 - (t - a) * 2.6) for a in entra.values()]
        g = max(gole, key=lambda x: x[1])
        am = 1 + sum(batida(t - a - .22, .06) for a in entra.values())
        s.liga(*s.t.pecas)
        s.t.poe(gole=.9 * g[1], zg=clamp(g[2]), boca=1.05 - .16 * g[1] - .30 * suave((t - 1.72) / .12) * (1 - suave((t - 2.0) / .2)), alt=am,
                onda=.03 * math.sin(t * 9), lx=.05 * math.sin(t * 7), alca=(.55 + .16 * math.sin(t * 11), .7 + .15 * math.sin(t * 10 + 1)), bal=.03 * math.sin(t * 9))
        zb = s.t.boca_z()
        s.b.poe(t, (EIXO[0], EIXO[1], zb + .02), forca, s.cam)
        ini = dict(compacto=(4.55, 1.25, .62), frasco=(2.55, 1.06, 1.30), creme=(6.15, 1.35, 1.45), batom=(4.70, 1.40, 1.16))
        for k, te in entra.items():
            i, (a0, r0, h0) = s.it[k], ini[k]
            u = clamp((t + .35) / (te + .35))
            if t > te + .10:
                continue
            s.liga(*i.pecas)
            v = u ** (4.2 if k == "batom" else 1.8)
            r = r0 * (1 - v) ** .8
            a = a0 + 4.2 * v
            z = zb + h0 * (1 - v ** 1.5) + (.15 * math.sin(math.pi * clamp((u - .12) / .88)) ** 2 if k == "batom" else 0) - .9 * max(0, t - te) / .10
            esc = 1.30 if k == "batom" else .86
            st = 1 + 1.5 * clamp((v - .62) / .38) ** 1.3
            i.r.location = (EIXO[0] + 1.05 * r * math.cos(a), EIXO[1] + .72 * r * math.sin(a) - .10, z - .25 * esc)
            i.r.rotation_quaternion = qz(3.0 * v * (1 if k != "batom" else .6)) @ qy((.55 if k == "batom" else 1.0) * (1 - v) * math.sin(2 + a0 + 3 * t)) @ qx(.25 * (1 - v))
            i.r.scale = (esc / st ** .8, esc / st ** .8, esc * st)
        s.assustada(t, .55 * forca)
        k = suave(t / 2.3)
        s.mira(-9 + 12 * k, 19 - 3 * k, 11.9 - .6 * k, (.08, 0, 1.80), 62, 2 - 2 * k, 1.0)

    def tomadaB(s, t):
        """O sofá inteiro passa pela boca."""
        forca = 1.0 - .55 * suave((t - 1.35) / .3)
        s.clima(.6)
        u = clamp(t / 1.18)
        z = 3.80 + .25 * math.sin(t * 5) * (1 - u) - 3.3 * u ** 2.6
        q = qz(.5 + 2.3 * u ** 1.5) @ qy(-.40 + .75 * u) @ qx(.35 * math.sin(1 + 4 * t) * (1 - u))
        ch = morro(t, 1.22, .16)
        d = t - 1.24
        s.liga(*s.t.pecas)
        am = 1 + batida(d, .16, 7, 24)
        s.t.poe(barriga=.50 * ch + .10 * suave(d / .3) + batida(d, .12, 6, 22), gole=.9 * ch, zg=clamp(1.0 - max(0, d) * 2.6), boca=1.12 + .10 * u - .34 * suave((t - 1.26) / .1) * (1 - suave((t - 1.5) / .2)), alt=am,
                onda=.03 * math.sin(t * 15), lx=.06 * math.sin(t * 14), alca=(.95 + .2 * math.sin(t * 13), 1.0), bal=.04 * math.sin(t * 12))
        zb = s.t.boca_z()
        s.sofa.poe((EIXO[0] + .55 * (1 - u) ** 1.5, EIXO[1], z), q, 1.0, zb, EIXO, .66, 1.5, 1.2, 1 + .35 * u ** 3)
        s.b.poe(t + 2.3, (EIXO[0], EIXO[1], zb + .02), forca, s.cam)
        s.assustada(t + 2.3, .9)
        tr = .05 * math.exp(-max(0, d) * 8) * math.sin(d * 85) if d > 0 else 0
        k = suave(t / 1.8)
        s.mira(12 - 9 * k, 15 - 1 * k, 13.6 - .8 * k, (.02, 0, 2.27 - .34 * k + tr), 62, -2 + 3 * k, 1.0)

    def tomadaC(s, t):
        """A Lua desce, espreme e entra. A bolsa vira uma bola."""
        s.clima(1 - .4 * suave((t - 1.5) / .4))
        u = clamp(t / 1.42)
        z = 6.7 - 2.05 * suave(t / .62) - 4.45 * clamp((u - .30) / .70) ** 2.0
        zb0 = 1.95
        cheio = suave((t - .95) / .52)
        d = t - 1.46
        am = 1 + batida(d, .13, 6, 22) - .05 * cheio
        s.liga(*s.t.pecas)
        s.t.poe(barriga=.12 + .88 * cheio + batida(d, .16, 6, 20), boca=1.22 - .42 * suave((t - 1.44) / .12), alt=am, onda=.03 * math.sin(t * 17) * (1 - cheio),
                lx=.06 * math.sin(t * 15) * (1 - cheio) + .05 * math.sin(max(0, d) * 9) * math.exp(-max(0, d) * 2), alca=(1.1 + .2 * math.sin(t * 14) - .5 * cheio, 1.1), bal=.04 * math.sin(t * 12))
        zb = s.t.boca_z()
        s.lua.poe((EIXO[0], EIXO[1], z), qz(.8 * t) @ qx(.3 + .5 * t), 1.42, zb, EIXO, .70, 1.9, 1.5, 1.0 + .10 * u)
        s.brilho(.16 * cheio * (.8 + .2 * math.sin(t * 20)))
        s.b.poe(t + 4.1, (EIXO[0], EIXO[1], zb + .02), 1.0 - .85 * suave((t - 1.42) / .25), s.cam)
        s.assustada(t + 4.1, 1.0 - .7 * suave((t - 1.5) / .3), empurra=cheio)
        tr = .07 * math.exp(-max(0, d) * 7) * math.sin(d * 85) if d > 0 else 0
        k = suave(t / 2.1)
        s.mira(-10 + 14 * k, 13 + 3 * k, 15.0 - 2.2 * k, (0, 0, 2.98 - 1.13 * k + tr), 62, 2 - 2 * k, 1.0)

    # depois: a bolsa redonda atrás, a necessaire na frente, em tamanho grande
    LG = Vector((.05, -1.75, 0))
    CAI = dict(compacto=1.18, creme=1.50, frasco=1.82, batom=2.7 + .52)     # hora (na D) em que cada um encosta no fundo

    def bolsa_cheia(s, t, soluco=(), boca=.86, extra=0.0):
        d = [t - x for x in soluco]
        b = .92 + .025 * math.sin(t * 4) + sum(batida(x, .16, 7, 22) for x in d) + extra
        am = .97 + sum(-batida(x, .12, 8, 24) for x in d)
        s.liga(*s.t.pecas)
        s.t.poe(barriga=b, boca=boca + sum(.30 * morro(x, .02, .07) for x in d), alt=am, lx=.05 * math.sin(t * 3.1), alca=(.05 + .05 * math.sin(t * 5) + sum(batida(x, .5, 5, 16) for x in d), .3), bal=.03 * math.sin(t * 4))
        s.brilho(.07 + .02 * math.sin(t * 5))

    def voo(s, k, t, loc, q, esc, am):
        """Do soluço da bolsa até o lugar dentro da necessaire. t = tempo da cena D."""
        tb = s.CAI[k]
        T = .60 if k != "batom" else .66
        u = (t - tb + T) / T
        if u < 0:
            return
        if u >= 1:
            d = t - tb
            s.guardado(k, loc, q, esc, am, sobe=max(0, .75 * d - 6.5 * d * d))
            return
        ini = Vector((EIXO[0], EIXO[1], 1.75)) - Vector(loc)
        topo = 3.55 if k != "batom" else 3.75
        h = suave(clamp(u / .70))
        # sobe rápido, passa por cima e entra reto na boca
        a = .42
        z = ini.z + (topo - ini.z) * (1 - (1 - clamp(u / a)) ** 2) if u < a else topo - (topo - CHAO) * ((u - a) / (1 - a)) ** 2
        p = Vector((ini.x + (VAGA[k] - ini.x) * h, ini.y * (1 - h), z))
        g = 1 - suave(u / .72)
        s.guardado(k, loc, q, esc, am, vira=qy((-1) ** len(k) * 4.4 * g) @ qx(1.5 * g), em=p)

    def tomadaD(s, t):
        """A necessaire aterrissa aberta; a bolsa soluça e devolve tudo no lugar."""
        ti = .34
        d = t - ti
        s.bolsa_cheia(t, [s.CAI[k] - .60 for k in ("compacto", "creme", "frasco")], boca=.86)
        zz = 5.0 * (1 - clamp(t / ti) ** 2) if d < 0 else max(0, 1.5 * d - 13 * d * d)
        pousos = sum(batida(t - s.CAI[k], .045, 10, 30) for k in ("compacto", "creme", "frasco"))
        am = 1 - batida(d, .15, 8, 26) - pousos
        loc = s.LG + Vector((0, 0, zz))
        q = qz(.10 - .05 * t) @ qy(.10 * (1 - clamp(t / ti)))
        ab = .10 + .90 * suave((d - .05) / .22)
        s.necessaire(loc, 1.0, 0, 0, 0, am, ab, 0, pend=.5 * math.exp(-max(0, d) * 2.2) * math.sin(max(0, d) * 9), pendy=0)
        s.n.r.rotation_quaternion = q
        for k in ("compacto", "creme", "frasco"):
            s.voo(k, t, loc, q, 1.0, am)
        tr = .07 * math.exp(-max(0, d) * 8) * math.sin(d * 85) if d > 0 else 0
        k = suave(t / 2.7)
        s.mira(-8 + 12 * k, 17 - 2 * k, 13.4 - .9 * k, (.02, -.4, 1.72 - .04 * k + tr), 62, 0, 1.2)

    def tomadaE(s, t):
        """O batom cai na vaga e o zíper fecha."""
        td = t + 2.7
        s.bolsa_cheia(td, [s.CAI["batom"] - .66], boca=.86)
        am = 1 - batida(td - s.CAI["batom"], .04, 10, 30)
        q = qz(-.035 - .05 * t)
        z = suave((t - .72) / .42)
        s.necessaire(s.LG, 1.0, 0, 0, 0, am, 1, z, pend=-.9 * math.sin(math.pi * clamp((t - .72) / .42)) * (z < 1) + (.55 * math.exp(-(t - 1.14) * 4) * math.sin((t - 1.14) * 15) if t > 1.14 else 0))
        s.n.r.rotation_quaternion = q
        for k in ("compacto", "creme", "frasco", "batom"):
            s.voo(k, td, s.LG, q, 1.0, am)
        k = suave(t / 1.7)
        s.mira(6 - 10 * k, 15 - 5 * k, 11.0 - 1.35 * k, (.10, -1.3, 1.38 - .22 * k), 62, 0, .95, 1.6)

    def tomadaF(s, t):
        """A Lua tenta sair; a bolsa engole de volta."""
        # sobe curiosa até .95, engasga, e some num gole em 1.35
        so = suave((t - .12) / .62) + .05 * math.sin(t * 9) * morro(t, .85, .3)
        de = clamp((t - 1.12) / .20) ** 1.8
        ch = suave((t - .10) / .5) * (1 - de)
        d = t - 1.32
        s.bolsa_cheia(t + 4.4, [t - d + 4.4] if d > 0 else [], boca=.86 + .22 * ch - .42 * suave((t - 1.28) / .08) * (1 - suave((t - 1.75) / .3)), extra=-.30 * ch - .95 * suave((t - 1.62) / .45))
        zb = s.t.boca_z()
        zl = .30 + 1.95 * so * (1 - de)
        s.lua.poe((EIXO[0], EIXO[1], zl), qz(.0 + .4 * so) @ qx(.15 + .30 * so), 1.0, zb, EIXO, .80, .75, .3, 1.0)
        s.brilho(.07 + .10 * ch - .07 * suave((t - 1.6) / .4))
        volta = suave((t - 1.72) / .42)
        s.b.poe(t - 2.2, (EIXO[0], EIXO[1], zb + .02), .55 * volta, s.cam)
        s.clima(.165 * volta)
        pulo = max(0, 1.3 * (t - 1.40) - 7 * (t - 1.40) ** 2) if t > 1.40 else 0
        s.necessaire(s.LN + Vector((-.07, -.47, pulo)), s.PEQ, -.16, -.04 * ch, 0, 1 - batida(t - 1.586, .07), pend=.25 * math.sin(t * 6) * math.exp(-t), dentro=tuple(VAGA))
        tr = .05 * math.exp(-max(0, d) * 8) * math.sin(d * 85) if d > 0 else 0
        k = suave(t / 2.2)
        s.mira(4 - 13 * k, 14 + 5 * k, 12.3 - .4 * k, (.08, 0, 1.86 - .06 * k + tr), 62, 2 * k, 1.0)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
