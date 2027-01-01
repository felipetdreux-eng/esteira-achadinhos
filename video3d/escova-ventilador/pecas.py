"""Peças da escova de frestas (formato absurdo): Ventilador (grade, pás, base), PoGrade (poeira que a escova vai arrancando),
Escova (cerdas em Curves que entortam), Tufos (bolinhas de poeira), Dunas (deserto por parâmetro), Camelo (peludo, anda, mastiga e vira a cabeça), Baforada."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("pecas_nec", Path(__file__).resolve().parents[1] / "necessaire" / "pecas.py")
N = importlib.util.module_from_spec(_e)
_e.loader.exec_module(N)
B, H, K = N.B, N.H, N.K
clamp, suave, sai, mola, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mola, B.mat, B.obj, K.vazio
TAU = math.tau
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
LONGE = np.array((0, 0, -60.0))

R, HC = 1.05, np.array((0, 0, 2.05))      # raio da grade e centro dela (com a base na origem)
NW = 72
RH = .25
sup = lambda r: -(.17 + .10 * (1 - (np.asarray(r) / R) ** 3))      # y da grade da frente


def junta(nome, partes, m, pai=None, liso=40):
    V, F = [], []
    for v, f in partes:
        b = len(V)
        V += [tuple(x) for x in np.asarray(v, float)]
        F += [tuple(int(b + i) for i in q) for q in f]
    o = obj(nome, V, F, m, liso)
    o.parent = pai
    return o


def tubos(P, r, lados=8, fecha=False, tampa=True, achata=None, ref=(0, 1, 0)):
    """Tubos varridos: P (k,3), r escalar ou (k,). Devolve (V, F)."""
    P = np.asarray(P, float)
    k = len(P)
    r = np.broadcast_to(r, (k,))
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if fecha else np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    e1 = np.cross(T, ref)
    e1 /= np.maximum(np.linalg.norm(e1, axis=1), 1e-6)[:, None]
    e2 = np.cross(T, e1)
    a = np.arange(lados) * TAU / lados
    ax = 1 if achata is None else achata
    V = (P[:, None] + (e1[:, None] * np.cos(a)[None, :, None] * ax + e2[:, None] * np.sin(a)[None, :, None]) * r[:, None, None]).reshape(-1, 3)
    F = [(i * lados + j, i * lados + (j + 1) % lados, ((i + 1) % k) * lados + (j + 1) % lados, ((i + 1) % k) * lados + j) for i in range(k if fecha else k - 1) for j in range(lados)]
    if tampa and not fecha:
        F += [tuple(reversed(range(lados))), tuple(range((k - 1) * lados, k * lados))]
    return V, F


def torno(perfil, n=72, eixo="z", c=(0, 0, 0)):
    """Perfil [(raio, altura)] girado em volta do eixo."""
    a = np.arange(n) * TAU / n
    V = []
    for r, h in perfil:
        x, y = r * np.cos(a), r * np.sin(a)
        V.append(np.c_[x, y, x * 0 + h] if eixo == "z" else np.c_[x, x * 0 + h, y])
    k = len(perfil)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]
    F += [tuple(reversed(range(n))), tuple(range((k - 1) * n, k * n))]
    return np.concatenate(V) + np.array(c), F


def arruma(o):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    return o


def fios(nome, n, k, raio, m, pai=None):
    c = bpy.data.hair_curves.new(nome)
    c.add_curves([k] * n)
    c.materials.append(m)
    o = bpy.data.objects.new(nome, c)
    bpy.context.collection.objects.link(o)
    a = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")
    a.data.foreach_set("value", np.broadcast_to(raio, (n, k)).astype("f4").ravel())
    o.parent = pai
    return o


def poe_fios(o, Q):
    o.data.position_data.foreach_set("vector", Q.astype("f4").ravel())
    o.data.update_tag()


def afina(k, r, ponta=.35):
    return r * np.linspace(1, ponta, k)


def materiais():
    M = {}
    M["branco"] = mat("branco", (.80, .80, .78), .28, Coat_Weight=.4, Coat_Roughness=.12)
    M["pa"] = mat("pa", (.150, .040, .022), .16, Coat_Weight=.7, Coat_Roughness=.06)
    M["cinza"] = mat("cinza", (.33, .34, .35), .4)
    M["preto"] = mat("preto", (.011, .011, .013), .26, Coat_Weight=.6, Coat_Roughness=.12)
    M["alu"] = mat("alu", (.30, .315, .335), .30, Metallic=.60, Coat_Weight=.2)
    M["cerda"] = mat("cerda", (.010, .010, .012), .38)
    M["po"] = mat("po", (.345, .255, .165), .95, Sheen_Weight=.25)
    M["pog"] = mat("pog", (.330, .270, .205), .95, Sheen_Weight=.3)
    M["poa"] = mat("poa", (.50, .365, .235), .95)
    M["areia"] = m = mat("areia", (.345, .250, .158), .95, Sheen_Weight=.15)
    H_ = m.node_tree
    co, tx, bu = H_.nodes.new("ShaderNodeTexCoord"), H_.nodes.new("ShaderNodeTexNoise"), H_.nodes.new("ShaderNodeBump")
    tx.inputs["Scale"].default_value, tx.inputs["Detail"].default_value = 34, 5
    H_.links.new(co.outputs["Object"], tx.inputs["Vector"])
    H_.links.new(tx.outputs[0], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .5, .03
    H_.links.new(bu.outputs[0], H_.nodes["Principled BSDF"].inputs["Normal"])
    M["pelo"] = mat("pelo", (.400, .225, .095), .85, Sheen_Weight=.3)
    M["pele"] = mat("pele", (.300, .165, .070), .9)
    M["pelo2"] = mat("pelo2", (.170, .092, .042), .85)
    M["olho"] = mat("olho", (.010, .006, .004), .04, Coat_Weight=1.0, Coat_Roughness=.02)
    M["brilho"] = mat("brilho", (1, 1, 1), .3, Emission_Color=(1, 1, 1, 1), Emission_Strength=1.2)
    M["mala"] = mat("mala", (.300, .018, .016), .34, Coat_Weight=.5, Coat_Roughness=.15)
    M["couro"] = mat("courom", (.50, .30, .12), .5)
    M["latao"] = mat("latao", (.75, .50, .18), .25, Metallic=.8)
    M["veludo"] = mat("veludo", (.62, .085, .035), .75, Sheen_Weight=.6, Sheen_Roughness=.4)
    M["pe"] = mat("pesofa", (.35, .17, .07), .4)
    m = bpy.data.materials.new("bafo")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    Nn = lambda t: nt.nodes.new("ShaderNode" + t)
    at, sp, out, tr, em, mx = Nn("Attribute"), Nn("SeparateColor"), Nn("OutputMaterial"), Nn("BsdfTransparent"), Nn("Emission"), Nn("MixShader")
    at.attribute_name = "fu"

    def conta(op, a, b=None):
        n = Nn("Math")
        n.operation = op
        for i, x in enumerate((a, b)):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            elif x is not None:
                nt.links.new(x, n.inputs[i])
        return n.outputs[0]
    nt.links.new(at.outputs["Color"], sp.inputs[0])
    u, v = conta("SUBTRACT", sp.outputs[0], .5), conta("SUBTRACT", sp.outputs[1], .5)
    d = conta("SQRT", conta("ADD", conta("MULTIPLY", u, u), conta("MULTIPLY", v, v)))
    q = conta("MAXIMUM", conta("SUBTRACT", 1.0, conta("MULTIPLY", d, 2.0)), 0.0)
    no, cb = Nn("TexNoise"), Nn("CombineXYZ")
    for i, x in enumerate((sp.outputs[0], sp.outputs[1], conta("MULTIPLY", at.outputs["Alpha"], 40.0))):
        nt.links.new(x, cb.inputs[i])
    nt.links.new(cb.outputs[0], no.inputs["Vector"])
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 3.2, 5
    ru = conta("MAXIMUM", conta("SUBTRACT", conta("MULTIPLY", no.outputs[0], 2.6), .55), 0.0)
    a = conta("MINIMUM", conta("MULTIPLY", conta("MULTIPLY", conta("POWER", q, 1.4), sp.outputs[2]), ru), .85)
    em.inputs[0].default_value, em.inputs[1].default_value = (.72, .56, .38, 1), .95
    for x, y in ((a, mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (em.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs[0])):
        nt.links.new(x, y)
    M["bafo"] = m
    return M


# ------------------------------------------------------------ ventilador
def arame(th, r, frente=True):
    y = sup(r) if frente else .30 - sup(r) * .9
    return np.stack([r * np.cos(th), y * np.ones_like(r), r * np.sin(th)], -1)


class Ventilador:
    def __init__(s, M):
        s.r = vazio("vent")
        s.cab = vazio("vcab", s.r)
        s.cab.location = HC
        s.helice = vazio("helice", s.cab)
        s.helice.location = (0, .09, 0)
        rr = np.linspace(RH - .02, R, 16)
        arm = [tubos(arame(TAU * i / NW, rr), .0085, 6, ref=(.3, .2, .9)) for i in range(NW)]
        arm += [tubos(arame(TAU * i / NW, rr, False), .0085, 6, ref=(.3, .2, .9)) for i in range(0, NW, 2)]
        th = np.linspace(0, TAU, 120, endpoint=False)
        for q, e in ((.56, .0095), (.80, .0095)):
            for fr in (True, False):
                p = arame(th, np.full(120, q * R), fr)
                p[:, 1] += .010 if fr else -.01
                arm.append(tubos(p, e, 6, True))
        s.pecas = [junta("arames", arm, M["branco"], s.cab, 60)]
        aro = np.c_[(R + .012) * np.cos(th), th * 0, (R + .012) * np.sin(th)]
        s.pecas.append(junta("aro", [tubos(aro + (0, sup(R) + .0, 0), .030, 12, True), tubos(aro + (0, .30 - sup(R) * .9, 0), .026, 12, True),
                                     torno([(R + .004, sup(R)), (R + .030, sup(R) + .02), (R + .030, .42), (R + .004, .44)], 120, "y")][:2], M["branco"], s.cab, 60))
        s.pecas.append(arruma(junta("miolo", [torno([(.02, -.345), (.13, -.340), (.20, -.325), (.245, -.300), (.265, -.262), (.262, -.235), (.10, -.23)], 64, "y")], M["branco"], s.cab, 60)))
        s.pecas.append(arruma(junta("miolo2", [torno([(.02, -.358), (.105, -.354), (.118, -.342), (.118, -.33)], 64, "y")], M["cinza"], s.cab, 40)))
        s.pecas.append(arruma(junta("motor", [torno([(.25, .36), (.34, .42), (.36, .60), (.33, .80), (.22, .92), (.04, .95)], 64, "y")], M["branco"], s.cab, 50)))
        s.pecas.append(arruma(junta("poste", [tubos([(0, .55, .10), (0, .55, 1.0), (0, .55, 2.0)], [.105, .085, .085], 32, ref=(1, 0, 0)),
                                              torno([(.60, 0), (.64, .02), (.64, .07), (.60, .12), (.30, .17), (.16, .22), (.13, .34), (.10, .36)], 96, "z", (0, .40, 0))], M["branco"], s.r, 40)))
        b = [torno([(.045, .155), (.045, .20), (.038, .208)], 24, "z", (x, -.05 + .012 * abs(x) * 10, -.02)) for x in (-.18, -.06, .06, .18)]
        s.pecas.append(junta("botoes", b, M["cinza"], s.r, 40))
        # pás
        V, F, nr, na = [], [], 18, 14
        for p in range(4):
            b0 = len(V)
            for lado in (-1, 1):
                for i in range(nr):
                    u = i / (nr - 1)
                    q = .15 + (R * .88 - .15) * u
                    ab = .34 + .52 * math.sin(math.pi * min(1, u * .62 + .05))
                    cap = 1 - .55 * max(0, (u - .80) / .20) ** 2
                    for j in range(na):
                        v = 2 * j / (na - 1) - 1
                        a = TAU * p / 4 + .5 * ab * v * cap * (.42 / (q + .18) + .55) + .25 * u
                        V.append((q * math.cos(a), .09 * v * (1 - .35 * u) + lado * .007, q * math.sin(a)))
            g = nr * na
            for l in (0, 1):
                F += [tuple(b0 + l * g + x for x in ((i * na + j, i * na + j + 1, (i + 1) * na + j + 1, (i + 1) * na + j) if l else (i * na + j, (i + 1) * na + j, (i + 1) * na + j + 1, i * na + j + 1))) for i in range(nr - 1) for j in range(na - 1)]
            bd = [(i, 0) for i in range(nr)] + [(nr - 1, j) for j in range(1, na)] + [(i, na - 1) for i in range(nr - 2, -1, -1)] + [(0, j) for j in range(na - 2, 0, -1)]
            ix = [b0 + i * na + j for i, j in bd]
            F += [(ix[q], ix[(q + 1) % len(ix)], ix[(q + 1) % len(ix)] + g, ix[q] + g) for q in range(len(ix))]
        s.pas = [arruma(obj("pas", V, F, M["pa"], 50)), arruma(junta("cubo", [torno([(.03, -.15), (.13, -.14), (.17, -.10), (.17, .12)], 48, "y")], M["pa"], None, 50))]
        for o in s.pas:
            o.parent = s.helice
        s.pecas += s.pas

    def gira(s, a):
        s.helice.rotation_quaternion = Quaternion((0, 1, 0), a)


class PoGrade:
    """Poeira presa na grade da frente. prog 0..1 = quanto da volta a escova já limpou (sentido horário, a partir do alto)."""
    T0 = math.pi / 2

    def __init__(s, M, cab, n=34000, sem=4):
        g = np.random.default_rng(sem)
        k = s.k = 8
        w = g.integers(0, NW, n)
        r = RH + (R - RH) * g.random(n) ** .62
        # chumaços: a poeira se junta em alguns trechos
        fofo = .55 + .45 * np.sin(w * 1.7 + 5 * r) * np.sin(r * 9 + w * .6) + g.normal(0, .15, n)
        L = (.050 + .110 * np.clip(fofo, 0, 1.2)) * g.uniform(.6, 1.3, n)
        fica = g.random(n) < np.clip(.34 + .62 * fofo, .10, 1)              # falhas: dá pra ver arame e pá
        w, r, L, n = w[fica], r[fica], L[fica], int(fica.sum())
        th = TAU * w / NW
        p = arame(th, r)
        p += g.normal(0, .008, (n, 3))
        d = g.normal(0, 1, (n, 3)) * (1, .7, 1) + (0, -.55, -.35)
        d /= np.linalg.norm(d, axis=1)[:, None]
        Q = np.empty((n, k, 3))
        q = p.copy()
        for i in range(k):
            Q[:, i] = q
            d = d + g.normal(0, .75, (n, 3))
            d /= np.linalg.norm(d, axis=1)[:, None]
            q = q + d * (L / (k - 1))[:, None]
        # teias entre um arame e o outro
        nt = 4200
        w, r = g.integers(0, NW, nt), RH + (R - RH) * g.random(nt) ** .6
        a, b = arame(TAU * w / NW, r), arame(TAU * (w + 1) / NW, np.clip(r + g.normal(0, .06, nt), RH, R))
        u = np.linspace(0, 1, k)[None, :, None]
        W = a[:, None] * (1 - u) + b[:, None] * u + g.normal(0, .012, (nt, k, 3)) * np.sin(u * math.pi)
        W[:, :, 2] -= np.sin(u[..., 0] * math.pi) * g.uniform(0, .05, nt)[:, None]
        W[:, :, 1] -= np.sin(u[..., 0] * math.pi) * g.uniform(0, .03, nt)[:, None]
        s.Q = np.concatenate([Q, W])
        s.th = np.arctan2(s.Q[:, 0, 2], s.Q[:, 0, 0])
        s.j = g.normal(0, .010, len(s.Q))
        s.cai = g.random(len(s.Q))
        s.o = fios("agua_po", len(s.Q), k, afina(k, .0023, .5), M["pog"], cab)
        s.pecas = [s.o]

    def falta(s, prog):
        return ((s.T0 - s.th) % TAU) / TAU + s.j - prog

    def poe(s, prog, sopro=0.0, t=0.0, empurra=True):
        Q = s.Q.copy()
        u = np.linspace(0, 1, s.k)[None, :, None]
        if sopro:
            f = s.cai[:, None, None] * 6
            Q[:, :, 1:2] -= u ** 1.5 * sopro * (.05 + .03 * np.sin(t * 38 + f))
            Q[:, :, 0:1] += u ** 1.5 * sopro * .018 * np.sin(t * 31 + f * 2)
            Q[:, :, 2:3] += u ** 1.5 * sopro * .018 * np.sin(t * 27 + f * 3)
        if prog > 0:
            fa = s.falta(prog)
            if empurra:                                 # quem está na frente da escova deita
                w = np.clip(1 - fa / .035, 0, 1) * (fa > 0)
                tg = np.stack([np.sin(s.th), s.th * 0 - .9, -np.cos(s.th)], -1)
                Q += u * (w * .07)[:, None, None] * tg[:, None]
            Q[fa <= 0] = LONGE
        poe_fios(s.o, Q)


# ------------------------------------------------------------ escova
LE, ZC, ZS, ZB = 1.90, .84, .90, 1.56           # comprimento, gola, começo da tira, dobra da ponta
LC = .235                                       # cerda


def eixo_tira(z):
    """Linha da tira (x, z): reta e depois virada pra longe das cerdas."""
    z = np.asarray(z, float)
    d = np.maximum(z - ZB, 0)
    a = math.radians(17)
    s_ = d - .05 * (1 - np.exp(-d / .05))
    return -np.sin(a) * s_, z - d + d * math.cos(a) * 1.0 + 0 * d


class Escova:
    """Cabo em z (0 = ponta do cabo), cerdas pra +x."""

    def __init__(s, M):
        s.r = vazio("escova")
        z = np.linspace(0, ZC, 40)
        u = z / ZC
        x = -.050 * np.sin(u * math.pi * 1.0) * (1 - u * .3) + .018 * np.sin(u * TAU)
        r = np.interp(u, [0, .02, .06, .20, .45, .70, .90, 1], [.034, .062, .080, .096, .092, .074, .058, .056])
        cabo = tubos(np.c_[x, z * 0, z], r, 36, achata=.84, ref=(1, 0, 0))
        gola = torno([(.05, ZC - .035), (.092, ZC - .020), (.100, ZC), (.092, ZC + .020), (.055, ZC + .035), (.050, ZS + .05)], 48, "z")
        s.pecas = [arruma(junta("cabo", [cabo, gola], M["preto"], s.r, 50))]
        zz = np.linspace(ZS - .02, LE, 60)
        ex, ez = eixo_tira(zz)
        # perfil em U arredondado da tira
        sec = np.array(B.rr(.066, .074, .020, 5))
        T = np.gradient(np.c_[ex, ez], axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        V, n = [], len(sec)
        for (a, b), (tx, tz) in zip(np.c_[ex, ez], T):
            V += [(a + p * tz, q, b - p * tx) for p, q in sec]
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(59) for j in range(n)] + [tuple(reversed(range(n))), tuple(range(59 * n, 60 * n))]
        s.pecas.append(arruma(junta("tira", [(V, F)], M["alu"], s.r, 40)))
        g = np.random.default_rng(8)
        ncol, nfil = 430, 9
        zr = np.repeat(np.linspace(ZS + .03, LE - .012, ncol), nfil) + g.normal(0, .0012, ncol * nfil)
        yr = np.tile(np.linspace(-.024, .024, nfil), ncol) + g.normal(0, .0015, ncol * nfil)
        ex, ez = eixo_tira(zr)
        tx, tz = np.interp(zr, zz, T[:, 0]), np.interp(zr, zz, T[:, 1])
        s.n, s.k = len(zr), 6
        s.nx = np.c_[tz, tz * 0, -tx]                   # pra onde a cerda aponta
        s.tg = np.c_[tx, tz * 0, tz]
        s.b = np.c_[ex, yr, ez] + s.nx * .028
        s.comp = LC * g.uniform(.955, 1.0, s.n) * (1 + .018 * np.sin(zr * 23) * 0)
        tufo = np.repeat(g.normal(0, .020, ncol), nfil)
        s.ab = np.c_[g.normal(0, .016, s.n) + tufo, g.normal(0, .020, s.n) + yr * .8]
        s.ab[zr > LE - .03, 0] += .06
        s.z, s.f = zr, g.random(s.n)
        s.cerdas = fios("cerdas", s.n, s.k, afina(s.k, .0042, .65), M["cerda"], s.r)
        s.pecas.append(s.cerdas)
        s.dobra()

    def dobra(s, lado=0.0, treme=0.0, t=0.0, enc=0.0, onda=0.0):
        """lado = quanto a ponta vai pra +y; enc = amassa contra a superfície; onda = pente passando pelos arames."""
        u = np.linspace(0, 1, s.k)[None, :, None]
        l = lado + treme * np.sin(t * 60 + s.z * 14 + s.f * 1.5) + onda * np.sin(s.z * 40 + t * 90 + s.f * 2)
        l = np.broadcast_to(l, (s.n,))
        enc = np.broadcast_to(enc, (s.n,))
        ex = np.array((0, 1.0, 0))
        Q = s.b[:, None] + s.nx[:, None] * (s.comp * (1 - enc))[:, None, None] * u * (1 - .28 * np.clip(np.abs(l) / LC, 0, 1.2)[:, None, None] ** 2 * u)
        Q = Q + ex * (l + s.ab[:, 1] * 1.0)[:, None, None] * u ** 1.8 + s.tg[:, None] * (s.ab[:, 0])[:, None, None] * u ** 1.5
        poe_fios(s.cerdas, Q)

    def poe(s, loc, q, esc=1.0):
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, q, (esc,) * 3 if isinstance(esc, (int, float)) else esc


# ------------------------------------------------------------ poeira solta
class Tufos:
    """Bolinhas de poeira: cada uma é um novelo de fios. poe(P, E, ang) com E = raio (0 some)."""

    def __init__(s, M, nome, n, nh=70, k=6, sem=1, mat_="po", raio=.0040, mod=5):
        g = np.random.default_rng(sem)
        T = []
        for _ in range(mod):
            p = g.normal(0, 1, (nh, 3))
            p = p / np.linalg.norm(p, axis=1)[:, None] * g.random(nh)[:, None] ** .6 * .72
            d = g.normal(0, 1, (nh, 3))
            Q = np.empty((nh, k, 3))
            for i in range(k):
                Q[:, i] = p
                d = d + g.normal(0, .8, (nh, 3)) - p * .9
                d /= np.linalg.norm(d, axis=1)[:, None]
                p = p + d * .30
            T.append(Q * (1.1, .95, .88))
        s.T, s.n, s.nh, s.k = np.array(T)[np.arange(n) % mod], n, nh, k
        s.ax = g.normal(0, 1, (n, 3))
        s.ax /= np.linalg.norm(s.ax, axis=1)[:, None]
        s.g = g.random((n, 8))
        s.o = fios("agua_tf" + nome, n * nh, k, afina(k, raio, .5), M[mat_])
        s.pecas = [s.o]

    def poe(s, P, E, ang):
        a = np.asarray(ang)[:, None, None, None]
        ax = s.ax[:, None, None, :]
        c, si = np.cos(a), np.sin(a)
        V = s.T
        V = V * c + np.cross(np.broadcast_to(ax, V.shape), V) * si + ax * (V * ax).sum(-1, keepdims=True) * (1 - c)
        E = np.asarray(E)
        Q = P[:, None, None, :] + V * E[:, None, None, None]
        Q[E <= 1e-4] = LONGE
        poe_fios(s.o, Q.reshape(-1, s.k, 3))


class Baforada:
    """Nuvens de poeira em plaquinhas; lista de (ponto, tamanho, força, semente)."""

    def __init__(s, M):
        s.o = bpy.data.objects.new("agua_bafo", bpy.data.meshes.new("agua_bafo"))
        bpy.context.collection.objects.link(s.o)
        s.o.data.materials.append(M["bafo"])
        s.o.visible_shadow = False
        s.pecas = [s.o]

    def poe(s, L, cam):
        q = cam.rotation_quaternion
        cx, cy = np.array(q @ Vector((1, 0, 0))), np.array(q @ Vector((0, 1, 0)))
        V, C = [], []
        for p, T, al, sem in L:
            if al <= .01:
                continue
            an = sem * 50
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                e = (cx * (sx * math.cos(an) - sy * math.sin(an)) + cy * (sx * math.sin(an) + sy * math.cos(an))) * T / 2
                V.append(np.asarray(p) + e)
                C.append(((sx + 1) / 2, (sy + 1) / 2, al, sem))
        me = s.o.data
        me.clear_geometry()
        s.o.hide_render = not V
        if V:
            me.from_pydata([tuple(v) for v in V], [], [tuple(range(k, k + 4)) for k in range(0, len(V), 4)])
            me.color_attributes.new("fu", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.array(C, "f4").ravel())


# ------------------------------------------------------------ deserto
def alto(x, y):
    """Altura do deserto cheio."""
    def duna(cx, cy, rx, ry, h, torto=0.0):
        sx = (x - cx) / rx
        c = cy + torto * sx + .22 * np.sin(x * 1.3 + cx * 3)          # linha da crista
        d = y - c
        p = np.where(d < 0, np.exp(-(d / ry) ** 2), np.clip(1 - d / (ry * .75), 0, 1) ** 1.3)
        return h * p * np.exp(-np.abs(sx) ** 2.4)
    z = .34 + .10 * np.sin(x * .9 + .6) * np.cos(y * .8)
    z = z + duna(.2, .35, 2.3, 1.35, .52, .25) + duna(-1.9, 2.6, 2.0, 1.5, 1.20, .3) + duna(1.9, 3.0, 2.2, 1.6, 1.55, -.35)
    z = z + duna(1.5, -.9, 1.1, .8, .20, .2) + duna(-1.6, -1.2, 1.3, .8, .22, -.2)
    return z


def rugas(x, y):
    return .011 * np.sin(21 * (y + .16 * np.sin(x * 2.1 + .7) + .07 * np.sin(x * 5.3 + y * 2)))


class Dunas:
    NX, NY = 260, 330

    def __init__(s, M, nf=80000):
        x, y = np.meshgrid(np.linspace(-4.6, 4.6, s.NX), np.concatenate([np.linspace(-9.5, -3.6, 50), np.linspace(-3.58, 4.05, s.NY - 50)]), indexing="ij")
        s.x, s.y = x.ravel(), y.ravel()
        F = [(i * s.NY + j, (i + 1) * s.NY + j, (i + 1) * s.NY + j + 1, i * s.NY + j + 1) for i in range(s.NX - 1) for j in range(s.NY - 1)]
        s.o = obj("agua_dunas", np.c_[s.x, s.y, s.x * 0].tolist(), F, M["areia"], 180)
        g = np.random.default_rng(12)
        k = s.k = 4
        rx, ry = g.uniform(-3.0, 3.0, nf), g.uniform(-7.2, 3.6, nf)
        d = g.normal(0, 1, (nf, 3)) + (0, -.3, .9)
        Q = np.zeros((nf, k, 3))
        L = g.uniform(.02, .062, nf)
        for i in range(1, k):
            d /= np.linalg.norm(d, axis=1)[:, None]
            Q[:, i] = Q[:, i - 1] + d * (L / (k - 1))[:, None]
            d = d + g.normal(0, .6, (nf, 3))
        s.fq, s.fx, s.fy = Q, rx, ry
        s.f = fios("agua_fdunas", nf, k, afina(k, .0030, .5), M["poa"])
        s.pecas = [s.o, s.f]

    @staticmethod
    def z(x, y, k, t=0.0):
        """k de 0 (chão limpo) a 1 (deserto)."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        # brota do centro pra fora
        d = np.hypot(x * .8, y * .6)
        q = np.clip(k * 1.55 - .55 * np.clip(d / 3.4, 0, 1), 0, None)
        q = np.where(q < 1, sm(q), 1 + (q - 1) * .0) * (1 + max(0, k - 1))
        return alto(x, y) * q + rugas(x + .25 * t, y - .12 * t) * np.clip(q * 1.5, 0, 1) - .035 * (1 - np.clip(q * 4, 0, 1))

    def poe(s, k, t=0.0):
        if k <= 0:
            for o in s.pecas:
                o.hide_render = True
            return
        for o in s.pecas:
            o.hide_render = False
        s.o.data.vertices.foreach_set("co", np.c_[s.x, s.y, s.z(s.x, s.y, k, t)].astype("f4").ravel())
        s.o.data.update()
        b = np.c_[s.fx, s.fy, s.z(s.fx, s.fy, k, t) - .004]
        b[b[:, 2] < .012] = LONGE
        poe_fios(s.f, s.fq + b[:, None])


