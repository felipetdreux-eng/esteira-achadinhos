"""Mini escova em formato de ovo em 3D: o pente trava no nó e quebra, o ovo pula do copinho e desfaz. Reusa ../garra-grande/cena.py (cabeça de costas).
Peças em pecas.py; cabelo com nós em cabelo.py."""
import importlib.util
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

AQUI = Path(__file__).resolve().parent
_e = importlib.util.spec_from_file_location("garrao3d", AQUI.parent / "garra-grande" / "cena.py")
GG = importlib.util.module_from_spec(_e)
_e.loader.exec_module(GG)
sys.path.insert(0, str(AQUI))
import cabelo as C  # noqa: E402
import pecas as Z  # noqa: E402

MG, GS, S, P, H, B, K = GG.MG, GG.GS, GG.S, GG.P, GG.H, GG.B, GG.K
clamp, suave, sai, mat, obj, vazio, sm, catmull = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, GS.sm, GS.catmull

FPS = 30
TOTAL = 357
CORTES = [("A", 0.0), ("B", 2.8), ("C", 5.0), ("D", 7.3), ("E", 9.7)]
FUNDO = (.33, .150, .006)
E = .52                                          # tamanho da escova perto da cabeça
COPO = Vector((1.40, -1.95, 1.62))               # boca do porta-ovo
rz, rx, ry = (lambda a: Quaternion((0, 0, 1), a)), (lambda a: Quaternion((1, 0, 0), a)), (lambda a: Quaternion((0, 1, 0), a))
QC = rz(-.75) @ rx(-.05)                         # no copinho: casca de frente, cerdas aparecendo de lado


