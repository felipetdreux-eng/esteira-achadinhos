"""Alicate furador em 3D: a calça cai, o alicate morde o cinto, nasce furo novo e a calça fica. Peças em pecas.py."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

_e = importlib.util.spec_from_file_location("pecasalic", Path(__file__).resolve().parent / "pecas.py")
A = importlib.util.module_from_spec(_e)
_e.loader.exec_module(A)
B, K, H = A.B, A.K, A.H
clamp, suave, sai, qx, qy, qz = B.clamp, B.suave, B.sai, A.qx, A.qy, A.qz

FPS = 30
TOTAL = 330
CORTES = [("A", 0.0), ("B", 2.1), ("C", 5.0), ("D", 6.6)]
MORDE = [.34, 1.05, 1.60, 2.10]      # instante em que cada mordida fecha (cena B)
PASSO = .36                           # distância entre furos no alicate grande
LT, ET = .62, .06                     # tira grande: largura e espessura
RF = .050
EC_ = 4.3                             # escala do boneco no close da fivela
EM_PE = qy(math.pi / 2)               # alicate de boca pra cima, cabos viram pernas


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.075, .016, .150, 1)
    nt["Roughness"].default_value = .5
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.95, .92, 1, 1), .50
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.72, .45, 1), 300
    l["contra"].color, l["lado"].color = (1, .92, .86), (.95, .95, 1)
    l["chave"].energy, l["frente"].energy, l["lado"].energy = 640, 330, 330


def pulo(t, t0, d, h):
    """Altura e amasso de um pulo que sai em t0 e dura d."""
    u = (t - t0) / d
    if u < -.35:
        return 0, 1
    if u < 0:
        return 0, 1 - .10 * math.sin(math.pi * (u + .35) / .35)
    if u < 1:
        return 4 * h * u * (1 - u), 1 + .06 * math.sin(math.pi * u)
    e = (u - 1) * d
    return 0, 1 - .13 * math.exp(-e * 10) * math.cos(e * 30)


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = A.materiais()
        estudio()
        s.luz = {o.name: o.location.copy() for o in bpy.data.objects if o.type == "LIGHT"}
        s.cam = B.camera()
        s.b = A.Boneco(M)
        s.a = A.Alicate(M)
        # tira grande da cena B: 3 furos velhos e 4 novos
        s.comp, s.u0 = 8.4, 4.3
        s.novos = [s.u0 + PASSO * k for k in range(4)]
        s.velhos = [s.u0 - PASSO * (k + 1) for k in range(4)]
        s.tira = A.Tira("tira", s.comp, LT, ET, s.velhos + s.novos, RF, M["couro"], M["borda"])
        s.tira.forma(lambda u, v, w: np.stack([v, -(u - s.u0), w], 1))
        s.tira.o.rotation_mode = "QUATERNION"
        s.rod = []
        for k in range(4):
            o = H.loft("rodela", [(2 * r, 2 * r, r, z) for r, z in ((RF * .90, -ET / 2), (RF, -ET / 2 + .006), (RF, ET / 2 - .006), (RF * .96, ET / 2))], M["rodela"] if "rodela" in M else M["couro"], None, liso=40)
            o.rotation_mode = "QUATERNION"
            s.rod.append(o)
        # cena C: cauda com furos, fivela grande
        s.uh = 2.9
        s.cauda = A.Tira("agua_cauda", 5.6, .88, .11, [s.uh + .46 * k for k in range(5)], .075, M["couro"], M["borda"], ponta=True, passo=.06)
        s.cos = A.Tira("agua_cos", 4.2, .88, .11, [], .075, M["couro"], M["borda"], passo=.08)
        s.fiv = K.vazio("fivg")
        q = [(x - .52, 0, z) for x, z in B.rr(1.04, 1.22, .20, 10)]
        K.tubo("arog", q + q[:2], .080, M["aco"], s.fiv)
        s.pino = K.vazio("pinog", s.fiv)
        K.tubo("ping", A.C.liso([(0, .02, 0), (-.01, -.10, 0), (-.06, -.20, 0), (-.20, -.245, 0), (-.60, -.215, 0), (-1.10, -.125, 0)], 40), .052, M["aco"], s.pino, .040)
        K.tubo("argg", [(0, .035 * 0 + .075 * math.cos(a), .0 + .0 * a) for a in (0, .01)], .01, M["aco"], s.pino)
        K.tubo("anelg", [(0, .0, -.075), (0, 0, .075)], .125, M["aco"], s.pino)
        s.pas = H.caixas("passg", [(1.05, -.27, 0, .30, .05, 1.06), (1.05, .06, 0, .30, .05, 1.06), (1.05, -.105, .505, .30, .33, .05), (1.05, -.105, -.505, .30, .33, .05)], M["couroliso"], None)
        b = s.pas.modifiers.new("b", "BEVEL")
        b.width, b.segments = .015, 3
        s.gC = [s.cauda.o, s.cos.o, *[o for o in s.fiv.children_recursive if o.type == "MESH"], s.pas]
        s.todos = [*s.b.p, *s.a.p, s.tira.o, *s.rod, *s.gC]

    def liga(s, l, v=True):
        for o in l:
            o.hide_render = not v

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        s.liga(s.todos, False)
        for n, p in s.luz.items():
            bpy.data.objects[n].location = p
        s.b.r.location, s.b.r.rotation_quaternion, s.b.r.scale = (0, 0, 0), Quaternion(), (1, 1, 1)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.4, f=1.8):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def sobe_luz(s, dz, dy=0):
        for n in s.luz:
            bpy.data.objects[n].location.z += dz
            bpy.data.objects[n].location.y += dy

    # alicate em pé no canto, feito bicho
    EA = .56

    def bicho(s, x, y, z, am=1.0, giro=0.0, tomba=0.0, boca=1.0):
        e = s.EA
        s.a.abre(boca)
        c = math.radians(A.ABRE * boca)
        alt = (2.95 * math.cos(c) + .205 * math.sin(c) + .06) * e
        s.a.r.location = (x, y, z + alt * am)
        s.a.r.rotation_quaternion = qz(giro) @ qy(tomba) @ EM_PE
        s.a.r.scale = (e * am, e / math.sqrt(am), e / math.sqrt(am))
        s.liga(s.a.p)

    CHAO = .86        # instante em que a calça bate no chão

    def tomadaA(s, t):
        """A calça escorrega e despenca; o alicate leva um susto e parte pra cima."""
        s.liga(s.b.p)
        t1 = .30
        d = .13 + .16 * suave(t / t1) if t < t1 else .29 + 1.0 * (t - t1) + .5 * 9.6 * (t - t1) ** 2
        d = min(d, A.QUEDA)
        s.b.veste(d, .075, bamba=t * 5)
        s.b.r.location = (.52, 0, 0)
        s.b.r.rotation_quaternion = qz(-.16)
        e = t - s.CHAO
        z, am, boca, x, tb = 0, 1, .55 + .10 * math.sin(t * 9), -.98, 0
        if e > 0:
            z, am = pulo(e, .10, .34, .42)
            boca = .6 + .75 * clamp(e / .08) * (1 - .5 * suave((e - .5) / .2))
        sl = clamp((t - 1.72) / .38)
        if t > 1.50:                                     # agacha e salta pra câmera
            am *= 1 - .16 * math.sin(math.pi * clamp((t - 1.50) / .30))
        z += 2.6 * sl ** 1.5
        y = -.55 - 3.0 * sl ** 1.7
        x += .75 * sl
        s.bicho(x, y, z, am, .22, .10 * math.sin(t * 7) * (e < 0) - .5 * sl, boca)
        k = suave(t / 2.1)
        tr = .05 * math.exp(-max(0, e) * 9) * math.sin(e * 85) if e > 0 else 0
        s.mira(-9 + 15 * k, 8 - 1.5 * k, 12.4 - 1.5 * k, (.02, 0, 1.62 + .05 * k + tr), 62, 0, .5, 2.2)

    def fecha(s, t):
        """Abertura da boca (1 aberta, 0 fechada) e quantos furos já saíram."""
        ab, n = 1.0, 0
        for k, tb in enumerate(MORDE):
            at = .20 if k == 0 else .13
            if t >= tb - at:
                if t < tb:
                    ab = 1 - clamp((t - tb + at) / at) ** 1.7
                elif t < tb + .09:
                    ab = 0
                else:
                    ab = B.mola((t - tb - .09) * 2.6, 5, 1.1)
            if t >= tb:
                n = k + 1
        return ab, n

    def tomadaB(s, t):
        """De perto: a boca fecha no couro, a rodelinha pula, a tira anda e vem outra."""
        zb = 2.0
        s.liga([*s.a.p, s.tira.o])
        ab, n = s.fecha(t)
        anda = 0.0
        for k, tb in enumerate(MORDE[:-1]):
            anda += PASSO * suave((t - tb - .15) / (MORDE[k + 1] - tb - .15 - .12))
        anda += 1.3 * suave((t - MORDE[-1] - .25) / .75) * 0
        tr = 0
        for tb in MORDE:
            if t > tb:
                tr += .035 * math.exp(-(t - tb) * 12) * math.sin((t - tb) * 80)
        s.a.abre(ab)
        px = -A.Alicate.FURO[0]
        cai = 1.6 * (1 - suave(clamp((t + .12) / .30))) ** 2
        s.a.poe((px + cai, 0, zb - .05 + tr * .6), qy(-math.radians(2.0) * ab))
        # furo k fica em y = -(novos[k]-u0) + anda = anda - k*PASSO
        s.tira.o.location = (0, anda, zb + tr * .6)
        for k, o in enumerate(s.rod):
            o.hide_render = False
            tb = MORDE[k]
            y0 = anda - k * PASSO
            e = t - tb - .10
            if e < 0:
                sub = .0 if t < tb - .03 else .045 * clamp((t - tb + .03) / .03)
                o.location, o.rotation_quaternion = (0, y0, zb + sub + tr * .6), Quaternion()
            else:
                v = Vector(((-.55, .35, -.75, -.30)[k], -2.3 - .3 * k, 3.4 + .25 * k))
                o.location = Vector((0, y0 * 0, zb + .05)) + v * e - Vector((0, 0, 5.2 * e * e))
                o.rotation_quaternion = Quaternion(Vector((.8, .5, .2)).normalized(), 15 * e)
        k = suave(t / 2.9)
        s.mira(-16 + 20 * k, 40 - 6 * k, 7.5 - .9 * k, (.62 - .12 * k, -.05, zb + .05), 60, -44 + 8 * k, .2, 2.0)

    def tomadaC(s, t):
        """O furo novo desce no pino e a fivela fecha: TLIM."""
        s.liga(s.gC)
        s.liga([*s.b.fix, s.b.calca.o, *s.b.pass_])
        s.b.veste(0, .0, .012)
        zc, yf = 2.9, -1.95
        s.b.r.scale = (EC_,) * 3
        s.b.r.location = (.10, 0, zc - 2.935 * EC_)
        a_, b_ = .56 * EC_, .435 * EC_
        fr = lambda x: -b_ * np.sqrt(np.maximum(.02, 1 - np.clip(np.abs((x - .10) / a_), 0, .985) ** 2.27)) - .15
        y0 = float(fr(np.array(0.0)))
        puxa = .46 * (1 - suave(clamp(t / .40)))
        longe = 1 - suave(clamp((t - .42) / .26)) ** 1.3
        vira = clamp((t - .74) / .13) ** 1.8
        e = t - .87
        q = vira if e < 0 else 1 - .10 * abs(math.sin(e * 26)) * math.exp(-e * 11)
        ang = 76 * (1 - q)
        hx = .24 * (1 - q)
        ap = .05 * math.exp(-max(0, e) * 9) * math.sin(max(0, e) * 40)

        def cauda(u, v, w):
            x = u - s.uh + hx - puxa
            fora = A.sm((x + 1.42) / .75)                # atrás da argola à esquerda, na frente do pino daí em diante
            y = fr(x) + .10 - .24 * fora - .98 * longe * np.exp(-((x - .15) / .75) ** 2)
            return np.stack([x, y - w, zc + v], 1)
        s.cauda.forma(cauda)
        s.cos.forma(lambda u, v, w: np.stack([u - .02, fr(u) + .10 - w, zc + v], 1))
        s.fiv.location = (0, y0 + .04, zc + ap)
        s.pino.rotation_quaternion = qz(math.radians(ang))
        s.pas.location = (0, float(fr(np.array(1.05))) + .09, zc)
        s.pas.rotation_quaternion = Quaternion()
        s.sobe_luz(1.6, -1.4)
        k = suave(t / 1.6)
        s.mira(-30 + 20 * k, 15 - 7 * k, 9.3 - 1.3 * k, (.02, y0, zc + .02 + .4 * ap), 62, 3 - 3 * k, .25, 2.2)

    SOBE = .36
    PULOS = ((1.12, .42, .50), (1.74, .42, .62))

    def tomadaD(s, t):
        """A calça sobe num puxão, o boneco pula e ela não cai."""
        s.liga(s.b.p)
        u = clamp((t + .08) / (s.SOBE + .08))
        d = A.QUEDA * (1 - u ** 1.6) * .62 if t < s.SOBE else 0
        e = t - s.SOBE
        z, am = 0, 1
        if e > 0:
            z = max(0, 2.1 * e - 9 * e * e) if e < .24 else 0
        for t0, du, h in s.PULOS:
            z1, a1 = pulo(t, t0, du, h)
            z += z1
            am *= a1
        g = clamp((t - .9) / .3) * (1 - suave((t - 3.2) / .6))
        fim = suave((t - 3.55) / .7)
        s.b.veste(max(0, d) + .13 * fim * 0, 0, .014 * (1 if e > 0 else 0), cauda=.72, bamba=t * 3)
        s.b.r.location = (.52, 0, z)
        ginga = .07 * math.sin((t - .9) * 2 * math.pi / .62) * g
        s.b.r.rotation_quaternion = qz(-.16 + .35 * math.sin((t - .9) * 2 * math.pi / 1.24) * g) @ qy(ginga)
        s.b.r.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)
        # alicate comemora: bate a boca no ritmo e pula no contratempo
        za, aa, boca = 0, 1, .55
        for t0 in (.62, 1.44, 2.06, 2.66):
            z1, a1 = pulo(t, t0, .32, .30)
            za += z1
            aa *= a1
        bt = (t * 3.2) % 1
        if .5 < t < 3.3:
            boca = .15 + .95 * abs(math.sin(math.pi * bt))
        boca = boca + (.55 - boca) * fim
        s.bicho(-.98, -.55, za, aa, .22, .10 * math.sin(t * 7) * (1 - fim), boca)
        k = suave(t / 4.4)
        tr = .05 * math.exp(-max(0, e) * 9) * math.sin(e * 80) if e > 0 else 0
        s.mira(12 - 21 * k, 6 + 2 * k, 11.2 + 1.2 * k, (.02, 0, 1.78 - .16 * k + tr), 62, 0, .5, 2.2)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
