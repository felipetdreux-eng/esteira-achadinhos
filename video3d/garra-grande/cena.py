"""Garra grande de acrílico pra coque em 3D. Reusa ../presilha-margarida/cena.py (cabeça de costas, ombros) e garrao.py (a peça, medida na foto).
`Juba`: o cabelo todo em três formas com os mesmos fios: solto, coque de rosquinha no lápis e coque mordido pela garra."""
import importlib.util
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import garrao as Z  # noqa: E402

_e = importlib.util.spec_from_file_location("margarida", AQUI.parent / "presilha-margarida" / "cena.py")
MG = importlib.util.module_from_spec(_e)
_e.loader.exec_module(MG)
GS, S, P, H, B, K = MG.GS, MG.S, MG.P, MG.H, MG.B, MG.K
clamp, suave, sai, mat, obj, vazio, nrm, sm, catmull = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, S.nrm, GS.sm, GS.catmull
CAB, EIX = S.CAB, S.EIXOS

FPS = 30
TOTAL = 321
CORTES = [("A", 0.0), ("B", 2.7), ("C", 4.7), ("D", 7.1), ("E", 8.5)]
FUNDO = (.038, .165, .125)
EG = .66                                    # tamanho da garra perto da cabeça
OG = Vector((0, -1.84, 3.72))               # dobradiça da garra presa
QG = Matrix(((0, -1, 0), (0, 0, -1), (1, 0, 0))).to_quaternion()      # comprida na vertical, pegador pra fora
PT = Vector((0, -.10, 5.27))                # em pé no alto da cabeça
QT = Quaternion((0, 0, 1), -.50) @ Quaternion((1, 0, 0), .10)
NC, NS = 14, 58


def materiais():
    M = Z.materiais(mat)
    M["cabelo"] = S.mat_cabelo("cabelo", .56, .20)
    M["pele"] = mat("pele", (.70, .42, .30), .42, Subsurface_Weight=.3, Subsurface_Scale=.12)
    M["pele2"] = mat("pele_o", (.70, .42, .30), .42, Subsurface_Weight=.3, Subsurface_Scale=.12)
    M["blusa"] = P.bump(mat("blusa", (.80, .76, .68), .85, Sheen_Weight=.5), 40, .35, .02)
    M["ouro"] = mat("ouro", (.90, .58, .20), .18, Metallic=.9)
    M["lapis"] = mat("lapis", (.72, .035, .045), .28, Coat_Weight=.8, Coat_Roughness=.06)
    M["pau"] = mat("pau", (.80, .52, .28), .6)
    M["grafite"] = mat("grafite", (.03, .03, .035), .35)
    M["borracha"] = mat("borracha", (.86, .38, .42), .7)
    M["lata"] = mat("lata", (.75, .72, .66), .25, Metallic=.9)
    return M


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value, nt["Roughness"].default_value = (*FUNDO, 1), .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .96, .92, 1), .55
    l = bpy.data.lights
    l["halo"].color = (.75, 1, .88)
    l["contra"].color, l["lado"].color = (1, .92, .80), (1, .96, .92)