def materiais():
    M = {}
    M["cabelo"] = S.mat_cabelo("cabelo", .58, .20)
    M["pele"] = mat("pele", (.70, .42, .30), .42, Subsurface_Weight=.3, Subsurface_Scale=.12)
    M["pele2"] = mat("pele_o", (.70, .42, .30), .42, Subsurface_Weight=.3, Subsurface_Scale=.12)
    M["ouro"] = mat("ouro", (.90, .58, .20), .18, Metallic=.9)
    M["blusa"] = P.bump(mat("blusa", (.10, .27, .36), .85, Sheen_Weight=.5), 40, .35, .02)
    M["pente"] = mat("pente", (.70, .045, .030), .25, Coat_Weight=.6, Coat_Roughness=.08)
    M["louca"] = mat("louca", (.86, .84, .80), .18, Coat_Weight=.7, Coat_Roughness=.05)
    M["coluna"] = mat("coluna", (.80, .76, .70), .6)
    M["polpa"] = P.bump(mat("polpa", (.42, .40, .38), .95), 30, .5, .02)
    M["ovo"] = mat("ovo", (.84, .78, .70), .42, Subsurface_Weight=.2, Subsurface_Scale=.06)
    return M


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        B.estudio()
        nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
        nt["Base Color"].default_value, nt["Roughness"].default_value = (*FUNDO, 1), .45
        w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
        w[0].default_value, w[1].default_value = (1, .95, .90, 1), .55
        l = bpy.data.lights
        l["halo"].color, l["contra"].color, l["lado"].color = (1, .88, .55), (1, .94, .86), (1, .97, .94)
        s.luzes = [(o, o.location.copy(), o.rotation_euler.to_quaternion()) for o in bpy.data.objects if o.type == "LIGHT"]
        s.en = {o.name: o.data.energy for o, _, _ in s.luzes}
        s.fundo = bpy.data.objects["fundo"]
        s.cam = B.camera()
        s.cab = C.Cabelao(S, catmull, M["cabelo"])
        s.corpo = MG.Filme.costas(s, M) + GG.Filme.touca(s)
        s.ov = {c: Z.Ovo(B, vazio, c) for c in Z.CORES}
        s.pe = Z.Pente(B, vazio, M["pente"])
        s.copo = vazio("copo")
        s.copo.location = COPO
        s.pc = Z.porta_ovo(H, M["louca"], M["coluna"], s.copo)
        s.cx = Z.caixa_ovos(B, M["polpa"])
        s.brancos = []
        for i in range(3):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32)
            o = bpy.context.object
            for v in o.data.vertices:
                v.co = (v.co.x * .36 * (1 - .15 * v.co.z), v.co.y * .36 * (1 - .15 * v.co.z), v.co.z * .48)
            o.data.shade_smooth()
            o.data.materials.append(M["ovo"])
            o.location = (-1 + i, .5, .56)
            s.brancos.append(o)
        s.tudo = [s.cab.o, *s.corpo, *s.pe.p, *s.pc, *s.cx, *s.brancos]

    liga, luz, mira = GS.Filme.liga, GS.Filme.luz, GS.Filme.mira

    def pose(s, f):
        bpy.context.scene.cycles.transparent_max_bounces = 24
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        for o in s.ov.values():
            o.some()
            o.entorta((0, 0))
        s.fundo.location.z = 0 if nome in "BD" else -3.2
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    # ------------------------------------------------ pente
    TQ = 1.20                                     # o pente quebra

    def pente(s, t, z, dx):
        """Preso no nó; depois da quebra, metades e dentes voam."""
        p0, q0 = Vector((C.NOS[0][0] + dx, float(s.cab.y(0, z)) - .40, z + .30)), rx(.50) @ ry(.05)
        d = t - s.TQ
        rnd = random.Random(4)
        s.liga(*s.pe.p)
        for k, v in enumerate(s.pe.g):
            sg = -1 if k == 0 else 1
            if d <= 0:
                u = clamp((t - .55) / (s.TQ - .55))
                v.location, v.rotation_quaternion = p0, q0 @ ry(-sg * .10 * u ** 2)       # enverga antes de quebrar
            else:
                v.location = p0 + Vector((sg * 2.0 * d, -2.0 * d, 2.3 * d - 7.5 * d * d))
                v.rotation_quaternion = Quaternion(Vector((.5, sg * 1.0, .25)).normalized(), 8.5 * d) @ q0
        for o, x, solto in s.pe.dentes:
            if not solto:
                continue
            a = (rnd.uniform(-2.2, 2.2), rnd.uniform(-3.2, -1.2), rnd.uniform(1.2, 3.6), rnd.uniform(-14, 14), rnd.uniform(-1, 1))
            b = p0 + q0 @ Vector((x, 0, 0))
            if d <= 0:
                o.location, o.rotation_quaternion = b, q0
            else:
                o.location = b + Vector((a[0] * d, a[1] * d, a[2] * d - 7.5 * d * d))
                o.rotation_quaternion = Quaternion(Vector((a[4], 1, .3)).normalized(), a[3] * d) @ q0
        if d > 1.3:
            for o in s.pe.p:
                o.hide_render = True

    def no_copo(s, t, agacha=0.0):
        """Ovo no copinho, balançando; agacha 0..1 antes do pulo."""
        am = 1 - .16 * agacha
        e = E * .92
        s.ov["lilas"].poe(COPO + Vector((0, 0, 1.25 * e * am - .17)), ry(.07 * math.sin(t * 9)) @ QC, (e / math.sqrt(am), e / math.sqrt(am), e * am))

    def no_cabelo(s, x, z, fora=0.0, inc=0.0):
        """Posição e giro da escova com as cerdas dentro do cabelo."""
        y = float(s.cab.y(x, z))
        fi = math.atan2(float(s.cab.y(x + .2, z)) - float(s.cab.y(x - .2, z)), .4) * .8
        q = rz(fi) @ rx(inc)
        n = q @ Vector((0, -1, 0))
        return Vector((x, y, z)) + n * (Z.COMPR * E * .42 + .05 + fora), q

    def camA(s, t, tr=0.0):
        k = suave(t / 2.8)
        s.mira(-9 + 17 * k, 5, 13.6 - 2.0 * k, (.24 - .02 * k, -.7, 3.06 - .14 * k + tr), 2.4, foco=12.3 - 2.0 * k, f=3.6, contra=.25, topo=.35)

    T1, T2, T3 = 1.30, 1.84, 2.70                 # pula, encosta no cabelo, chega na ponta

    def tomadaA(s, t):
        s.liga(*s.corpo, *s.pc)
        d = t - s.TQ
        zb = 9.0
        z0 = C.NOS[0][1]
        if d < 0:                                # três puxões cada vez mais fortes
            pux = sum(a * sm((t - b) / .09) * (1 - .55 * sm((t - b - .12) / .10)) for a, b in ((.10, -.10), (.13, .24), (.17, .60))) + .12 * clamp((t - .85) / .3)
            zk, dx = z0 - pux, .03 * math.sin(t * 60) * clamp(t / s.TQ)
        else:
            zk, dx = z0 - .24 * math.exp(-d * 7) * math.cos(d * 24), 0
        fo = 1.0
        ov = s.ov["lilas"]
        pas, tri = [], None
        if t < s.T1:
            s.no_copo(t, suave((t - s.T1 + .16) / .16) + .5 * (math.exp(-d * 9) * math.sin(d * 30) if d > 0 else 0))
        else:
            z_ini = 3.62
            p1, q1 = s.no_cabelo(0, z_ini, 0, -.30)
            e0 = E * .92
            p0 = COPO + Vector((0, 0, 1.25 * e0 - .17))
            if t < s.T2:
                u = (t - s.T1) / (s.T2 - s.T1)
                v = u * u * (3 - 2 * u)
                c1, c2 = p0 + Vector((.05, -1.0, 1.9)), p1 + Vector((.35, -2.2, .75))
                p = p0 * (1 - v) ** 3 + c1 * 3 * v * (1 - v) ** 2 + c2 * 3 * v * v * (1 - v) + p1 * v ** 3
                ov.poe(p, rz(math.tau * (1 - suave(u * 1.05))) @ QC.slerp(q1, suave(u)), e0 + (E - e0) * u)
            else:
                u = clamp((t - s.T2) / (s.T3 - s.T2))
                w = .30 * u + .70 * suave(u)
                zb = z_ini + (1.02 - z_ini) * w
                p, q = s.no_cabelo(0, zb, 0, -.30 * (1 - clamp(u * 3)))
                ov.poe(p, q, E)
                ov.entorta((0, .20 * clamp((t - s.T2) / .08)))
                pas, tri = [(0, zb)], (0, zb, 1)
                lim = zb - .58
                if lim < zk:
                    zk = lim
                    fo = clamp((zk - 1.05) / 1.1) ** .6
        if t < s.TQ + 1.3:
            s.pente(t, min(zk, z0) if d < 0 else z0 - .24, dx)
        s.cab.poe(t, [(zk, fo, dx), (C.NOS[1][1], 1, 0), (C.NOS[2][1], 1, 0)], pas, trilho=tri)
        s.camA(t, .06 * math.exp(-d * 9) * math.sin(d * 85) if d > 0 else 0)

    # ------------------------------------------------ "é uma escova"
    def tomadaB(s, t):
        """Cai em pé feito ovo, tomba de costas e balança; as cerdas fazem onda."""
        ov, e = s.ov["lilas"], 1.0
        t1 = .62
        if t < .24:
            z = 1.25 + 24 * (.24 - t) ** 2
            am = 1
        else:
            d = t - .24
            z = 1.25 + .16 * abs(math.sin(d * 13)) * math.exp(-d * 7)
            am = 1 - .12 * math.exp(-d * 9) * math.cos(d * 27)
        if t > t1:                               # tomba pra trás rolando no domo
            d = t - t1
            a = 1.16 * (1 - math.exp(-3.4 * d) * (math.cos(6.5 * d) + .52 * math.sin(6.5 * d)))
        else:
            a = -.03 * math.sin(t * 16)
        gz = math.pi + .50 - .95 * suave(t / 2.3)
        # casca pra frente em pé; gira meia volta enquanto tomba
        vira = suave((t - .46) / .62)
        q = rz(gz + math.pi * (1 - vira)) @ rx(a)
        # apoio: ponto mais baixo da casca encosta no chão
        v = np.array([(x, y, zz) for x, y, zz in s.casca()])
        R = np.array(q.to_matrix())
        baixo = (v @ R.T)[:, 2].min()
        ov.poe((0, 0, -baixo + (z - 1.25)), q, (e / math.sqrt(am), e / math.sqrt(am), e * am))
        o = t - 1.05
        if o > 0:
            fr = Z.CERDAS[:, 1] + 1.3 - 3.4 * o
            dd = .17 * np.exp(-(fr / .32) ** 2) * np.sign(1)
            fr2 = Z.CERDAS[:, 0] + 1.1 - 3.4 * (o - .55)
            d2 = .17 * np.exp(-(fr2 / .30) ** 2) if o > .55 else 0 * fr2
            ov.entorta(np.c_[d2, dd])
        k = suave(t / 2.3)
        tr = .05 * math.exp(-(t - .24) * 9) * math.sin((t - .24) * 85) if t > .24 else 0
        s.mira(-8 + 14 * k, 14 + 12 * k, 8.6 - .9 * k, (0, 0, 1.12 - .22 * k + tr), 0, foco=7.7 - .9 * k, f=3.2)

    def casca(s):
        if not hasattr(s, "_casca"):
            f, a = np.meshgrid(np.linspace(0, math.tau, 60), np.linspace(0, math.pi / 2, 24))
            x, z = Z.contorno(f)
            s._casca = np.stack([x * np.sin(a), -.74 * np.cos(a), z * np.sin(a)], -1).reshape(-1, 3)
        return s._casca

    # ------------------------------------------------ de perto, de lado
    def tomadaC(s, t):
        """Desce no segundo nó: encosta, empurra, desmancha e sobra cabelo liso."""
        s.liga(*s.corpo)
        x, z0, R = C.NOS[1]
        ta = .55                                 # encosta no nó
        za, zf = z0 + .68, .75
        if t < ta:
            zb = 3.35 + (za - 3.35) * suave(t / ta * .5 + .0) * 2 if t / ta < 1 else za
        elif t < ta + .42:                       # empurra, o nó segura
            u = (t - ta) / .42
            zb = za - .16 * sai(u) + .03 * math.sin(t * 55) * u
        else:
            u = clamp((t - ta - .42) / 1.45)
            zb = za - .16 + (zf - za + .16) * (1 - (1 - u) ** 1.7 if u < 1 else 1)
        lim = zb - .52
        zk = min(z0, lim)
        fo = clamp((zk - 1.0) / (z0 - 1.16)) ** .7 if zk < z0 - .16 else 1
        p, q = s.no_cabelo(x - .04, zb, 0, 0)
        s.ov["lilas"].poe(p, q, E)
        esf = clamp((t - ta) / .1) * (1 - .6 * clamp((t - ta - .5) / .3))
        s.ov["lilas"].entorta((0, .10 + .22 * esf))
        s.cab.poe(t, [(1, 0, 0), (zk, fo, .02 * math.sin(t * 50) * esf * (fo > .9)), (C.NOS[2][1], 1, 0)], [(0, 0), (x, zb)], trilho=(x - .04, zb, 1))
        k = suave(t / 2.3)
        s.mira(78 - 22 * k, 7 - 3 * k, 7.3 - .5 * k, (.80 - .1 * k, -1.62 + .14 * k, 2.32 - .55 * k), 1.6, foco=6.9 - .5 * k, f=3.6, contra=.3, topo=.4)

    # ------------------------------------------------ caixa de ovos
    CAI = (.30, 1.28, 1.86)

    def tomadaD(s, t):
        s.liga(*s.cx, *s.brancos)
        e = .445
        pulo = 0
        for c, tb, x, a in zip(("lilas", "menta", "rosa"), s.CAI, (-1, 0, 1), (-.72, 2.55, .75)):
            d = t - tb
            z = .08 + 1.25 * e
            am, g = 1, 0
            if d < 0:
                z += 15 * d * d + 1.2 * -d
                g = 5 * d
            else:
                z += .16 * abs(math.sin(d * 12)) * math.exp(-d * 6)
                am = 1 - .13 * math.exp(-d * 9) * math.cos(d * 27)
                pulo += math.exp(-d * 8) * math.sin(d * 30)
                g = .10 * math.exp(-d * 4) * math.sin(d * 16)
            s.ov[c].poe((x, -.5, z), rz(a + g + .12 * math.sin(t * 2)), (e / math.sqrt(am), e / math.sqrt(am), e * am))
            if z > 7:                            # já no lugar, só escondida, senão o borrão risca
                s.ov[c].some()
        for i, o in enumerate(s.brancos):        # os ovos de verdade dão um susto
            o.location.z = .56 + .07 * max(0, pulo) * (1 + .3 * i)
            o.rotation_euler = (.0, .10 * pulo * (-1) ** i, 0)
        k = suave(t / 2.4)
        s.mira(-20 + 30 * k, 24 - 4 * k, 12.6 - 1.2 * k, (0, 0, .95 + .03 * pulo), 0, foco=12 - 1.2 * k, f=4)

    # ------------------------------------------------ fim: liso, sacode e embaraça de novo
    def tomadaE(s, t):
        T = TOTAL / FPS - dict(CORTES)["E"]
        s.liga(*s.corpo, *s.pc)
        tp = T - .50                             # PUF: volta tudo
        d = t - tp
        bal = .34 * math.sin(t * 4.6) * math.exp(-max(0, t - .9) * 1.4)
        b = B.mola(max(0, d) * 2.2, 5, 1.2) if d > 0 else 0
        s.cab.poe(t - T, [(C.NOS[i][1], clamp(B.mola(max(0, d - .05 * i) * 2.4, 6, 1.0), 0, 1) if d > .05 * i else 0, 0) for i in range(3)], baguncado=b, balanco=bal)
        # a escova pousa no copinho
        ov, e = s.ov["lilas"], E * .92
        tc = .42
        if t < tc:
            u = tc - t
            ov.poe(COPO + Vector((0, -.4 * u, 1.25 * e - .17 + 2.2 * u + 6 * u * u)), rz(5 * u) @ QC, e)
        else:
            h = t - tc
            s.no_copo(t - T, .9 * math.exp(-h * 8) * math.cos(h * 24) + (.9 * math.exp(-d * 9) * math.sin(d * 28) if d > 0 else 0))
        u = (t - tp - .08) / .36                 # o pente volta voando pro nó
        longe = Vector((-.9, -2.2, 2.9)) * (1 - min(u, 1)) ** 2
        s.pente(0, C.NOS[0][1] - .09, 0)
        for v in [*s.pe.g, *[o for o, x, solto in s.pe.dentes if solto]]:
            v.location += longe
        if u < -.15:
            for o in s.pe.p:
                o.hide_render = True
        k = suave(t / T)
        s.mira(14 - 23 * k, 5, 11.6 + 2.0 * k, (.22 + .02 * k, -.7, 2.92 + .14 * k), 2.4, foco=10.3 + 2.0 * k, f=3.6, contra=.25, topo=.35)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