# ------------------------------------------------------------ camelo
def capsula(a, b, ra, rb, n=9, ach=(1, 1, 1)):
    a, b = np.array(a, float), np.array(b, float)
    return [(a + (b - a) * i / (n - 1), (ra + (rb - ra) * i / (n - 1)), ach) for i in range(n)]


def funde(nome, bolas, m, vox=.022, suaviza=6):
    """Bolas soltas viram uma malha só (remesh)."""
    a, V, F = np.arange(20) * TAU / 20, [], []
    for c, r, ach in bolas:
        ach = np.array(ach)
        b = len(V)
        for i in range(13):
            e = -math.pi / 2 + math.pi * i / 12
            V += [tuple(c + np.array((math.cos(e) * math.cos(q), math.cos(e) * math.sin(q), math.sin(e))) * r * ach * (1 if 0 < i < 12 else 1)) for q in a]
        F += [(b + i * 20 + j, b + i * 20 + (j + 1) % 20, b + (i + 1) * 20 + (j + 1) % 20, b + (i + 1) * 20 + j) for i in range(12) for j in range(20)]
    me = bpy.data.meshes.new(nome)
    me.from_pydata(V, [], F)
    o = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(o)
    r = o.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size = "VOXEL", vox
    l = o.modifiers.new("s", "SMOOTH")
    l.iterations, l.factor = suaviza, .5
    nm = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    nm.materials.clear()
    nm.materials.append(m)
    nm.shade_smooth()
    o = bpy.data.objects.new("agua_" + nome, nm)
    bpy.context.collection.objects.link(o)
    return o