# ---------------------------------------------------------------- cabelo
class Juba:
    G_ = nrm(np.array((0, -.985, .09)))
    CQ = CAB + G_ * EIX * 1.0
    EX = np.array((1.0, 0, 0))
    EZ = np.cross(G_, EX) * -1

    def __init__(s, m):
        g = np.random.default_rng(5)
        Q, _, _ = S.penteia(17000, 40, 1)
        s.n = n = len(Q)
        k = NC + NS
        s.L = catmull(Q.transpose(1, 0, 2), k)
        s.d = nrm((Q[:, 0] - CAB) / EIX)
        lat = s.d - (s.d @ s.G_)[:, None] * s.G_
        s.ang = np.arctan2(lat @ s.EZ, lat @ s.EX)
        s.ca, s.sa = np.cos(s.ang), np.sin(s.ang)
        s.v, s.v2, s.v3 = g.random((3, n))
        s.b = s.v2 * 2 - 1
        s.fino = .35 + .65 * sm((s.d[:, 2] + .25) / .45)
        s.atraso = g.uniform(0, .05, n)[:, None]
        s.j, s.js = np.linspace(0, 1, k)[None], np.linspace(0, 1, NS)[None]
        s.mec = np.sin(s.ang * 21)
        # rebeldes em tufinhos
        nt_ = 26
        s.reb = g.random(n) < .022
        gr = g.integers(0, nt_, n)
        s.r0 = np.linspace(.25, .80, nt_)[gr] + g.normal(0, .008, n)
        aa = g.uniform(0, math.tau, nt_)[gr] + g.normal(0, .07, n)
        s.rd = nrm(np.stack([np.cos(aa), -.45 + .0 * aa, .25 + np.sin(aa)], -1) + g.normal(0, .05, (n, 3)))
        s.rl = g.uniform(.30, .75, nt_)[gr] * g.uniform(.75, 1.08, n)
        s.ruido = np.cumsum(g.normal(0, .0018, (n, NS, 3)), 1)
        r = np.repeat(g.uniform(.0050, .0086, n)[:, None], k, 1) * (1 - .75 * s.j ** 5)
        r[s.reb, NC:] *= .7 * (1 - .8 * s.js ** 2)
        s.cima = (s.sa + .35 * g.normal(0, 1, n)) > -.28             # vai pro gomo de cima ou de baixo
        s.o = S.fios("agua_juba", s.L, r, m)
        s.CG, s.CK = s.garra(), {}

    def couro(s, alvo, off0, off1):
        w = np.maximum(np.arccos(np.clip((s.d * alvo).sum(1), -1, 1)), 1e-3)[:, None]
        t = np.linspace(0, 1, NC)[None]
        p = (np.sin((1 - t) * w)[..., None] * s.d[:, None] + np.sin(t * w)[..., None] * alvo[:, None]) / np.sin(w)[..., None]
        off = off0[:, None] * sm(t * 4) * (1 - t) + off1[:, None] * t
        return CAB + p * (EIX + .012 + off[..., None])

    def emenda(s, c, p, i=9):
        """Couro e coque sem quina (Hermite)."""
        u = (np.arange(i) / i)[None, :, None]
        a, d = c[:, -1:], (c[:, -1:] - c[:, -2:-1]) * 3.0
        b, f = p[:, i:i + 1], (p[:, i + 1:i + 2] - p[:, i:i + 1]) * i
        p[:, :i] = a * (2 * u ** 3 - 3 * u ** 2 + 1) + d * (u ** 3 - 2 * u ** 2 + u) + b * (3 * u ** 2 - 2 * u ** 3) + f * (u ** 3 - u ** 2)
        return np.concatenate([c, p], 1)

    def tufos(s, q, f, t=0.0, so=True):
        """Fios rebeldes saindo do coque."""
        I = np.where(s.reb & so)[0]
        i0 = NC + np.clip((s.r0[I] * (NS - 1)).astype(int), 0, NS - 2)
        b0 = q[I, i0][:, None]
        u = np.clip((np.arange(q.shape[1])[None] - i0[:, None]) / (q.shape[1] - 1 - i0[:, None]), 0, 1)[..., None]
        L = s.rl[I][:, None, None]
        alvo = b0 + s.rd[I][:, None] * L * u + np.array((0, 0, -.75)) * L * u ** 2
        alvo[..., 0] += .03 * np.sin(t * 9 + s.r0[I] * 40)[:, None] * u[..., 0]
        q[I] = q[I] * (1 - f) + alvo * f
        return q

    def rosca(s, cai=0.0, t=0.0):
        """Coque de rosquinha: cada fio entra por onde chega e gira até o meio. cai: 0 firme, 1 desabando."""
        al = nrm(s.G_ + .36 * (s.ca[:, None] * s.EX + s.sa[:, None] * s.EZ))
        c = s.couro(al, (.02 + .07 * s.v + .012 * s.mec) * s.fino, .03 + .05 * s.v)
        j = s.js
        be = math.radians(84) * j ** .8
        fi = s.ang[:, None] + 3.9 * j ** 1.1
        gomo = 1 + .075 * np.sin(5 * s.ang)[:, None] * np.sin(math.pi * np.clip(j * 1.1, 0, 1)) + .02 * s.mec[:, None]
        cam_ = (.60 + .40 * np.sqrt(s.v))[:, None] * gomo
        ro = (.60 * np.cos(be) + .02) * cam_ * (1 + .16 * cai)
        h = .08 + (.54 * np.sin(be)) * cam_ * (1 - .05 * cai)
        p = s.CQ + (ro * np.cos(fi))[..., None] * s.EX + (ro * np.sin(fi))[..., None] * s.EZ + h[..., None] * s.G_ + s.ruido
        k = np.clip(h / .6, 0, 1)
        p[..., 2] -= cai * .46 * k
        p[..., 0] -= cai * .12 * k
        return s.tufos(s.emenda(c, p), .55 + .45 * cai, t)

    def garra(s):
        """Mordido: entra pelo lado da cabeça, passa dentro da garra e vira um gomo em cima e outro embaixo."""
        rr = np.sqrt(.06 + .94 * s.v)
        lado = np.sign(s.ca) * np.abs(s.ca) ** .7
        zs = OG.z + .44 * np.clip(s.sa, -1, 1) * (.7 + .3 * s.v2)
        xs = .15 * lado
        dy = -np.sqrt(np.clip(1 - (xs / EIX[0]) ** 2 - ((zs - CAB[2]) / EIX[2]) ** 2, .02, 1))
        c = s.couro(nrm(np.stack([xs / EIX[0], dy, (zs - CAB[2]) / EIX[2]], -1)), (.02 + .07 * s.v + .012 * s.mec) * s.fino, .01 + .03 * s.v)
        p0, a = c[:, -1], lado * rr
        sg = np.where(s.cima, 1.0, -1.0)
        zi = np.clip(zs + .10 * sg, OG.z - .44, OG.z + .44)
        k = [p0, np.stack([a * .165, -1.47 - .15 * s.b, zi], -1), np.stack([a * .170, -1.50 - .15 * s.b, OG.z + sg * .56], -1)]
        # cada gomo é uma bola: o fio corre pelo meridiano, sai da garra, dá a volta e some por trás
        cy, cz = np.where(s.cima, -1.27, -1.33), OG.z + np.where(s.cima, .84, -.77)
        R = np.where(s.cima, .37, .29) * (.55 + .45 * np.sqrt(s.v3)) * (1 + .045 * np.sin(a * 13 + 1.5 * s.sa))
        la = a * 1.22                                               # longitude
        W_ = np.where(s.cima, .50, .40)
        for th in (-.85, -.25, .40, 1.05, 1.70, 2.35, 3.0, 3.6, 4.2):
            e = (th + .85) / 5.05
            ab = .36 + .64 * math.sin(math.pi * min(1, .10 + e * .90)) ** .9
            x = np.sin(la) * W_ * ab
            q = R * (1 - .22 * e) * np.cos(la * .86) ** .75
            tor = .10 * (e - .3) * np.sin(math.pi * e)              # torcidinha
            k.append(np.stack([x + tor, cy - q * math.cos(th), cz + sg * (q * math.sin(th) * 1.08 - .05 * np.abs(la) * (1 - e))], -1))
        q = catmull(np.stack(k), NS + 1)[:, 1:] + s.ruido * .8
        q = np.concatenate([c, q], 1)
        return s.tufos(q, .8, so=s.cima & (s.r0 > .48) & (s.rd[:, 2] > .35))

    def mistura(s, A, B_, u, arco=.35, cauda=.40):
        v = np.clip(u * (1 + cauda + .10) - cauda * s.j - s.atraso, 0, 1)
        v = v * v * (3 - 2 * v)
        q = A * (1 - v[..., None]) + B_ * v[..., None]
        q[..., 1] -= np.sin(math.pi * v) * arco * (.15 + s.j)
        n = len(q)
        q[:, :NC] = S.fora(q[:, :NC].reshape(-1, 3), np.full(n * NC, .03), CAB, EIX).reshape(n, NC, 3)
        return q

    def balanca(s, q, w, pulo=0.0):
        """Os gomos molejam, o meio fica preso."""
        k = np.clip((np.abs(q[..., 2] - OG.z) - .50) / .6, 0, 1) * (s.j > .3) * np.clip((-.9 - q[..., 1]) / .2, 0, 1)
        q[..., 0] += w * k
        q[..., 2] += pulo * k
        return q

    def poe(s, q):
        S.poe_fios(s.o, q)
        s.o.hide_render = False


