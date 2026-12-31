"""Kit de cachos sem calor (rolinhos autoadesivos + faixa de cetim) em 3D. Reusa ../prateleira/cena.py e o material de cabelo de ../escova-couro.
Todo fio tem os mesmos índices em qualquer penteado (liso, enrolado, cacho), então trocar de penteado é só misturar pontos."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("esc3d", Path(__file__).resolve().parents[1] / "escova-couro" / "cena.py")
S = importlib.util.module_from_spec(_e)
_e.loader.exec_module(S)
P, H, B, K = S.P, S.H, S.B, S.K
clamp, suave, sai, mat, obj, vazio, nrm = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, S.nrm

FPS = 30
TOTAL = 324
CORTES = [("A", 0.0), ("B", 1.6), ("G", 3.1), ("C", 4.4), ("D", 7.8), ("E", 9.2)]
CAB, EIX = np.array((0, 0, 3.55)), np.array((1.0, 1.10, 1.18))
RR = .125                                  # raio da faixa de cetim
NS, NL = 24, 72                            # pontos no couro e soltos
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def mat_fumo():
    m = bpy.data.materials.new("fumo")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = lambda t: nt.nodes.new("ShaderNode" + t)
    at, sp, out, tr, em, mx = N("Attribute"), N("SeparateColor"), N("OutputMaterial"), N("BsdfTransparent"), N("Emission"), N("MixShader")
    at.attribute_name = "fu"

    def conta(op, a, b=None, c=None):
        n = N("Math")
        n.operation = op
        for i, x in enumerate((a, b, c)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                nt.links.new(x, n.inputs[i])
        return n.outputs[0]
    nt.links.new(at.outputs["Color"], sp.inputs[0])
    u, v = conta("SUBTRACT", sp.outputs[0], .5), conta("SUBTRACT", sp.outputs[1], .5)
    d = conta("SQRT", conta("ADD", conta("MULTIPLY", u, u), conta("MULTIPLY", v, v)))
    q = conta("MAXIMUM", conta("SUBTRACT", 1.0, conta("MULTIPLY", d, 2.0)), 0.0)
    no, cb = N("TexNoise"), N("CombineXYZ")
    for i, x in enumerate((sp.outputs[0], sp.outputs[1], conta("MULTIPLY", at.outputs["Alpha"], 40.0))):
        nt.links.new(x, cb.inputs[i])
    nt.links.new(cb.outputs[0], no.inputs["Vector"])
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 3.0, 4
    ru = conta("MAXIMUM", conta("SUBTRACT", conta("MULTIPLY", no.outputs[0], 2.6), .55), 0.0)
    a = conta("MINIMUM", conta("MULTIPLY", conta("MULTIPLY", conta("POWER", q, 1.6), sp.outputs[2]), ru), .9)
    em.inputs[0].default_value, em.inputs[1].default_value = (.92, .90, .88, 1), .95
    nt.links.new(a, mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    return m


class Fumaca:
    """Baforadas que sobem de um ponto; uma malha só."""

    def __init__(s, M, nome, n=26, sem=1):
        r = np.random.default_rng(sem)
        s.n, s.r = n, r.random((n, 8))
        s.o = bpy.data.objects.new("agua_fumo" + nome, bpy.data.meshes.new("agua_fumo" + nome))
        bpy.context.collection.objects.link(s.o)
        s.o.data.materials.append(M["fumo"])
        s.o.visible_shadow = False

    def poe(s, t, cam, fonte, abre=(.3, .3), forca=.5, sobe=1.5, vida=1.3, tam=1.0, desde=-9.0, ate=99.0):
        """fonte(t) -> ponto de onde a baforada nasceu."""
        q = cam.rotation_quaternion
        cx, cy = np.array(q @ Vector((1, 0, 0))), np.array(q @ Vector((0, 1, 0)))
        V, C = [], []
        for i in range(s.n):
            r = s.r[i]
            fase = (t / vida + i / s.n + r[7] * .02)
            a = (fase % 1) * vida
            nasc = t - a
            if nasc < desde or nasc > ate:
                continue
            ciclo = math.floor(fase)
            r = (r + ciclo * np.array((.37, .61, .23, .47, .11, .73, .29, 0))) % 1
            p = np.array(fonte(nasc)) + np.array(((r[0] - .5) * abre[0] * 2, (r[1] - .5) * abre[1] * 2, 0))
            p += np.array((.16 * math.sin(a * 3.2 + r[2] * 6) * a, .10 * math.sin(a * 2.7 + r[3] * 6) * a, sobe * (.75 + .5 * r[4]) * a * (1 - .22 * a / vida)))
            T = tam * (.22 + .85 * (a / vida) ** .8) * (.7 + .6 * r[5])
            al = forca * clamp(a / .14) * (1 - a / vida) ** 1.3
            an = r[6] * 6 + a * .7
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                e = (cx * (sx * math.cos(an) - sy * math.sin(an)) + cy * (sx * math.sin(an) + sy * math.cos(an))) * T / 2
                V.append(p + e)
                C.append(((sx + 1) / 2, (sy + 1) / 2, al, r[6]))
        me = s.o.data
        me.clear_geometry()
        s.o.hide_render = not V
        if not V:
            return
        me.from_pydata([tuple(v) for v in V], [], [tuple(range(k, k + 4)) for k in range(0, len(V), 4)])
        me.color_attributes.new("fu", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.array(C, "f4").ravel())


def materiais():
    M = {"fumo": mat_fumo()}
    M["cabelo"] = S.mat_cabelo("cabelo", .19, .24)
    M["pele"] = mat("pele", (.70, .42, .30), .42, Subsurface_Weight=.3, Subsurface_Scale=.12)
    M["blusa"] = P.bump(mat("blusa", (.10, .27, .42), .75, Sheen_Weight=.5), 40, .25, .02)
    M["gola"] = mat("gola", (.74, .76, .78), .6, Sheen_Weight=.4)
    M["cetim"] = mat("cetim", (.80, .27, .40), .27, Sheen_Weight=.35, Coat_Weight=.25, Coat_Roughness=.25)
    M["velcro"] = mat("velcro", (.72, .22, .25), .75, Sheen_Weight=.5)
    M["pelo"] = mat("pelo", (.86, .36, .40), .7)
    M["ouro"] = mat("ouro", (.93, .50, .22), .20, Metallic=.9)
    M["mesa"] = mat("mesa", (.62, .50, .42), .35, Coat_Weight=.4, Coat_Roughness=.15)
    M["preto"] = mat("preto", (.035, .045, .06), .25, Coat_Weight=.7, Coat_Roughness=.08)
    M["prata"] = mat("prata", (.6, .62, .65), .25, Metallic=.9)
    M["brasa"] = mat("brasa", (.8, .08, .01), .4, Emission_Color=(1, .13, .015, 1), Emission_Strength=2.2)
    return M


# ---------------------------------------------------------------- cabelo comprido
def catmull(Pk, n):
    """Pk (m, N, 3) pontos-chave -> (N, n, 3) curva suave."""
    m = len(Pk)
    P_ = np.concatenate([2 * Pk[:1] - Pk[1:2], Pk, 2 * Pk[-1:] - Pk[-2:-1]])
    t = np.linspace(0, m - 1 - 1e-6, n)
    i = t.astype(int)
    f = (t - i)[:, None, None]
    a, b, c, d = P_[i], P_[i + 1], P_[i + 2], P_[i + 3]
    r = .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
    return r.transpose(1, 0, 2)


def centro(n=700):
    """Linha da faixa de cetim: arco por cima da cabeça e duas pernas na frente do ombro. Devolve pontos por comprimento."""
    lado = [(1.215, -.34, 3.90), (1.30, -.42, 3.42), (1.28, -.62, 2.90), (1.20, -.98, 2.35), (1.10, -1.24, 1.80), (1.02, -1.32, 1.25), (1.0, -1.33, .80)]
    arco = []
    for a in np.linspace(-68, 68, 9):
        a = math.radians(a)
        arco.append((1.20 * math.sin(a), -.30, 3.55 + 1.355 * math.cos(a)))
    pts = [(-x, y, z) for x, y, z in lado[::-1]] + arco + lado
    c = catmull(np.array(pts)[:, None, :], 1500)[0]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, c[:, k]) for k in range(3)], 1), d[-1]


CENTRO, COMP = centro()


def na_linha(s, C=CENTRO, comp=COMP):
    """Ponto em qualquer comprimento; passa das pontas em linha curva pra baixo e pra fora."""
    s = np.asarray(s, float)
    x = np.linspace(0, comp, len(C))
    p = np.stack([np.interp(s, x, C[:, k]) for k in range(3)], -1)
    e = np.maximum(0, s - comp)[..., None]
    p = p + e * np.array((.10, -.10, -1.0)) + e ** 2 * np.array((.10, -.03, 0))
    e = np.maximum(0, -s)[..., None]
    return p + e * np.array((-.10, -.10, -1.0))


def eixos(p):
    """Tangente e dois lados pra uma linha (n, 3), sem torcer."""
    t = nrm(np.gradient(p, axis=0))
    u = np.empty_like(t)
    a = np.cross(t[0], (0, 1, 0))
    u[0] = a / np.linalg.norm(a)
    for i in range(1, len(t)):
        a = u[i - 1] - t[i] * (u[i - 1] @ t[i])
        u[i] = a / np.linalg.norm(a)
    return t, u, np.cross(t, u)


class Longo:
    """Cabelo dos dois lados, repartido no meio."""
    NC = 8                                  # cachos por lado

    def __init__(s, n, sem, m):
        g = np.random.default_rng(sem)
        s.g = g
        N = 2 * n
        s.N = N
        s.sg = np.repeat((1.0, -1.0), n)
        f = np.r_[g.random(n), g.random(n)]
        s.f = f
        # raiz na risca, do meio da testa até a nuca; alvo na altura da orelha
        th = np.radians(58 - 168 * f)
        be = np.radians(30 - 85 * f + g.normal(0, 3, N))
        a = np.stack([.02 * s.sg + g.normal(0, .010, N), -np.sin(th), np.cos(th)], -1)
        b = np.stack([s.sg * np.cos(be), -np.sin(be), np.full(N, -.16) + g.normal(0, .05, N)], -1)
        a, b = nrm(a), nrm(b)
        w = np.arccos(np.clip((a * b).sum(1), -1, 1))
        t = np.linspace(0, 1, NS)
        d = (np.sin((1 - t)[None] * w[:, None])[..., None] * a[:, None] + np.sin(t[None] * w[:, None])[..., None] * b[:, None]) / np.sin(w)[:, None, None]
        s.cam = g.random(N)
        fase = g.uniform(0, 6.3, 60)[(f * 40).astype(int)]
        off = .025 + .13 * s.cam[:, None] * sm(t * 3.2 + .15)[None] + .012 * np.sin(6 * t[None] + fase[:, None])
        s.couro = CAB + d * (EIX + off[..., None])
        # queda até a frente do peito
        p1, dp = s.couro[:, -1], s.couro[:, -1] - s.couro[:, -2]
        x3 = .68 + .68 * f + g.normal(0, .035, N)
        y3 = -1.02 - .16 * s.cam - .10 * np.sin(math.pi * f)
        z = np.zeros(N)
        k = [p1, p1 + nrm(dp) * .28 + np.stack([s.sg * .02, z - .02, z - .10], -1)]
        k.append(np.stack([s.sg * (.80 + .46 * f), -.50 - .12 * s.cam + .50 * f, z + 2.72], -1))
        k.append(np.stack([s.sg * (.72 + .62 * f), -.90 - .12 * s.cam + .12 * f, z + 2.02], -1))
        k.append(np.stack([s.sg * x3, y3, z + 1.40], -1))
        k.append(np.stack([s.sg * x3 * .98, y3 - .02, .72 + .30 * g.random(N) - .1 * np.cos(f * 9)], -1))
        s.solto = catmull(np.stack(k), NL)
        s.j = np.linspace(0, 1, NL)
        r = np.repeat(g.uniform(.0052, .0088, N)[:, None], NS + NL, 1)
        r *= 1 - .7 * np.r_[np.zeros(NS), s.j ** 5]
        s.v = g.random(N)                   # lugar dentro da mecha
        s.v2 = g.random(N)
        # cacho de cada fio
        s.c = np.minimum((f * s.NC).astype(int), s.NC - 1) + s.NC * (s.sg < 0)
        s.guia = np.stack([s.solto[s.c == q].mean(0) for q in range(2 * s.NC)])
        ordem = np.arange(2 * s.NC) % s.NC
        s.gfase = g.uniform(0, 6.3, 2 * s.NC)
        s.ggiro = g.uniform(2.3, 2.9, 2 * s.NC)
        s.gcomp = g.uniform(.74, .86, 2 * s.NC)
        lado = np.where(np.arange(2 * s.NC) < s.NC, 1.0, -1.0)
        s.gabre = np.stack([lado * (.0 + .34 * ordem / s.NC), -.30 * (ordem % 2) + .02, 0 * lado], -1)
        s.liso = np.concatenate([s.couro, s.solto], 1)
        s.o = S.fios("agua_longo", s.liso, r, m)
        # hélice em volta da faixa
        s.ini = COMP / 2 + 1.72             # onde a mecha encosta na faixa (lado direito)
        s.fimr = COMP - .42
        ss = np.linspace(s.ini, s.fimr, NL)
        c = na_linha(ss)
        s.hc, (s.ht, s.hu, s.hv) = c, eixos(c)

    def helice(s, voltas=4.6):
        """Todo o cabelo do lado enrolado na faixa: mecha larga com sulco entre as voltas."""
        j = s.j[None]
        a = math.tau * (s.v[:, None] * .93 + voltas * j) + .6
        r = RR + .035 + (.05 + .15 * np.sin(math.pi * s.v) ** .6 * s.v2 ** .4)[:, None] * (1 - .25 * j)
        r = RR + .02 + (r - RR - .02) * (.45 + .55 * sm(j / .16))
        p = s.hc[None] + r[..., None] * (np.cos(a)[..., None] * s.hu[None] + np.sin(a)[..., None] * s.hv[None])
        t = nrm(np.gradient(p, axis=1))
        p[s.sg < 0, :, 0] *= -1
        t[s.sg < 0, :, 0] *= -1
        return p, t

    def enrolado(s, w):
        """w 0..1: quanto já enrolou, da orelha pra ponta; o resto gira solto."""
        if w <= 0:
            return s.liso
        if not hasattr(s, "_h"):
            s._h = s.helice()
        h, tg = s._h
        i = int(clamp(w) * (NL - 1))
        q = h.copy()
        if i < NL - 1:
            e = (np.arange(NL - i) / (NL - 1))[None, :, None] * 2.9
            p0, d0 = h[:, i:i + 1], tg[:, i:i + 1]
            dw = np.array((0, -.06, -1.0))
            c = 1 - np.exp(-e * 1.6)
            tail = p0 + d0 * (1 - np.exp(-e * 2.2)) * .45 + dw * (e - .5 * c * .6)
            tail = tail + (s.solto[:, i:] - s.solto[:, i:i + 1]) * np.array((.35, .35, 0))
            q[:, i:] = tail
        return s.junta(q, sm(w / .10))

    def junta(s, q, k):
        """Emenda o couro com o começo de q e mistura com o liso por k."""
        L = s.solto * (1 - k) + q * k
        b = sm((s.j - .0) / .16)[None, :, None]
        c0 = L[:, :1]
        # o fio sai do couro e chega na mecha sem quina
        alvo = s.couro[:, -1:]
        L = L * b + (alvo + (L - c0) * .5 + (c0 - alvo) * s.j[None, :, None] / .16 * .8) * (1 - b)
        return np.concatenate([s.couro, L], 1)

    def cacheado(s, osc=0.0, lado=0.0, gira=0.0):
        """Cachos soltos. osc>0 estica (mola), lado balança."""
        j = s.j
        G = np.empty((2 * s.NC, NL, 3))
        for q in range(2 * s.NC):
            u = np.clip(j * (s.gcomp[q] + .20 * osc), 0, 1) * (NL - 1)
            G[q] = np.stack([np.interp(u, np.arange(NL), s.guia[q][:, k]) for k in range(3)], -1)
            G[q] += s.gabre[q] * sm(j * 2.2)[:, None]
            G[q, :, 0] += lado * j ** 1.7
        ro = .215 * sm(j / .24) * (1 - .32 * j) * (1 - .45 * osc)
        sg = np.where(np.arange(2 * s.NC) < s.NC, 1.0, -1.0)
        a = (s.gfase + gira)[:, None] + math.tau * s.ggiro[:, None] * (j ** .92)[None]
        a = (a[s.c] + (s.v[:, None] - .5) * 1.9) * sg[s.c][:, None]
        rr = ro[None] * (.74 + .34 * s.v2[:, None])
        p = G[s.c] + np.stack([np.cos(a) * rr, np.sin(a) * rr, .10 * (s.v[:, None] - .5) * sm(j * 4)[None]], -1)
        # antes de cachear, o fio segue o próprio caminho liso
        k = sm(j / .22)[None, :, None]
        p = p * k + s.solto * (1 - k)
        return np.concatenate([s.couro, p], 1)


# ---------------------------------------------------------------- franja
class Franja:
    NF, LF, L = 8, 60, 1.62                 # pontos no couro, soltos, comprimento
    AH, AZ = 1.06, 4.27                     # onde a franja deixa a testa (h = -y)

    def __init__(s, n, sem, m):
        g = np.random.default_rng(sem)
        s.n = n
        s.x = g.uniform(-.50, .50, n)
        s.v, s.v2 = g.random(n), g.random(n)
        s.j = np.linspace(0, 1, s.LF)
        s.len = s.L * g.uniform(.93, 1.0, n) * (1 - .10 * (s.x / .5) ** 2)
        el = np.radians(np.linspace(74, 41, s.NF))[None] + np.radians(g.uniform(0, 9, n))[:, None] * np.linspace(1, 0, s.NF)[None]
        x = s.x[:, None] * np.linspace(.62, .97, s.NF)[None]
        cx = np.sqrt(np.clip(1 - x ** 2, .1, 1))
        off = .03 + (.03 + .15 * np.linspace(0, 1, s.NF)[None] ** .8) * (.45 + .55 * s.v[:, None]) * (1 - .55 * (np.abs(s.x[:, None]) / .5) ** 4)
        s.co = CAB + np.stack([x, -np.cos(el) * cx, np.sin(el) * cx], -1) * (EIX + off[..., None])
        s.onda = g.uniform(0, 6.3, (n, 2))
        s.mec = g.uniform(0, 6.3, 20)[((s.x + .5) * 13).astype(int)]
        r = np.repeat(g.uniform(.0052, .0085, n)[:, None], s.NF + s.LF, 1)
        r *= 1 - .7 * np.r_[np.zeros(s.NF), s.j ** 5]
        s.o = S.fios("agua_franja", s.fecha(s.lisa()), r, m)

    def fecha(s, p):
        """Emenda couro + parte solta."""
        a = s.co[:, -1:]
        b = sm(s.j / .14)[None, :, None]
        d = a - p[:, :1]
        return np.concatenate([s.co, p + d * (1 - b)], 1)

    def monta(s, h, z, x=None):
        x = s.x[:, None] * .98 + 0 * h if x is None else x
        return np.stack([x, -h, z], -1)

    def lisa(s, frito=0.0, t=0.0):
        e = s.j[None] * s.len[:, None]
        h = s.AH + .16 + .05 * s.v[:, None] + .03 * np.sin(e * 2.2) - .05 * s.j[None]
        z = s.AZ - e
        x = s.x[:, None] * (1 - .10 * s.j[None] * np.cos(s.mec)[:, None])
        k = (s.j[None] ** 2) * frito * (s.v2[:, None] ** 2)
        x = x + k * .16 * np.sin(e * 26 + s.onda[:, :1] + t * 2)
        h = h + k * (.12 * np.sin(e * 23 + s.onda[:, 1:]) + .10)
        z = z + k * .10 * np.sin(s.onda[:, 1:] * 3)
        return s.monta(h, z, x)

    def rolada(s, hc, zc, R):
        """Franja presa por fora do rolinho (centro hc, zc) e enrolada por baixo."""
        ah, az = s.AH + .17, s.AZ
        rf = R + .015 + .055 * s.v[:, None]
        dh, dz = ah - hc, az - zc
        D = np.sqrt(dh * dh + dz * dz)
        be = math.atan2(dz, dh)
        a0 = be - np.arccos(np.clip(rf / D, -1, .999))
        th, tz = hc + rf * np.cos(a0), zc + rf * np.sin(a0)
        reto = np.sqrt((th - ah) ** 2 + (tz - az) ** 2)
        e = s.j[None] * s.len[:, None]
        w = np.maximum(0, e - reto) / rf
        rq = rf + .012 * w
        h = np.where(e < reto, ah + (th - ah) * e / reto, hc + rq * np.cos(a0 - w))
        z = np.where(e < reto, az + (tz - az) * e / reto, zc + rq * np.sin(a0 - w))
        return s.monta(h, z)

    def curva(s, osc=0.0, lado=0.0):
        """Curvinha de cortina: sai pra frente, cai e volta pra dentro. osc>0 enrola mais."""
        tot = math.radians(172) * (1 + .42 * osc) * (.92 + .16 * s.v2[:, None])
        ang = math.radians(4) - tot * s.j[None] ** 1.05
        ds = s.len[:, None] / (s.LF - 1) * .97
        h = s.AH + .13 + .10 * s.v[:, None] + np.cumsum(np.cos(ang) * ds, 1)
        z = s.AZ + .02 + np.cumsum(np.sin(ang) * ds, 1)
        sx = np.sign(s.x)[:, None]
        abre = sm(s.j)[None]
        x = s.x[:, None] * (1 + .55 * abre) + sx * .17 * abre + lado * abre
        x = x + .022 * np.sin(s.mec[:, None] + 5 * s.j[None]) * abre
        z = z + .10 * abre * np.abs(s.x[:, None]) * -1
        h = np.maximum(h, s.AH + .06 + .06 * s.v[:, None])
        return s.monta(h, z, x)


# ---------------------------------------------------------------- produto
def malha_rolo(M):
    """Rolinho de raio 1, comprimento 5, deitado em x: velcro rosa com risquinhos, janelas e miolo dourado."""
    na, nx, C, R = 144, 150, 4.7, 1.0
    x = np.linspace(-C / 2, C / 2, nx)
    a = np.linspace(0, math.tau, na, endpoint=False)
    fora = R * (1 + .018 * np.maximum(0, np.sin(x * math.tau * 34 / C)))
    fora[[0, 1, -2, -1]] = R * .985
    V = [(xx, r * math.cos(q), r * math.sin(q)) for xx, r in zip(x, fora) for q in a]
    V += [(xx, .93 * R * math.cos(q), .93 * R * math.sin(q)) for xx in x for q in a]
    n0 = nx * na
    furo = np.zeros((nx - 1, na), bool)
    for li in range(12):                      # 12 filas de janelas, em xadrez
        for k in range(6):
            cx = -C / 2 + C * (k + (.75 if li % 2 else .35)) / 6.2
            ci = int((cx + C / 2) / C * (nx - 1))
            cj = int(li * na / 12)
            for di in range(-5, 6):
                for dj in range(-2, 3):
                    if (abs(di) == 5 and abs(dj) > 0) or (abs(di) == 4 and abs(dj) == 2):
                        continue
                    if 3 < ci + di < nx - 5:
                        furo[ci + di, (cj + dj) % na] = True
    F, I = [], []
    for i in range(nx - 1):
        for j in range(na):
            j1 = (j + 1) % na
            q = (i * na + j, (i + 1) * na + j, (i + 1) * na + j1, i * na + j1)
            if not furo[i, j]:
                F.append(q)
                I.append(0)
                F.append(tuple(n0 + k for k in q[::-1]))
                I.append(1)
                continue
            for di, dj, b in ((-1, 0, (q[0], q[3])), (1, 0, (q[1], q[2])), (0, -1, (q[0], q[1])), (0, 1, (q[3], q[2]))):
                if not furo[i + di, (j + dj) % na]:
                    F.append((b[0], b[1], b[1] + n0, b[0] + n0))
                    I.append(1)
    for i in (0, nx - 1):
        for j in range(na):
            j1 = (j + 1) % na
            F.append((i * na + j, i * na + j1, n0 + i * na + j1, n0 + i * na + j))
            I.append(1)
    o = obj("rolo", V, F, M["velcro"], 60)
    me = o.data
    me.materials.append(M["ouro"])
    me.polygons.foreach_set("material_index", np.array(I, "i4"))
    bpy.data.objects.remove(o)
    # ganchinhos do velcro
    g = np.random.default_rng(4)
    n = 15000
    xx, aa = g.uniform(-C / 2 + .05, C / 2 - .05, n), g.uniform(0, math.tau, n)
    ok = ~furo[np.clip(((xx + C / 2) / C * (nx - 1)).astype(int), 0, nx - 2), (aa / math.tau * na).astype(int) % na]
    xx, aa = xx[ok], aa[ok]
    k = []
    for r, da, dx in ((1.0, 0, 0), (1.06, .02, .02), (1.085, .05, .05), (1.055, .08, .07)):
        q = aa + da * g.normal(0, 1, len(aa))
        k.append(np.stack([xx + dx * g.normal(0, 1, len(aa)), r * np.cos(q), r * np.sin(q)], -1))
    pl = S.fios("pelo", np.stack(k, 1), np.full((len(aa), 4), .0075), M["pelo"])
    hc = pl.data
    bpy.data.objects.remove(pl)
    return me, hc


class Rolo:
    R = .255

    def __init__(s, me, hc):
        s.v = vazio("rolinho")
        s.p = [K.poe_malha("rolo", me, None, s.v)]
        o = bpy.data.objects.new("rolo_pelo", hc)
        bpy.context.collection.objects.link(o)
        o.parent = s.v
        s.p.append(o)

    def poe(s, loc, q=Quaternion(), esc=1.0):
        s.v.location, s.v.rotation_quaternion, s.v.scale = loc, q, (s.R * esc,) * 3
        for o in s.p:
            o.hide_render = False


class Faixa:
    """Faixa de cetim: tubo que segue qualquer linha; franzida no arco do meio, lisa nas pernas."""
    N, A = 520, 48

    def __init__(s, M, nome="agua_faixa"):
        s.l = np.linspace(0, 1, s.N)
        a = np.linspace(0, math.tau, s.A, endpoint=False)
        F = [(i * s.A + j, i * s.A + (j + 1) % s.A, (i + 1) * s.A + (j + 1) % s.A, (i + 1) * s.A + j) for i in range(s.N - 1) for j in range(s.A)]
        F += [tuple(reversed(range(s.A))), tuple(range((s.N - 1) * s.A, s.N * s.A))]
        s.o = obj(nome, [(0, 0, i * .01 + j * .001) for i in range(s.N) for j in range(s.A)], F, M["cetim"], 180)
        l = s.l[:, None]
        fr = sm((.27 - np.abs(l - .5)) / .03)
        ru = np.zeros((s.N, s.A))
        g = np.random.default_rng(8)
        for _ in range(9):
            f, k, q = g.uniform(130, 330), g.integers(1, 4) * g.choice((-1, 1)), g.uniform(0, 6.3)
            ru += np.abs(np.sin(f * l / 2 + k * a[None] + q + 1.5 * np.sin(17 * l + q))) - .6
        s.r = RR * (1 + .10 * ru * fr * .55 + .05 * fr)
        s.r *= 1 + .02 * np.sin(3 * a[None] + 25 * l) * (1 - fr)
        p = np.minimum(l, 1 - l) * COMP / RR           # ponta arredondada
        s.r *= np.sqrt(np.clip(1 - (1 - np.clip(p / .9, 0, 1)) ** 2, .02, 1))
        s.ca, s.sa = np.cos(a)[None, :, None], np.sin(a)[None, :, None]

    def poe(s, C):
        t, u, v = eixos(C)
        p = C[:, None] + s.r[..., None] * (s.ca * u[:, None] + s.sa * v[:, None])
        s.o.data.vertices.foreach_set("co", p.astype("f4").ravel())
        s.o.data.update()
        s.o.hide_render = False


def malha_xuxinha(M, sem):
    """Xuxinha de cetim: rosca com babado."""
    g = np.random.default_rng(sem)
    nu, nv = 200, 40
    u, v = np.meshgrid(np.linspace(0, math.tau, nu, endpoint=False), np.linspace(0, math.tau, nv, endpoint=False), indexing="ij")
    b = .62 * np.sin(8 * u + .7 * np.sin(3 * u + g.uniform(0, 6))) + .28 * np.sin(13 * u + v + g.uniform(0, 6))
    fo = np.clip(np.cos(v) * .5 + .5, 0, 1)            # babado cresce pra fora
    r = .55 * (1 + .26 * b * fo + .03 * np.sin(23 * u + v))
    R = 1.0 + r * np.cos(v) * (1 + .22 * fo * np.sin(5 * u + 1))
    z = r * np.sin(v) * .85 + .26 * fo * np.sin(7 * u + 1.2 * np.sin(4 * u)) * .8
    V = np.stack([R * np.cos(u), R * np.sin(u), z], -1).reshape(-1, 3)
    F = [(i * nv + j, ((i + 1) % nu) * nv + j, ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv) for i in range(nu) for j in range(nv)]
    o = obj("xux", V.tolist(), F, M["cetim"], 180)
    me = o.data
    bpy.data.objects.remove(o)
    return me


class Chapinha:
    """Prancha genérica: placas em brasa na ponta esquerda, dobradiça na direita."""

    def __init__(s, M):
        s.v = vazio("chapinha")
        s.br = [vazio("braco", s.v) for _ in range(2)]
        for k, b in enumerate(s.br):
            sg = 1 if k else -1
            b.location = (1.45, 0, 0)
            o = H.loft("corpo", [(.16, .13, .06, -2.22), (.24, .20, .08, -2.17), (.27, .22, .09, -1.9), (.27, .22, .09, -.75), (.23, .22, .09, -.45), (.20, .20, .08, -.05), (.12, .12, .05, .05)], M["preto"], b, liso=50)
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = Quaternion((0, 1, 0), math.pi / 2)
            o.location = (0, sg * .15, 0)
            H.caixas("placa", [(-1.45, sg * .035, 0, 1.25, .03, .20)], M["brasa"], b)
            H.caixas("friso", [(-.72, sg * .15, 0, .03, .235, .285)], M["prata"], b)
        K.tubo("fio", K.bez((1.45, 0, 0), (2.3, .1, .0), (3.2, .3, -.9)), .035, M["preto"], s.v)
        s.p = [o for o in s.v.children_recursive if o.type == "MESH"]

    def poe(s, loc, q, abre):
        s.v.location, s.v.rotation_quaternion = loc, q
        for k, b in enumerate(s.br):
            b.rotation_quaternion = Quaternion((0, 0, 1), math.radians(abre) * (-1 if k else 1))
        for o in s.p:
            o.hide_render = False


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.050, .017, .017, 1)
    nt["Roughness"].default_value = .45


LUZ = {}


# ---------------------------------------------------------------- filme
class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.cycles.transparent_max_bounces = 256
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
            o.location.z += 2.4
        s.bgw = bpy.context.scene.world.node_tree.nodes["Background"].inputs
        s.longo = Longo(5200, 1, M["cabelo"])
        s.franja = Franja(2600, 2, M["cabelo"])
        s.corpo = s.busto(M)
        me, hc = malha_rolo(M)
        s.rolos = [Rolo(me, hc) for _ in range(5)]
        s.faixa = Faixa(M)
        s.xux = []
        for i in range(2):
            v = vazio("xuxinha")
            s.xux.append((v, K.poe_malha("xux", malha_xuxinha(M, i), None, v)))
        s.chap = Chapinha(M)
        s.fumo = Fumaca(M, "a", 34, 3)
        s.mesa = H.loft("mesa", [(3.9, 1.5, .30, 0), (4.0, 1.6, .34, .03), (4.0, 1.6, .34, .12), (3.9, 1.5, .30, .15)], M["mesa"], None, liso=50)
        s.tudo = [s.longo.o, s.franja.o, *s.corpo, *[o for r in s.rolos for o in r.p], s.faixa.o, *[x[1] for x in s.xux], *s.chap.p, s.fumo.o, s.mesa]

    def busto(s, M):
        """Cabeça lisa de vitrine (sem rosto), pescoço e blusa."""
        n, m = 96, 72
        a = np.linspace(0, math.tau, n, endpoint=False)
        e = np.linspace(.001, math.pi - .001, m)
        d = np.stack([np.sin(e)[:, None] * np.sin(a), -np.sin(e)[:, None] * np.cos(a), np.repeat(np.cos(e)[:, None], n, 1)], -1)
        p = d * EIX * .985
        b, fr = np.clip(-d[..., 2], 0, 1), np.clip(-d[..., 1] * .5 + .5, 0, 1)
        p[..., 0] *= 1 - .30 * b ** 1.5
        p[..., 1] = p[..., 1] * (1 - .22 * b ** 2) - .26 * b ** 1.4 * fr
        p[..., 2] -= .24 * b ** 1.6 * fr
        gr = lambda i, j: [(q * j + w, q * j + (w + 1) % j, (q + 1) * j + (w + 1) % j, (q + 1) * j + w) for q in range(i - 1) for w in range(j)]
        cab = obj("cabeca", (p + CAB).reshape(-1, 3).tolist(), gr(m, n), M["pele"], 180)
        pes = K.tubo("pescoco", [(0, .10, 1.7), (0, .06, 2.2), (0, .02, 2.7), (0, 0, 3.0)], .46, M["pele"], None)
        perf = [(.60, .52, 2.12), (.70, .60, 2.06), (.90, .66, 1.97), (1.15, .72, 1.86), (1.50, .80, 1.68), (1.78, .86, 1.40), (1.90, .88, 1.0), (1.92, .88, .4), (1.92, .88, -.1)]
        z, V = np.linspace(0, 1, 50), []
        px = [np.interp(z, np.linspace(0, 1, len(perf)), [q[i] for q in perf]) for i in range(3)]
        for x, y, zz in zip(*px):
            V += [(x * math.cos(math.tau * i / 72), .10 + y * math.sin(math.tau * i / 72), zz) for i in range(72)]
        o = obj("blusa", V, gr(50, 72), M["blusa"], 180)
        gola = K.tubo("gola", [(.62 * math.cos(w), .10 + .55 * math.sin(w), 2.08 + .10 * math.sin(w)) for w in np.linspace(0, math.tau, 60)], .07, M["gola"], None)
        return [cab, pes, o, gola]

    # ------------------------------------------------ apoio
    def pose(s, f):
        bpy.context.scene.cycles.transparent_max_bounces = 256   # senão a fumaça fica preta
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        bpy.data.objects['fundo'].rotation_euler = (0, 0, math.radians(38) if nome == 'G' else 0)
        s.luz(0)
        s.liga(s.longo.o, s.franja.o, *s.corpo)
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, *l):
        for o in l:
            o.hide_render = False

    def luz(s, noite, manha=0.0):
        """noite 0..1 escurece e azula; manha 0..1 esquenta."""
        l = bpy.data.lights
        cor = lambda a, b, c: tuple(np.array(a) * (1 - noite) * (1 - manha) + np.array(b) * noite + np.array(c) * manha * (1 - noite))
        for n, e, c, no, cn, cm in (("chave", 560, (1, .96, .90), .16, (.35, .5, 1), (1, .82, .58)), ("lado", 330, (1, .95, .92), .45, (.30, .48, 1), (1, .90, .78)),
                                    ("contra", 620, (1, .90, .78), .55, (.35, .52, 1), (1, .80, .50)), ("topo", 260, (1, 1, 1), .20, (.4, .55, 1), (1, .92, .8)),
                                    ("frente", 210, (1, .98, .96), .16, (.4, .55, 1), (1, .92, .82)), ("halo", 330, (1, .66, .56), .35, (.22, .32, 1), (1, .62, .25))):
            l[n].energy, l[n].color = e * (1 - noite * (1 - no)) * (1 + .25 * manha), cor(c, cn, cm)
        s.bgw[0].default_value = (*cor((1, .90, .84), (.35, .5, 1), (1, .85, .68)), 1)
        s.bgw[1].default_value = .5 * (1 - .6 * noite)

    def cabelo(s, L=None, F=None):
        if L is not None:
            S.poe_fios(s.longo.o, L)
        if F is not None:
            S.poe_fios(s.franja.o, F)

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, foco=None, f=2.4):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = foco or dist - 1.1
        s.cam.data.dof.aperture_fstop = f

    def penteadeira(s, quais=(1, 2, 3, 4)):
        """Mesa na frente com os rolinhos empilhados, miolo dourado virado pra câmera."""
        s.mesa.location = (0, -2.55, MESA - .15)
        s.liga(s.mesa)
        r = Rolo.R
        lug = {1: (-.86, 0, 0, 74), 2: (-.86 + 2 * r + .03, .02, 0, 68), 3: (-.86 + r + .015, .0, 1.76, 72), 4: (.80, .05, 0, 62)}
        for i in quais:
            x, y, k, a = lug[i]
            s.rolos[i].poe((x, -2.55 + y, MESA + r * (1.03 + k)), Quaternion((0, 0, 1), math.radians(a)))

    def pescoco(s):
        """Faixa pendurada no pescoço e as duas xuxinhas na mesa: o kit inteiro aparece."""
        s.faixa.poe(PESCOCO)
        for i, ((v, o), (x, y, z, a)) in enumerate(zip(s.xux, ((.0, -2.98, .10, .0), (.03, -2.95, .27, .16)))):
            v.location, v.scale = (x, y, MESA + z), (.155,) * 3
            v.rotation_quaternion = Quaternion((0, 1, 0), a) @ Quaternion((0, 0, 1), i)
            o.hide_render = False

    TI, TR, TS = .50, .64, 1.36                # batida, começa a enrolar, termina
    ALTO, BAIXO = (1.31, 4.12), (1.50, 2.86)   # centro do rolinho (h, z)

    def camA(s, t):
        k = suave(t / 1.8)
        d = t - s.TI
        tr = .05 * math.exp(-max(0, d) * 9) * math.sin(d * 85) if d > 0 else 0
        s.mira(-9 + 15 * k, 5 - 1 * k, 10.7 - .45 * k, (.04, -.3, 3.12 + .28 * k + tr), 62, 0, None, 2.6)

    def tomadaA(s, t):
        """A chapinha frita a franja; o rolinho dá uma pancada nela e enrola tudo."""
        s.penteadeira()
        s.pescoco()
        d = t - s.TI
        zc = 3.42 - .30 * suave((t + .2) / .7)
        base = Vector((.05, -(s.franja.AH + .185), zc))
        if d < 0:
            s.chap.poe(base + Vector((0, 0, .008 * math.sin(t * 60))), Quaternion((0, 1, 0), .05 * math.sin(t * 5)) @ Quaternion((0, 0, 1), -.10), 0)
        else:
            q = Quaternion((0, 0, 1), -.10 - 1.2 * d) @ Quaternion((0, 1, 0), 5.0 * d) @ Quaternion((1, 0, 0), 2.5 * d)
            s.chap.poe(base + Vector((5.2 * d, -1.6 * d, 2.8 * d - 7 * d * d)), q, 26 * clamp(d / .12))
        r = s.rolos[0]
        R = r.R
        h1, z1 = s.BAIXO
        if d < 0:
            u = clamp((t + .12) / (s.TI + .12))
            a, b = Vector((-.86, -2.0, 4.30)), Vector((-.62, -(s.franja.AH + .60), zc))
            p = a.lerp(b, u * u) + Vector((0, 0, .15 * math.sin(math.pi * u)))
            p += Vector((-.16, 0, 0)) * math.sin(math.pi * clamp((t - .05) / .3))
            r.poe(p, Quaternion((0, 0, 1), .35 - .2 * u) @ Quaternion((0, 1, 0), -.45 + .45 * u) @ Quaternion((1, 0, 0), 7 * u * u))
            k = 0
        else:
            k = clamp((t - s.TR) / (s.TS - s.TR))
            k = suave(k) * .55 + k * .45
            a, b = Vector((-.62, -(s.franja.AH + .60), 3.12)), Vector((0, -h1, z1))
            v = suave(d / (s.TR - s.TI))
            p = a.lerp(b, v)
            hc, zc_ = h1 + (s.ALTO[0] - h1) * k, z1 + (s.ALTO[1] - z1) * k
            if v >= 1:
                p = Vector((0, -hc, zc_))
            r.poe(p, Quaternion((1, 0, 0), 7 + 9.5 * k) @ Quaternion((0, 1, 0), 0))
        F0 = s.franja.lisa(.35 + .65 * clamp(t / .6), t)
        z = F0[..., 2]
        if d < 0:                                      # placas apertam a mecha
            ap = np.exp(-((z - zc) / .13) ** 2)
            F0[..., 1] = F0[..., 1] * (1 - ap) - (s.franja.AH + .185) * ap
            F = F0
        else:
            hc, zc_ = h1 + (s.ALTO[0] - h1) * k, z1 + (s.ALTO[1] - z1) * k
            m = suave((t - s.TR + .10) / .14)
            F = F0
            if m > 0:
                F = F0 * (1 - m) + s.franja.rolada(hc, zc_, R) * m
        s.cabelo(s.longo.liso, s.franja.fecha(F))
        s.camA(t)
        s.fumo.poe(t + 1.0, s.cam, lambda n: (.0, -(s.franja.AH + .22), 3.50), (.5, .10), 1.0, 1.7, 1.15, .85, ate=1.0 + s.TI)

    def tomadaB(s, t):
        """De perto: o rolinho gruda sozinho, sai de lado e a franja pula em curvinha."""
        r = s.rolos[0]
        TS = .72
        d = t - TS
        h, z = s.ALTO
        giro = 16.5
        if d < 0:
            b = .10 * math.sin(math.pi * clamp((d + .30) / .30))
            r.poe((0, -h, z + .015 * math.sin(t * 9)), Quaternion((1, 0, 0), giro + b))
            F = s.franja.rolada(h, z + .015 * math.sin(t * 9), r.R)
        else:
            u = d / .20
            r.poe((.0 + 1.9 * u ** 1.6, -h - .35 * u, z + .10 * u + .3 * d), Quaternion((0, 0, 1), -.10 * u) @ Quaternion((1, 0, 0), giro + 3 * d))
            m = suave((d - .05) / .16)
            e = max(0, d - .12)
            osc = 1.5 * math.exp(-e * 3.6) * math.cos(e * 15)
            F = s.franja.rolada(h, z, r.R) * (1 - m) + s.franja.curva(osc, .05 * math.sin(e * 5) * math.exp(-e)) * m
        s.cabelo(s.longo.liso, s.franja.fecha(F))
        k = suave(t / 1.6)
        s.mira(-36 + 24 * k, 7 - 3 * k, 6.7 + .5 * k, (.10, -.65, 3.98 - .16 * k), 62, 0, 5.8 + .5 * k, 2.8)

    def tomadaG(s, t):
        """De perfil: o rolinho dá um toque por baixo e a curva balança."""
        r = s.rolos[0]
        t1 = .30
        u = t - t1
        z = 2.86 - (2.6 * u * u * 6 if u < 0 else 3.4 * u + 2 * u * u)
        if z > 1.2:
            r.poe((0, -1.58, z), Quaternion((1, 0, 0), 9 * t))
        osc = 1.0 * math.exp(-u * 3.0) * math.sin(u * 13 + .3) if u > 0 else 0
        s.cabelo(s.longo.liso, s.franja.fecha(s.franja.curva(osc, .04 * math.sin(max(0, u) * 5))))
        k = suave(t / 1.4)
        s.mira(62 - 34 * k, 3 + 2 * k, 8.0 - .6 * k, (0, -1.05, 3.72 + .05 * k), 62, 0, 7.5 - .6 * k, 2.8)

    def xuxas(s, n, k):
        """Xuxinha na ponta de cada lado; k 0..1 = sobe pela perna até prender."""
        for i, (v, o) in enumerate(s.xux):
            l = s.longo.fimr + .02 + (1 - k) * 1.5
            q = np.array([l - .02, l, l + .02])
            p = na_linha(q)
            if i:
                p[:, 0] *= -1
            tg = Vector(p[2] - p[0]).normalized()
            v.location = p[1]
            v.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(tg) @ Quaternion((0, 0, 1), 3 * k + i)
            v.scale = (.215 * n,) * 3
            o.hide_render = False

    def tomadaC(s, t):
        """A faixa cai na cabeça, o cabelo se enrola nela e a xuxinha prende."""
        tp = .26
        d = t - tp
        q = 3.6 * (1 - clamp(t / tp) ** 1.6) if d < 0 else .10 * math.exp(-d * 9) * abs(math.sin(d * 20))
        C = na_linha(np.linspace(0, COMP, s.faixa.N))
        ab = max(0, .18 * math.exp(-max(0, d) * 6) * math.cos(max(0, d) * 22))
        C = C + np.stack([np.sign(C[:, 0]) * ab * np.clip((4 - C[:, 2]) / 3, 0, 1), 0 * C[:, 0], np.full(len(C), q)], -1)
        s.faixa.poe(C)
        w = clamp((t - .72) / 1.25)
        w = .5 * w + .5 * suave(w)
        s.cabelo(s.longo.enrolado(w), s.franja.fecha(s.franja.curva()))
        tx = 2.13
        if t > tx - .02:
            k = clamp((t - tx) / .22)
            e = max(0, t - tx - .22)
            s.xuxas(1 + .35 * math.exp(-e * 9) * math.cos(e * 30), k * k)
        no = .62 * suave((t - 2.62) / .40)
        s.luz(no)
        k = suave(t / 2.9)
        s.mira(26 - 34 * k, 8 - 3 * k, 10.9 - .4 * k - .4 * no, (0, -.3, 3.12 - .06 * k), 62, 0, None, 2.8)

    def tomadaD(s, t):
        """Amanheceu: a faixa escorrega pra fora e os cachos pulam."""
        s.luz((1 - suave((t + .05) / .22)) * .62, suave(t / .4))
        t0 = .14
        d = t - t0
        o = 8.6 * clamp(d / .52) ** 1.7 if d > 0 else 0
        if o < 8.5:
            s.faixa.poe(na_linha(np.linspace(0, COMP, s.faixa.N) + o))
        W = s.longo.enrolado(1)
        if t < .14:
            s.xuxas(1 + .5 * clamp(t / .14), 1 - clamp(t / .14) ** 2 * .9)
        # a ponta da faixa passa primeiro pelo lado esquerdo, depois pelo direito
        L = W
        if d > 0:
            Q = W.copy()
            for sg, tr in ((-1, t0 + .22), (1, t0 + .42)):
                e = t - tr
                if e <= 0:
                    continue
                m = suave(e / .20)
                f = max(0, e - .08)
                osc = 1.25 * math.exp(-f * 3.0) * math.cos(f * 13)
                i = s.longo.sg == sg
                Q[i] = (W * (1 - m) + s.longo.cacheado(osc, .10 * math.sin(f * 6) * math.exp(-f * 1.5)) * m)[i]
            L = Q
        s.cabelo(L, s.franja.fecha(s.franja.curva(.25 * math.exp(-max(0, d) * 3) * math.sin(max(0, d) * 14) if d > 0 else 0)))
        k = suave(t / 1.8)
        s.mira(-14 + 22 * k, 5, 10.7 - .3 * k, (0, -.3, 3.08), 62, 0, None, 2.8)

    def tomadaE(s, t):
        """Kit na mesa, cachos balançando; a chapinha tenta voltar e o vídeo emenda no começo."""
        s.luz(0, 1 - suave(t / 1.6))
        s.penteadeira(())
        s.pescoco()
        r, y0 = Rolo.R, -2.55
        lug = {1: (-.86, 0, 0, 74, .0), 2: (-.86 + 2 * r + .03, .02, 0, 68, .10), 3: (-.86 + r + .015, .0, 1.76, 72, .24), 4: (.80, .05, 0, 62, .16)}
        for i, (x, y, k, a, tn) in lug.items():
            u = t - tn - .22
            alt = 14 * u * u if u < 0 else .16 * abs(math.sin(u * 13)) * math.exp(-u * 7)
            s.rolos[i].poe((x, y0 + y, MESA + r * (1.03 + k) + min(alt, 4)), Quaternion((0, 0, 1), math.radians(a)) @ Quaternion((1, 0, 0), min(0, u) * 9))
        b = math.exp(-t * .8)
        s.cabelo(s.longo.cacheado(.5 * math.exp(-t * 3) * math.cos(t * 13), .13 * math.sin(t * 5.2) * b), s.franja.fecha(s.franja.curva(.15 * math.sin(t * 6) * b)))
        fim = (TOTAL / FPS) - dict(CORTES)["E"]
        u = clamp((t - fim + .75) / .75)
        if u > 0:                                      # ela volta, soltando fumaça, bem no lugar do quadro 0
            v = 1 - (1 - u) ** 2.2
            zc = 3.42 - .30 * suave(.25)
            alvo = Vector((.05, -(s.franja.AH + .185), zc))
            s.chap.poe(alvo + Vector((1.18 + 1.6 * (1 - v), -.75, .22 + .03 * math.sin(t * 9))), Quaternion((0, 0, 1), -.10), 9 + 5 * math.sin(t * 16))
            s.fumo.poe(t - fim + 1.0, s.cam, lambda n: (.95, -2.0, 3.72), (.28, .10), 1.0, 1.7, 1.0, .8, desde=.42)
            w = suave((t - fim + .5) / .5)
            s.rolos[0].poe((-.86 - 1.6 * (1 - w), -2.0, 4.30 + .2 * (1 - w)), Quaternion((0, 0, 1), .35) @ Quaternion((0, 1, 0), -.45))
        s.camA(0)


MESA = 1.42


def linha_pescoco(n):
    d = [(.50, .62, 2.36), (.70, .12, 2.34), (.62, -.46, 2.20), (.48, -.84, 1.93), (.42, -1.02, 1.55), (.42, -1.06, 1.15), (.44, -1.06, .75)]
    c = catmull(np.array([(-x, y, z) for x, y, z in d[::-1]] + [(0, .80, 2.36)] + d)[:, None, :], 1500)[0]
    e = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, e[-1], n), e, c[:, k]) for k in range(3)], 1)


PESCOCO = linha_pescoco(Faixa.N)

if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