def roda(p, c, eixo, a):
    """Gira pontos p em volta de c; a = ângulo por ponto."""
    q = p - c
    ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]
    e = np.array(eixo, float)
    return c + q * ca + np.cross(np.broadcast_to(e, q.shape), q) * sa + e * (q @ e)[:, None] * (1 - ca)


class Camelo:
    """Olha pra +x, patas em z=0, ~1,95 de altura."""
    ANCA = {"ff": (.42, .15), "fb": (.42, -.15), "bf": (-.46, .15), "bb": (-.46, -.15)}
    PESC, NUCA = np.array((.58, 0, 1.10)), np.array((1.04, 0, 1.50))

    def __init__(s, M, nf=52000):
        s.r = vazio("camelo")
        corpo = capsula((-.50, 0, 1.10), (.42, 0, 1.12), .285, .295, 12, (1, .86, 1)) + capsula((-.25, 0, .99), (.25, 0, 1.00), .25, .27, 6, (1, .86, 1))
        corpo += capsula((-.34, 0, 1.28), (-.37, 0, 1.63), .195, .075, 9, (1, .80, 1)) + capsula((.20, 0, 1.30), (.17, 0, 1.66), .195, .075, 9, (1, .80, 1))
        corpo += capsula((.45, 0, 1.12), (.78, 0, 1.00), .215, .150, 8, (1, .8, 1)) + capsula((.78, 0, 1.00), (.99, 0, 1.18), .150, .122, 8) + capsula((.99, 0, 1.18), (1.05, 0, 1.64), .122, .098, 12)
        cab = capsula((1.03, 0, 1.70), (1.20, 0, 1.70), .128, .112, 8) + capsula((1.20, 0, 1.69), (1.37, 0, 1.650), .108, .092, 9, (1, 1.0, 1)) + capsula((1.39, 0, 1.645), (1.43, 0, 1.630), .098, .100, 4, (.95, 1.12, .95)) + [(np.array((1.465, l * .038, 1.592)), .060, (.9, 1, 1)) for l in (-1, 1)]
        cab += [(np.array((1.13, l * .075, 1.775)), .050, (1.3, 1, .8)) for l in (-1, 1)]            # sobrancelha
        cab += [x for l in (-1, 1) for x in capsula((.99, l * .085, 1.79), (.955, l * .150, 1.86), .034, .022, 5, (1, 1, 1.2))]     # orelhas
        rabo = capsula((-.76, 0, 1.16), (-.84, 0, .78), .040, .028, 14)
        mand = capsula((1.16, 0, 1.615), (1.385, 0, 1.545), .070, .066, 8, (1, .95, .8))
        per = []
        for q, (x, y) in s.ANCA.items():
            f = x > 0
            L = capsula((x, y, 1.02), (x, y, .62), .165 if f else .185, .080, 10, (1, .75, 1)) + capsula((x, y, .62), (x, y, .50), .078, .082, 4) + capsula((x, y, .50), (x, y, .12), .068, .048, 10) + \
                [(np.array((x + .025, y, .045)), .088, (1.15, .95, .62)), (np.array((x + .075, y + .035, .04)), .050, (1.1, .9, .7)), (np.array((x + .075, y - .035, .04)), .050, (1.1, .9, .7))]
            per.append(("p" + q, L))
        s.partes = {}
        g = np.random.default_rng(3)
        lista = [("corpo", corpo + cab + rabo), ("mand", mand)] + per
        malhas = [(n, funde(n, b, M["pele"])) for n, b in lista]
        areas = []
        for n, o in malhas:
            me = o.data
            co = np.empty(len(me.vertices) * 3, "f4")
            me.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3).astype(float)
            me.calc_loop_triangles()
            tr = np.empty(len(me.loop_triangles) * 3, "i4")
            me.loop_triangles.foreach_get("vertices", tr)
            tr = tr.reshape(-1, 3)
            a = np.cross(co[tr[:, 1]] - co[tr[:, 0]], co[tr[:, 2]] - co[tr[:, 0]])
            areas.append((co, tr, a))
        tot = sum(np.linalg.norm(a, axis=1).sum() for _, _, a in areas)
        k = s.k = 5
        s.pecas = []
        for (n, o), (co, tr, a) in zip(malhas, areas):
            ar = np.linalg.norm(a, axis=1)
            nh = int(nf * ar.sum() / tot)
            i = g.choice(len(tr), nh, p=ar / ar.sum())
            u = g.random((nh, 2))
            u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u)
            p = co[tr[i, 0]] + (co[tr[i, 1]] - co[tr[i, 0]]) * u[:, :1] + (co[tr[i, 2]] - co[tr[i, 0]]) * u[:, 1:]
            nn = a[i] / np.maximum(ar[i], 1e-9)[:, None]
            x, y, z = p.T
            L = np.full(nh, .040)
            if n == "corpo":
                L += .085 * np.exp(-((z - 1.68) / .10) ** 2) * (np.abs(x + .09) < .45)                     # topete das corcovas
                L += .075 * np.exp(-((z - 1.84) / .05) ** 2) * (x > .9) * (x < 1.12) * (np.abs(y) < .07)          # topete da cabeça
                L += .085 * (nn[:, 2] < -.1) * (x > .55) * (x < 1.0)                                       # barba do pescoço
                L += .10 * (x < -.70) * (z < .88)                                                         # ponta do rabo
                L *= np.where(x > 1.16, .32, 1)
            elif n == "mand":
                L *= .4
            else:
                L *= np.interp(z, [.1, .5, .8], [.5, .75, 1.1])
            L *= g.uniform(.6, 1.25, nh)
            cai = np.array((-.35, 0, -.75))
            d = nn + cai * .8 + g.normal(0, .28, (nh, 3))
            Q = np.empty((nh, k, 3))
            q = p - nn * .004
            for j in range(k):
                Q[:, j] = q
                d /= np.linalg.norm(d, axis=1)[:, None]
                q = q + d * (L / (k - 1))[:, None]
                d = d + cai * .25 + g.normal(0, .30, (nh, 3))
            f = fios("agua_pelo" + n, nh, k, afina(k, .0042, .4), M["pelo"])
            o.parent = f.parent = s.r
            s.partes[n] = (o, co, f, Q)
            s.pecas += [o, f]
        # olhos, pálpebras e narinas andam com a cabeça
        s.cab = vazio("ccab", s.r)
        for l in (-1, 1):
            e = junta("olho", [torno([(.056 * math.cos(a), .056 * math.sin(a)) for a in np.linspace(-1.5, 1.5, 14)], 24)], M["olho"], s.cab, 180)
            e.location = Vector((1.205, l * .088, 1.742)) - Vector(s.NUCA)
            b = junta("bri", [torno([(.012 * math.cos(a), .012 * math.sin(a)) for a in np.linspace(-1.5, 1.5, 8)], 12)], M["brilho"], s.cab, 180)
            b.location = Vector((1.242, l * .120, 1.762)) - Vector(s.NUCA)
            s.pecas += [e, b]
            s.bri = getattr(s, "bri", []) + [b]
            nr = junta("nar", [torno([(.016 * math.cos(a), .016 * math.sin(a)) for a in np.linspace(-1.5, 1.5, 8)], 12)], M["olho"], s.cab, 180)
            nr.location = Vector((1.515, l * .046, 1.668)) - Vector(s.NUCA)
            nr.scale = (.8, .6, 1.5)
            s.pecas.append(nr)
        s.palp = []
        for l in (-1, 1):
            v = vazio("vpalp", s.cab)
            v.location = Vector((1.205, l * .088, 1.742)) - Vector(s.NUCA)
            a = np.linspace(0, math.pi / 2, 9)
            o = junta("palp", [torno([(.063 * math.cos(x), .063 * math.sin(x)) for x in a], 28)], M["pele"], v, 180)
            cil = [tubos([(.062 * math.cos(b), .062 * math.sin(b), 0), (.078 * math.cos(b), .078 * math.sin(b), -.004), (.098 * math.cos(b), .098 * math.sin(b), .008)], [.0035, .003, .001], 5) for b in (l * math.pi / 2 + np.linspace(-.8, .8, 8))]
            c = junta("cil", cil, M["olho"], v, 180)
            s.palp.append((v, l))
            s.pecas += [o, c]

    def deforma(s, p, parte, a):
        """a = dict(anda, passo, pesc, vira, baixa, masca, rabo)"""
        x, z = p[:, 0], p[:, 2]
        if parte[0] == "p":
            X, Y = s.ANCA[parte[1:]]
            g1, g2 = a["pernas"][parte[1:]]
            p = roda(p, np.array((X, Y, .50)), (0, 1, 0), g2 * sm((.60 - z) / .20))
            return roda(p, np.array((X, Y, 1.02)), (0, 1, 0), g1 * sm((1.16 - z) / .28))
        o = np.ones(len(p))
        if parte == "mand":
            p = roda(p, np.array((1.13, 0, 1.64)), (0, 1, 0), o * (.05 + .20 * a["masca"]))
            p = p + np.array((0, .024 * a["lado"], 0))
            w1 = w2 = o
        else:
            w1 = sm((x - .50) / .45)
            w2 = np.maximum(sm((z - 1.36) / .24), sm((x - 1.15) / .05) * (z > 1.35)) * (x > .8)
            r = (x < -.68) * sm((1.16 - z) / .12)
            p = roda(p, np.array((-.76, 0, 1.16)), (1, 0, 0), r * a["rabo"])
        p = roda(p, s.NUCA, (0, 1, 0), w2 * a["baixa"])
        p = roda(p, s.NUCA, (0, 0, 1), w2 * a["vira"])
        return roda(p, s.PESC, (0, 1, 0), w1 * a["pesc"])

    def poe(s, loc, giro, t, fase=None, anda=1.0, esc=1.0, vira=0.0, baixa=0.0, pesc=0.0, masca=0.0, pisca=.35, amp=.42, incl=0.0):
        """fase = ângulo do passo; anda 0..1."""
        a = dict(vira=vira, baixa=baixa, pesc=pesc, masca=.5 - .5 * math.cos(masca), lado=math.sin(masca), rabo=.35 * math.sin(t * 7), pernas={})
        desce = 0
        for q, (df, _) in dict(ff=(0, 0), bf=(-.55, 0), fb=(math.pi, 0), bb=(math.pi - .55, 0)).items():
            f = (fase or 0) + df
            g1 = -amp * math.sin(f) * anda
            g2 = max(0, math.cos(f)) ** 1.2 * .95 * anda                  # dobra o joelho com a pata no ar
            a["pernas"][q] = (g1 - g2 * .35, g2)
            desce = max(desce, math.cos(g1)) if g2 < .1 else desce
        for n, (o, co, f, Q) in s.partes.items():
            o.data.vertices.foreach_set("co", s.deforma(co, n, a).astype("f4").ravel())
            o.data.update()
            poe_fios(f, s.deforma(Q.reshape(-1, 3), n, a))
        qq = Quaternion((0, 0, 1), vira) @ Quaternion((0, 1, 0), baixa)
        qp = Quaternion((0, 1, 0), pesc)
        pc = Vector(s.PESC)
        s.cab.rotation_quaternion = qp @ qq
        s.cab.location = pc + qp @ (Vector(s.NUCA) - pc)
        for b in s.bri:
            b.scale = (clamp((pisca - .35) * 5),) * 3
        for v, l in s.palp:
            v.rotation_quaternion = Quaternion((1, 0, 0), -l * (1.15 - 1.75 * clamp(pisca))) @ Quaternion((0, 1, 0), .12)
        s.r.location = Vector(loc) + Vector((0, 0, -(1 - math.cos(amp * .8)) * anda * .95 * esc + .018 * math.sin(2 * (fase or 0)) * anda * esc))
        s.r.rotation_quaternion = Quaternion((0, 0, 1), giro) @ Quaternion((0, 1, 0), incl)
        s.r.scale = (esc,) * 3

    def boca(s):
        """Ponto da boca no mundo (pra pendurar a mala)."""
        m = Matrix.LocRotScale(s.r.location, s.r.rotation_quaternion, s.r.scale)
        return m @ (s.cab.location + s.cab.rotation_quaternion @ (Vector((1.42, 0, 1.545)) - Vector(s.NUCA)))


def mala(M):
    """Malinha de viagem; origem na alça."""
    v = vazio("mala")
    p = []
    o = H.loft("mcorpo", [(.50, .17, .05, 0), (.52, .19, .06, .015), (.52, .19, .06, .345), (.50, .17, .05, .36)], M["mala"], v, liso=50)
    o.location = (0, 0, -.46)
    p.append(o)
    for x in (-.15, .15):
        o = H.loft("cinta", [(.045, .196, .004, 0), (.045, .204, .004, .01), (.045, .204, .004, .35), (.045, .196, .004, .366)], M["couro"], v, liso=40)
        o.location = (x, 0, -.463)
        p.append(o)
        o = H.caixas("fiv", [(x, -.104, -.25, .07, .012, .05)], M["latao"], v)
        p.append(o)
    p.append(junta("alca", [tubos([(-.09, 0, -.105), (-.085, 0, -.04), (-.05, 0, -.004), (0, 0, .004), (.05, 0, -.004), (.085, 0, -.04), (.09, 0, -.105)], .017, 10)], M["couro"], v, 180))
    return v, p


def sofa(M):
    f = N.sofa(M)
    return f
