"""Porta-joias de tecido que abre feito livrinho: `Livro` (capas bordadas, lombada que dobra, argolas, 6 folhas com 3 bolsos de zíper, fecho que corre em volta
com berloque de flor), `joia` (argola, pulseira, colar, brincos, pérolas, anéis) e `elos` (corrente de verdade ao longo de qualquer linha).
Livro no próprio eixo: lombada em y (x=0), folhas pra +x, capa de trás em z=0. `poe(M, capa, v, ziper, pend)`."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

AQUI = Path(__file__).resolve().parent
_e = importlib.util.spec_from_file_location("alho3d", AQUI.parent / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K, G = H.B, H.K, H.G
clamp, suave, sai, mat, vazio = B.clamp, B.suave, B.sai, B.mat, K.vazio
WB, HB, T = 1.85, 2.62, .70          # capa (x, y) e espessura fechado
RA, CA = .17, .19                    # raio da argola e distância dela até a lombada
WP, HP, NP = 1.33, 2.34, 6           # folha
PASSO_F = .084
BOLSO = [.775, .02, -.735]           # centro (y) dos 3 bolsos
ZIP = [1.02, .385, -.37]             # y do zíper de cada bolso
XC = .765                             # centro do bolso em x


# ---------------------------------------------------------------- malhas
def obj(nome, V, F, m, pai=None, liso=40, mi=None, viva=False):
    me = bpy.data.meshes.new(("agua_" if viva else "") + nome)
    me.from_pydata(np.asarray(V, float).tolist(), [], [tuple(int(i) for i in f) for f in F])
    for x in (m if isinstance(m, (list, tuple)) else [m]):
        me.materials.append(x)
    if mi is not None:
        me.polygons.foreach_set("material_index", np.asarray(mi, "i4"))
    if liso:
        me.shade_smooth()
        if liso < 180:
            me.set_sharp_from_angle(angle=math.radians(liso))
    o = bpy.data.objects.new(me.name, me)
    bpy.context.collection.objects.link(o)
    o.rotation_mode, o.parent = "QUATERNION", pai
    return o


def junta(nome, partes, mats, pai=None, liso=40, viva=False):
    """partes = [(V, F, nome do material)]."""
    ns = list(dict.fromkeys(p[2] for p in partes))
    V, F, mi, b = [], [], [], 0
    for v, f, n in partes:
        v = np.asarray(v, float)
        V.append(v)
        F += [tuple(int(i) + b for i in q) for q in f]
        mi += [ns.index(n)] * len(f)
        b += len(v)
    return obj(nome, np.concatenate(V), F, [mats[n] for n in ns], pai, liso, mi, viva)


def quad(nl, nc, fl=False, fc=True):
    i, j = np.meshgrid(np.arange(nl if fl else nl - 1), np.arange(nc if fc else nc - 1), indexing="ij")
    i2, k = (i + 1) % nl, (j + 1) % nc
    return np.stack([i * nc + j, i * nc + k, i2 * nc + k, i2 * nc + j], -1).reshape(-1, 4)


def tubo(C, r, n=10, fecha=False, tampa=True, ref=(0, 0, 1)):
    """Tubo numpy por pontos; r número ou lista."""
    C = np.asarray(C, float)
    t = (np.roll(C, -1, 0) - np.roll(C, 1, 0)) if fecha else np.gradient(C, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    u = np.zeros_like(C)
    a = np.cross(t[0], ref)
    if np.linalg.norm(a) < 1e-3:
        a = np.cross(t[0], (1, .3, 0))
    for i in range(len(C)):
        a = a - t[i] * (a @ t[i])
        a /= np.linalg.norm(a) + 1e-9
        u[i] = a
    w = np.cross(t, u)
    an = np.linspace(0, math.tau, n, endpoint=False)
    r = np.broadcast_to(np.asarray(r, float), (len(C),))[:, None, None]
    V = C[:, None] + r * (np.cos(an)[None, :, None] * u[:, None] + np.sin(an)[None, :, None] * w[:, None])
    F = [tuple(q) for q in quad(len(C), n, fecha)]
    if tampa and not fecha:
        F += [tuple(range(n))[::-1], tuple(range((len(C) - 1) * n, len(C) * n))]
    return V.reshape(-1, 3), F


def contorno(x0, x1, y, r1, r0=.03, lados=(40, 26, 40, 26)):
    """Retângulo de x0 a x1, ±y; cantos r1 do lado de fora (x1) e r0 na lombada. Sentido anti-horário, pontos densos."""
    P = []
    for k, (cx, cy, r, a0, n) in enumerate(((x1 - r1, -y + r1, r1, -90, 12), (x1 - r1, y - r1, r1, 0, 12), (x0 + r0, y - r0, r0, 90, 4), (x0 + r0, -y + r0, r0, 180, 4))):
        c = [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cy + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
        if P:
            a, b = np.array(P[-1]), np.array(c[0])
            m = lados[(k - 1) % 4]
            P += [tuple(a + (b - a) * i / m) for i in range(1, m)]
        P += c
    a, b = np.array(P[-1]), np.array(P[0])
    m = lados[3]
    return np.array(P + [tuple(a + (b - a) * i / m) for i in range(1, m)])


def aneis(perfil, f):
    """perfil = [(recuo, z)]; f(recuo) -> contorno. Devolve anéis empilhados com o mesmo número de pontos."""
    L = [np.c_[f(d), np.full(len(f(0)), z)] for d, z in perfil]
    return np.concatenate(L), len(L[0])


def caixa(x0, x1, y0, y1, z0, z1, nx=1):
    X = np.linspace(x0, x1, nx + 1)
    V = np.array([(x, *p) for x in X for p in ((y0, z0), (y1, z0), (y1, z1), (y0, z1))])
    F = [tuple(q) for q in quad(nx + 1, 4)] + [(3, 2, 1, 0), tuple(4 * nx + i for i in range(4))]
    return V, F


# elo oval de corrente
def _elo(comp, larg, fio, m=12, n=6):
    a = np.linspace(0, math.tau, m, endpoint=False)
    c = np.c_[comp / 2 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8, larg / 2 * np.sin(a), 0 * a]
    return tubo(c, fio, n, True)


def quadros(P, fecha):
    """Tangente e lado (sem torcer) ao longo da linha."""
    t = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if fecha else np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    u = np.zeros_like(P)
    a = np.cross(t[0], (0, 0, 1)) if abs(t[0][2]) < .95 else np.cross(t[0], (1, 0, 0))
    for i in range(len(P)):
        a = a - t[i] * (a @ t[i])
        a /= np.linalg.norm(a) + 1e-9
        u[i] = a
    return t, u, np.cross(t, u)


def reparte(P, n, fecha):
    Q = np.r_[P, P[:1]] if fecha else P
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    q = (np.arange(n) + .5) / n * s[-1] if fecha else np.linspace(0, s[-1], n)
    return np.c_[[np.interp(q, s, Q[:, k]) for k in range(3)]].T


class Corrente:
    """Corrente de n elos; `v(P)` dá os vértices pra qualquer linha P. tipo: elo, bola, lisa."""

    def __init__(s, n, fecha, tipo="elo", esp=.0125, comp=None):
        s.n, s.fecha, s.tipo, s.esp = n, fecha, tipo, esp
        if tipo == "elo":
            s.V0, f = _elo(1, 1, 1)
            s.F0, s.comp = f, comp
            a = np.linspace(0, math.tau, 12, endpoint=False)
            s.an = a
        elif tipo == "bola":
            th, ph = np.meshgrid(np.linspace(.0, math.pi, 7), np.linspace(0, math.tau, 10, endpoint=False), indexing="ij")
            s.V0 = np.stack([np.cos(th), np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph)], -1).reshape(-1, 3)
            s.F0 = [tuple(q) for q in quad(7, 10)]

    def faces(s):
        if s.tipo == "lisa":
            return [tuple(q) for q in quad(s.n, 8, s.fecha)]
        m = len(s.V0)
        return [tuple(i + k * m for i in f) for k in range(s.n) for f in s.F0]

    def nv(s):
        return s.n * (8 if s.tipo == "lisa" else len(s.V0))

    def v(s, P):
        P = reparte(np.asarray(P, float), s.n, s.fecha)
        t, u, w = quadros(P, s.fecha)
        passo = np.linalg.norm(np.diff(P, axis=0), axis=1).mean()
        if s.tipo == "lisa":
            a = np.linspace(0, math.tau, 8, endpoint=False)
            r = s.esp * (1 + .16 * (np.arange(s.n) % 2))[:, None, None]
            return (P[:, None] + r * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None])).reshape(-1, 3)
        if s.tipo == "bola":
            return (P[:, None] + passo * .47 * (s.V0[None, :, 0:1] * t[:, None] + s.V0[None, :, 1:2] * u[:, None] + s.V0[None, :, 2:3] * w[:, None])).reshape(-1, 3)
        # elos alternados, um de pé e outro deitado (45 graus pra cada lado)
        a = s.an
        co, la = passo * 1.42, passo * .86
        L0 = tubo(np.c_[co / 2 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8, la / 2 * np.sin(a), 0 * a], s.esp, 6, True)[0]
        g = np.where(np.arange(s.n) % 2, 1, -1)[:, None] * math.pi / 4
        e1, e2 = np.cos(g) * u + np.sin(g) * w, -np.sin(g) * u + np.cos(g) * w
        return (P[:, None] + L0[None, :, 0:1] * t[:, None] + L0[None, :, 1:2] * e1[:, None] + L0[None, :, 2:3] * e2[:, None]).reshape(-1, 3)


def bolinha(c, r, n=14, esc=(1, 1, 1)):
    th, ph = np.meshgrid(np.linspace(0, math.pi, n // 2 + 2), np.linspace(0, math.tau, n, endpoint=False), indexing="ij")
    V = np.stack([np.sin(th) * np.cos(ph) * esc[0], np.sin(th) * np.sin(ph) * esc[1], np.cos(th) * esc[2]], -1).reshape(-1, 3) * r + np.array(c)
    return V, [tuple(q) for q in quad(n // 2 + 2, n)]


def aro(c, r, fio, n=40, m=10, ab=0.0):
    a = np.linspace(ab, math.tau - ab, n, endpoint=ab > 0)
    return tubo(np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full(n, c[2])], fio, m, ab == 0)


def flor(c, r, esp, furo=.0, n=5, fundo=.55):
    """Flor chata de n pétalas (berloque). Se furo > 0, vazada no meio."""
    a = np.linspace(0, math.tau, n * 12, endpoint=False)
    R = r * (fundo + (1 - fundo) * np.abs(np.cos(a * n / 2)) ** .55)
    ca, sa = np.cos(a), np.sin(a)
    L = []
    for k, z in ((furo / r if furo else .02, 1.0), (.55, 1.0), (.90, .9), (1.0, .35), (1.0, -.35), (.90, -.9), (.55, -1.0), (furo / r if furo else .02, -1.0)):
        rr = R * k if k > (furo / r if furo else .02) else np.full(len(a), k * r)
        L.append(np.c_[c[0] + rr * ca, c[1] + rr * sa, np.full(len(a), c[2] + z * esp / 2)])
    return np.concatenate(L), [tuple(q) for q in quad(8, len(a), True)]


def estrela(c, r, esp, n=5):
    a = np.linspace(0, math.tau, 2 * n, endpoint=False) + math.pi / 2
    R = np.where(np.arange(2 * n) % 2, r * .48, r)
    V = np.r_[np.c_[c[0] + R * np.cos(a), c[1] + R * np.sin(a), np.full(2 * n, c[2])], [[c[0], c[1], c[2] + esp], [c[0], c[1], c[2] - esp]]]
    return V, [(i, (i + 1) % (2 * n), 2 * n) for i in range(2 * n)] + [((i + 1) % (2 * n), i, 2 * n + 1) for i in range(2 * n)]


def coracao(c, r, esp):
    a = np.linspace(0, math.tau, 48, endpoint=False)
    x, y = 16 * np.sin(a) ** 3 / 17, (13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) / 17
    L = [np.c_[c[0] + r * k * x, c[1] + r * k * (y + .1), np.full(48, c[2] + z * esp)] for k, z in ((.02, 1), (.6, .9), (.92, .5), (1, 0), (.92, -.5), (.6, -.9), (.02, -1))]
    return np.concatenate(L), [tuple(q) for q in quad(7, 48)]


def laco(tipo):
    """Linha de colar deitado no bolso (fechada), cabe em 1,0 x 0,5."""
    a = np.linspace(0, math.tau, 240, endpoint=False)
    if tipo == 0:
        r = 1 + .11 * np.sin(3 * a + .6) + .05 * np.sin(5 * a)
        return np.c_[.37 * r * np.cos(a), .205 * r * np.sin(a) * (1 + .2 * np.sin(a * 2)), 0 * a]
    if tipo == 1:                       # dobrado em duas voltas; uma passa por cima da outra
        r = 1 + .20 * np.sin(a + .5)
        return np.c_[.34 * r * np.cos(2 * a) + .04 * np.sin(a), .19 * r * np.sin(2 * a), .012 * np.sin(a)]
    return np.c_[.36 * np.cos(a), .20 * np.sin(a) * (1 + .22 * np.cos(a)) + .035 * np.sin(2 * a), 0 * a]


def joia(qual, lin=False):
    """Peças deitadas no plano xy, centro na origem, dentro de 1,0 x 0,5. Devolve partes pra `junta`."""
    O, P = "ouro", []
    if qual == "pulseira":
        P = [(*aro((0, 0, 0), .245, .026, 64, 12), O), (*bolinha((.245, 0, 0), .040, esc=(.8, 1, .9)), O)]
    elif qual == "pulseira2":
        P = [(*aro((-.10, 0, .012), .215, .017, 64), O), (*aro((.10, .01, -.012), .215, .017, 64), "rose")]
    elif qual in ("colar", "colar2", "colar3"):
        k = ("colar", "colar2", "colar3").index(qual)
        c = Corrente((66, 92, 70)[k], True, ("elo", "elo", "bola")[k], .0098)
        L = laco(k)
        P = [(c.v(L), c.faces(), O if k != 1 else "prata")]
        i = (200, 60, 180)[k]
        x, y = L[i][:2] * np.array([.62, .5])
        P.append((*(coracao((x, y, 0), .075, .022) if k == 0 else flor((x, y, 0), .085, .03, .022) if k == 1 else estrela((x, y, 0), .09, .028)), O))
    elif qual == "perolas":
        for x in (-.16, .16):
            P += [(*bolinha((x, -.03, 0), .100, 24, (1, 1, .62)), "perola"), (*aro((x, .10, 0), .035, .010, 20, 8), O), (*flor((x, .155, 0), .045, .03), O)]
    elif qual == "argolas":
        P = [(*aro((-.17, .02, 0), .150, .028, 40, 12, .18), O), (*aro((.19, -.03, 0), .150, .028, 40, 12, .18), O)]
    elif qual == "margaridas":
        for x, y in ((-.18, .03), (.18, -.03)):
            for i in range(7):
                a = math.tau * i / 7
                P.append((*bolinha((x + .088 * math.cos(a), y + .088 * math.sin(a), 0), .038, 10, (1, 1, .5)), "esmalte"))
                P.append((*aro((x + .088 * math.cos(a), y + .088 * math.sin(a), 0), .040, .007, 14, 6), O))
            P.append((*bolinha((x, y, .0), .048, 14, (1, 1, .75)), O))
    elif qual == "aneis":
        P = [(*aro((-.26, .03, 0), .115, .024, 36, 10), O), (*aro((.03, -.05, 0), .110, .022, 36, 10), "prata"), (*aro((.30, .04, 0), .115, .024, 36, 10), "rose")]
        P.append((*bolinha((.30, .155, 0), .045, 8, (1, 1, .7)), "pedra"))
    elif qual == "estrelas":
        P = [(*estrela((x, y, 0), .085, .03), O) for x, y in ((-.27, .06), (0, -.05), (.27, .06))]
    return P


# ---------------------------------------------------------------- materiais
def bordado(nome="bordado"):
    m = mat(nome, (.02, .03, .08), .80, Specular_IOR_Level=.22)
    nt, L = m.node_tree, m.node_tree.links.new
    p = nt.nodes["Principled BSDF"]
    uv = nt.nodes.new("ShaderNodeUVMap")
    a, b, bu = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeBump")
    a.image = bpy.data.images.load(str(AQUI / "bordado_cor.png"), check_existing=True)
    b.image = bpy.data.images.load(str(AQUI / "bordado_alt.png"), check_existing=True)
    b.image.colorspace_settings.name = "Non-Color"
    L(uv.outputs[0], a.inputs[0]), L(uv.outputs[0], b.inputs[0])
    g = nt.nodes.new("ShaderNodeGamma")
    g.inputs[1].default_value = 1.12
    L(a.outputs[0], g.inputs[0]), L(g.outputs[0], p.inputs["Base Color"])
    L(b.outputs[0], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .7, .022
    L(bu.outputs[0], p.inputs["Normal"])
    return m


def pano(nome, cor, esc=150, forca=.35):
    """Lona fininha: trama de fios cruzados."""
    m = mat(nome, cor, .85, Sheen_Weight=.25)
    nt, L = m.node_tree, m.node_tree.links.new
    co, a, b, mx, bu = (nt.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeMath", "ShaderNodeBump"))
    a.bands_direction, b.bands_direction = "X", "Y"
    for w in (a, b):
        w.inputs["Scale"].default_value = esc / 6.28
        L(co.outputs["Object"], w.inputs["Vector"])
    L(a.outputs["Fac"], mx.inputs[0]), L(b.outputs["Fac"], mx.inputs[1])
    L(mx.outputs[0], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = forca, .008
    L(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m


def filme(nome="filme", leite=.05, brilho=.015):
    """Plástico do bolso: quase some, sobra o reflexo e um leitosinho."""
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt, L = m.node_tree, m.node_tree.links.new
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    tr, gl, di, m1, m2, fr, no, bu, ad, co = (nt.nodes.new(x) for x in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeBsdfDiffuse", "ShaderNodeMixShader", "ShaderNodeMixShader",
                                                                          "ShaderNodeFresnel", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeMath", "ShaderNodeTexCoord"))
    tr.inputs[0].default_value = (.975, .972, .965, 1)
    di.inputs[0].default_value = (.85, .76, .68, 1)
    gl.inputs["Roughness"].default_value = .07
    fr.inputs["IOR"].default_value = 1.32
    no.inputs["Scale"].default_value = 1.5
    L(co.outputs["Object"], no.inputs["Vector"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .22, .06
    L(no.outputs[0], bu.inputs["Height"])
    L(bu.outputs[0], gl.inputs["Normal"]), L(bu.outputs[0], fr.inputs["Normal"])
    m1.inputs[0].default_value = leite
    L(tr.outputs[0], m1.inputs[1]), L(di.outputs[0], m1.inputs[2])
    ad.operation, ad.inputs[1].default_value, ad.inputs[2].default_value = "MULTIPLY_ADD", .38, brilho
    L(fr.outputs[0], ad.inputs[0]), L(ad.outputs[0], m2.inputs[0])
    L(m1.outputs[0], m2.inputs[1]), L(gl.outputs[0], m2.inputs[2])
    L(m2.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m


def materiais():
    M = {}
    M["bordado"] = bordado()
    M["creme"] = pano("creme", (.74, .62, .49))
    M["forro"] = pano("forro", (.66, .54, .42), 110, .5)
    M["vies"] = pano("vies", (.80, .69, .56), 190, .25)
    M["fita"] = pano("fita", (.70, .56, .42), 230, .5)
    M["dente"] = mat("dente", (.72, .52, .28), .35, Metallic=.45)
    M["ouro"] = mat("ouro", (.86, .53, .17), .20, Metallic=1.0)
    M["rose"] = mat("rose", (.84, .44, .30), .20, Metallic=1.0)
    M["prata"] = mat("prata", (.74, .74, .76), .18, Metallic=1.0)
    M["aco"] = mat("aco", (.55, .55, .57), .22, Metallic=1.0)
    M["perola"] = mat("perola", (.86, .79, .72), .22, Coat_Weight=1.0, Coat_Roughness=.05, Sheen_Weight=.2)
    M["esmalte"] = mat("esmalte", (.84, .83, .80), .18, Coat_Weight=1.0)
    M["pedra"] = mat("pedra", (.75, .90, 1.0), .02, Metallic=.55, Coat_Weight=1.0)
    M["filme"], M["leitoso"] = filme(), filme("leitoso", .80, .0)
    return M


# ---------------------------------------------------------------- livro
JOIAS = [("argolas", "colar2", "aneis"), ("perolas", "colar", "pulseira"), ("colar", "margaridas", "pulseira2"), ("aneis", "perolas", "colar3"), ("pulseira", "estrelas", "colar2"), ("colar3", "pulseira2", "margaridas")]


class Folha:
    """Folha de 3 bolsos: viés, tira da argola, 3 zíperes, plástico dos dois lados e as joias."""

    def __init__(s, M, k, joias, pai):
        s.r = vazio("folha", pai)
        V, F = [], []
        c0 = lambda d: contorno(.0 + d, WP - d, HP / 2 - d, .20 - d * .8, .05)
        b = .105
        per = [(0, 0), (.006, .018), (.028, .027), (b - .02, .025), (b, .012), (b, -.012), (b - .02, -.025), (.028, -.027), (.006, -.018)]
        v, n = aneis(per, c0)
        ps = [(v, quad(len(per), n, True), "vies")]
        ps.append((*caixa(.06, .25, -HP / 2 + .05, HP / 2 - .05, -.016, .016, 4), "creme"))
        for y in ZIP:
            for l in (-1, 1):
                ps.append((*caixa(.20, WP - (.085 if y > 1 and l > 0 else .06), y + l * .012, y + l * .070, -.020, .020, 20), "fita"))
            ps.append((*caixa(.20, WP - .06, y - .013, y + .013, -.010, .010, 20), "dente"))
        for i in range(6):
            y = (i - 2.5) * .34
            for z in (-.017, .017):
                ps.append((*aro((.075, y, z), .040, .011, 20, 6), "aco"))
        s.pano = junta("fpano", ps, M, s.r)
        # plástico estufadinho
        nx, ny = 22, 12
        s.plast = []
        for l, n_ in ((1, "filme"), (-1, "leitoso")):
          ps = []
          for y in range(3):
            y1, y0 = ZIP[y] - .03, (ZIP[y + 1] + .03 if y < 2 else -HP / 2 + .07)
            X, Y = np.meshgrid(np.linspace(.20, WP - .05, nx), np.linspace(y0, y1, ny), indexing="ij")
            h = np.maximum(0, np.sin(np.pi * (X - .2) / (WP - .25)) * np.sin(np.pi * (Y - y0) / (y1 - y0))) ** .5
            ps.append((np.stack([X, Y, l * (.012 + .030 * h)], -1).reshape(-1, 3), quad(nx, ny, fc=False), n_))
          o = junta("fplast", ps, M, s.r, 180)
          o.material_slots[0].link = "OBJECT"
          s.plast.append(o)
        s.M = M
        s.base = [(o, np.array([v.co for v in o.data.vertices])) for o in (s.pano, *s.plast)]
        s.pux = []
        for y in ZIP:
            p = [(*caixa(-.030, .030, -.030, .030, -.030, .030), "ouro"), (*aro((-.035, 0, .034), .020, .007, 14, 6), "ouro"), (*caixa(-.20, -.05, -.019, .019, .030, .042), "ouro")]
            s.pux.append(junta("pux", p, M, s.r, 30))
        s.pux2 = []
        s.j = [junta("joia", joia(q), M, s.r, 50) for q in joias]
        s.pecas = [s.pano, *s.plast, *s.pux, *s.j]
        s.k0, s.boca0 = 0.0, 0.0
        s.zip = [0, 0, 0]
        s.arruma()

    def curva(s, P, k):
        if abs(k) < 1e-4:
            return P
        x, z = P[:, 0], P[:, 2]
        a = k * x
        return np.c_[np.sin(a) / k - z * np.sin(a), P[:, 1], (1 - np.cos(a)) / k + z * np.cos(a)]

    def arruma(s, k=0.0, boca=0.0, lado=1):
        """k = curvatura da folha; boca = quanto o bolso de cima está aberto."""
        if (k, boca) != (s.k0, s.boca0):
            for o, V in s.base:
                W = V.copy()
                if boca:
                    y = W[:, 1]
                    u = np.clip((W[:, 0] - .22) / (WP - .30), 0, 1)
                    fr = (W[:, 2] > .008) & (y < ZIP[0] - .008) & (y > ZIP[0] - .55)
                    W[:, 2] += fr * boca * .115 * np.maximum(0, np.sin(np.pi * u)) ** .8 * np.clip(1 - (ZIP[0] - .07 - y) / .48, 0, 1) ** 1.3
                    W[:, 1] -= fr * boca * .035 * np.sin(np.pi * u) * (y > ZIP[0] - .08)
                W = s.curva(W, k)
                o.data.vertices.foreach_set("co", W.astype("f4").ravel())
                o.data.update()
            s.k0, s.boca0 = k, boca
        q = lambda x: Quaternion((0, 1, 0), -k * x)
        for o, n in zip(s.plast, ("filme", "leitoso") if lado > 0 else ("leitoso", "filme")):
            o.material_slots[0].material = s.M[n]
        for o, y, a in zip(s.pux, ZIP, s.zip):
            x = .30 + (WP - .44) * a
            o.location = Vector(s.curva(np.array([[x, y, 0.]]), k)[0])
            o.rotation_quaternion = q(x) @ (Quaternion((0, 1, 0), math.pi) @ Quaternion((0, 0, 1), math.pi) if lado < 0 else Quaternion())
        for o, y in zip(s.j, BOLSO):
            o.location = Vector(s.curva(np.array([[XC, y, 0.]]), k)[0])
            o.rotation_quaternion = q(XC)


def base(o, x, z):
    """Matriz com eixos x e z dados (y = z × x)."""
    x, z = Vector(x), Vector(z)
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(o)
    return m


class Livro:
    def __init__(s, M, joias=JOIAS, leve=False):
        s.M, s.r = M, vazio("livro")
        s.cp = [vazio("capa", s.r), vazio("capa", s.r)]
        ext = lambda d: contorno(d * .4, WB - d, HB / 2 - d, .30 - d * .7, .05)
        for v in s.cp:
            per = [(.9, .0), (.10, .0), (.045, .004), (.016, .020), (.002, .045), (.0, .075), (.010, .100), (.045, .108)]
            f = lambda d: ext(d) if d < .5 else ext(0) * [.05, .05] + [WB * .5, 0]
            a, n = aneis(per, f)
            o = obj("capa", a, [tuple(q)[::-1] for q in quad(len(per), n)] + [tuple(range(n))], M["bordado"], v, 180)
            s.uv(o, lambda c: (c[:, 0] / WB, c[:, 1] / HB + .5))
            # parede de creme com a fita do zíper
            e1, e0 = .050, .088
            per = [(e1, .07), (e1 - .004, T / 2 - .05), (e1, T / 2 - .012), (e0, T / 2 - .012), (e0 + .004, T / 2 - .05), (e0, .07)]
            a, n = aneis(per, ext)
            keep = s.meio(n, ext)
            ps = [(a, [q for q in quad(len(per), n, True) if keep[q[0] % n] and keep[q[1] % n]], "creme")]
            ca = lambda d: [tuple(p) for p, k in zip(ext(d), keep) if k]
            for d, z, r in ((e1 - .002, .135, .016), (e1 - .003, T / 2 - .085, .011)):
                ps.append((*tubo([(*p, z) for p in s.ordena(ca(d))], r, 8), "vies"))
            # forro
            a = np.c_[ext(.07), np.full(n, .112)]
            ps.append((a, [tuple(range(n))], "forro"))
            s.trilho = np.array(s.ordena(ca((e0 + e1) / 2)))
            q = reparte(np.c_[s.trilho, np.zeros(len(s.trilho))], 150, False)
            t, _, _ = quadros(q, False)
            for p, d in zip(q, t):
                m = np.array([d[0], d[1], 0]), np.array([-d[1], d[0], 0])
                v0, f0 = caixa(-.011, .011, -.022, .022, T / 2 - .016, T / 2 + .0)
                ps.append((p + v0[:, :1] * m[0] + v0[:, 1:2] * m[1] + v0[:, 2:] * [0, 0, 1], f0, "dente"))
            junta("parede", ps, M, v, 50)
        # lombada, trilho e argolas
        s.nl = 29
        s.lomb = obj("lomb", np.zeros((s.nl * 2 * 6, 3)), [tuple(x) for x in quad(6, s.nl * 2)] + [tuple(range(s.nl * 2))[::-1], tuple(range(5 * s.nl * 2, 6 * s.nl * 2))], [M["bordado"], M["creme"]], s.r, 60, viva=True,
                     mi=[int(j % (s.nl * 2) >= s.nl - 1) for j in range(5 * s.nl * 2)] + [0, 0])
        s.uvl = s.uv(s.lomb, lambda c: (c[:, 0], c[:, 1]))
        s.ag = vazio("arg", s.r)
        ps = [(*caixa(-.95, .95, -.045, .045, .0, .035), "aco")]
        ps[0] = (ps[0][0][:, [1, 0, 2]] * [1, 1, 1], ps[0][1], "aco")
        for i in range(6):
            y, a = (i - 2.5) * .34, np.linspace(0, math.tau, 40, endpoint=False)
            ps.append((*tubo(np.c_[RA * np.cos(a), np.full(40, y), CA - .015 + RA * np.sin(a)], .0135, 8, True, ref=(0, 1, 0)), "aco"))
        junta("argolas", ps, M, s.ag, 50)
        s.f = [Folha(M, k, joias[k], s.r) for k in range(NP)]
        # cursor e berloque
        s.cur = vazio("cursor", s.r)
        junta("cursorm", [(*caixa(-.055, .055, -.040, .040, -.035, .035), "ouro"), (*aro((0, .050, 0), .030, .010, 16, 6), "ouro")], M, s.cur, 30)
        s.pen = vazio("berl", None)
        ps = []
        for i in range(3):
            a = np.linspace(0, math.tau, 20, endpoint=False)
            e = np.c_[.022 * np.cos(a), 0 * a, -.030 - .048 * i + .032 * np.sin(a)]
            ps.append((*tubo(e[:, [1, 0, 2]] if i % 2 else e, .0085, 6, True, ref=(.3, 1, .2)), "ouro"))
        v, f = flor((0, 0, 0), .125, .032, .030)
        ps.append((v[:, [0, 2, 1]] * [1, 1, -1] + [0, 0, -.285], f, "ouro"))
        junta("berloque", ps, M, s.pen, 50)
        bpy.context.view_layer.update()
        s.fixas = [o for v in (s.cp[0], s.cp[1], s.ag, s.cur) for o in v.children] + [s.lomb, *s.pen.children]
        s.pecas = s.fixas + [o for f in s.f for o in f.pecas]

    @staticmethod
    def meio(n, ext):
        """Pontos do contorno que não são da lombada."""
        return ext(0)[:, 0] > .055

    @staticmethod
    def ordena(p):
        """Tira o pulo: começa do lado -y da lombada, vai pela borda de fora e volta em +y."""
        p = np.array(p)
        d = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
        return [tuple(x) for x in np.roll(p, -(int(np.argmax(d)) + 1), 0)]

    def uv(s, o, f):
        me = o.data
        l = me.uv_layers.new(name="uv")
        i = np.empty(len(me.loops), "i4")
        me.loops.foreach_get("vertex_index", i)
        c = np.empty(len(me.vertices) * 3, "f4")
        me.vertices.foreach_get("co", c)
        u, v = f(c.reshape(-1, 3))
        l.data.foreach_set("uv", np.stack([u, v], -1)[i].astype("f4").ravel())
        return i

    def angulos(s, capa):
        u = clamp(capa / 180)
        return math.radians(90 + 90 * u), math.radians(180 * u)

    def poe(s, M, capa=0.0, v=None, ziper=0.0, pend=(0, 0), k=None, folga=0.0):
        """M = matriz no mundo; capa = ângulo (0 fechado, 180 todo aberto); v[i] = 0 folha na direita, 1 na esquerda; ziper = 0 a 1; k = curvatura de cada folha."""
        s.r.matrix_world = M
        s.capa = capa
        ts, tc = s.angulos(capa)
        h = np.array([T * math.cos(ts), 0, T * math.sin(ts)])
        dc, nc = np.array([math.cos(tc), 0, math.sin(tc)]), np.array([math.sin(tc), 0, -math.cos(tc)])
        s.cp[0].matrix_local = base((0, 0, 0), (1, 0, 0), (0, 0, 1))
        s.cp[1].matrix_local = base(h, dc, nc)
        ds, ns = np.array([math.cos(ts), 0, math.sin(ts)]), np.array([math.sin(ts), 0, -math.cos(ts)])
        s.ag.matrix_local = Matrix(((ds[0], 0, ns[0], 0), (0, 1, 0, 0), (ds[2], 0, ns[2], 0), (0, 0, 0, 1)))
        s.ag.location = Vector(ds * T / 2 + ns * .045)
        # lombada: curva lisa da capa de trás até a da frente
        L = []
        e = .075
        ex = np.array([1., 0, 0])
        for c0, a, b in ((np.zeros(3), ex, ds), (h, -ds, dc)):
            r = .16
            p0, p2 = c0 + a * r, c0 + b * r
            L += [p0 * (1 - t) ** 2 + 2 * t * (1 - t) * c0 + p2 * t * t for t in np.linspace(0, 1, 12)]
        P = np.array(L[:12] + [L[11] + (L[12] - L[11]) * t for t in np.linspace(0, 1, 7)[1:-1]] + L[12:])
        tg = np.gradient(P, axis=0)
        tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
        nn = np.c_[tg[:, 2], 0 * tg[:, 0], -tg[:, 0]]
        V, arc = [], np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        C = np.r_[P + nn * .002, (P + nn * e)[::-1]]
        m = C.copy()
        for y, d in ((-1, .03), (-.994, .008), (-.985, 0), (.985, 0), (.994, .008), (1, .03)):
            q = np.r_[P + nn * (.002 + d), (P + nn * (e - d))[::-1]]
            q[:, 1] = y * (HB / 2 - .01)
            V.append(q)
        V = np.concatenate(V)
        s.lomb.data.vertices.foreach_set("co", V.astype("f4").ravel())
        u = np.tile(np.r_[arc, arc[::-1]] / WB * -1 + .1, 6)
        s.lomb.data.uv_layers[0].data.foreach_set("uv", np.stack([u, V[:, 1] / HB + .5], -1)[s.uvl].astype("f4").ravel())
        s.lomb.data.update()
        # folhas
        C = ds * T / 2 + ns * (.03 + CA)
        sc = (C - h) @ dc + RA
        v = v if v is not None else [0] * NP
        for i, f in enumerate(s.f):
            zr = .140 + PASSO_F * (NP - 1 - i)          # i = 0 é a de cima da pilha da direita
            zl = .140 + PASSO_F * i
            oR = np.array([C[0] + RA, 0, zr])
            oL = h + dc * sc + nc * zl
            a = tc * v[i]
            M2 = C + (RA + .01) * np.array([math.cos(a), 0, math.sin(a)])
            w = v[i]
            pc = 2 * (C + (RA + .03) * np.array([math.cos(tc / 2), 0, math.sin(tc / 2)])) - (oR + oL) / 2
            o = (1 - w) ** 2 * oR + 2 * w * (1 - w) * pc + w * w * oL
            f.r.matrix_local = base(o, (math.cos(a), 0, math.sin(a)), (-math.sin(a), 0, math.cos(a)))
            f.ang = a
            f.lado = 1 if w < .5 else -1
            f.arruma(k[i] if k else 0.0, f.boca0, f.lado)
        # cursor no trilho da capa de trás
        q = reparte(np.c_[s.trilho, np.zeros(len(s.trilho))], 400, False)
        i = clamp(ziper) * 398
        j = int(i)
        p = q[j] + (q[j + 1] - q[j]) * (i - j)
        d = q[min(399, j + 4)] - q[max(0, j - 4)]
        d /= np.linalg.norm(d)
        s.cur.matrix_local = base((p[0] + d[1] * .01, p[1] - d[0] * .01, T / 2), (-d[0], -d[1], 0), (0, 0, 1))
        bpy.context.view_layer.update()
        m = M @ s.cur.matrix_local
        s.ponta = m @ Vector((0, .085, 0))
        fora = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
        giro = Vector((0, -1, 0)).rotation_difference(Vector((fora.x, fora.y, 0)).normalized()) if abs(fora.z) < .9 else Quaternion()
        s.pen.location = s.ponta
        s.pen.rotation_quaternion = giro @ Quaternion((1, 0, 0), -pend[0]) @ Quaternion((0, 1, 0), pend[1])
