"""Prato de cerâmica com inicial pra anéis e brincos, em 3D. Peças em pecas.py (que traz porta-joias-tecido, alho e potes).
História: o anel roda na pia rumo ao ralo; o prato salta e pega na última hora; o anel gira feito moeda; caem brincos e colar; pratos com iniciais; outro anel cai na pia."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("pecas3d", Path(__file__).resolve().parent / "pecas.py")
P = importlib.util.module_from_spec(_e)
_e.loader.exec_module(P)
B, H, K, L, Z = P.B, P.H, P.K, P.L, P.Z
clamp, suave, sai, vazio = P.clamp, P.suave, P.sai, P.vazio
CX, CY = P.CX, P.CY

FPS = 30
TOTAL = 327
CORTES = [("A", 0.0), ("B", 2.6), ("C", 4.5), ("D", 6.9), ("E", 8.6)]
PISO = -2.2
RA, EP = .285, .66               # raio do anel e do prato na pia
GB = 1.35                        # raio do prato nas cenas de perto
T1, T2, T3 = 1.10, 1.66, 2.06    # anel pula da beira do ralo; prato chega; anel cai nele
TS = 1.03                        # prato salta
GP = 9.0                         # gravidade do pulo do prato
XP, BETA = -.72, 74              # prato encostado na parede
PODIO = .55


def estudio():
    B.estudio()
    bpy.data.objects["fundo"].location.z = PISO
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.200, .010, .016, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .93, .90, 1), .50
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .45, .38), 300
    l["contra"].color, l["lado"].color = (1, .92, .82), (1, .96, .93)
    l["chave"].energy, l["frente"].energy = 520, 240


def matriz(x, y, z):
    return Matrix((x, y, z)).transposed().to_quaternion()


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = P.materiais()
        estudio()
        s.cam = B.camera()
        s.pia = P.pia(M) + P.gotinhas(M)
        s.pr = P.Prato(M, "A")
        s.outros = [P.Prato(M, c) for c in "FIRUX"]
        s.a1, s.a2 = P.Anel(M), P.Anel(M, "rose", .36)
        s.br = [P.Brinco(M), P.Brinco(M)]
        s.col = P.Colar(M)
        s.col.P[:, 2] += P.zs(np.hypot(s.col.P[:, 0] + s.COLXY[0], s.col.P[:, 1] + s.COLXY[1]) / GB / .97) * GB
        s.fa = [P.Faisca(M) for _ in range(6)]
        c_ = lambda r, z: (2 * r, 2 * r, r, z)
        s.pod = [H.loft("podio", [c_(1.58, PISO), c_(1.58, PISO + PODIO - .09), c_(1.56, PISO + PODIO - .03), c_(1.50, PISO + PODIO)], M["rosa"], None, liso=60)]
        for o in s.pod:
            for p in o.data.polygons:
                p.use_smooth = len(p.vertices) == 4
        s.tudo = [*s.pia, *s.pr.p, *[o for q in s.outros for o in q.p], *s.a1.p, *s.a2.p, *[o for b in s.br for o in b.p], s.col.o, s.col.pg, *[f.o for f in s.fa], *s.pod]

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.3, f=2.4):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    # ------------------------------------------------------------ anel na cuba
    @staticmethod
    def esp(t):
        """Raio e ângulo da espiral (t < 0 = antes do quadro 0)."""
        r = 1.0 - .72 * (clamp(t / T1, -1, 1) if t < 0 else clamp(t / T1) ** 1.35)
        if t < 0:
            r = 1.0 + .10 * clamp(-t / .30)
        a = math.radians(-150) + 5.6 * t + (4.6 * t * t if t > 0 else 0)
        return r, a

    def rola(s, an, t):
        """Anel rolando em pé na parede da cuba."""
        r, a = s.esp(t)
        n = P.normal_c(r)
        rd, tg = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        U = (rd * n.x + Z * n.z).normalized()
        bal = .10 * math.sin(t * 17)
        U = (U + U.cross(tg) * bal).normalized()
        T = (tg - U * tg.dot(U)).normalized()
        q = matriz(T, U, T.cross(U)) @ Quaternion(Z, -(s.esp(t)[1] * .62 / RA))
        c = Vector((CX, CY, 0)) + rd * r + Z * float(P.zc(r))
        n3 = (rd * n.x + Z * n.z).normalized()
        return c + n3 * (an.apoia(q, RA, n3) + .012), q

    def voa(s, t):
        """Pulo na beira do ralo até cair no prato; depois gira e deita."""
        p0, q0 = s.rola(s.a1, T1)
        zf = s.zp + .066 * EP
        tv = T3 - T1
        fim = .55
        qf = P.moeda(0, fim, 1.6)
        pf = Vector((CX - .06, CY + .10, zf + s.a1.apoia(qf, RA)))
        g = 13.0
        if t < T3:
            u = (t - T1) / tv
            v0 = (pf.z - p0.z + g / 2 * tv * tv) / tv
            d = t - T1
            p = p0.lerp(pf, u)
            p.z = p0.z + v0 * d - g / 2 * d * d
            q = Quaternion(Vector((.5, .8, .1)).normalized(), math.tau * (1 - u) * -1.0) @ q0.slerp(qf, suave(u))
            return p, q
        d = t - T3
        q = P.moeda(d / 1.1, fim, 1.6)
        h = max(0, 1.5 * d - g / 2 * d * d)
        return Vector((pf.x, pf.y, zf + s.a1.apoia(q, RA) + h)), q

    def camA(s, t):
        k = suave(t / 2.3)
        tr = .05 * math.exp(-max(0, t - T2) * 10) * math.sin((t - T2) * 85) if t > T2 else 0
        s.mira(-7 + 9 * k, 39 + 6 * k, 12.6 - 4.2 * k, (.13 - .13 * k, .05 - .50 * k, -.06 - .30 * k + tr), 62, 0, .2, 3.2)

    @property
    def zp(s):
        """Altura do prato pousado na cuba, em cima do ralo."""
        return float(P.zc(.57 * EP)) + .018

    def tomadaA(s, t):
        """O anel roda rumo ao ralo; o prato salta e pega."""
        s.liga(s.pia)
        s.a1.poe(*(s.rola(s.a1, t) if t < T1 else s.voa(t)), RA)
        p0, q0 = s.pr.encosta(XP, P.PAREDE - .006, BETA, EP)
        pf = Vector((CX, CY, s.zp))
        if t < TS:                                 # fica nervoso e abaixa pra pular
            nerv = clamp((t - .35) / .3)
            w = .055 * nerv * math.sin(t * 34)
            q = Quaternion((0, 1, 0), w) @ q0
            s.pr.poe(p0 + Vector((0, 0, abs(w) * .25)), q, EP)
        elif t < T2:
            u = (t - TS) / (T2 - TS)
            p = p0.lerp(pf, sai(u, 1.3))
            g = GP
            v0 = (pf.z - p0.z + g / 2 * (T2 - TS) ** 2) / (T2 - TS)
            d = t - TS
            p.z = p0.z + v0 * d - g / 2 * d * d
            q = Quaternion((1, 0, 0), math.radians(BETA) * (1 - suave(u * 1.25))) @ Quaternion(Z, -math.tau * (1 - suave(u)) + math.tau)
            s.pr.poe(p, q, EP)
        else:
            d = t - T2
            am = .05 * math.exp(-d * 9) * math.cos(d * 34)
            e = t - T3
            afunda = -.0
            s.pr.poe(pf + Vector((0, 0, max(0, .9 * d - 11 * d * d) + afunda)), Quaternion((1, .4, 0), .5 * am * clamp(d * 20)), EP)
            if e > 0:
                s.brilha(s.fa[0], s.a1.pedra_em(), e - .04, .30)
        s.camA(t)
        if .0 <= t < T1:
            s.fa[1].poe(s.a1.pedra_em(), s.cam, .26 * max(0, math.sin(t * 15 + .9)) ** 3, .3)

    def brilha(s, fa, p, d, tam):
        """Faísca que abre e fecha em ~0,4 s."""
        if 0 < d < .42:
            fa.poe(p, s.cam, tam * math.sin(math.pi * d / .42) ** .7, .35 + d * 1.6)

    # ------------------------------------------------------------ de perto
    BASE = Vector((0, 0, PISO + PODIO))
    A1F, A2F = Vector((.47, .36, 0)), Vector((.02, .97, 0))
    RB, RC_ = .30, .25

    def pousa(s, V, q, esc, x, y):
        """Altura do centro pra peça encostar no prato (que sobe na beira), seja qual for a inclinação."""
        v = V @ np.array(q.to_matrix()).T * esc
        return s.BASE.z + float((P.zs(np.hypot(v[:, 0] + x, v[:, 1] + y) / GB / P.raio(np.arctan2(v[:, 1] + y, v[:, 0] + x))) * GB - v[:, 2]).max()) + .006

    def tomadaB(s, t):
        """O anel gira feito moeda, desenha um caracol e deita do lado da letra."""
        s.liga(s.pod)
        s.pr.poe(s.BASE, Quaternion(), GB)
        u = (t + .12) / 1.62
        q = P.moeda(u, .9, 6.0, 1.50)
        k = suave(u)
        r = .34 * (1 - k)
        p = s.A1F + Vector((-.45 * (1 - k) + r * math.cos(u * 7), -.05 * (1 - k) + r * math.sin(u * 7), 0))
        p.z = s.pousa(s.a1.V, q, s.RB, p.x, p.y)
        s.a1.poe(p, q, s.RB)
        k = suave(t / 2.0)
        s.mira(-20 + 26 * k, 31 + 9 * k, 10.2 - .7 * k, s.BASE + Vector((.03, 0, .22)), 62, 0, .2, 1.6)
        s.brilha(s.fa[0], s.a1.pedra_em(), t - 1.40, .42)
        if t < 1.2:
            s.fa[1].poe(s.a1.pedra_em(), s.cam, .30 * max(0, math.sin(t * 19)) ** 4, .3)

    COLXY = (-.50, .22)
    CAI = (.55, 1.14, 1.34)
    COL0, COL1 = 1.40, 2.22
    BR = ((-.66, -.56, .5), (-.20, -.80, -.25))

    def solta(s, t, ti, piso, h=3.6, g=24.0, q=1.5):
        """Altura de queda com um quique; None antes de aparecer."""
        tq = math.sqrt(2 * h / g)
        d = t - ti
        if d < 0:
            return h - g / 2 * (d + tq) ** 2 if d > -tq else h
        return max(0, q * d - g / 2 * d * d)

    def joias(s, t):
        """Anel que já estava, mais um anel, dois brincos e o colar."""
        q = P.moeda(1, .9)
        p = s.A1F.copy()
        p.z = s.pousa(s.a1.V, q, s.RB, p.x, p.y)
        s.a1.poe(p, q, s.RB)
        ti = s.CAI[0]
        if t > ti - .55:
            d = t - ti
            q = P.moeda(d / .62, 2.2, 1.5, 1.2) if d > 0 else Quaternion((1, .3, 0), d * 9) @ P.moeda(0, 2.2, 1.5, 1.2)
            p = s.A2F + Vector((.10 * clamp(-d * 2), 0, 0))
            p.z = s.pousa(s.a2.V, q, s.RC_, p.x, p.y) + s.solta(t, ti, 0)
            s.a2.poe(p, q, s.RC_)
        for b, ti, (x, y, a) in zip(s.br, s.CAI[1:], s.BR):
            if t > ti - .55:
                d = t - ti
                q = Quaternion(Z, a) @ Quaternion((1, .2, 0), d * 8 if d < 0 else .30 * math.exp(-d * 9) * math.sin(d * 30))
                z = s.pousa(b.V, q, 1.35, x, y)
                b.poe((x, y, z + s.solta(t, ti, 0)), q, 1.35)
        d = (t - s.COL0) / (s.COL1 - s.COL0)
        cq = Vector((*s.COLXY, s.BASE.z + .016))
        if d > -.5:
            v = s.col.COMP * (clamp(d) ** 1.15)
            base = cq.copy()
            if d < 0:
                base.z += 4.2 * (1 - (1 + d / .5) ** 2)
            s.col.poe(v, base, t)

    def tomadaC(s, t):
        """Chuva de joias: anel, brincos e o colar que se enrola."""
        s.liga(s.pod)
        am = sum(.022 * math.exp(-(t - ti) * 10) * math.cos((t - ti) * 36) for ti in s.CAI if t > ti)
        s.pr.poe(s.BASE, Quaternion(), GB)
        s.joias(t)
        k = suave(t / 2.5)
        s.mira(15 - 27 * k, 37 + 5 * k, 10.3 - .7 * k, s.BASE + Vector((0, .02, .24 + am)), 62, 0, .2, 2.2)
        s.brilha(s.fa[0], s.a2.pedra_em(), t - s.CAI[0] - .45, .34)
        s.brilha(s.fa[1], s.a1.pedra_em(), t - 1.95, .42)

    # ------------------------------------------------------------ iniciais
    ORD = ((0, -1, 1), (1, 1, 1), (2, 1, 0), (3, -1, 0), (4, -1, -1), (5, 1, -1))

    def tomadaD(s, t):
        """Seis pratos viram no ar, batem no chão e mostram a inicial."""
        R = .78
        ps = [s.pr] + s.outros
        im = 0
        for k, lx, ly in s.ORD:
            ti = .16 + .115 * k
            d = t - ti
            tq = .46
            x, y = lx * .84, ly * 1.72 - .05
            if d < 0:
                u = clamp(1 + d / tq)
                z = 5.2 * (1 - u * u)
                q = Quaternion((1, 0, 0), math.pi * 1.0 * (1 - u) * 1.15) @ Quaternion(Z, .5 * lx * (1 - u))
            else:
                # bamboleio de prato caindo na mesa
                al = .19 * math.exp(-d * 5.2)
                ph = 9 * d + 14 * d * d + k
                q = Quaternion(Vector((math.cos(ph), math.sin(ph), 0)), al)
                z = s.pr.apoia(q, R) + max(0, 1.1 * d - 12 * d * d)
                im += .035 * math.exp(-d * 11) * math.cos(d * 40)
            p = ps[k]
            p.poe((x, y, PISO + max(z, s.pr.apoia(q, R))), q, R)
            # brilho varrendo as letras
            s.brilha(s.fa[k], Vector((x + (P.POS_L[0] + .10) * R, y + (P.POS_L[1] + .18) * R, PISO + .16)), t - .98 - .07 * k, .42)
        k = suave(t / 1.8)
        s.mira(-6 + 10 * k, 58 + 3 * k, 13.6 - .9 * k, (0, -.85, PISO + .1 + im), 62, -3 + 3 * k, .0, 3.5)

    # ------------------------------------------------------------ outro anel
    def tomadaE(s, t):
        """De volta à pia: o prato se encosta, e lá vem outro anel. Emenda no quadro 0."""
        s.liga(s.pia)
        fim = (TOTAL / FPS) - dict(CORTES)["E"]
        e = t - fim                                  # tempo até o quadro 0
        p0, q0 = s.pr.encosta(XP, P.PAREDE - .006, BETA, EP)
        ti = .26
        d = t - ti
        tb, te = -.86, -.30                          # bate no tampo; entra na cuba
        if d < 0:
            u = clamp(t / ti)
            p = p0 + Vector((0, -.25 * (1 - u), 3.2 * (1 - u * u)))
            q = Quaternion((1, 0, 0), -.35 * (1 - u)) @ q0 @ Quaternion(Z, 1.6 * (1 - u))
        else:
            w = .07 * math.exp(-d * 5) * math.sin(d * 24)
            h = e - tb
            z = 0
            if h > 0:                                # leva um susto quando o anel bate
                z = max(0, 1.5 * h - 9 * h * h)
                w += .06 * math.exp(-h * 3.0) * math.sin(h * 30)
            p, q = p0 + Vector((0, 0, z + abs(w) * .25)), Quaternion((0, 1, 0), w) @ q0
        s.pr.poe(p, q, EP)
        s.brilha(s.fa[0], p0 + q0 @ (Vector((P.POS_L[0] + .1, P.POS_L[1] + .2, .12)) * EP), t - .55, .42)
        # anel: cai do alto, quica no tampo e entra rodando
        pe, qe = s.rola(s.a1, te)
        g = 15.0
        if e >= te:
            s.a1.poe(*s.rola(s.a1, e), RA)
        else:
            d1 = te - tb
            pb = Vector((pe.x - 0.20, pe.y - .50, 0))
            ax = Vector((.9, -.3, .2)).normalized()
            q = Quaternion(ax, 9.5 * (e - te)) @ qe
            zb = s.a1.apoia(Quaternion(ax, 9.5 * (tb - te)) @ qe, RA)
            if e >= tb:
                h = e - tb
                v0 = (pe.z - zb + g / 2 * d1 * d1) / d1
                p = Vector((pb.x + (pe.x - pb.x) * h / d1, pb.y + (pe.y - pb.y) * h / d1, zb + v0 * h - g / 2 * h * h))
            else:
                h = tb - e
                p = Vector((pb.x - .9 * h, pb.y - .2 * h, zb + 7.0 * h + g / 2 * h * h * 0 + 2.0 * h * h))
            if p.z < 5:
                s.a1.poe(p, q, RA)
        k = suave(t / (fim - .05))
        s.mira(5 - 12 * k, 36 + 3 * k, 11.6 + 1.0 * k, (.06 + .07 * k, .15 - .10 * k, -.04 - .02 * k), 62, 0, .2, 3.2)
        if not s.a1.p[0].hide_render:
            s.fa[1].poe(s.a1.pedra_em(), s.cam, .26 * max(0, math.sin(e * 15 + .9)) ** 3, .3)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
