"""Toucas elásticas de plástico pra tampar comida, em 3D. Reusa ../alho/cena.py (que traz manga, cereja e potes)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector

_e = importlib.util.spec_from_file_location("alho3d", Path(__file__).resolve().parents[1] / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K, G = H.B, H.K, H.G
clamp, suave, sai, mat, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 369
CORTES = [("A", 0.0), ("B", 3.5), ("C", 5.9), ("D", 7.7), ("E", 10.3)]
c_ = lambda r, z: (2 * r, 2 * r, r, z)
V3 = Vector
QX, QY, QZ = (lambda a: Quaternion((1, 0, 0), a)), (lambda a: Quaternion((0, 1, 0), a)), (lambda a: Quaternion((0, 0, 1), a))
RM, ZM = 1.15, 1.02                               # melancia: raio e altura do corte


def ruga(o, escala, forca, dist, esc=(1, 1, 1)):
    """Relevo fino no material."""
    nt = o.node_tree
    co, mp, tx, bu = (nt.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeBump"))
    mp.inputs["Scale"].default_value, tx.inputs["Scale"].default_value = esc, escala
    tx.inputs["Detail"].default_value = 4
    nt.links.new(co.outputs["Object"], mp.inputs[0])
    nt.links.new(mp.outputs[0], tx.inputs["Vector"])
    nt.links.new(tx.outputs[0], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = forca, dist
    nt.links.new(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    return o


def por_cor(nome, rough, **kw):
    """Material pintado pelo atributo 'cor' da malha."""
    m = mat(nome, (1, 1, 1), rough, **kw)
    nt = m.node_tree
    a = nt.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "cor"
    nt.links.new(a.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def filme(nome="filme"):
    """Plástico fininho: quase tudo passa, sobra o brilho nas rugas."""
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    N = lambda t: nt.nodes.new(t)
    L = nt.links.new
    uv, bu = N("ShaderNodeUVMap"), None
    ant = None
    for rot, ex, sc, fo in ((.5, .16, 9, .55), (2.0, .13, 11, .5), (3.6, .35, 5, .5)):
        mp, no, b = N("ShaderNodeMapping"), N("ShaderNodeTexNoise"), N("ShaderNodeBump")
        mp.inputs["Rotation"].default_value, mp.inputs["Scale"].default_value = (0, 0, rot), (ex, 1, 1)
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = sc, 2.5, .5
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = fo, .06
        L(uv.outputs[0], mp.inputs[0])
        L(mp.outputs[0], no.inputs["Vector"])
        L(no.outputs[0], b.inputs["Height"])
        if ant:
            L(ant.outputs[0], b.inputs["Normal"])
        ant = b
    lw, at, mu, ad = N("ShaderNodeLayerWeight"), N("ShaderNodeVertexColor"), N("ShaderNodeMath"), N("ShaderNodeMath")
    lw.inputs["Blend"].default_value = .30
    at.layer_name = "cor"
    L(ant.outputs[0], lw.inputs["Normal"])
    mu.operation, mu.inputs[1].default_value = "MULTIPLY", .33
    ad.operation, ad.inputs[1].default_value, ad.use_clamp = "ADD", .018, True
    L(lw.outputs["Fresnel"], mu.inputs[0])
    L(mu.outputs[0], ad.inputs[0])
    gl, tr, df, m1, m2 = N("ShaderNodeBsdfAnisotropic"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeBsdfDiffuse"), N("ShaderNodeMixShader"), N("ShaderNodeMixShader")
    gl.inputs["Roughness"].default_value = .13
    gl.inputs["Color"].default_value = (1, 1, 1, 1)
    df.inputs[0].default_value = (.92, .94, .97, 1)
    L(ant.outputs[0], gl.inputs["Normal"])
    L(ad.outputs[0], m1.inputs[0])
    L(tr.outputs[0], m1.inputs[1])
    L(gl.outputs[0], m1.inputs[2])
    L(at.outputs[0], m2.inputs[0])                 # branco onde o plástico junta em pregas
    L(m1.outputs[0], m2.inputs[1])
    L(df.outputs[0], m2.inputs[2])
    L(m2.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m


def materiais():
    M = {}
    M["filme"] = filme()
    M["elast"] = mat("elast", (.84, .85, .88), .30, Alpha=.86, Coat_Weight=.6, Coat_Roughness=.12)
    M["casca"] = por_cor("casca", .24, Coat_Weight=.6, Coat_Roughness=.10)
    M["polpa"] = ruga(por_cor("polpa", .30, Coat_Weight=.7, Coat_Roughness=.12, Subsurface_Weight=.12, Subsurface_Scale=.05), 26, .35, .012)
    M["semente"] = mat("semente", (.012, .008, .006), .18, Coat_Weight=.8)
    M["louca"] = mat("louca", (.84, .84, .83), .13, Coat_Weight=.9, Coat_Roughness=.04)
    M["filete"] = mat("filete", (.03, .16, .11), .2, Coat_Weight=.6)
    M["tomate"] = mat("tomate", (.56, .010, .008), .16, Coat_Weight=.7, Coat_Roughness=.06, Subsurface_Weight=.12, Subsurface_Scale=.05)
    M["cabo"] = mat("cabo", (.07, .20, .02), .5)
    M["kum"] = ruga(mat("kum", (.62, .125, .002), .24, Coat_Weight=.5, Coat_Roughness=.12, Subsurface_Weight=.15, Subsurface_Scale=.05), 60, .15, .004)
    M["morango"] = por_cor("morango", .22, Coat_Weight=.7, Coat_Roughness=.10, Subsurface_Weight=.10, Subsurface_Scale=.04)
    M["folha"] = mat("folha", (.055, .20, .018), .45)
    M["milho"] = por_cor("milho", .26, Coat_Weight=.6, Coat_Roughness=.10, Subsurface_Weight=.15, Subsurface_Scale=.04)
    M["inox"] = mat("inox", (.55, .56, .58), .22, Metallic=.65, Coat_Weight=.4)
    M["preto"] = mat("preto", (.015, .015, .017), .3, Coat_Weight=.4)
    M["azul"] = mat("azul", (.010, .20, .52), .28, Coat_Weight=.5)
    M["amarelo"] = mat("amarelo", (.80, .36, .01), .28, Coat_Weight=.5)
    return M


def pinta(o, cores):
    at = o.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.asarray(cores, dtype=np.float32).ravel())
    return o


def grade(nl, na, volta=True):
    F = []
    for i in range(nl - 1):
        for j in range(na if volta else na - 1):
            k = (j + 1) % na
            F.append((i * na + j, i * na + k, (i + 1) * na + k, (i + 1) * na + j))
    return F


# ---------------------------------------------------------------- touca
class Touca:
    """Filme transparente com elástico franzido na borda. `poe` estica, molda e encaixa.
    Nome começa com 'agua': a malha muda de forma por quadro."""
    NP, SP = 84, 6
    RC = .33                                       # raio do elástico solto

    def __init__(s, M, sem=0):
        s.na = na = s.NP * s.SP
        rnd = np.random.default_rng(sem)
        s.th = th = math.tau * np.arange(na) / na
        s.c, s.s = np.cos(th), np.sin(th)
        pr = np.repeat(rnd.uniform(.55, 1.25, s.NP), s.SP)
        s.prega = np.tile(np.cos(math.tau * np.arange(s.SP) / s.SP), s.NP) * pr
        s.sorte = np.interp(np.arange(na) / s.SP, np.arange(s.NP + 1), np.append(z := rnd.uniform(-1, 1, s.NP), z[0]))
        s.rho = np.concatenate([[.004], np.linspace(.05, .90, 20), [.94, .97, .99, 1.0]])
        s.saia = np.linspace(0, 1, 9)[1:]
        nr = len(s.rho) + len(s.saia)
        # rugas: ondas radiais que crescem pra borda e amassado de sacola solta
        R = s.rho[:, None]
        s.rug = sum(a * np.cos(th[None] * k + f + 2.0 * np.sin(3 * R + f)) for k, f, a in ((9, 1.0, .5), (17, 2.2, .6), (29, .4, .5), (43, 4.0, .4)))
        s.rug = np.sign(s.rug) * np.abs(s.rug) ** .8 * R ** 1.6
        X, Y = R * s.c[None], R * s.s[None]
        s.am = sum(a * np.sin(X * k * math.cos(q) + Y * k * math.sin(q) + f) for k, q, f, a in ((9, .3, 0, 1), (13, 1.5, 1, .8), (17, 2.6, 2, .7), (23, 4.1, 3, .5), (31, 5.2, 4, .35)))
        V = np.zeros((nr * na, 3))
        s.f = obj("agua_filme", V, grade(nr, na), M["filme"], 0)
        s.f.data.shade_smooth()
        uv = s.f.data.uv_layers.new(name="UVMap")
        q = np.concatenate([s.rho, 1 + .16 * s.saia])[:, None]
        co = np.stack([(q * s.c[None]).ravel(), (q * s.s[None]).ravel()], 1)
        li = np.empty(len(s.f.data.loops), dtype=np.int32)
        s.f.data.loops.foreach_get("vertex_index", li)
        uv.data.foreach_set("uv", co[li].astype(np.float32).ravel())
        s.f.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
        s.nc = 12
        s.e = obj("agua_elast", np.zeros((s.nc * na, 3)), grade(s.nc, na) + [((s.nc - 1) * na + j, (s.nc - 1) * na + (j + 1) % na, (j + 1) % na, j) for j in range(na)], M["elast"], 0)
        s.e.data.shade_smooth()
        for o in (s.f, s.e):
            o.rotation_mode = "QUATERNION"
            o.data.update()

    def pecas(s):
        return [s.f, s.e]

    @staticmethod
    def contorno(c, s, a, b, n):
        return a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)

    def poe(s, loc, q=None, forma=(1, 1, 2), e=1.0, k=1.0, h=.1, queda=.14, kb=1.0, p=2.4, onda=None, bolsa=0.0, treme=0.0):
        """e: 0 solta e franzida, 1 esticada. k: folga além da borda. h: altura do domo. kb: aperto embaixo da borda.
        onda: função(ângulo) -> deslocamento do elástico. bolsa: barriga de ar. treme: vibração do filme."""
        x1, y1 = s.contorno(s.c, s.s, *forma)
        x = s.RC * s.c * (1 - e) + x1 * k * e
        y = s.RC * s.s * (1 - e) + y1 * k * e
        dx, dy = np.roll(x, -1) - np.roll(x, 1), np.roll(y, -1) - np.roll(y, 1)
        d = np.maximum(np.hypot(dx, dy), 1e-6)
        nx, ny = dy / d, -dx / d
        ee = clamp(e)
        solto = (1 - ee) ** 1.3
        w = onda(s.th) if onda else 0.0
        qd = queda * (.30 + .70 * ee) - w
        kk = 1 + (kb - 1) * ee
        R = s.rho[:, None]
        alt = (h * ee + bolsa) * (1 - R ** p)
        zf = alt + s.rug * (.010 + .5 * treme) * ee + s.am * solto * .045 * (1 - .5 * R)
        X, Y = x[None] * R, y[None] * R
        S = s.saia[:, None]
        fr = .010 * ee + .055 * solto              # fundura da prega
        g = .022 * np.sin(math.pi * S ** .7) * ee + s.prega[None] * fr * S ** 1.4 * .8
        kx = 1 + (kk - 1) * S ** 1.6
        Xs, Ys = x[None] * kx + nx[None] * g, y[None] * kx + ny[None] * g
        Zs = -qd * S ** .9 + s.sorte[None] * .02 * solto * S
        P = np.stack([np.concatenate([X, Xs]), np.concatenate([Y, Ys]), np.concatenate([zf, np.broadcast_to(Zs, Xs.shape)])], -1).reshape(-1, 3)
        s.f.data.vertices.foreach_set("co", P.astype(np.float32).ravel())
        # branco das pregas: mais forte perto do elástico e quando está solta
        a = np.concatenate([np.broadcast_to(.05 * solto + .06 * clamp(1) * np.maximum(0, R - .93) / .07 + .02 * np.maximum(0, s.rug), X.shape),
                            np.broadcast_to((.06 + .26 * S) * (1 + .7 * s.prega[None]) + .25 * solto, Xs.shape)]).ravel()
        a = np.clip(a, 0, .85)
        s.f.data.color_attributes["cor"].data.foreach_set("color", np.stack([a, a, a, np.ones_like(a)], 1).astype(np.float32).ravel())
        # elástico: rosca achatada toda pregueada
        ph = math.tau * np.arange(s.nc)[:, None] / s.nc
        la, al = .036 * ee + .105 * solto, .042 * ee + .080 * solto
        m = 1 + (.30 * ee + .42 * solto) * s.prega[None] * (.6 + .4 * np.cos(ph))
        rr, zz = la * np.cos(ph) * m, al * np.sin(ph) * (1 + .22 * s.prega[None])
        gx = (1 - ee) * .012 * s.sorte
        cx, cy = x * kk + nx * gx, y * kk + ny * gx
        E = np.stack([cx[None] + nx[None] * rr, cy[None] + ny[None] * rr, np.broadcast_to(-qd + s.sorte * .012, x.shape)[None] + zz], -1).reshape(-1, 3)
        s.e.data.vertices.foreach_set("co", E.astype(np.float32).ravel())
        for o in (s.f, s.e):
            o.data.update()
            o.hide_render = False
            o.location, o.rotation_quaternion = loc, q or Quaternion()


# ---------------------------------------------------------------- comida
def melancia(M):
    r = vazio("melancia")
    rnd = np.random.default_rng(3)
    na, nl = 288, 70
    th = math.tau * np.arange(na) / na
    V, C = [], []
    t0 = math.asin(ZM / RM * .985)
    for i in range(nl):
        u = i / (nl - 1)
        f = -math.pi / 2 + (math.pi / 2) * u        # do polo de baixo ao corte
        q, z = RM * math.cos(f), ZM * (1 + math.sin(f))
        z = max(z, .015 + .02 * q)
        V += [(q * math.cos(a), q * math.sin(a), z) for a in th]
        for a in th:
            ond = .040 * math.sin(11 * z + 3 * a) + .030 * math.sin(27 * z + 5 * a) + .022 * math.sin(61 * z + 11 * a)
            v = math.cos(12 * (a + ond))
            l = clamp((v + .05 + .22 * math.sin(43 * z + 7 * a)) * 2.6)
            m = .5 + .5 * math.sin(37 * a + 9 * math.sin(23 * z)) * math.sin(51 * z + 4 * a)
            C.append((.13 - .105 * l - .03 * m, .27 - .205 * l - .05 * m, .035 - .022 * l, 1))
    # borda arredondada e casca clara
    for q, z, c in ((RM - .004, ZM + .012, (.20, .34, .06)), (RM - .018, ZM + .024, (.42, .55, .20)), (RM - .045, ZM + .028, (.72, .78, .52))):
        V += [(q * math.cos(a), q * math.sin(a), z) for a in th]
        C += [(*c, 1)] * na
    pinta(obj("casca", V, grade(nl + 3, na), M["casca"], 180), C).parent = r
    # polpa
    V, C, nr = [], [], 44
    for i in range(nr):
        q = (RM - .045) * (1 - i / (nr - 1)) + .002
        for a in th:
            x, y = q * math.cos(a), q * math.sin(a)
            g = .010 * math.sin(7 * x + 2) * math.sin(6 * y) + .006 * math.sin(19 * x + 4 * y) + .004 * math.sin(31 * y - 9 * x)
            V.append((x, y, ZM + .028 + g * clamp((RM - .08 - q) / .1)))
            e = q / RM + .010 * math.sin(11 * a) + .006 * math.sin(29 * a)
            k = clamp((e - .84) / .085)
            v = .93 + .10 * math.sin(5 * a + 7 * q) * math.sin(13 * q)
            ver, cla = np.array((.60 * v, .018, .022)), np.array((.80, .74, .50))
            C.append((*(ver * (1 - k) + cla * k), 1))
    pinta(obj("polpa", V, grade(nr, na), M["polpa"], 180), C).parent = r
    # sementes em coroa, deitadas e meio enterradas
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1)
    o = bpy.context.object
    for v in o.data.vertices:
        x, y, z = v.co
        v.co = (.046 * x, .027 * y * (1 - .45 * x), .014 * z)
    me = o.data
    me.shade_smooth()
    bpy.data.objects.remove(o)
    rd = random.Random(12)
    for q, n in ((.80, 20), (.60, 13), (.38, 7)):
        for i in range(n):
            a = math.tau * (i + rd.uniform(-.28, .28)) / n + q * 5
            rr = q + rd.uniform(-.055, .055)
            poe_malha("semente", me, M["semente"], r, (rr * math.cos(a), rr * math.sin(a), ZM + .034), rd.uniform(.85, 1.1), (rd.uniform(-.2, .2), rd.uniform(-.2, .2), a + rd.uniform(-.4, .4)))
    return r


def morango(M):
    """Morango com covinhas, sementinhas claras e coroa de folhas. Eixo z, ponta pra baixo."""
    nl, na, V, C = 44, 60, [], []
    for i in range(nl):
        u = i / (nl - 1)
        q = max(.004, .80 * math.sin(math.pi * u ** .72) ** .72 * (1 - .10 * u) * (.62 + .42 * u))
        z = -1.05 + 1.75 * u
        for j in range(na):
            a = math.tau * j / na
            lin = u * 10
            fase = (a / math.tau * 11 + .5 * (int(lin) % 2)) % 1
            dd = math.hypot((fase - .5) * 1.5, (lin % 1 - .5) * 1.6)
            cov = math.exp(-(dd / .30) ** 2)
            sem = clamp((.17 - dd) / .05)
            k = q * (1 - .055 * cov + .035 * sem)
            V.append((k * math.cos(a), k * math.sin(a), z))
            cla = clamp((u - .86) / .14)
            c = np.array((.60, .012, .012)) * (1 - cla) + np.array((.72, .22, .10)) * cla
            c = c * (1 - .25 * cov) * (1 - sem) + np.array((.80, .50, .10)) * sem
            C.append((*c, 1))
    F = grade(nl, na) + [tuple(reversed(range(na))), tuple(range((nl - 1) * na, nl * na))]
    o = pinta(obj("morango", V, F, M["morango"], 180), C)
    me = o.data
    bpy.data.objects.remove(o)
    V, F = [], []
    for i in range(9):
        a = math.tau * i / 9
        b = len(V)
        for k in range(7):
            u = k / 6
            w, q, z = .17 * math.sin(math.pi * (u * .85 + .12)) * (1 - .3 * u), .05 + .66 * u, .70 + .10 * math.sin(2.6 * u) - .18 * u * u
            for l in (-1, 0, 1):
                V.append((q * math.cos(a) - l * w * math.sin(a), q * math.sin(a) + l * w * math.cos(a), z + .05 * abs(l)))
        F += [(b + 3 * k + l, b + 3 * k + l + 1, b + 3 * k + l + 4, b + 3 * k + l + 3) for k in range(6) for l in (0, 1)]
    o = obj("coroa", V, F, M["folha"], 180)
    o.modifiers.new("s", "SOLIDIFY").thickness = .03
    fo = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    return me, fo


def espiga(M):
    """Espiga de milho deitada no eixo x, grão por grão no relevo."""
    nl, na, V, C = 300, 14 * 10, [], []
    comp = 1.95
    for i in range(nl):
        u = i / (nl - 1)
        lin = u * 32
        R = .235 * (clamp(u / .05) ** .5) * (1 - .62 * clamp((u - .55) / .45) ** 2.2) + .004
        for j in range(na):
            a = math.tau * j / na
            fx, fz = (j / 10) % 1 - .5, lin % 1 - .5
            g = max(0, 1 - (abs(fx) * 2) ** 3.2) ** .5 * max(0, 1 - (abs(fz) * 2) ** 3.6) ** .5
            k = R * (.86 + .15 * g)
            V.append((comp * (u - .5), k * math.cos(a), k * math.sin(a)))
            v = .92 + .08 * math.sin(int(lin) * 3.7 + int(j / 10) * 5.1)
            c = np.array((.80 * v, .42 * v, .018)) * (.55 + .45 * g)
            C.append((*c, 1))
    o = pinta(obj("milho", V, grade(nl, na) + [tuple(reversed(range(na))), tuple(range((nl - 1) * na, nl * na))], M["milho"], 180), C)
    me = o.data
    bpy.data.objects.remove(o)
    return me


def amontoa(n, raio, forma, fundo, sem, zb, cone=.95, varia=.06, passos=420):
    """Bolas soltas que assentam dentro de uma vasilha (forma da borda, função do fundo)."""
    a, b, ex = forma
    g = np.random.default_rng(sem)
    q, t = np.sqrt(g.random(n)) * .75, g.random(n) * math.tau
    p = np.stack([a * q * np.cos(t), b * q * np.sin(t), .4 + np.linspace(0, 2.6, n)], 1)
    r = raio * g.uniform(1 - varia, 1 + varia, n)
    for k in range(passos):
        p[:, 2] -= .020
        p[:, :2] *= 1 - .0015
        for _ in range(4):
            d = p[:, None] - p[None]
            di = np.linalg.norm(d, axis=2) + np.eye(n) * 9
            pen = np.clip(r[:, None] + r[None] - di, 0, None)
            p += (d / di[..., None] * (pen * .40)[..., None]).sum(1)
            la, lb = a - r - .05, b - r - .05
            rh = (np.abs(p[:, 0] / la) ** ex + np.abs(p[:, 1] / lb) ** ex) ** (1 / ex)
            lim = np.clip(.95 - np.clip(p[:, 2] - zb - .02, 0, None) * cone, .05, .95)
            f = np.where(rh > lim, lim / np.maximum(rh, 1e-6), 1)
            p[:, :2] *= f[:, None]
            p[:, 2] = np.maximum(p[:, 2], fundo(np.minimum(rh, 1)) + r)
    return p, r


class Prato:
    """Vasilha com comida. Origem na mesa; sabe a altura do domo que a touca precisa."""

    def __init__(s, nome, forma, zb, queda, kb):
        s.r = vazio(nome)
        s.forma, s.zb, s.queda, s.kb = forma, zb, queda, kb
        s.com = []

    def fecha(s):
        bpy.context.view_layer.update()
        a, b, n = s.forma
        s.p_ = [o for o in s.r.children_recursive if o.type == "MESH"]
        h = .02
        for o in s.com:
            co = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
            o.data.vertices.foreach_get("co", co)
            mw = np.array(o.matrix_world)
            P = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
            rh = (np.abs(P[:, 0] / a) ** n + np.abs(P[:, 1] / b) ** n) ** (1 / n)
            q = (rh < .985) & (P[:, 2] > s.zb - .02)
            if (P[:, 2] > s.zb).any() and rh[P[:, 2] > s.zb].max() > .985:
                print("AVISO: comida passa da borda", s.r.name, o.name, float(rh[P[:, 2] > s.zb].max()))
            if q.any():
                h = max(h, float(((P[q, 2] - s.zb) / (1 - rh[q] ** 2.4)).max()))
        s.h = h + .03
        print("domo", s.r.name, round(s.h, 3))
        return s

    def pecas(s):
        return s.p_


def tigela(M):
    s = Prato("tigela", (1.0, 1.0, 2), .82, .17, .975)
    H.loft("t", [c_(.44, 0), c_(.47, .02), c_(.47, .06), c_(.62, .13), c_(.82, .32), c_(.94, .58), c_(.985, .79), c_(.995, .81), c_(.985, .822), c_(.965, .81), c_(.90, .56), c_(.77, .33), c_(.56, .16), c_(.30, .11)], M["louca"], s.r, liso=60)
    tv, tc = B.malha_tomate("t", M["tomate"], M["cabo"])
    P, R = amontoa(44, .178, (.97, .97, 2), lambda q: .13 + .55 * q ** 2.4, 5, .82)
    rnd = random.Random(2)
    for p, r in zip(P, R):
        q = (rnd.uniform(-.9, .9), rnd.uniform(-.9, .9), rnd.uniform(0, 6))
        s.com.append(poe_malha("tom", tv, None, s.r, tuple(p), r, q))
        if rnd.random() < .45:
            s.com.append(poe_malha("cab", tc, None, s.r, tuple(p), r, q))
    return s.fecha()


def prato(M):
    s = Prato("prato", (1.08, 1.08, 2), .20, .10, .90)
    H.loft("p", [c_(.60, 0), c_(.63, .012), c_(.70, .04), c_(1.0, .165), c_(1.07, .19), c_(1.075, .20), c_(1.06, .206), c_(.98, .185), c_(.68, .065), c_(.40, .05)], M["louca"], s.r, liso=60)
    H.loft("fi", [c_(1.035, .2015), c_(1.035, .206), c_(1.01, .2005), c_(1.01, .196)], M["filete"], s.r, tampa0=False, tampa1=False, liso=60)
    me, fo = morango(M)
    lug = [(.60 * math.cos(math.tau * i / 7 + .2), .60 * math.sin(math.tau * i / 7 + .2), .30, 1) for i in range(7)] + [(0, 0, .30, 1)] + [(.33 * math.cos(math.tau * i / 4 + .7), .33 * math.sin(math.tau * i / 4 + .7), .60, 2) for i in range(4)] + [(0, .02, .88, 3)]
    rnd = random.Random(6)
    for i, (x, y, z, n) in enumerate(lug):
        a = math.atan2(y, x)
        # ponta pra fora e pra cima, folha à mostra aqui e ali
        q = QZ(a + rnd.uniform(-.4, .4)) @ QY(rnd.uniform(1.9, 2.3) if n < 3 else 2.75) @ QZ(rnd.uniform(0, 6))
        e = .285 * rnd.uniform(.94, 1.06)
        for m in (me, fo):
            o = poe_malha("mor", m, None, s.r, (x, y, z), e)
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = q
            s.com.append(o)
    return s.fecha()


def travessa(M):
    s = Prato("travessa", (1.42, .92, 4.2), .30, .13, .95)
    n = 96
    th = math.tau * np.arange(n) / n
    V = []
    perf = [(.80, 0), (.82, .012), (.86, .05), (.97, .25), (.995, .285), (.997, .297), (.985, .304), (.955, .28), (.84, .085), (.60, .06), (.02, .06)]
    for k, z in perf:
        x, y = Touca.contorno(np.cos(th), np.sin(th), s.forma[0] - 1.0 * (1 - k), s.forma[1] - .9 * (1 - k) if k > .1 else .01, s.forma[2])
        if k < .1:
            x = x * .05
        V += list(zip(x, y, [z] * n))
    obj("tr", V, grade(len(perf), n) + [tuple(reversed(range(n)))], M["louca"], 60).parent = s.r
    me = espiga(M)
    for x, y, z, a, g in ((-.02, .46, .31, .03, 0), (.06, .02, .31, math.pi - .04, 1.0), (.0, .24, .66, .06, 2.0)):
        o = poe_malha("esp", me, None, s.r, (x, y, z))
        o.rotation_euler = Euler((g, 0, a))
        s.com.append(o)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=1)
    o = bpy.context.object
    kum = o.data
    kum.shade_smooth()
    kum.materials.append(M["kum"])
    bpy.data.objects.remove(o)
    rnd = random.Random(9)
    for i in range(9):
        o = poe_malha("kum", kum, None, s.r, (-1.10 + .275 * i, -.50 + rnd.uniform(-.03, .03), .215))
        o.scale, o.rotation_euler = (.155, .132, .132), Euler((0, rnd.uniform(-.3, .3), rnd.uniform(0, 3)))
        s.com.append(o)
    for i in range(6):
        o = poe_malha("kum", kum, None, s.r, (-.82 + .33 * i, -.40 + rnd.uniform(-.03, .03), .415))
        o.scale, o.rotation_euler = (.150, .130, .130), Euler((0, rnd.uniform(-.3, .3), rnd.uniform(0, 3)))
        s.com.append(o)
    return s.fecha()


# ---------------------------------------------------------------- tampas que não servem
def tampas(M):
    p = vazio("tpanela")
    H.loft("cupula", [c_(.60, 0), c_(.62, .008), c_(.62, .03), c_(.58, .045), c_(.44, .10), c_(.22, .14), c_(.02, .15)], M["inox"], p, liso=50)
    H.loft("pomo", [c_(.05, .14), c_(.05, .19), c_(.115, .215), c_(.125, .25), c_(.10, .28), c_(.02, .285)], M["preto"], p, liso=50)
    q = vazio("tpote")
    H.loft("placa", [(.98, .70, .13, 0), (1.0, .72, .14, .015), (1.0, .72, .14, .07), (.96, .68, .12, .09), (.80, .52, .08, .09), (.78, .50, .07, .07), (.05, .04, .01, .07)], M["azul"], q, liso=40)
    r = vazio("tpequena")
    H.loft("rosca", [c_(.27, 0), c_(.28, .01), c_(.28, .11), c_(.26, .13), c_(.20, .13), c_(.19, .115), c_(.01, .115)], M["amarelo"], r, liso=40)
    return p, q, r


def caminho(ch, t):
    """ch: (tempo, posição, giro, g até o próximo). g=0 desliza reto; g>0 é voo com essa gravidade."""
    if t <= ch[0][0]:
        i, u = 0, 0
    elif t >= ch[-1][0]:
        return V3(ch[-1][1]), ch[-1][2]
    else:
        i = max(j for j, c in enumerate(ch[:-1]) if c[0] <= t)
        u = (t - ch[i][0]) / (ch[i + 1][0] - ch[i][0])
    a, b = ch[i], ch[i + 1]
    d = b[0] - a[0]
    p = V3(a[1]).lerp(V3(b[1]), u)
    p.z += a[3] / 2 * d * d * u * (1 - u)
    return p, a[2].slerp(b[2], u)


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.060, .010, .165, 1)
    nt["Roughness"].default_value = .5
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.86, .84, 1, 1), .42
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.72, .40, 1), 420
    l["contra"].color, l["lado"].color = (1, .95, .90), (.93, .95, 1)
    l["chave"].energy = 520


# ---------------------------------------------------------------- filme
CHAO = [(-.50, -1.60, .3), (.52, -1.60, 1.4), (1.08, -.74, 2.0), (-1.10, -.80, 4.0)]     # toucas no chão
TS = 2.40                                         # estalo na melancia


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.mel = melancia(M)
        s.tig, s.pra, s.tra = tigela(M), prato(M), travessa(M)
        s.tp = tampas(M)
        s.t = [Touca(M, i) for i in range(len(CHAO))]
        s.tudo = [o for r in (s.mel, s.tig.r, s.pra.r, s.tra.r, *s.tp) for o in r.children_recursive if o.type == "MESH"] + [o for t in s.t for o in t.pecas()]

    def liga(s, r):
        for o in r.children_recursive:
            if o.type == "MESH":
                o.hide_render = False

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=2.0):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def amassa(s, r, d, a=.05, loc=(0, 0, 0), giro=0.0):
        am = 1 - a * math.exp(-d * 9) * math.cos(d * 32) if d > 0 else 1
        r.location, r.rotation_quaternion = loc, QZ(giro)
        r.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)
        return am

    def encaixa(s, tc, d, loc, forma, zb, h, queda, kb, alto=1.25, abre=.34, desce=.13, giro=0.0, de=None, am=1.0):
        """Touca chega solta, abre no ar, desce e estala na borda em d=0."""
        loc = V3(loc)
        topo = loc + V3((0, 0, zb))
        if d < 0:
            t0 = -(abre + desce)
            u = clamp((d - t0) / abre)
            e = B.mola(u * .75, 4.2, 1.5) if d > t0 else 0
            k = 1.15
            v = clamp((d + desce) / desce) ** 1.6
            z = alto * (1 - v)
            p = topo + V3((0, 0, z))
            q = QZ(giro)
            if d < t0 and de:
                p, q = de(d - t0, topo + V3((0, 0, alto)))
            tr = .010 * math.exp(-(d - t0) * 5) * math.sin((d - t0) * 95) if d > t0 else 0
            tc.poe(p, q, forma, max(0, e), k + tr * 2, h, queda, 1.0, bolsa=.10 * e + .20 * v * (1 - v) * 4 * .5, treme=abs(tr) + .004 * e)
            return
        a = math.exp(-d * 8)
        rod = lambda th: .045 * math.exp(-d * 5) * np.sin(4 * th - d * 34) * clamp(d / .04)
        kbb = kb + (1.08 - kb) * math.exp(-d * 30) - .018 * math.exp(-d * 9) * math.sin(d * 38)
        tc.poe(topo * 1.0 + V3((0, 0, (am - 1) * zb)), QZ(giro), forma, 1.0, 1.0 + .10 * math.exp(-d * 34), h * (1 + .22 * a * math.cos(d * 30) ** 2), queda, kbb, onda=rod, treme=.020 * a * math.cos(d * 60))

    def solta(s, i, t=0.0, z=0.0, q=None, p=None):
        x, y, a = CHAO[i]
        s.t[i].poe(p or V3((x, y, .165 + z)), q or QZ(a), e=0.0)

    # ---- A
    def tampas_a(s, t):
        """Três tampas tentam e escorregam."""
        z = ZM + .05
        pan, pot, peq = s.tp
        D = QX(0)
        chs = (
            [(-.20, (.10, .05, z + .50), QY(.30), 30), (.0, (.16, .0, z + .20), QY(.34) @ QX(.1), 0), (.10, (.24, -.05, z + .02), QY(-.02), 30), (.20, (.36, -.10, z + .06), QY(.16), 0),
             (.42, (.84, -.24, z + .06), QY(.20), 0), (.55, (1.22, -.38, z + .02), QY(.72), 30), (.80, (1.72, -.62, .64), QY(1.55), 22), (.95, (2.05, -.72, .64), QY(1.60) @ QZ(1.5), 0), (1.5, (3.6, -1.1, .64), QY(1.60) @ QZ(4.2), 0)],
            [(-.32, (-.95, .15, z + 2.9), QZ(.9) @ QY(-1.3), 9), (.0, (-.62, .1, z + .85), QZ(.5) @ QY(-.55), 9), (.46, (-.36, .0, z + .24), QZ(.35) @ QY(-.42), 0), (.54, (-.40, -.02, z + .015), QZ(.3), 34), (.72, (-.62, -.10, z + .10), QZ(.1) @ QY(-.24), 0),
             (.90, (-.98, -.24, z + .10), QZ(-.1) @ QY(-.42), 0), (1.02, (-1.38, -.36, z - .18), QZ(-.2) @ QY(-1.0), 28), (1.22, (-1.95, -.50, .52), QZ(-.3) @ QY(-1.9), 26), (1.6, (-3.4, -.7, .40), QZ(-.4) @ QY(-3.1), 0)],
            [(.62, (.10, -.25, z + 2.6), QZ(0) @ QX(.5), 0), (1.02, (.10, -.28, z + .0), D, 34), (1.14, (.11, -.30, z), QX(.05), 0), (1.74, (.11, -.30, z), D, 30), (2.14, (1.9, .9, z + .4), QX(2.5) @ QY(1.5), 30), (2.4, (3.4, 1.5, .4), QX(4.5) @ QY(2.5), 0)])
        for r, ch in zip((pan, pot, peq), chs):
            if t < ch[0][0] and r is not pan or t > ch[-1][0]:
                continue
            s.liga(r)
            r.location, r.rotation_quaternion = caminho(ch, t)

    def pulo(s, i, tl, dur):
        """Do chão até em cima da melancia, girando."""
        x, y, a = CHAO[i]

        def de(d, alvo):
            u = clamp((d + dur) / dur)
            p0 = V3((x, y, .165))
            if d < -dur:                             # encolhe pra pular
                return p0, QZ(a)
            p = p0.lerp(alvo, u ** 2.2)
            p.z = p0.z + (alvo.z - p0.z) * (1 - (1 - u) ** 2) + .15 * math.sin(math.pi * u)
            p.y = p0.y + (alvo.y - p0.y) * u ** 2.6
            return p, QZ(a * (1 - u)) @ QX(-math.tau * suave(u))
        return de

    def tomadaA(s, t):
        s.liga(s.mel)
        s.tampas_a(t)
        d = t - TS
        am = s.amassa(s.mel, d, .05)
        if t > 2.55:                               # a teimosa tenta de novo e quica no plástico
            zq = ZM + .09
            s.liga(s.tp[2])
            s.tp[2].location, s.tp[2].rotation_quaternion = caminho([(2.55, (.30, -.30, zq + 2.4), QX(.4), 0), (2.93, (.10, -.22, zq), QX(.0), 26), (3.24, (.48, -.62, zq + .16), QX(.7), 26), (3.70, (1.9, -1.8, .15), QX(4.0), 0)], t)
        for i in range(1, len(CHAO)):
            pu = .10 * max(0, math.sin(math.pi * clamp((d - .02 * i) / .16))) if d > 0 else 0
            s.solta(i, z=pu)
        s.encaixa(s.t[0], d, (0, 0, 0), (RM + .012, RM + .012, 2), ZM + .03, .045, .20, .985, alto=1.15, abre=.30, desce=.13, de=s.pulo(0, 0, .42), am=am)
        k = suave(t / 3.5)
        tr = 0
        for ti, a in ((.10, .02), (.54, .025), (1.02, .012), (TS, .05), (2.93, .02)):
            if t > ti:
                tr += a * math.exp(-(t - ti) * 10) * math.sin((t - ti) * 80)
        s.mira(-14 + 22 * k, 33 - 5 * k, 10.6 - .6 * k, (0, -.28, .86 - .10 * k + tr), 62, 2 - 2 * k)

    # ---- B
    def tomadaB(s, t):
        """De frente: solta, estica, e vira qualquer forma."""
        fs = [(0, (.33, .33, 2), 0), (.34, (.98, .98, 2), 1), (.80, (.50, .50, 2), .35), (1.14, (.90, .90, 5), 1), (1.66, (1.30, .62, 2), 1), (2.02, (1.20, 1.20, 2), 1)]
        a, b, n, e = .33, .33, 2.0, 0.0
        for (t0, f0, e0), (t1, f1, e1) in zip(fs, fs[1:]):
            if t < t1 - .10:
                continue
            u = B.mola((t - t1 + .10) * 2.6, 3.4, 1.5)
            a, b, n, e = a + (f1[0] - a) * u, b + (f1[1] - b) * u, n + (f1[2] - n) * clamp(u), e + (e1 - e) * u
        gx = -.95 + .30 * math.sin(t * 2.2)
        s.t[0].poe(V3((0, .3, 1.75)), QZ(.30 * math.cos(t * 2.0)) @ QX(1.571 + gx * .55) @ QZ(t * .8), (max(.2, a), max(.2, b), max(1.8, n)), clamp(e, 0, 1.0), 1.0, .22, .12, 1.0, treme=.006 * abs(math.sin(t * 60)) * math.exp(-((t * 3) % 1) * 4), bolsa=.04 * math.sin(t * 7) * e)
        k = suave(t / 2.4)
        s.mira(-10 + 22 * k, 6 + 4 * k, 8.2 + 1.6 * suave(t / .6), (0, .3, 1.75), 62, 0, .3, 1.8)

    # ---- C
    def tomadaC(s, t):
        """Pertinho da borda: desce, passa e abraça."""
        s.liga(s.tig.r)
        d = t - .78
        am = s.amassa(s.tig.r, d, .05)
        g = s.tig
        s.encaixa(s.t[0], d, (0, 0, 0), (g.forma[0] + .012, g.forma[1] + .012, 2), g.zb, g.h, g.queda, g.kb, alto=1.35, abre=.30, desce=.34, am=am)
        k = suave(t / 1.8)
        tr = .035 * math.exp(-d * 10) * math.sin(d * 80) if d > 0 else 0
        s.mira(-34 + 40 * k, 13 + 5 * k, 8.3 - .5 * k, (0, 0, .98 + tr), 62, -3 + 3 * k, .9, 1.8)

    # ---- D
    LUG = (((-.72, -1.15, 0), .3, .70), ((.86, .42, 0), 1.0, 1.30), ((-.35, 2.05, 0), -.10, 1.90))

    def tomadaD(s, t):
        """Tigela, prato, travessa: três estalos."""
        tr = 0
        for i, (g, (loc, a, ti)) in enumerate(zip((s.tig, s.pra, s.tra), s.LUG)):
            s.liga(g.r)
            d = t - ti
            am = s.amassa(g.r, d, .09, loc, a)
            if d > 0:
                g.r.location.z = max(0, 1.1 * d - 9 * d * d)
                tr += .03 * math.exp(-d * 10) * math.sin(d * 80)
            de = lambda dd, alvo, x=loc: (alvo + V3((0, 0, -dd * 7 + 0)), QZ(-dd * 9) @ QX(-dd * 5))
            f = g.forma
            s.encaixa(s.t[i], d, V3(loc) + V3((0, 0, g.r.location.z if d > 0 else 0)), (f[0] + .012, f[1] + .012, f[2]), g.zb, g.h, g.queda, g.kb, alto=1.0, abre=.24, desce=.11, giro=a, de=de, am=am)
        k = suave(t / 2.6)
        s.mira(-16 + 26 * k, 47 - 9 * k, 14.6 - 1.0 * k, (-.08, .35, .45 + tr), 62, 0, 1.2, 2.4)

    # ---- E
    def tomadaE(s, t):
        """Chovem toucas em volta da melancia; a de cima salta fora e volta pro chão: emenda no quadro 0."""
        s.liga(s.mel)
        T = (TOTAL - CORTES[-1][1] * FPS) / FPS
        for i, ti in ((1, .20), (2, .46), (3, .33)):
            d = t - ti
            x, y, a = CHAO[i]
            if d < -.42:
                continue
            z = 26 / 2 * (d * d) + 2.0 * -d if d < 0 else max(0, 2.2 * d - 13 * d * d) + max(0, 1.0 * (d - .17) - 13 * (d - .17) ** 2) * (d > .17)
            fo = 1 + 1.3 * max(0, -d)
            s.solta(i, q=QZ(a) @ QX(1.6 * min(0, d)), p=V3((x * fo, y * fo, .165 + z)))
        ts = T - .92                                # solta
        d = t - ts
        s.mel.location, s.mel.rotation_quaternion = (0, 0, 0), QZ(0)
        am = s.amassa(s.mel, d, -.03)
        forma, zb = (RM + .012, RM + .012, 2), ZM + .03
        x, y, a = CHAO[0]
        if d < 0:
            ant = clamp((d + .22) / .22)             # estica antes de escapar
            s.t[0].poe(V3((0, 0, zb)), QZ(0), forma, 1.0, 1 + .06 * ant, .045 + .10 * ant, .20, .985 + .05 * ant, treme=.006 * ant * math.sin(t * 90))
        else:
            T1 = .62
            u = clamp(d / T1)
            p0, p1 = V3((0, 0, zb)), V3((x, y, .165))
            p = p0.lerp(p1, u ** .52)
            g = 32.0
            p.z = p0.z + (p1.z - p0.z) * u + g / 2 * T1 * T1 * u * (1 - u)
            if d > T1:
                b = d - T1
                p.z = p1.z + max(0, 1.3 * b - 12 * b * b)
            e = max(0, 1 - sai((d - .05) / .24, 2)) + .10 * math.exp(-d * 9) * math.sin(d * 40)
            s.t[0].poe(p, QZ(a * u) @ QX(math.tau * suave(u)), forma, max(0, e), 1.06, .12, .16, 1.0)
        # a tampa de panela volta caindo pro quadro 0
        q = t - T
        if q > -.34:
            s.tampas_a(q)
        k = suave(t / T)
        s.mira(12 - 26 * k, 25 + 8 * k, 10.0 + .6 * k, (0, -.28, .76 + .10 * k), 62, 2 * k)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
