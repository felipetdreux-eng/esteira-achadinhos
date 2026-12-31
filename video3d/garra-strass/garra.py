"""Garra de cabelo (piranha) paramétrica. Eixo comprido em x (2 unidades = 10 cm), pegadores pra +z, dentes pra -z, dobradiça na origem.
Contorno plano -> malha com beirada redonda -> casca curva. `Garra.abre(graus)` gira as duas metades (0 fechada, 36 = no batente)."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.geometry import delaunay_2d_cdt

T = .030                                   # meia espessura
PASSO = .262
XD = np.array([(i - 3) * PASSO + PASSO / 4 for i in range(7)])     # dentes da metade A
XN = -XD                                    # recortes: onde passam os dentes da outra
_z = np.linspace(-1.0, .6, 801)
_s = np.clip(-_z / .72, 0, 1)
_g = np.where(_z < 0, .33 * np.sin(math.pi * .80 * _s ** .85), .68 * np.maximum(_z, 0) + .35 * np.maximum(_z, 0) ** 2)
_k = np.exp(-.5 * (np.arange(-60, 61) * .002 / .030) ** 2)
_g = np.convolve(np.pad(_g, 60, mode="edge"), _k / _k.sum(), "valid")


def casca(x, z):
    """Quanto a metade A sai pro lado (y) em cada ponto do contorno."""
    b = np.where(z < 0, 1 - .42 * np.abs(x) ** 2.4, 1)
    return .055 + np.interp(z, _z, _g) * b


def normal(x, z, e=.004):
    dx = (casca(x + e, z) - casca(x - e, z)) / (2 * e)
    dz = (casca(x, z + e) - casca(x, z - e)) / (2 * e)
    n = np.stack([-dx, np.ones_like(dx), -dz], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def ponto(x, z, alt=0.0):
    n = normal(x, z)
    return np.stack([x, casca(x, z), z], -1) + n * alt, n


def catmull(p, n):
    p = np.array(p, float)
    p = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    r = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.arange(n) / n:
            r.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(r + [p[-2]])


def zbaixo(x):
    b = -.705 - .015 * np.abs(x)
    for q in XN:
        b = b + .085 * np.exp(-(np.abs(x - q) / .062) ** 3.2)
    return b


def contorno():
    cima = catmull([(0, .400), (.20, .392), (.335, .368), (.392, .335), (.392, .290), (.345, .215), (.292, .120), (.275, .045), (.300, -.030), (.40, -.075), (.55, -.135),
                    (.70, -.225), (.84, -.345), (.94, -.475), (.992, -.590), (.985, -.672), (.945, -.712)], 10)
    x = np.linspace(.945, -.945, 260)[1:-1]
    d = np.stack([x, zbaixo(x)], -1)
    # emenda suave nas pontas
    k = np.clip((np.abs(x) - .86) / .085, 0, 1)
    d[:, 1] = d[:, 1] * (1 - k) - .712 * k
    c = np.concatenate([cima, d, (cima * [-1, 1])[::-1][:-1]])
    # espaça por igual
    c = np.concatenate([c, c[:1]])
    e = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    s = np.linspace(0, e[-1], 620, endpoint=False)
    return np.stack([np.interp(s, e, c[:, i]) for i in range(2)], -1)


CONT = contorno()


def dist(p):
    """Distância com sinal até o contorno (positivo dentro)."""
    a, b = CONT, np.roll(CONT, -1, 0)
    ab = b - a
    d2 = np.full(len(p), 9.0)
    dentro = np.zeros(len(p), bool)
    for i in range(len(a)):
        q = p - a[i]
        t = np.clip((q @ ab[i]) / (ab[i] @ ab[i]), 0, 1)[:, None]
        d2 = np.minimum(d2, ((q - t * ab[i]) ** 2).sum(1))
        c = (a[i, 1] > p[:, 1]) != (b[i, 1] > p[:, 1])
        if c.any():
            dentro[c] ^= p[c, 0] < (ab[i, 0] * (p[c, 1] - a[i, 1]) / ab[i, 1] + a[i, 0])
    return np.sqrt(d2) * np.where(dentro, 1, -1)


def malha():
    """Vértices e faces da metade A."""
    t = np.roll(CONT, -1, 0) - np.roll(CONT, 1, 0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.stack([t[:, 1], -t[:, 0]], -1)
    if dist(CONT[:40] + n[:40] * .01).mean() < 0:
        n = -n
    R = .034
    P = [CONT]
    for r in (.003, .010, .020, R):
        q = CONT + n * r
        P.append(q[np.abs(dist(q) - r) < 5e-4])
    gx, gz = np.meshgrid(np.arange(-1.0, 1.001, .022), np.arange(-.8, .42, .022))
    q = np.stack([gx.ravel(), gz.ravel()], -1)
    P.append(q[dist(q) > R + .008])
    P = np.concatenate(P)
    m = len(CONT)
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in P], [(i, (i + 1) % m) for i in range(m)], [], 1, 1e-6)
    v = np.array([tuple(a) for a in v])
    f = [tuple(a) for a in f]
    d = np.clip(dist(v), 0, R)
    h = T * np.sqrt(np.clip(1 - (1 - d / R) ** 2, 0, 1))
    F_, _ = ponto(v[:, 0], v[:, 1])
    N_ = normal(v[:, 0], v[:, 1])
    fora, den = F_ + N_ * h[:, None], F_ - N_ * h[:, None]
    borda = d < 1e-5
    idx = np.where(borda, np.arange(len(v)), len(v) + np.arange(len(v)))
    V = np.concatenate([fora, den])
    F = []
    a, b, c = v[f[0][0]], v[f[0][1]], v[f[0][2]]
    s = np.sign((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    for q in f:
        q = q if s < 0 else q[::-1]           # frente olha pra +y
        F.append(q)
        F.append(tuple(int(idx[i]) for i in q[::-1]))
    return V, F


def tubo(P, r, n=16):
    """Tubo com raio por ponto e pontas redondas. Devolve V, F."""
    P, r = np.array(P, float), np.broadcast_to(np.asarray(r, float), (len(P),)).copy()
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    u = np.cross(t[0], (.31, .2, .93))
    U = []
    for a in t:
        u = u - a * (u @ a)
        u = u / np.linalg.norm(u)
        U.append(u)
    U = np.array(U)
    W = np.cross(t, U)
    w = np.linspace(0, math.tau, n, endpoint=False)
    V = P[:, None] + r[:, None, None] * (np.cos(w)[None, :, None] * U[:, None] + np.sin(w)[None, :, None] * W[:, None])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(P) - 1) for j in range(n)]
    F += [tuple(reversed(range(n))), tuple(range((len(P) - 1) * n, len(P) * n))]
    return V.reshape(-1, 3), F


def junta(l):
    V, F, b = [], [], 0
    for v, f in l:
        V.append(np.asarray(v))
        F += [tuple(int(i) + b for i in q) for q in f]
        b += len(v)
    return np.concatenate(V), F


def dentes():
    r = []
    for x in XD:
        y0 = float(casca(np.array(x), np.array(-.64)))
        k = catmull([(x, y0 - .01, -.60), (x, y0 - .015, -.70), (x, y0 - .10, -.775), (x, .0, -.795), (x, -y0 + .06, -.765), (x, -y0 - .07, -.700)], 7)
        s = np.linspace(0, 1, len(k))
        ra = .044 - .012 * s
        p = np.clip((1 - s) / .10, 0, 1)
        ra = ra * np.sqrt(np.clip(1 - (1 - p) ** 2, .03, 1))
        r.append(tubo(k, ra))
    return junta(r)


# pedras medidas na foto (x, altura relativa 0 = beirada de cima, 1 = de baixo)
def pedras():
    px = [(233, 792), (312, 765), (393, 758), (478, 736), (549, 744), (617, 755), (700, 776), (774, 788), (838, 818), (919, 856), (986, 889), (1053, 931), (1108, 998), (1174, 1055),
          (1225, 1126), (393, 823), (523, 811), (629, 822), (746, 865), (870, 901), (967, 966), (1061, 1051), (472, 902), (617, 900), (709, 983), (831, 966), (949, 1063)]
    cab = [(-.20, .30), (-.075, .315), (.045, .315), (.185, .30), (-.10, .235), (.08, .22)]
    r = []
    for a, b in px:
        a, b = a - 707, b - 1067
        x = (a * .957 + b * .289) / 632
        h = (a * .289 - b * .957) / 632        # altura sobre a corda
        r.append((x, -.70 + (h + .10) * 1.05))
    r = np.array(r)
    # puxa pra dentro da casca
    for _ in range(40):
        d = dist(r)
        r[d < .075] += (np.array((0, -.40)) - r[d < .075]) * .02
    g = np.random.default_rng(6)
    G = [tuple(p) for p in r] + cab
    peq = []
    while len(peq) < 105:
        p = np.array((g.uniform(-1, 1), g.uniform(-.7, .4)))
        if dist(p[None])[0] < .045:
            continue
        if min(np.hypot(*(p - q)) for q in G) < .062 or (peq and min(np.hypot(*(p - q)) for q in peq) < .062):
            continue
        if p[1] < -.45 and g.random() < .55:
            continue
        peq.append(p)
    return np.array(G), np.array(peq)


def strass(r):
    """Brilhante facetado (raio r, sai de z=0 pra +z) + garrinha."""
    V, F = [(0, 0, r * .62)], []
    n = 8
    for i in range(n):
        a = math.tau * i / n
        V.append((r * .52 * math.cos(a), r * .52 * math.sin(a), r * .60))
    for i in range(n):
        a = math.tau * (i + .5) / n
        V.append((r * .84 * math.cos(a), r * .84 * math.sin(a), r * .36))
    for i in range(2 * n):
        a = math.tau * i / (2 * n)
        V.append((r * math.cos(a), r * math.sin(a), r * .10))
    for i in range(n):
        j = (i + 1) % n
        F += [(0, 1 + i, 1 + j), (1 + i, 1 + n + i, 1 + j), (1 + j, 1 + n + i, 1 + n + j)]
        b = 1 + 2 * n
        F += [(1 + n + i, b + 2 * i, b + 2 * i + 1), (1 + n + i, b + 2 * i + 1, b + (2 * i + 2) % (2 * n)), (1 + n + i, b + (2 * i + 2) % (2 * n), 1 + n + j)]
    return np.array(V), F


def esfera(r, n=10, m=5):
    V = [(0, 0, r * .8)] + [(r * math.sin(a) * math.cos(b), r * math.sin(a) * math.sin(b), r * math.cos(a) * .8) for a in np.linspace(0, 1.75, m + 1)[1:] for b in np.linspace(0, math.tau, n, endpoint=False)]
    F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    F += [(1 + i * n + j, 1 + (i + 1) * n + j, 1 + (i + 1) * n + (j + 1) % n, 1 + i * n + (j + 1) % n) for i in range(m - 1) for j in range(n)]
    return np.array(V), F


GR, PQ = pedras()
_cache = {}


def _pecas():
    if _cache:
        return _cache
    _cache["casca"] = malha()
    _cache["dentes"] = dentes()
    g = np.random.default_rng(2)

    def espalha(L, base, dz):
        P, N = ponto(L[:, 0], L[:, 1], T + dz)
        r = []
        for p, n in zip(P, N):
            u = np.cross(n, (0, 0, 1))
            u /= np.linalg.norm(u)
            w = np.cross(n, u)
            a = g.uniform(0, 1)
            u, w = u * math.cos(a) + w * math.sin(a), w * math.cos(a) - u * math.sin(a)
            n = n + u * g.normal(0, .05) + w * g.normal(0, .05)
            v = base[0]
            r.append((p + v[:, :1] * u + v[:, 1:2] * w + v[:, 2:] * n, base[1]))
        return junta(r), P, N
    _cache["strass"], _cache["pp"], _cache["pn"] = espalha(GR, strass(.037), -.006)
    _cache["bolinha"], _, _ = espalha(PQ, esfera(.0125), .0)
    # mola e pino
    a = np.linspace(0, math.tau * 9, 220)
    mola = tubo(np.stack([np.linspace(-.17, .17, 220), .050 * np.cos(a), .050 * np.sin(a) - .005], -1), .011, 8)
    pino = tubo([(-.25, 0, -.005), (-.24, 0, -.005), (.24, 0, -.005), (.25, 0, -.005)], .018, 12)
    _cache["mola"] = junta([mola, pino])
    # orelhas da dobradiça, da casca até o pino
    o = []
    for x in (-.215, .215):
        w = np.linspace(0, math.tau, 24, endpoint=False)
        c = np.stack([.0 + np.where(np.cos(w) > 0, .085, .036) * np.cos(w), -.005 + .038 * np.sin(w)], -1)
        V = np.concatenate([np.c_[np.full(24, x + s * .018), c] for s in (-1, 1)])
        o.append((V, [(i, (i + 1) % 24, 24 + (i + 1) % 24, 24 + i) for i in range(24)] + [tuple(reversed(range(24))), tuple(range(24, 48))]))
    _cache["orelha"] = junta(o)
    return _cache


def _obj(nome, V, F, m, liso=180, angulo=None):
    me = bpy.data.meshes.new(nome)
    me.from_pydata(np.asarray(V).tolist(), [], F)
    me.materials.append(m)
    if liso:
        me.shade_smooth()
        if angulo:
            me.set_sharp_from_angle(angle=math.radians(angulo))
    o = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(o)
    return o


def _vazio(nome, pai=None):
    o = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(o)
    o.rotation_mode, o.parent = "QUATERNION", pai
    return o


def perola(nome, cor, claro, forca=.30, irid=380.0):
    """Madrepérola: lascas dobradas por dentro (voronoi vira normal), vincos claros e verniz liso por cima."""
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    b = nt.nodes["Principled BSDF"]
    for k, v in dict(Roughness=.27, Coat_Weight=1.0, Coat_Roughness=.04, Specular_IOR_Level=.9, Metallic=.22, Thin_Film_Thickness=irid, Thin_Film_IOR=1.45).items():
        b.inputs[k.replace("_", " ")].default_value = v

    def conta(classe, op, *e):
        n = N("ShaderNode" + classe)
        n.operation = op
        for i, x in enumerate(e):
            if hasattr(x, "links"):
                L(x, n.inputs[i])
            else:
                n.inputs[i].default_value = x
        return n.outputs[0]
    co, no = N("ShaderNodeTexCoord"), N("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value = 2.4
    L(co.outputs["Object"], no.inputs["Vector"])
    v = conta("VectorMath", "MULTIPLY_ADD", no.outputs["Color"], (.55,) * 3, co.outputs["Object"])
    v = conta("VectorMath", "MULTIPLY", v, (.8, 1.0, 1.9))
    vo, ve = N("ShaderNodeTexVoronoi"), N("ShaderNodeTexVoronoi")
    ve.feature = "DISTANCE_TO_EDGE"
    for x in (vo, ve):
        x.inputs["Scale"].default_value = 3.6
        L(v, x.inputs["Vector"])
    ge = N("ShaderNodeNewGeometry")
    # cada lasca inclina pra um lado e ainda encurva até a dobra
    d = conta("VectorMath", "SUBTRACT", v, vo.outputs["Position"])
    d = conta("VectorMath", "MULTIPLY", d, (1.3,) * 3)
    r = conta("VectorMath", "MULTIPLY_ADD", vo.outputs["Color"], (2 * forca,) * 3, (-forca,) * 3)
    r = conta("VectorMath", "ADD", r, d)
    r = conta("VectorMath", "NORMALIZE", conta("VectorMath", "ADD", r, ge.outputs["Normal"]))
    L(r, b.inputs["Normal"])
    vinco = N("ShaderNodeMapRange")
    vinco.inputs["From Max"].default_value, vinco.inputs["To Min"].default_value, vinco.inputs["To Max"].default_value = .03, .5, 0
    L(ve.outputs["Distance"], vinco.inputs["Value"])
    sp, mx = N("ShaderNodeSeparateColor"), N("ShaderNodeMix")
    mx.data_type = "RGBA"
    L(vo.outputs["Color"], sp.inputs[0])
    f = conta("Math", "MULTIPLY_ADD", sp.outputs[2], .45, .10)
    f = conta("Math", "MAXIMUM", f, vinco.outputs[0])
    L(f, mx.inputs["Factor"])
    mx.inputs["A"].default_value, mx.inputs["B"].default_value = (*cor, 1), (*claro, 1)
    L(mx.outputs["Result"], b.inputs["Base Color"])
    return m


def materiais(mat):
    M = {}
    M["perola"] = perola("perola", (.60, .50, .38), (.90, .83, .74), .42)
    M["creme"] = mat("creme", (.72, .63, .42), .28, Coat_Weight=.6, Coat_Roughness=.08, Subsurface_Weight=.15, Subsurface_Scale=.05)
    M["marrom"] = mat("marrom", (.040, .010, .007), .22, Coat_Weight=1.0, Coat_Roughness=.03)
    M["pedra"] = mat("pedra", (.93, .95, 1.0), .03, Metallic=1.0, Emission_Color=(.85, .92, 1, 1), Emission_Strength=.10)
    M["bola"] = mat("bola", (.75, .75, .76), .14, Metallic=1.0)
    M["ouro"] = mat("ouro_mola", (.80, .55, .25), .25, Metallic=.9)
    e = bpy.data.materials.new("faisca")
    e.use_nodes = True
    nt = e.node_tree
    nt.nodes.clear()
    em, ou = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    em.inputs[0].default_value, em.inputs[1].default_value = (1, .97, .90, 1), 3.2
    nt.links.new(em.outputs[0], ou.inputs[0])
    M["faisca"] = e
    return M


class Garra:
    def __init__(s, M, cor="perola", faiscas=True):
        c = _pecas()
        s.r = _vazio("garra")
        s.m = [_vazio("metade", s.r) for _ in range(2)]
        s.p = []
        fundo = M["creme"] if cor == "perola" else M["marrom"]
        for k, e in enumerate(s.m):
            for n, m, an in (("casca", M[cor], None), ("dentes", fundo, None), ("orelha", fundo, 40), ("strass", M["pedra"], 1), ("bolinha", M["bola"], None)):
                V, F = c[n]
                if n == "orelha" and k:
                    V = V * [.80, 1, 1]              # uma encaixa do lado da outra
                o = _obj("g_" + n, V, F, m, n != "strass", an)
                o.parent = e
                s.p.append(o)
        o = _obj("g_mola", *c["mola"], M["ouro"])
        o.parent = s.r
        s.p.append(o)
        s.abre(0)
        s.fa = None
        if faiscas:                                  # estrelinhas de brilho em cima das pedras
            s.fa = _obj("agua_faisca", [(0, 0, 0)] * (8 * 2 * len(GR)), [tuple(range(8 * i, 8 * i + 8)) for i in range(2 * len(GR))], M["faisca"], 0)
            s.fa.visible_shadow = s.fa.visible_diffuse = s.fa.visible_glossy = False
            s.fase = np.random.default_rng(9).random((2 * len(GR), 3))

    def abre(s, g):
        s.g = g
        for k, e in enumerate(s.m):
            # metade A abre em volta de x; B é ela girada 180 em z
            e.rotation_quaternion = Quaternion((0, 0, 1), math.pi * k) @ Quaternion((1, 0, 0), math.radians(g))

    def poe(s, loc, q=Quaternion(), esc=1.0, abre=None):
        s.r.location, s.r.rotation_quaternion = loc, q
        s.r.scale = (esc,) * 3 if not hasattr(esc, "__len__") else esc
        if abre is not None:
            s.abre(abre)
        for o in s.p:
            o.hide_render = False

    def brilha(s, t, cam, forca=1.0, tam=.15, ritmo=1.0, onda=None):
        """Faíscas em algumas pedras. onda(x) -> 0..1 acende em varredura."""
        c = _pecas()
        esc = s.r.scale[0]
        R = Matrix.Translation(s.r.location) @ s.r.rotation_quaternion.to_matrix().to_4x4() @ Matrix.Scale(esc, 4)
        cp = np.array(cam.location)
        cq = cam.rotation_quaternion
        cx, cy = np.array(cq @ Vector((1, 0, 0))), np.array(cq @ Vector((0, 1, 0)))
        V = []
        n = len(GR)
        for k, e in enumerate(s.m):
            A = np.array(R @ e.rotation_quaternion.to_matrix().to_4x4())
            P = c["pp"] @ A[:3, :3].T + A[:3, 3]
            Nn = c["pn"] @ A[:3, :3].T / esc
            for i in range(n):
                f = s.fase[k * n + i]
                d = cp - P[i]
                d = d / np.linalg.norm(d)
                viz = np.clip((Nn[i] @ d - .25) / .3, 0, 1)
                pisca = max(0, math.sin(math.tau * (t * ritmo * (.55 + .5 * f[0]) + f[1]))) ** 14
                if onda is not None:
                    pisca = max(pisca * .6, onda(GR[i, 0] if k == 0 else -GR[i, 0]) * (.55 + .45 * f[2]))
                h = tam * esc * forca * viz * pisca * (.6 + .7 * f[2])
                if h < .004:
                    V += [(0, 0, -50)] * 8
                    continue
                o = P[i] + d * .05 * esc
                for q in range(8):
                    a = math.tau * q / 8 + .12
                    r = h * (1 if q % 2 == 0 else .085) * (1.25 if q % 4 == 0 else 1)
                    V.append(tuple(o + (cx * math.sin(a) + cy * math.cos(a)) * r))
        s.fa.data.vertices.foreach_set("co", np.array(V, "f4").ravel())
        s.fa.data.update()
        s.fa.hide_render = False

    def some(s):
        for o in s.p + ([s.fa] if s.fa else []):
            o.hide_render = True
