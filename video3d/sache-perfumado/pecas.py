"""Peças do sachê de guarda-roupa: Armario (incha, entorta, enjoa), Camisas (pano simulado), Cabide, Sache (papel que dobra), Meia (fantoche) e tecidos voando."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

AQUI = Path(__file__).resolve().parent


def _mod(nome, rel):
    e = importlib.util.spec_from_file_location(nome, AQUI.parent / rel)
    m = importlib.util.module_from_spec(e)
    e.loader.exec_module(m)
    return m


Q = _mod("arom3d", "aromatizador/pecas.py")
S = _mod("panos3d", "sache-perfumado/panos.py")
P, E, H, B, K = Q.P, Q.E, Q.H, Q.B, Q.K
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio
qx, qy, qz = Q.qx, Q.qy, Q.qz
TAU = math.tau
VARAO, PISO = S.VARAO, S.PISO
NOMES = ("ocean", "rose", "jasmine", "lily", "lavender", "lemon")


def imagem(nome, arq, rough=.8, gama=1.0, **kw):
    m = mat(nome, (1, 1, 1), rough, **kw)
    nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(AQUI / "arte" / arq))
    t.extension = "EXTEND"
    g = nt.nodes.new("ShaderNodeGamma")                 # o estúdio é claro: escurece a pintura
    g.inputs[1].default_value = gama
    nt.links.new(t.outputs[0], g.inputs[0])
    nt.links.new(g.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def materiais():
    M = Q.materiais()
    for n in NOMES:
        M["s_" + n] = imagem("s_" + n, f"s_{n}.jpg", .48, 1.75, Coat_Weight=.12, Coat_Roughness=.3)
    for n, c in dict(ocean=(.20, .44, .62), rose=(.74, .30, .39), jasmine=(.72, .39, .05), lily=(.76, .62, .26), lavender=(.43, .28, .66), lemon=(.30, .57, .07)).items():
        M["v_" + n] = mat("v_" + n, c, .5)
    for n in ("sol", "listra", "onda", "suja", "coral", "verde"):
        M["c_" + n] = P.bump(imagem("c_" + n, f"c_{n}.jpg", .92, 1.2, Sheen_Weight=.25), 70, .25, .006)
    M["gancho"] = mat("gancho", (.86, .88, .92), .18, Alpha=.78, Coat_Weight=.6)
    M["tinta"] = mat("tinta", (.50, .445, .36), .38, Coat_Weight=.25, Coat_Roughness=.2)
    M["latao"] = mat("latao", (.72, .46, .14), .25, Metallic=1.0)
    M["botao"] = mat("botao", (.010, .010, .012), .15, Coat_Weight=1.0)
    M["mala"] = mat("mala", (.16, .055, .020), .45, Coat_Weight=.3)
    M["couro"] = mat("couro_m", (.46, .22, .07), .5)
    m = mat("meia", (1, 1, 1), .95, Sheen_Weight=.4)
    a = m.node_tree.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "cor"
    m.node_tree.links.new(a.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    M["meia"] = P.bump(m, 75, .5, .012)
    return M


class Viva:
    """Malha que muda por quadro (nome começa com 'agua': sem borrão)."""

    def __init__(s, nome, V, F, mats, idx=None, liso=180):
        s.V = np.asarray(V, float)
        s.o = obj("agua_" + nome, [tuple(v) for v in s.V], [tuple(int(i) for i in f) for f in F], None, liso)
        for m in mats if isinstance(mats, (list, tuple)) else [mats]:
            s.o.data.materials.append(m)
        if idx is not None:
            s.o.data.polygons.foreach_set("material_index", np.asarray(idx, "i4"))

    def poe(s, V):
        s.o.data.vertices.foreach_set("co", np.asarray(V, "f4").ravel())
        s.o.data.update()
        s.o.hide_render = False


def rbox(c, t, r=.02, passo=.17):
    """Caixa de cantos redondos bem dividida (pra poder entortar)."""
    c, h = np.array(c, float), np.array(t, float) / 2
    r = min(r, h.min() * .9)

    def eixo(a):
        n = max(1, round(2 * (a - r) / passo))
        return np.unique(np.round(np.r_[-a, -a + r * .25, -a + r * .6, np.linspace(-a + r, a - r, n + 1), a - r * .6, a - r * .25, a], 6))
    V, F = [], []
    for k in range(3):
        i, j = (k + 1) % 3, (k + 2) % 3
        u, w = eixo(h[i]), eixo(h[j])
        for s in (-1, 1):
            b = len(V)
            for x in u:
                for y in w:
                    p = np.zeros(3)
                    p[k], p[i], p[j] = s * h[k], x, y
                    V.append(p)
            m = len(w)
            for x in range(len(u) - 1):
                for y in range(m - 1):
                    f = (b + x * m + y, b + (x + 1) * m + y, b + (x + 1) * m + y + 1, b + x * m + y + 1)
                    F.append(f if s > 0 else f[::-1])
    V = np.array(V)
    q = np.clip(V, -h + r, h - r)
    d = V - q
    n = np.linalg.norm(d, axis=1, keepdims=True)
    V = np.where(n > 1e-9, q + d / np.maximum(n, 1e-9) * r, V)
    _, ix, inv = np.unique(np.round(V, 5), axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    F = [tuple(inv[i] for i in f) for f in F]
    F = [f for f in F if len(set(f)) == 4]
    return V[ix] + c, F


def soma(partes):
    V, F, b = [], [], 0
    for v, f in partes:
        V.append(np.asarray(v, float))
        F += [tuple(int(i) + b for i in q) for q in f]
        b += len(v)
    return np.concatenate(V), F


# ---------------------------------------------------------------- guarda-roupa
LX, FY, TY, ZB, ZC = 1.50, -.80, .80, .52, 4.80


class Armario:
    def __init__(s, M):
        s.m = M["tinta"]
        e, h = .11, ZC - ZB
        X, D = LX + e / 2, TY - FY
        ext = [rbox((-X, 0, (ZB + ZC) / 2), (e, D, h)), rbox((X, 0, (ZB + ZC) / 2), (e, D, h)), rbox((0, 0, ZC + .04), (2 * X + .34, D + .26, .12), .04), rbox((0, 0, ZC + .13), (2 * X + .18, D + .12, .07), .03),
               rbox((0, 0, ZB - .03), (2 * X + .26, D + .16, .13), .04)]
        for x in (-1.36, 1.36):
            for y in (-.60, .60):
                v, f = E.torno([(.075, 0), (.10, .03), (.085, .10), (.13, .30), (.16, .46)], 28)
                ext.append((v + np.array((x, y, 0)), f))
        s.ext = Viva("arm_e", *soma(ext), s.m, liso=40)
        cl = .04
        dentro = [rbox((0, TY - .03, (ZB + ZC) / 2), (2 * LX, .05, h)), rbox((0, 0, PISO - .06), (2 * LX, D - .02, .08)), rbox((0, 0, ZC - .05), (2 * LX, D - .02, .07))]
        dentro += [rbox((l * (LX - .012), 0, (ZB + ZC) / 2), (.03, D - .03, h - .1)) for l in (-1, 1)]
        s.den = Viva("arm_d", *soma(dentro), M["madeira"], liso=40)
        v, f = E.tubos(np.c_[np.linspace(-LX, LX, 24), np.zeros(24), np.full(24, VARAO)], .052, 20, ref=(0, 0, 1))
        pe = [(v, f)]
        for l in (-1, 1):
            v, f = E.torno([(.10, 0), (.10, .03), (.07, .05)], 24)
            pe.append((np.c_[l * (LX - v[:, 2]), v[:, 0], VARAO + v[:, 1]], f))
        s.var = Viva("arm_v", *soma(pe), M["latao"], liso=50)
        # portas: a da esquerda no espaço da dobradiça, a da direita é espelho
        w, zb, zt, g = LX + e - .012, ZB + .06, ZC - .035, .085
        z = (zb + zt) / 2
        pt = [rbox((w / 2, -g / 2, z), (w, g, zt - zb), .02)]
        for z0, z1 in ((zb + .20, zb + 1.35), (zb + 1.60, zt - .20)):
            for yy in (-g - .012, .012):
                pt += [rbox((w / 2, yy, z0), (w - .36, .05, .07), .02), rbox((w / 2, yy, z1), (w - .36, .05, .07), .02), rbox((.18, yy, (z0 + z1) / 2), (.07, .05, z1 - z0), .02), rbox((w - .18, yy, (z0 + z1) / 2), (.07, .05, z1 - z0), .02)]
        V, F = soma(pt)
        v, f = E.torno([(.03, 0), (.03, .07), (.085, .09), (.10, .13), (.085, .175), (.03, .19)], 28)
        kn = np.c_[v[:, 0] + w - .09, -g - v[:, 2], v[:, 1] + 2.55]
        s.por, s.pux = [], []
        for l in (1, -1):
            s.por.append((l, Viva("porta", V * (l, 1, 1), F if l > 0 else [q[::-1] for q in F], s.m, liso=40)))
            s.pux.append((l, Viva("puxador", kn * (l, 1, 1), f if l < 0 else [q[::-1] for q in f], M["latao"], liso=60)))
        s.v = [s.ext, s.den, s.var, *[p for _, p in s.por], *[p for _, p in s.pux]]

    @staticmethod
    def deforma(V, am=1.0, bx=0.0, by=0.0, inc=0.0, zi=2.6, li=.9):
        V = np.array(V, float)
        u = V[:, 2] / ZC
        g = 1 + inc * np.exp(-((V[:, 2] - zi) / li) ** 2) + (1 / math.sqrt(am) - 1)
        V[:, 0] *= g
        V[:, 1] *= g
        V[:, 0] += bx * u ** 2
        V[:, 1] += by * u ** 2
        V[:, 2] = V[:, 2] * am - (abs(bx) + abs(by)) * .10 * u ** 2
        return V

    def poe(s, abre=(111, 111), verde=0.0, **d):
        k = clamp(verde)
        a, b = np.array((.50, .445, .36)), np.array((.125, .30, .03))
        s.m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*(a * (1 - k) + b * k), 1)
        for v in (s.ext, s.den, s.var):
            v.poe(s.deforma(v.V, **d) if d else v.V)
        for l, v in (*s.por, *s.pux):
            t = math.radians(abre[0 if l > 0 else 1])
            c, n = math.cos(t), math.sin(t)
            x, y = v.V[:, 0] * l, v.V[:, 1]
            W = np.c_[l * (-(LX + .11) + x * c + y * n), FY - .005 - x * n + y * c, v.V[:, 2]]
            v.poe(s.deforma(W, **d) if d else W)


# ---------------------------------------------------------------- camisetas
UV = lambda p: np.c_[(p[:, 0] + 1.35) / 2.7, 1 - (.15 - p[:, 1]) / 2.5]


def _uv(me, uv):
    l = me.uv_layers.new(name="uv")
    ix = np.empty(len(me.loops), "i4")
    me.loops.foreach_get("vertex_index", ix)
    l.data.foreach_set("uv", uv[ix].astype("f4").ravel())


class Camisas:
    COR = ("sol", "listra", "onda", "suja")

    def __init__(s, M):
        d = np.load(AQUI / "panos.npz")
        s.p, s.calma = d["p"].astype("f4") / 3000, d["calma"].astype("f4") / 3000
        s.plano, s.tri = d["plano"], d["tri"].astype(int)
        s.v = []
        for m, c in enumerate(s.COR):
            v = Viva("camisa", s.p[0, m], s.tri, M["c_" + c])
            _uv(v.o.data, UV(s.plano))
            q = v.o.modifiers.new("s", "SUBSURF")
            q.levels = q.render_levels = 2
            s.v.append(v)
        s.cab = [Cabide(M) for _ in range(4)]

    def em(s, m, t):
        q = clamp(t * 30, 0, len(s.p) - 1)
        i = int(q)
        return s.p[i, m] * (1 - q + i) + s.p[min(i + 1, len(s.p) - 1), m] * (q - i)

    def poe(s, t, quais=(0, 1, 2, 3)):
        for m in quais:
            s.v[m].poe(s.em(m, t))
            s.cab[m].poe(S.cabide(m, t), m < 3 and t > S.FALHA[m] + .1)

    def recortes(s, M, cores, n):
        """Malhas paradas (amassadas, de verdade) pra voar; origem no meio."""
        out = []
        for k in range(n):
            m = k % 3
            q = int(S.FALHA[m] * 30) + (6, 11, 15, 19, 24)[k % 5]
            V = s.p[min(q, len(s.p) - 1), m]
            V = V - V.mean(0)
            o = obj("rec", [tuple(float(c) for c in v) for v in V], [tuple(int(i) for i in f) for f in s.tri], M["c_" + cores[k % len(cores)]], 180)
            _uv(o.data, UV(s.plano))
            x = o.modifiers.new("s", "SUBSURF")
            x.levels = x.render_levels = 1
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            me.shade_smooth()
            bpy.data.objects.remove(o)
            out.append(me)
        return out


class Cabide:
    def __init__(s, M):
        s.r = vazio("cabide")
        s.r.rotation_mode = "QUATERNION"
        a = np.linspace(math.radians(-15), math.radians(215), 22)
        g = [(.082 * math.cos(x), 0, .082 * math.sin(x)) for x in a] + [(-.03, 0, -.12), (0, 0, -.17), (0, 0, -.33)]
        c = S.CAIDA
        ba = [(x, 0, -c - .045 - .20 * (abs(x) / .62) ** 1.25) for x in np.linspace(-.62, .62, 25)]
        s.p = [K.tubo("gan", g, .014, M["latao"], s.r), K.tubo("bar", ba, .032, M["madeira"], s.r), K.tubo("bar2", [(-.57, 0, -c - .22), (.57, 0, -c - .22)], .017, M["madeira"], s.r)]

    def poe(s, c, vazio_=False):
        (x, y, z), g, tb = c
        for o in s.p:
            o.hide_render = False
        s.r.location, s.r.rotation_quaternion = (x, y, z), qz(g) @ qy(tb)
        for o in s.p[1:]:                               # dentro da camiseta fica fininho, senão fura o ombro
            o.scale.y = 1 if vazio_ else .35


# ---------------------------------------------------------------- sachê
SW, SH, ST = .64, .94, -.17            # largura, altura e topo do papel (origem = eixo do varão)


class Sache:
    def __init__(s, M, cor):
        nx, nz = 17, 27
        V, F, I, uv = [], [], [], []
        for l in (-1, 1):
            b = len(V)
            for j in range(nz):
                for i in range(nx):
                    u, v = 2 * i / (nx - 1) - 1, 2 * j / (nz - 1) - 1
                    g = (1 - min(1, abs(u) / .96) ** 5) * (1 - min(1, abs(v) / .93) ** 7)
                    V.append((u * SW / 2, l * (.003 + .034 * max(0, g) + .004 * max(0, g) * math.sin(u * 7 + v * 4)), ST - SH / 2 + v * SH / 2))
                    uv.append((.5 + u / 2, .5 + v / 2))
            for j in range(nz - 1):
                for i in range(nx - 1):
                    f = (b + j * nx + i, b + j * nx + i + 1, b + (j + 1) * nx + i + 1, b + (j + 1) * nx + i)
                    F.append(f if l < 0 else f[::-1])
                    I.append(0 if l < 0 else 1)
        a = nx * nz
        for i in range(nx - 1):
            for j in (0, nz - 1):
                k = j * nx + i
                F.append((k, k + 1, a + k + 1, a + k)[::(1 if j else -1)])
                I.append(1)
        for j in range(nz - 1):
            for i in (0, nx - 1):
                k = j * nx + i
                F.append((k, k + nx, a + k + nx, a + k)[::(-1 if i else 1)])
                I.append(1)
        s.v = Viva("sache", V, F, [M["s_" + cor], M["v_" + cor]], I, 50)
        _uv(s.v.o.data, np.array(uv))
        r = .125
        g = np.array([(r * math.cos(x), 0, r * math.sin(x)) for x in np.linspace(math.radians(-62), math.radians(228), 30)] + [(-.045, 0, -.135), (-.012, 0, -.165), (0, 0, -.21)])
        g[:, 2] -= .0
        s.g = Viva("gancho", *E.tubos(g, np.full(len(g), .030), 12, achata=.45, ref=(0, 1, 0)), M["gancho"])

    def poe(s, loc, q=Quaternion(), esc=1.0, dobra=0.0, torce=0.0, pe=False, am=1.0):
        """Origem no varão (pe=False) ou na base em pé (pe=True). `dobra` curva o papel pra trás (+) ou pra frente (-)."""
        R = np.array(q.to_matrix())
        for o in (s.v, s.g):
            V = np.array(o.V)
            h = V[:, 2] - (ST - SH) if pe else -V[:, 2]
            L = SH + .3
            if abs(dobra) > 1e-4:
                a = dobra * h / L
                along = np.sin(a) * L / dobra
                off = (1 - np.cos(a)) * L / dobra
            else:
                a, along, off = h * 0, h, h * 0
            y = V[:, 1]
            sg = 1 if pe else -1
            V[:, 1] = off + y * np.cos(a)
            V[:, 2] = sg * (along - y * np.sin(a))
            if torce:
                t = torce * h / L
                x, y = V[:, 0].copy(), V[:, 1].copy()
                V[:, 0], V[:, 1] = x * np.cos(t) - y * np.sin(t), x * np.sin(t) + y * np.cos(t)
            V *= np.array((1 / math.sqrt(am), 1 / math.sqrt(am), am)) * esc
            o.poe(V @ R.T + np.array(loc))


# ---------------------------------------------------------------- meia fantoche
class Meia:
    NL, NA = 96, 40

    def __init__(s, M):
        a = np.arange(s.NA) * TAU / s.NA
        s.a = a
        V = np.zeros((s.NL * s.NA, 3)) + np.arange(s.NL * s.NA)[:, None] * 1e-4
        F = [(i * s.NA + j, i * s.NA + (j + 1) % s.NA, (i + 1) * s.NA + (j + 1) % s.NA, (i + 1) * s.NA + j) for i in range(s.NL - 1) for j in range(s.NA)]
        F += [tuple(range((s.NL - 1) * s.NA, s.NL * s.NA)), tuple(reversed(range(s.NA)))]
        s.v = Viva("meia", V, F, M["meia"])
        c = s.v.o.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
        u = np.repeat(np.linspace(0, 1, s.NL), s.NA)
        an = np.tile(a, s.NL)
        C = np.tile(np.array((.58, .50, .33)), (len(u), 1))
        C[(u > .14) & (u < .44) & ((u * 15.0) % 1 < .5)] = (.045, .20, .17)
        C[(u < .12)] = (.045, .20, .17)
        C[u > .87] = (.36, .07, .02)
        C[(((u - .51) / .10) ** 2 + ((np.angle(np.exp(1j * an))) / 1.25) ** 2) < 1] = (.36, .07, .02)
        m = .5 + .5 * np.sin(u * 31 + 3 * np.sin(an * 2)) * np.sin(an * 3 + u * 17)
        k = (np.clip(m - .62, 0, 1) * 1.5)[:, None]
        C = C * (1 - k) + np.array((.13, .12, .02)) * k
        fu = (((u - .90) / .022) ** 2 + ((np.angle(np.exp(1j * (an - 1.2)))) / .42) ** 2) < 1       # furo no dedão
        C[fu] = (.012, .009, .006)
        c.data.foreach_set("color", np.c_[C, np.ones(len(C))].astype("f4").ravel())
        s.olho = []
        for _ in range(2):
            v, f = E.torno([(.001, .034), (.05, .030), (.075, .012), (.078, 0), (.07, -.01)], 28)
            o = E.junta("olho", [(v, f)], M["botao"], None, 60)
            w, g = E.torno([(.001, .012), (.016, .009), (.02, 0)], 16)
            b = E.junta("olhob", [(w + np.array((.025, .03, .030)), g)], M["brilho"], o, 180)
            o.rotation_mode = "QUATERNION"
            s.olho.append((o, b))

    def poe(s, loc, giro=0.0, inc=0.0, alt=1.0, cai=0.0, esc=1.0, murcha=0.0):
        """Em pé no cano, pé virado pra -x. `inc` inclina o corpo, `cai` baixa o bico, `murcha` achata tudo."""
        n = s.NL
        u = np.linspace(0, 1, n)
        # direção do eixo ao longo do comprimento: sobe, dobra no calcanhar, vira bico
        d0 = math.pi / 2 - inc * .4 + (murcha * .5) * np.sin(u * 9)
        fim = math.pi * .97 + cai
        k = np.array([suave(x) for x in np.clip((u - .40) / .22, 0, 1)])
        base = d0 - inc * np.clip(u / .5, 0, 1)
        an = base * (1 - k) + fim * k
        ds = 2.0 / n * np.where(u < .45, alt, 1.0)
        X = np.cumsum(np.cos(an) * ds)
        Z = np.cumsum(np.sin(an) * ds)
        r = .225 + .060 * np.exp(-((u - .52) / .08) ** 2) + .045 * np.exp(-((u - .86) / .12) ** 2) - .015 * np.exp(-((u - .30) / .10) ** 2)
        r = r * np.sqrt(np.clip(1 - np.clip((u - .90) / .105, 0, 1) ** 2.4, .0004, 1)) / math.sqrt(alt)
        r = r * (1 + .045 * (u < .12))
        T = np.c_[np.cos(an), np.zeros(n), np.sin(an)]
        N = np.c_[-np.sin(an), np.zeros(n), np.cos(an)]          # no bico aponta pra baixo/cima
        ca, sa = np.cos(s.a), np.sin(s.a)
        rib = 1 + .03 * np.cos(s.a * 14)[None] * (u < .13)[:, None]
        rug = 1 + (.05 * murcha + .018) * np.sin(u * 46)[:, None] * (ca[None] * .5 + .5)
        rr = r[:, None] * rib * rug
        V = np.c_[X, np.zeros(n), Z][:, None] + N[:, None] * (rr * ca[None])[..., None] * (1 - .35 * murcha) + np.array((0, 1, 0)) * (rr * sa[None] * (1 + .25 * murcha))[..., None]
        R = np.array(qz(giro).to_matrix()) * esc
        W = V.reshape(-1, 3) @ R.T + np.array(loc)
        s.v.poe(W)
        i = int(.70 * n)
        for (o, b), l in zip(s.olho, (-1, 1)):
            nn = -N[i] * .74 + np.array((0, l * .67, 0))
            p = np.array((X[i], 0, Z[i])) + nn * r[i] * 1.0
            o.hide_render = b.hide_render = False
            o.location = R @ p + np.array(loc)
            o.rotation_quaternion = (qz(giro) @ Vector(nn)).to_track_quat("Z", "Y")
            o.scale = (esc * .95,) * 3
        return Vector(R @ np.array((X[-1], 0, Z[-1])) + np.array(loc))


def mala(M):
    return E.mala(M)
