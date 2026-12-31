"""Tiara de cetim que cacheia o cabelo sem calor (com 2 xuxinhas e presilha) em 3D. Reusa ../kit-franja/cena.py e o tubo de ../garra-strass/garra.py.
Cada fio tem os mesmos pontos em todo penteado (juba, enrolado, cacho): trocar de penteado é misturar pontos."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

AQUI = Path(__file__).resolve().parent


def _mod(nome, p):
    e = importlib.util.spec_from_file_location(nome, p)
    m = importlib.util.module_from_spec(e)
    e.loader.exec_module(m)
    return m


F3 = _mod("franja3d", AQUI.parent / "kit-franja" / "cena.py")
GA = _mod("garra3d", AQUI.parent / "garra-strass" / "garra.py")
PR = _mod("presilha3d", AQUI / "presilha.py")
S, P, H, B, K = F3.S, F3.P, F3.H, F3.B, F3.K
clamp, suave, sai, mat, obj, vazio, nrm, sm, catmull, eixos = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, S.nrm, F3.sm, F3.catmull, F3.eixos

FPS = 30
TOTAL = 318
CORTES = [("A", 0.0), ("B", 3.1), ("C", 4.6), ("D", 6.3), ("E", 7.4), ("F", 8.8)]
FUNDO = (.085, .098, .330)
CAB, EIX = F3.CAB, F3.EIX
R = .165                                   # raio da tiara
NS, NL = 22, 70


def reamostra(pts, n, m=1500):
    c = catmull(np.array(pts, float)[:, None, :], m)[0]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, c[:, k]) for k in range(3)], 1), d[-1]


def na_cabeca():
    lado = [(1.27, -.32, 3.95), (1.38, -.34, 3.40), (1.46, -.36, 2.80), (1.50, -.36, 2.15), (1.50, -.35, 1.50), (1.48, -.34, .95)]
    arco = [(1.29 * math.sin(a), -.30, 3.55 + 1.47 * math.cos(a)) for a in np.radians(np.linspace(-66, 66, 9))]
    return reamostra([(-x, y, z) for x, y, z in lado[::-1]] + arco + lado, 700)


CENTRO, COMP = na_cabeca()
F3.RR, F3.COMP = R, COMP
N = F3.Faixa.N


def na_linha(s):
    s = np.asarray(s, float)
    x = np.linspace(0, COMP, len(CENTRO))
    p = np.stack([np.interp(s, x, CENTRO[:, k]) for k in range(3)], -1)
    e = np.maximum(0, s - COMP)[..., None]
    f = np.maximum(0, -s)[..., None]
    return p + e * np.array((-.05, .02, -1.0)) + f * np.array((.05, .02, -1.0))


CABECA = na_linha(np.linspace(0, COMP, N))
# em volta do pescoço, cruzada na frente, como o laço da foto
PESCOCO, _ = reamostra([(.66, -1.02, .42), (.40, -1.04, .85), (.06, -1.06, 1.24), (-.34, -.96, 1.58), (-.72, -.56, 1.92), (-.82, .06, 2.16), (-.52, .62, 2.32), (0, .84, 2.36),
                        (.52, .62, 2.32), (.82, .06, 2.16), (.72, -.52, 1.92), (.34, -.72, 1.56), (-.06, -.72, 1.22), (-.40, -.74, .85), (-.62, -.76, .42)], N)
# deitada no chão, igual à foto
_c = [(-.30 + .92 * math.cos(a), .80 + 1.02 * math.sin(a), R) for a in np.radians(np.linspace(-38, 222, 12))]
DEITADA, _ = reamostra([(-.42, -2.15, R), (-.30, -1.62, R), (.02, -1.02, R), (.22, -.50, R), *_c, (-.62, -.42, R + .05), (-.05, -.92, 3 * R + .02), (.42, -1.30, 2 * R), (.92, -1.72, R)], N)


def materiais():
    M = {}
    M["cabelo"] = S.mat_cabelo("cabelo", .86, .20)
    M["pele"] = mat("pele", (.76, .47, .34), .38, Subsurface_Weight=.3, Subsurface_Scale=.12)
    M["blusa"] = M["gola"] = M["pele"]
    M["couro"] = mat("couro", (.008, .005, .004), .9, Specular_IOR_Level=.05)
    M["cetim"] = mat("cetim", (.86, .31, .42), .26, Sheen_Weight=.35, Coat_Weight=.3, Coat_Roughness=.22)
    M["bloco"] = mat("bloco", (.80, .80, .83), .5)
    M["mascara"] = mat("mascara", (.88, .80, .66), .30, Sheen_Weight=.4, Coat_Weight=.2, Coat_Roughness=.25)
    M["cilio"] = mat("cilio", (.035, .02, .03), .5)
    M["clara"] = mat("clara", (.95, .52, .56), .08, Alpha=.55, Coat_Weight=1.0, Coat_Roughness=.03)
    M["mola"] = mat("mola", (.85, .72, .66), .2, Metallic=.9)
    return M


def xuxinha(M, sem):
    """Xuxinha de cetim bem franzida: pregas finas que nascem no elástico e abrem no babado."""
    g = np.random.default_rng(sem)
    nu, nv = 420, 44
    u, v = np.meshgrid(np.linspace(0, math.tau, nu, endpoint=False), np.linspace(0, math.tau, nv, endpoint=False), indexing="ij")
    q = g.uniform(0, 6.3, 6)
    fo = np.clip(np.cos(v) * .5 + .5, 0, 1)
    uu = u + .10 * np.sin(5 * u + q[0]) + .05 * np.sin(v + q[1])
    b = .50 * np.sin(9 * uu + q[2]) + .42 * np.abs(np.sin(8.5 * uu + q[3])) + .30 * np.sin(19 * uu + 1.2 * v + q[4])
    r_ = .53 * (1 + .24 * b * (.25 + .75 * fo) + .07 * np.sin(34 * uu + q[5]))
    R_ = 1.0 + r_ * np.cos(v)
    z = r_ * np.sin(v) * .85 + .20 * fo * np.sin(7 * uu + 1.2 * np.sin(4 * u + q[1]))
    V = np.stack([R_ * np.cos(u), R_ * np.sin(u), z], -1).reshape(-1, 3)
    F = [(i * nv + j, ((i + 1) % nu) * nv + j, ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv) for i in range(nu) for j in range(nv)]
    o = obj("xux", V.tolist(), F, M["cetim"], 180)
    me = o.data
    bpy.data.objects.remove(o)
    return me


class Cabelo:
    NC = 16                                 # cachos por lado (8 na frente pra trás, 2 camadas)

    def __init__(s, n, sem, m):
        g = np.random.default_rng(sem)
        T = s.T = 2 * n
        s.sg = np.repeat((1.0, -1.0), n)
        f = s.f = g.random(T)
        s.cam, s.v, s.v2, s.j = g.random(T), g.random(T), g.random(T), np.linspace(0, 1, NL)
        th, be = np.radians(58 - 168 * f), np.radians(34 - 100 * f + g.normal(0, 3, T))
        a = nrm(np.stack([.02 * s.sg + g.normal(0, .010, T), -np.sin(th), np.cos(th)], -1))
        b = nrm(np.stack([s.sg * np.cos(be), -np.sin(be), np.full(T, -.16) + g.normal(0, .05, T)], -1))
        s.a, s.b, s.w = a, b, np.arccos(np.clip((a * b).sum(1), -1, 1))
        s.fase = g.uniform(0, 6.3, 60)[(f * 40).astype(int)]
        s.couro = s.pelo_couro(np.ones(T))
        p1 = s.couro[:, -1]
        dp = nrm(p1 - s.couro[:, -2])
        z = np.zeros(T)
        x0, y0 = np.abs(p1[:, 0]), p1[:, 1]
        kx = lambda u: s.sg * (x0 * (1 - u) + (.80 + .42 * s.cam) * u)
        k = [p1, p1 + dp * .28] + [np.stack([kx(u), y0 * (1 - .30 * u) - .10 * u, z + zz], -1) for u, zz in ((.5, 2.72), (.9, 2.05), (1, 1.45))]
        k.append(np.stack([kx(1), y0 * .68 - .1, .82 + .26 * g.random(T)], -1))
        s.solto = catmull(np.stack(k), NL)
        # cacho de cada fio
        s.c = np.minimum((f * 8).astype(int), 7) + 8 * (s.cam > .5) + s.NC * (s.sg < 0)
        Q = 2 * s.NC
        s.guia = np.stack([s.solto[s.c == q].mean(0) for q in range(Q)])
        o = np.arange(Q)
        lado = np.where(o < s.NC, 1.0, -1.0)
        s.lado = lado
        s.gfase, s.ggiro, s.gcomp = g.uniform(0, 6.3, Q), g.uniform(3.3, 4.1, Q), g.uniform(.74, .92, Q)
        fora = (o % s.NC) >= 8
        s.gabre = np.stack([lado * np.where(fora, .34, -.02), np.where(fora, .04, -.06) + .16 * ((o % 8) / 7 - .5), 0 * lado], -1)
        # cabelo armado de quem acabou de acordar: mechas lisas espetadas, cada uma pra um lado
        s.q = np.clip(g.beta(1.25, 1.0, T), .02, 1)
        mec = (np.minimum((s.q * 8).astype(int), 7) * 9 + np.minimum((f * 9).astype(int), 8) + 72 * (s.sg < 0)).astype(int)
        s.jb = s.pelo_couro(s.q)
        n = s.d1.copy()
        n[:, 1] = np.clip(n[:, 1] * .55, -.20, .45)
        n[:, 2] -= np.clip(s.q - .70, 0, 1) * 2.2
        cn = np.bincount(mec, minlength=144)[:, None] + 1e-9
        med = lambda x: np.stack([np.bincount(mec, x[:, k], 144) for k in range(3)], -1) / cn
        s.jn = nrm(nrm(med(n)) + g.normal(0, .36, (144, 3)) * (1, .5, 1))[mec]
        s.jr = s.jb[:, -1] - med(s.jb[:, -1])[mec]
        s.jc = (g.normal(0, .62, (144, 3)) * (1, .45, .8) + (0, 0, -.42))[mec]
        s.jl = g.uniform(.72, 1.04, 144)[mec] * (1 - .42 * np.clip(s.jn[:, 2], 0, 1)) * g.uniform(.86, 1.05, T)
        s.jz, s.jp = g.random(T), g.uniform(0, 6.3, 144)[mec]
        s.js = g.normal(0, 1, (T, 3)) * np.where(g.random(T) < .10, .20, .035)[:, None]
        # hélice na tiara
        s.ini, s.fimr = COMP / 2 + 1.98, COMP - .50
        ss = np.linspace(s.ini, s.fimr, NL)
        s.hs, s.hc = ss, na_linha(ss)
        s.ht, s.hu, s.hv = eixos(s.hc)
        s.h, s.tg = s.helice()
        s.W = s.enrolado(1)
        r = np.repeat(g.uniform(.0062, .0100, T)[:, None], NS + NL, 1)
        r *= 1 - .7 * np.r_[np.zeros(NS), s.j ** 5]
        s.o = S.fios("agua_cabelo", np.concatenate([s.couro, s.solto], 1), r, m)

    def pelo_couro(s, q):
        t = np.linspace(0, 1, NS)[None] * q[:, None]
        w = s.w[:, None]
        d = (np.sin((1 - t) * w)[..., None] * s.a[:, None] + np.sin(t * w)[..., None] * s.b[:, None]) / np.sin(w)[..., None]
        off = .025 + .13 * s.cam[:, None] * sm(t * 3.2 + .15) + .012 * np.sin(6 * t + s.fase[:, None])
        s.d1 = d[:, -1]
        return CAB + d * (EIX + off[..., None])

    def juba(s, t, k=1.0):
        """Mechas espetadas que balançam; k = quanto está armada."""
        c, j = s.jb, s.j[None, :, None]
        L = (s.jl * k)[:, None, None]
        vai = (.06 * np.sin(t * 9 + s.jp))[:, None, None]
        p = s.jn[:, None] * j * L + (s.jc[:, None] + vai) * L * j ** 2 - s.jr[:, None] * .86 * sm(j * 1.05) + s.js[:, None] * j ** 1.3
        e = sm(s.j / .22)[None, :, None]            # sai do couro sem quina
        dp = nrm(c[:, -1] - c[:, -2])[:, None] * j * L * .5
        return np.concatenate([c, c[:, -1:] + p * e + dp * (1 - e)], 1)

    def helice(s, voltas=4.3):
        """Mecha larga como corda na tiara; o cetim aparece entre as voltas."""
        j = s.j[None]
        ab = sm((j - .20) / .20)                    # chega juntinha do lado da cabeça e só depois abre em fita
        a = math.tau * ((s.v[:, None] - .5) * .70 * (.12 + .88 * ab) - voltas * j) + 7.9
        r = R + .02 + (.015 + .125 * np.sin(math.pi * s.v) ** .7 * s.v2 ** .35)[:, None] * (1 - .25 * j)
        p = s.hc[None] + r[..., None] * (np.cos(a)[..., None] * s.hu[None] + np.sin(a)[..., None] * s.hv[None]) + ((s.v[:, None] - .5) * .40 * (1 - ab))[..., None] * s.ht[None]
        t = nrm(np.gradient(p, axis=1))
        for q in (p, t):
            q[s.sg < 0, :, 0] *= -1
        return p, t

    def enrolado(s, w):
        if w <= 0:
            return np.concatenate([s.couro, s.solto], 1)
        i, q = int(clamp(w) * (NL - 1)), s.h.copy()
        if i < NL - 1:
            fr = clamp(w) * (NL - 1) - i
            e = (np.arange(NL - i) / (NL - 1))[None, :, None] * 2.7
            p0, d0 = s.h[:, i:i + 1] * (1 - fr) + s.h[:, i + 1:i + 2] * fr, s.tg[:, i:i + 1] * (1 - fr) + s.tg[:, i + 1:i + 2] * fr
            c = 1 - np.exp(-e * 1.6)
            alvo = np.empty((s.T, 1, 3))                # a parte solta se junta de um lado só da tiara
            for l in (1, -1):
                o, eixo = s.sg == l, s.hc[i] * (l, 1, 1)
                v = p0[o].mean((0, 1)) - eixo
                alvo[o] = eixo + v / np.linalg.norm(v) * (R + .13)
            q[:, i:] = p0 + (alvo - p0) * .72 * (1 - np.exp(-e * 3.5)) + d0 * (1 - np.exp(-e * 2.2)) * .45 + np.array((0, -.05, -1.0)) * (e - .5 * c * .6) + (s.solto[:, i:] - s.solto[:, i:i + 1]) * np.array((.30, .30, 0))
        return s.junta(q, sm(w / .10))

    def junta(s, q, k=1.0, emenda=.22):
        L = s.solto * (1 - k) + q * k
        i = int(emenda * NL)
        u = (np.arange(i) / i)[None, :, None]
        a, d = s.couro[:, -1:], nrm(s.couro[:, -1:] - s.couro[:, -2:-1]) * .45
        b, f = L[:, i:i + 1], (L[:, i + 1:i + 2] - L[:, i:i + 1]) * i
        L[:, :i] = a * (2 * u ** 3 - 3 * u ** 2 + 1) + d * (u ** 3 - 2 * u ** 2 + u) + b * (3 * u ** 2 - 2 * u ** 3) + f * (u ** 3 - u ** 2)
        return np.concatenate([s.couro, L], 1)

    def cacheado(s, osc=0.0, lado=0.0, gira=0.0):
        """Cachos em fita larga. osc>0 estica igual mola, lado balança."""
        j = s.j
        G = np.empty((2 * s.NC, NL, 3))
        for q in range(2 * s.NC):
            u = np.clip(j * (s.gcomp[q] * (.90 + .24 * osc)), 0, 1.0) * (NL - 1)
            G[q] = np.stack([np.interp(u, np.arange(NL), s.guia[q][:, k]) for k in range(3)], -1)
            G[q] += s.gabre[q] * sm(j * 2.0)[:, None]
            G[q, :, 0] += lado * j ** 1.7
        ro = (.045 + .135 * sm(j / .42)) * sm(j / .16) * (1 - .18 * j) * (1 - .40 * osc)
        a = s.gfase[:, None] + gira + math.tau * s.ggiro[:, None] * (j ** .95)[None]
        a = a[s.c] * s.lado[s.c][:, None]
        # seção da mecha: elipse cheia, larga na vertical e fina pra fora, afinando na ponta
        w, m = math.tau * s.v[:, None], np.sqrt(s.v2)[:, None] * (1 - .55 * j[None] ** 2)
        rr = ro[None] + .050 * m * np.cos(w)
        p = G[s.c] + np.stack([np.cos(a) * rr, np.sin(a) * rr, .125 * m * np.sin(w) * sm(j * 4)[None]], -1)
        k = sm(j / .20)[None, :, None]
        return np.concatenate([s.couro, p * k + s.solto * (1 - k)], 1)

    def poe(s, q):
        S.poe_fios(s.o, q)
        s.o.hide_render = False


# ---------------------------------------------------------------- filme
class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        B.estudio()
        nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
        nt["Base Color"].default_value, nt["Roughness"].default_value = (*FUNDO, 1), .45
        s.fundo = nt["Base Color"]
        s.cam = B.camera()
        for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
            o.location.z += 2.2
        s.bgw = bpy.context.scene.world.node_tree.nodes["Background"].inputs
        s.cab = Cabelo(4200, 1, M["cabelo"])
        s.corpo = s.manequim(M)
        s.faixa = F3.Faixa(M)
        s.xux = []
        for i in range(2):
            v = vazio("xuxinha")
            v.rotation_mode = "QUATERNION"
            s.xux.append((v, K.poe_malha("xux", xuxinha(M, i), None, v)))
        s.pre = PR.Presilha(GA, vazio, M["clara"], M["mola"])
        s.tudo = [s.cab.o, *s.corpo, s.faixa.o, *[x[1] for x in s.xux], *s.pre.p]

    def manequim(s, M):
        cab, pes, blusa, gola = F3.Filme.busto(s, M)
        for o in (blusa, gola, pes):
            bpy.data.objects.remove(o)
        c_ = lambda r, z: (2 * r, 1.9 * r, .95 * r, z)
        pesc = H.loft("pescoco", [c_(.74, 1.70), c_(.75, 1.74), c_(.70, 1.80), c_(.58, 1.93), c_(.49, 2.10), c_(.455, 2.30), c_(.46, 2.6), c_(.50, 3.0)], M["pele"], None, liso=70)
        bl = [H.loft("bloco", [(1.02, .92, .05, z0), (1.05, .95, .06, z0 + .03), (1.05, .95, .06, z1 - .03), (1.02, .92, .05, z1)], M["bloco"], None, liso=40) for z0, z1 in ((0, .845), (.855, 1.70))]
        # touca escura por baixo dos fios, pra não aparecer pele na risca
        n, m, V = 72, 40, []
        for e in np.linspace(.001, math.radians(112), m):
            for q in np.linspace(0, math.tau, n, endpoint=False):
                d = Quaternion((1, 0, 0), math.radians(-52)) @ Vector((math.sin(e) * math.sin(q), -math.sin(e) * math.cos(q), math.cos(e)))
                V.append(tuple(CAB + np.array(d) * (EIX + .012)))
        F = [(q * n + w, q * n + (w + 1) % n, (q + 1) * n + (w + 1) % n, (q + 1) * n + w) for q in range(m - 1) for w in range(n)]
        touca = obj("couro", V, F, M["couro"], 180)
        # máscara de dormir com cílios bordados
        def rosto(x, z, off):
            y = math.sqrt(max(.02, 1 - (x / EIX[0]) ** 2 - ((z - CAB[2]) / EIX[2]) ** 2))
            b = max(0, -(z - CAB[2]) / EIX[2])
            return (x, -y * EIX[1] * .985 * (1 - .22 * b * b) - .26 * b ** 1.4 * .8 - off, z)
        zc, V, F, na, nr = 3.52, [], [], 96, 14
        for i in range(nr):
            r = (i / (nr - 1))
            for q in range(na):
                a = math.tau * q / na
                ca, sa = math.cos(a), math.sin(a)
                x = .80 * math.copysign(abs(ca) ** .72, ca)
                z = .34 * math.copysign(abs(sa) ** .8, sa) + (.13 * math.exp(-(x / .16) ** 2) if sa < 0 else -.03 * math.exp(-(x / .2) ** 2))
                V.append(rosto(x * r, zc + z * r, .035 + .075 * math.sqrt(max(0, 1 - r ** 4))))
        F = [(i * na + q, i * na + (q + 1) % na, (i + 1) * na + (q + 1) % na, (i + 1) * na + q) for i in range(nr - 1) for q in range(na)]
        ms = [obj("mascara", V, F, M["mascara"], 180)]
        borda = V[-na:] + V[-na:-na + 1]
        ms.append(K.tubo("vies", borda, .024, M["mascara"], None))
        for l in (-1, 1):
            arco = [(l * .37 + .19 * math.cos(a), zc - .01 - .11 * math.sin(a)) for a in np.linspace(.12, math.pi - .12, 16)]
            ms.append(K.tubo("olho", [rosto(x, z, .118) for x, z in arco], .015, M["cilio"], None))
            for a in np.linspace(.45, math.pi - .45, 5):
                x, z = l * .37 + .19 * math.cos(a), zc - .01 - .11 * math.sin(a)
                ms.append(K.tubo("cilio", [rosto(x, z, .118), rosto(x + .035 * math.cos(a), z - .075, .118)], .012, M["cilio"], None))
        s.mascara = ms
        return [cab, pesc, *bl, touca, *ms]

    # ------------------------------------------------ apoio
    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        s.luz(0)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, *l):
        for o in l:
            o.hide_render = False

    def luz(s, noite, manha=0.0):
        l = bpy.data.lights
        cor = lambda a, b, c: tuple(np.array(a) * (1 - noite) * (1 - manha) + np.array(b) * noite + np.array(c) * manha * (1 - noite))
        for n, e, c, no, cn, cm in (("chave", 640, (1, .97, .93), .14, (.35, .5, 1), (1, .84, .62)), ("lado", 420, (1, .96, .95), .45, (.30, .48, 1), (1, .90, .78)),
                                    ("contra", 900, (1, .95, .92), .55, (.35, .52, 1), (1, .82, .55)), ("topo", 330, (1, 1, 1), .20, (.4, .55, 1), (1, .92, .8)),
                                    ("frente", 260, (1, .98, .97), .16, (.4, .55, 1), (1, .92, .82)), ("halo", 330, (.72, .78, 1), .30, (.22, .32, 1), (1, .70, .55))):
            l[n].energy, l[n].color = e * (1 - noite * (1 - no)) * (1 + .15 * manha), cor(c, cn, cm)
        s.bgw[0].default_value = (*cor((.90, .92, 1), (.35, .5, 1), (1, .88, .75)), 1)
        s.bgw[1].default_value = .6 * (1 - .6 * noite)

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, foco=None, f=2.6):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = foco or dist - 1.1
        s.cam.data.dof.aperture_fstop = f

    def xuxa(s, i, p, eixo, esc, giro=0.0):
        v, o = s.xux[i]
        v.location, v.scale = p, (esc,) * 3
        v.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(eixo)) @ Quaternion((0, 0, 1), giro + i)
        o.hide_render = False

    def xuxas_ponta(s, k, cheia=1.0, quais=(0, 1)):
        """k 0..1: sobe pela perna até prender o cabelo."""
        for i in quais:
            l = s.cab.fimr + .02 + (1 - k) * 1.36
            q = na_linha(np.array([l - .02, l + .02]))
            if i:
                q[:, 0] *= -1
            s.xuxa(i, q.mean(0), q[1] - q[0], .225 * cheia, 3 * k)

    TOPO = Vector((0, -.30, 3.55 + 1.47 + .22))

    def presilha_topo(s, dz=0.0, abre=0.0):
        s.pre.poe(s.TOPO + Vector((0, -.02, dz)), Quaternion(), .46, abre)

    def no_pescoco(s):
        """Kit descansando no manequim: tiara cruzada com xuxinha no nó."""
        s.faixa.poe(PESCOCO)
        s.xuxa(0, (.0, -.90, 1.23), (.0, -.25, 1), .29)
        s.xuxa(1, (.52, -.90, .62), (-.42, .0, 1), .235)

    def camA(s, t):
        s.mira(-7 + 4.5 * t, 5.5, 13.2 - .22 * t, (.0, -.2, 3.18), 62, 0, None, 3.0)

    # ------------------------------------------------ cenas
    TP, TE, TN, TM = -.60, 1.18, 1.72, 2.24      # poff, tiara encaixa, noite, amanhece

    def armada(s, t):
        """Quanto a juba está armada: estoura em TP e continua piorando."""
        d = t - s.TP
        if d <= 0:
            return 0
        return B.mola(d * 1.15, 6, 1.5) * (1 + .13 * suave((t + .1) / 1.2)) + .035 * math.sin(t * 17) * math.exp(-max(0, t) * .8)

    def tomadaA(s, t):
        """Juba enorme; a tiara pula do pescoço pra cabeça, doma tudo, anoitece, amanhece e o cacho pula."""
        s.liga(*s.corpo)
        ti, te = .74, s.TE
        d = t - te
        s.camA(t)
        if t < s.TN:
            k = s.armada(t)
            J = s.cab.juba(t, k)
            if d > -.05:
                m = clamp((d + .05) / .50)
                mj = sm(np.clip(m * 1.7 - .7 * np.r_[np.zeros(NS), s.cab.j], 0, 1))[None, :, None]
                J = J * (1 - mj) + s.cab.W * mj
            s.cab.poe(J)
        if t < ti:                                    # treme antes de pular
            a = clamp((t - .35) / .35)
            s.no_pescoco()
            s.faixa.poe(PESCOCO + np.array((.018 * a * math.sin(t * 75), 0, .02 * a * math.sin(t * 61) - .07 * a)))
            return
        if t < te:
            s.presilha_topo(1.7, 34)               # já no lugar, escondida: senão o borrão risca
            for o in s.pre.p:
                o.hide_render = True
            u = clamp((t - ti) / (te - ti))
            u = u ** 1.25
            ctrl = (PESCOCO + CABECA) / 2 + np.array((0, 1.3, 1.6)) * np.sin(np.linspace(0, math.pi, N))[:, None]
            ctrl[:, 0] = CABECA[:, 0] * 1.5
            s.faixa.poe(PESCOCO * (1 - u) ** 2 + ctrl * 2 * u * (1 - u) + (CABECA + np.array((0, 0, .5 * (1 - u)))) * u * u)
            for i in range(2):
                a, b = Vector((0, -.9, 1.23) if i == 0 else (.52, -.9, .62)), Vector((1.48 if i == 0 else -1.48, -.35, .14))
                s.xuxa(i, a.lerp(b, u), (0, 0, 1), .26, 5 * u)
            return
        if t < s.TM:
            ab = .16 * math.exp(-d * 7) * math.cos(d * 26)
            C = CABECA + np.stack([np.sign(CABECA[:, 0]) * ab * np.clip((4 - CABECA[:, 2]) / 3, 0, 1), 0 * ab * CABECA[:, 0], np.full(N, .10 * math.exp(-d * 9) * abs(math.sin(d * 20)))], -1)
            s.faixa.poe(C)
            u = clamp((d - .16) / .20)
            e = max(0, d - .36)
            s.xuxas_ponta(u * u, 1 + .4 * math.exp(-e * 9) * math.cos(e * 30))
            u = clamp(d / .22)
            s.presilha_topo(1.7 * (1 - u * u), 34 * (1 - clamp((d - .20) / .07)))
        if t >= s.TN:
            n = suave((t - s.TN) / .14) * (1 - suave((t - s.TM + .04) / .16))
            s.luz(.80 * n, suave((t - s.TM) / .2) * (1 - suave((t - s.TM - .4) / .5)) * .7)
        if s.TN <= t < s.TM:
            s.cab.poe(s.cab.W)
        elif t >= s.TM:                               # a tiara sobe e solta os cachos de baixo pra cima
            e = t - s.TM
            up = 26 * e * e
            if up < 7:
                s.faixa.poe(CABECA + np.array((0, 0, up)))
                s.presilha_topo(up, 0)
                for i in range(2):
                    x = 1.53 * (-1 if i else 1)
                    s.xuxa(i, (x * (1 + 1.2 * e), -.35, 1.45 + 3 * e - 14 * e * e), (0, .3, 1), .225, 9 * e)
            s.cab.poe(s.soltando(up, e))

    def soltando(s, up, e):
        """Hélice vira cacho onde a tiara já saiu; depois balança como mola."""
        c = s.cab
        ponta = .95 + up
        m = np.clip((ponta - c.hc[:, 2] + .10) / .9, 0, 1)
        m = sm(np.r_[np.full(NS, 1.0), m])[None, :, None]
        f = max(0, e - .30)
        osc = 1.15 * math.exp(-f * 3.2) * math.cos(f * 14) * suave(e / .3)
        return c.W * (1 - m) + c.cacheado(osc, .09 * math.sin(f * 7) * math.exp(-f * 1.6)) * m

    def tomadaB(s, t):
        """De perto: a cascata de cachos quica."""
        s.liga(*s.corpo)
        s.luz(0, .35)
        d = t - .10
        osc = 1.0 * math.exp(-d * 2.6) * math.sin(d * 12.5) if d > 0 else 0
        s.cab.poe(s.cab.cacheado(osc, .16 * math.sin(d * 5.5 + .4) * math.exp(-max(0, d) * .7), .5 * osc))
        k = suave(t / 1.5)
        s.mira(44 - 26 * k, 7 - 3 * k, 8.9 - .5 * k, (.86 - .16 * k, -.3, 2.62 + .10 * k), 62, 0, 7.7 - .5 * k, 2.8)

    def tomadaC(s, t):
        """De perto: a mecha dá voltas na tiara e a xuxinha prende."""
        s.liga(*s.corpo)
        s.faixa.poe(CABECA)
        s.presilha_topo()
        w = clamp((t - .02) / .92)
        w = .6 * w + .4 * suave(w)
        s.cab.poe(s.cab.enrolado(w))
        tx = 1.20
        s.xuxas_ponta(0)
        for _, o in s.xux:
            o.hide_render = True
        if t > tx - .24:
            u, e = clamp((t - tx + .24) / .24), max(0, t - tx)
            s.xuxas_ponta(u * u, 1 + .45 * math.exp(-e * 8) * math.cos(e * 28))
        k = suave(t / 1.25)
        tr = .03 * math.exp(-max(0, t - tx) * 9) * math.sin((t - tx) * 80) if t > tx else 0
        s.mira(-16 + 30 * k, 9 - 5 * k, 7.9 - .5 * k, (1.10 + .16 * k, -.3, 3.10 - 1.12 * k + tr), 62, 0, 7.5 - .5 * k, 2.8)

    def tomadaD(s, t):
        """Amanhece: a tiara escorrega pra cima e a mecha fica em espiral, que pula."""
        s.liga(*s.corpo)
        s.luz(0, .8 * (1 - .4 * suave(t / 1.1)))
        e = t - .06
        up = 9.5 * max(0, e) ** 1.7
        s.xuxas_ponta(1 - clamp(t / .16) ** 2 * .95, 1 + .5 * clamp(t / .1)) if t < .15 else None
        if up < 6:
            s.faixa.poe(CABECA + np.array((0, 0, up)))
            s.presilha_topo(up)
        s.cab.poe(s.soltando(up, max(0, e)))
        k = suave(t / 1.1)
        s.mira(32 - 14 * k, 4, 9.0 - .3 * k, (.92, -.3, 2.62), 62, 0, 8.2 - .3 * k, 2.8)

    def tomadaE(s, t):
        """O kit cai no chão como na foto."""
        def cai(t0, h=3.0, q=.16):
            d = t - t0
            return h * (1 - clamp((d + .30) / .30) ** 2) if d < 0 else q * abs(math.sin(d * 13)) * math.exp(-d * 6)
        z = cai(.16)
        onda = np.sin(np.linspace(0, 9, N)) * .10 * math.exp(-max(0, t - .16) * 7) * abs(math.sin(max(0, t - .16) * 17))
        s.faixa.poe(DEITADA + np.stack([0 * onda, 0 * onda, z + onda + .0 * onda + abs(onda)], -1))
        for i, (x, y, t0) in enumerate(((1.13, .92, .36), (1.17, -.22, .50))):
            s.xuxa(i, (x, y, .20 + cai(t0)), (.10, .08, 1), .30, 2.4 * min(0, t - t0) + .25 * t)
        q = Quaternion((0, 0, 1), .22) @ Quaternion((1, 0, 0), math.radians(-80))
        s.pre.poe((-.30, .74, .24 + cai(.66)), q, .50, 0)
        k = suave(t / 1.4)
        s.mira(-13 + 17 * k, 58 - 4 * k, 11.8 - .9 * k, (.18, -.45, .10), 62, 3 - 3 * k, 11.6 - .9 * k, 3.2)

    def tomadaF(s, t):
        """Cachos lindos, kit no pescoço... e POF: a juba volta e emenda no quadro 0."""
        s.liga(*s.corpo)
        s.no_pescoco()
        ta = t - (TOTAL / FPS - dict(CORTES)["F"])       # tempo da cena A (negativo)
        b = math.exp(-t * 1.0)
        C = s.cab.cacheado(.35 * math.exp(-t * 3) * math.cos(t * 13), .13 * math.sin(t * 5.2) * b)
        k = s.armada(ta)
        if k > 0:
            m = suave((ta - s.TP) / .16)
            C = C * (1 - m) + s.cab.juba(ta, max(.2, k)) * m
        elif ta > s.TP - .22:                            # encolhe antes de estourar
            C = s.cab.cacheado(-.35 * suave((ta - s.TP + .22) / .2), .13 * math.sin(t * 5.2) * b)
        s.cab.poe(C)
        s.camA(ta)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