class Lapis:
    """Lápis sextavado deitado em x, meio na origem; em duas metades que se separam."""

    def __init__(s, M):
        h = lambda x, r, n=6: [(x, r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n)) for i in range(n)]

        def tira(l, m, liso=0):
            n = len(l[0])
            V = [p for a in l for p in a]
            F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(l) - 1) for j in range(n)]
            F += [tuple(reversed(range(n))), tuple(range((len(l) - 1) * n, len(l) * n))]
            return obj("lapis", V, F, m, liso)
        r = .066
        rnd = np.random.default_rng(3)
        quebra = [(0 + .07 * (rnd.random() - .5) * 2, y, z) for _, y, z in h(0, r)]
        s.m = [vazio("lap0"), vazio("lap1")]
        a = [tira([quebra, h(.86, r)], M["lapis"]), tira([h(.86, r), h(1.09, .018)], M["pau"]), tira([h(1.085, .019), h(1.15, .003)], M["grafite"])]
        b = [tira([h(-.82, r), quebra], M["lapis"]), tira([h(-.96, .070, 20), h(-.82, .070, 20)], M["lata"], 40), tira([h(-1.10, .045, 20), h(-1.085, .060, 20), h(-.96, .062, 20)], M["borracha"], 40)]
        for v, l in zip(s.m, (a, b)):
            v.rotation_mode = "QUATERNION"
            for o in l:
                o.parent = v
        s.p = a + b

    def poe(s, loc, q, loc2=None, q2=None):
        s.m[0].location, s.m[0].rotation_quaternion = loc, q
        s.m[1].location, s.m[1].rotation_quaternion = loc2 or loc, q2 or q
        for o in s.p:
            o.hide_render = False


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.luzes = [(o, o.location.copy(), o.rotation_euler.to_quaternion()) for o in bpy.data.objects if o.type == "LIGHT"]
        s.en = {o.name: o.data.energy for o, _, _ in s.luzes}
        s.fundo = bpy.data.objects["fundo"]
        s.cam = B.camera()
        s.jb = Juba(M["cabelo"])
        s.corpo = MG.Filme.costas(s, M) + s.orelhas(M) + s.touca()
        s.g = {c: Z.Garrao(M, c) for c in ("caramelo", "preto", "vinho")}
        s.lap = Lapis(M)
        s.prepara_mecha(M)
        s.tudo = [s.jb.o, *s.corpo, *s.lap.p, s.mec]

    liga, luz, mira = GS.Filme.liga, GS.Filme.luz, GS.Filme.mira

    def touca(s):
        """Casquinha fosca da cor do cabelo no couro: sem ela o alto da cabeça brilha e parece careca."""
        C_ = np.array(S.COROA)
        t1 = nrm(np.cross(C_, (1, 0, 0)))
        t2 = np.cross(C_, t1)
        th, ph = np.linspace(.001, math.radians(88), 40), np.linspace(0, math.tau, 80, endpoint=False)
        d = np.cos(th)[:, None, None] * C_ + np.sin(th)[:, None, None] * (np.cos(ph)[None, :, None] * t1 + np.sin(ph)[None, :, None] * t2)
        V = CAB + d * EIX * np.interp(th, [0, math.radians(75), math.radians(88)], [1.012, 1.012, .97])[:, None, None]
        F = [(i * 80 + j, i * 80 + (j + 1) % 80, (i + 1) * 80 + (j + 1) % 80, (i + 1) * 80 + j) for i in range(39) for j in range(80)]
        return [obj("touca", V.reshape(-1, 3).tolist(), F, mat("touca", (.045, .018, .008), 1.0, Specular_IOR_Level=0.0), 180)]

    def orelhas(s, M):
        r = []
        for l in (-1, 1):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20)
            o = bpy.context.object
            o.name = "orelha"
            o.scale, o.location, o.rotation_euler = (.055, .15, .235), (l * .975, .10, 3.26), (.15, l * .16, -l * .45)
            o.data.materials.append(M["pele2"])
            o.data.shade_smooth()
            a = np.linspace(0, math.tau, 40)
            r += [o, K.tubo("argola", [(l * 1.0, .07 + .155 * math.sin(x), 2.90 + .155 * math.cos(x)) for x in a], .020, M["ouro"], None)]
        return r

    def prepara_mecha(s, M):
        g = np.random.default_rng(11)
        n, k = 12000, 90
        a, rr = g.uniform(0, math.tau, n), np.sqrt(g.random(n))
        s.ma, s.mb = rr * np.cos(a), rr * np.sin(a)
        s.mx = np.linspace(-4.4, 4.4, k)[None] + g.uniform(-.04, .04, (n, 1))
        s.mf = g.uniform(0, 6.3, 24)[np.clip(((a / math.tau) * 24).astype(int), 0, 23)][:, None]
        r = np.repeat(g.uniform(.0052, .0092, n)[:, None], k, 1)
        s.mec = S.fios("agua_mecha", s.mecha(0, 0, 0), r, M["cabelo"])

    def mecha(s, ap, osc, giro, zc=0.0):
        """Cabelão deitado em x; ap 0..1 aperto no meio."""
        x = s.mx
        w = np.exp(-(np.abs(x) / 1.12) ** 5)
        ry, rz = .56 * (1 - ap * w) + .325 * ap * w, .50 * (1 - ap * w) + .305 * ap * w
        bojo = 1 + .20 * ap * np.exp(-((np.abs(x) - 1.70) / .42) ** 2)
        tw = .55 * x + .10 * np.sin(x * 2)
        a = s.ma[:, None] * np.cos(tw) - s.mb[:, None] * np.sin(tw)
        b = s.ma[:, None] * np.sin(tw) + s.mb[:, None] * np.cos(tw)
        y = a * ry * bojo + .022 * np.sin(x * 4 + s.mf) * (1 - w * ap)
        z = b * rz * bojo + .022 * np.cos(x * 3.4 + s.mf) * (1 - w * ap) - .535
        z = z + osc * np.cos(np.clip(x * .42, -math.pi, math.pi)) - .055 * np.maximum(0, np.abs(x) - .9) ** 2 * (1 - .3 * ap)
        c, q = math.cos(giro), math.sin(giro)
        return np.stack([x * c - y * q, x * q + y * c, z + zc], -1)

    def pose(s, f):
        bpy.context.scene.cycles.transparent_max_bounces = 24
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        for g in s.g.values():
            g.some()
        s.fundo.location.z = 0 if nome in "CD" else -3.2
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def cabeca(s):
        s.liga(*s.corpo)

    def presa(s, g, d, esc=EG):
        """Garra mordendo o coque, com amassada depois da batida."""
        ab = 7 * math.exp(-d * 10) * abs(math.sin(d * 24)) if d >= 0 else 0
        am = 1 + .10 * math.exp(-d * 8) * math.cos(d * 26) if d >= 0 else 1
        g.poe(OG, QG, (esc * am, esc / math.sqrt(am), esc / math.sqrt(am)), ab)

    # ------------------------------------------------ lápis escorrega, coque desaba, garra morde
    TS, TP, TB = .46, 1.38, 2.02                                    # lápis solta, garra pula, garra morde

    def emcima(s, g, t):
        """Em pé na cabeça, respirando e batendo o pé."""
        g.poe(PT + Vector((0, 0, .02 * math.sin(t * 6))), QT @ Quaternion((0, 1, 0), .05 * math.sin(t * 7)), EG, 15 + 6 * math.sin(t * 9))

    def camA(s, t, tr=0.0):
        k = suave(t / 2.7)
        z = suave((t - 1.25) / 1.4)                       # só aproxima depois que o cabelo solto sai do caminho
        s.mira(-16 + 34 * k, 6, 11.2 - 2.5 * z, (0, -.65, 4.16 - .30 * z + tr), 2.6, foco=9.9 - 2.4 * z, f=3.4, contra=.2, topo=.3)

    def tomadaA(s, t):
        s.cabeca()
        c = s.jb
        d = t - s.TS
        cai = .28 + .34 * clamp(t / s.TS) ** 2 + .02 * math.sin(t * 40)
        if d < 0:
            q = c.rosca(cai, t)
        else:
            cai = .62 + .9 * d
            q = c.mistura(c.rosca(min(cai, 1.1), t), c.L.copy(), clamp(d / .78) ** .85, .34, .50)
            e = max(0, d - .5)
            q[..., 0] += .13 * c.j ** 2 * math.sin(e * 9) * math.exp(-e * 2.5)
            if t > s.TB - .62:
                q = c.mistura(q, c.CG, clamp((t - s.TB + .62) / .56), .05, .30)
                if t > s.TB:
                    b = t - s.TB
                    q = c.balanca(q.copy(), .05 * math.exp(-b * 4) * math.sin(b * 20), .09 * math.exp(-b * 5) * math.sin(b * 24))
        c.poe(q)
        # lápis atravessado no coque
        ql = Quaternion((0, 1, 0), -.62 - .10 * clamp(t / s.TS)) @ Quaternion((0, 0, 1), .16)
        eixo = ql @ Vector((-1, 0, 0))
        p = Vector((.05, -1.40, 3.62)) + eixo * .30 * clamp(t / s.TS) ** 2
        if d > 0:
            p = p + eixo * .9 * d + Vector((-.5 * d, -2.9 * d, 1.5 * d - 7.5 * d * d))
            ql = Quaternion(Vector((.3, -1, .25)).normalized(), 7.5 * d) @ ql
        if p.z > -.5:
            s.lap.poe(p, ql)
        # garra
        g = s.g["caramelo"]
        if t < s.TP:
            z = .22 * math.sin(math.pi * clamp(d / .30)) if d > 0 else 0                # pulo de susto
            agacha = suave((t - s.TP + .20) / .20)
            g.poe(PT + Vector((0, 0, .02 * math.sin(t * 6) + z - .05 * agacha)), QT @ Quaternion((0, 1, 0), .05 * math.sin(t * 7)) @ Quaternion((1, 0, 0), .16 * suave(d / .3)), EG, 15 + 6 * math.sin(t * 9) + 12 * agacha)
        elif t < s.TB:
            u = clamp((t - s.TP) / (s.TB - .09 - s.TP))
            v = u * u * (3 - 2 * u)
            p0 = PT - Vector((0, 0, .05))
            c1, c2 = p0 + Vector((0, -.5, 1.0)), OG + Vector((.0, -2.0, .55))
            p = p0 * (1 - v) ** 3 + c1 * 3 * v * (1 - v) ** 2 + c2 * 3 * v * v * (1 - v) + OG * v ** 3
            g.poe(p, (QT @ Quaternion((1, 0, 0), .16)).slerp(QG, suave(u * 1.1)), EG, 33 * (1 - clamp((t - s.TB + .10) / .10) ** 2))
        else:
            s.presa(g, t - s.TB)
        b = t - s.TB
        s.camA(t, .05 * math.exp(-b * 9) * math.sin(b * 85) if b > 0 else 0)

    # ------------------------------------------------ de lado, igual à foto
    def tomadaB(s, t):
        s.cabeca()
        w = .17 * math.sin(t * 9.5) * math.exp(-t * .55)
        s.jb.poe(s.jb.balanca(s.jb.CG.copy(), w, .06 * math.sin(t * 19) * math.exp(-t * .8)))
        s.g["caramelo"].poe(OG, QG, EG, 0)
        k = suave(t / 2.0)
        s.mira(72 - 48 * k, 10 - 3 * k, 6.9 - .8 * k, (.0, -1.46 + .10 * k, 3.66), 2.4, foco=6.1 - .9 * k, f=3.4, contra=.2, topo=.3)

    # ------------------------------------------------ dentes se cruzam
    def tomadaC(s, t):
        """Por baixo do cabelão: abriu, os dentes cruzam (1,02), puxão (1,60)."""
        s.liga(s.mec)
        z0 = 3.2
        t1, t2, t3 = .16, 1.02, 1.62
        ab = min(36, 34 * B.mola((t - t1) * 1.6, 6, 1.6)) if t > t1 else 0
        alt = 1.42 - .16 * suave(t / .6)
        if t > .58:
            u = clamp((t - .58) / (t2 - .58))
            alt = 1.26 * (1 - u ** 1.8)
            if u > .74:
                ab = 34 * (1 - ((u - .74) / .26) ** 1.5)
        d = t - t2
        osc = am = 0
        if d >= 0:
            ab = 5 * math.exp(-d * 11) * abs(math.sin(d * 25))
            osc = -.15 * math.exp(-d * 5) * math.sin(d * 17)
            am = .08 * math.exp(-d * 8) * math.cos(d * 26)
            ap = 1
            e = t - t3
            if e > 0:
                osc += .30 * math.exp(-e * 3.2) * math.sin(e * 15)
        else:
            ap = clamp((t - t2 + .09) / .09)
        g = math.radians(-50 + 70 * suave(t / 2.4))
        S.poe_fios(s.mec, s.mecha(ap, osc, g, z0))
        a = 1 + am
        s.g["caramelo"].poe((0, 0, z0 + alt + osc), Quaternion((0, 0, 1), g), (1 / math.sqrt(a), 1 / math.sqrt(a), a), ab)
        k = suave(t / 2.4)
        tr = .05 * math.exp(-d * 9) * math.sin(d * 85) if d > 0 else 0
        s.mira(0, -9 + 15 * k, 9.0 - .9 * k, (0, 0, z0 + .30 - .55 * k + tr), 2.2, foco=8.3 - .9 * k, f=2.8)

    # ------------------------------------------------ três cores
    def tomadaD(s, t):
        """Caem em pé, uma por sílaba, e batem os dentes juntas."""
        for c, tb, x, y, a in (("caramelo", .20, 0, -1.25, .28), ("preto", .46, -.76, .95, .85), ("vinho", .72, .78, 1.05, -1.0)):
            d = t - tb
            e = .92
            z = 1.0 * e
            ab = 4
            am = 1
            if d < 0:
                z += 32 * d * d + .0
                ab = 16
            else:
                z += .20 * abs(math.sin(d * 11)) * math.exp(-d * 6)
                am = 1 - .12 * math.exp(-d * 9) * math.cos(d * 27)
                ab = 10 * math.exp(-d * 9) * abs(math.sin(d * 22))
            h = (t - 1.02) / .30
            if 0 < h < 1:
                z += .34 * math.sin(math.pi * h)
                ab += 24 * math.sin(math.pi * h)
            s.g[c].poe((x, y, z * (am if d > 0 else 1)), Quaternion((0, 0, 1), a + .25 * t), (e / math.sqrt(am), e / math.sqrt(am), e * am), ab)
        k = suave(t / 1.4)
        s.mira(-10 + 16 * k, 27 - 3 * k, 11.9 - .6 * k, (.03, 0, 1.02), 0, foco=11.1 - .8 * k, f=3.6)

    # ------------------------------------------------ fim
    def tomadaE(s, t):
        """Coque na preta; o lápis volta, bate na garra e quebra; a caramelo pousa na cabeça."""
        T = TOTAL / FPS - dict(CORTES)["E"]
        s.cabeca()
        t1 = .60
        d = t - t1
        w = .05 * math.sin(t * 5) + (.10 * math.exp(-d * 3) * math.sin(d * 14) if d > 0 else 0)
        s.jb.poe(s.jb.balanca(s.jb.CG.copy(), w))
        am = 1 + (.09 * math.exp(-d * 8) * math.cos(d * 26) if d > 0 else 0)
        s.g["preto"].poe(OG, QG, (EG * am, EG / math.sqrt(am), EG / math.sqrt(am)), 0)
        alvo = Vector((1.16, -2.46, 3.98))                           # meio do lápis na batida; ponta na garra
        dr = (Vector((.10, -2.02, 3.74)) - alvo).normalized()
        q0 = Vector((1, 0, 0)).rotation_difference(dr)
        if d < 0:
            s.lap.poe(alvo - dr * 7.5 * -d, q0)
        elif d < 1.3:
            g_ = 6.5
            p1 = alvo + Vector((-1.5 * d, -1.2 * d, 2.3 * d - g_ * d * d))
            p2 = alvo + Vector((1.5 * d, -1.5 * d, 1.5 * d - g_ * d * d))
            s.lap.poe(p1, Quaternion(Vector((.2, -1, .1)).normalized(), -11 * d) @ q0, p2, Quaternion(Vector((.3, -1, 0)).normalized(), 9 * d) @ q0)
        g = s.g["caramelo"]
        tp = 1.22
        if t < tp:
            u = tp - t
            g.poe(PT + Vector((.0, -.5 * u, 2.6 * u + 7 * u * u)), QT @ Quaternion((0, 0, 1), 3.0 * u), EG, 30)
        else:
            e = t - tp
            k = math.exp(-e * 6)
            g.poe(PT + Vector((0, 0, .02 * math.sin((t - T) * 6) + .16 * abs(math.sin(e * 12)) * k)), QT @ Quaternion((0, 1, 0), .05 * math.sin((t - T) * 7)), EG, 15 + 6 * math.sin((t - T) * 9) + 10 * k * abs(math.cos(e * 12)))
        r = suave(t / T)
        s.mira(24 - 40 * r, 6, 9.0 + 2.2 * r, (0, -.65, 3.86 + .30 * r), 2.6, foco=7.6 + 2.3 * r, f=3.4, contra=.2, topo=.3)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
