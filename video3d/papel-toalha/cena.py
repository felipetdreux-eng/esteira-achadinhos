"""Suporte vertical de papel toalha em 3D. Reusa ../prateleira/cena.py (que traz alho, cereja e potes).
`Rolo` é o papel de verdade: a mesma fita dá a volta no rolo e sai dele, com a estampa correndo junto."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("prat3d", Path(__file__).resolve().parents[1] / "prateleira" / "cena.py")
P = importlib.util.module_from_spec(_e)
_e.loader.exec_module(P)
H, B, K = P.H, P.B, P.K
clamp, suave, sai, mat, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 342
CORTES = [("A", 0.0), ("B", 2.6), ("C", 4.6), ("D", 6.9), ("E", 9.3)]
RP, AP, FURO, FOLHA = .56, 2.45, .26, 1.75       # raio, altura e furo do rolo; comprimento da folha
ZR = .098                                        # onde o rolo apoia
LARANJA = (.90, .25, .0)
c_ = lambda r, z: (2 * r, 2 * r, r, z)
eixos = lambda a, b, c: Matrix((a, b, c)).transposed().to_quaternion()
EM_PE = Quaternion()
SAINDO = eixos((-1, 0, 0), (0, 0, 1), (0, 1, 0))         # folha esticada pra esquerda, em pé
NO_CHAO = eixos((0, -1, 0), (1, 0, 0), (0, 0, 1))


def macio(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- papel
def pinta(R=430):
    """Estampa de raminhos e florzinhas + relevo de gomos + picote (só numpy: o GitHub não tem pillow)."""
    nx, ny = int(FOLHA * R), int(AP * R)
    U, V = np.meshgrid((np.arange(nx) + .5) / nx * FOLHA, (np.arange(ny) + .5) / R)
    cor = np.ones((ny, nx, 3)) * (.86, .86, .84)

    def pe(c, m, f=.85):
        nonlocal cor
        m = (np.clip(m, 0, 1) * f)[..., None]
        cor = cor * (1 - m) + np.array(c) * m

    def local(x, y, a):
        du, dv = (U - x + FOLHA / 2) % FOLHA - FOLHA / 2, V - y
        return du * math.cos(a) + dv * math.sin(a), -du * math.sin(a) + dv * math.cos(a)

    def gota(x, y, a, comp, larg, c):
        p, q = local(x, y, a)
        k = np.clip(p / comp, 0, 1)
        d = np.abs(q) - larg * np.sin(np.pi * k ** .8)
        pe(c, np.where((p > 0) & (p < comp), -d / .006 + .5, 0))

    def ramo(x, y, a, e, c):
        for i in range(12):
            u = i / 11
            b = a + .5 * (u - .5)
            X, Y = x + e * .55 * u * math.cos(b), y + e * .55 * u * math.sin(b)
            p, q = local(X, Y, 0)
            pe(c, (.011 * e + .003 - np.hypot(p, q)) / .005 + .5)
            if i % 2 and i < 11:
                for l in (-1, 1):
                    gota(X, Y, b + l * .85, e * (.23 - .08 * u), e * .042, c)
        gota(X, Y, b, e * .20, e * .04, c)

    def flor(x, y, e, c):
        for i in range(5):
            gota(x, y, i * math.tau / 5 + x * 9, e, e * .33, c)
        p, q = local(x, y, 0)
        pe((.90, .55, .10), (.28 * e - np.hypot(p, q)) / .005 + .5, 1)
    vd, cl, co = (.10, .30, .21), (.20, .46, .44), (.86, .22, .16)
    for x, y, a, e, c in ((.30, .22, 1.1, .85, vd), (1.15, .30, 2.0, .80, cl), (.75, .98, .9, .85, cl), (1.60, .95, 1.9, .85, vd), (.22, 1.60, 1.3, .85, vd), (1.12, 1.72, 1.9, .85, cl), (.74, 1.95, .5, .5, vd)):
        ramo(x, y, a, e, c)
    for x, y, e in ((.76, .42, .125), (1.42, .72, .10), (.28, 1.20, .12), (1.17, 1.32, .125), (.68, 1.70, .10), (1.62, 2.05, .125), (.40, 2.27, .09), (1.60, .15, .09)):
        flor(x, y, e, co)
    # gomos em tijolinho
    gx, gy = FOLHA / 14, AP / 20
    lin = np.floor(V / gy)
    a, b = ((U / gx + .5 * (lin % 2)) % 1 - .5) * 2, (V / gy % 1 - .5) * 2
    alt = np.clip(1.15 - (np.abs(a) ** 2.6 + np.abs(b) ** 2.6), 0, 1) ** .5
    du = np.minimum(U, FOLHA - U)
    pic = np.exp(-(du / .006) ** 2) * ((V / .035 % 1) < .62)
    cor *= (1 - .30 * pic)[..., None]
    alt = alt * (1 - .5 * pic)
    liso = np.ones_like(cor) * (.87, .865, .85) * (1 - .22 * pic)[..., None]
    ims = []
    for n, q in (("estampa", cor), ("lisa", liso), ("gomos", np.repeat(alt[..., None], 3, 2))):
        im = bpy.data.images.new(n, nx, ny, float_buffer=True)
        im.colorspace_settings.name = "Non-Color"
        px = np.ones((ny, nx, 4), np.float32)
        px[..., :3] = np.clip(q, 0, 1)
        im.pixels.foreach_set(px.ravel())
        im.update()
        im.pack()
        ims.append(im)
    return ims


def mat_papel(nome, im, rel, tinta=(1, 1, 1)):
    m = mat(nome, (.9, .9, .9), .9, Sheen_Weight=.15, Specular_IOR_Level=.2)
    nt = m.node_tree
    N, L, p = nt.nodes.new, nt.links.new, nt.nodes["Principled BSDF"]
    tx, tr, bu, at = N("ShaderNodeTexImage"), N("ShaderNodeTexImage"), N("ShaderNodeBump"), N("ShaderNodeAttribute")
    tx.image, tr.image = im, rel
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .5, .03
    L(tr.outputs[0], bu.inputs["Height"])
    L(bu.outputs[0], p.inputs["Normal"])
    at.attribute_name = "mancha"
    mu = N("ShaderNodeMix")
    mu.data_type, mu.blend_type = "RGBA", "MULTIPLY"
    mu.inputs[7].default_value = (*LARANJA, 1)
    L(at.outputs["Fac"], mu.inputs[0])
    L(tx.outputs[0], mu.inputs[6])
    L(mu.outputs[2], p.inputs["Base Color"])
    ro = N("ShaderNodeMapRange")
    ro.inputs[3].default_value, ro.inputs[4].default_value = .9, .45
    L(at.outputs["Fac"], ro.inputs[0])
    L(ro.outputs[0], p.inputs["Roughness"])
    tl, mx = N("ShaderNodeBsdfTranslucent"), N("ShaderNodeMixShader")
    L(mu.outputs[2], tl.inputs[0])
    mx.inputs[0].default_value = .22
    L(p.outputs[0], mx.inputs[1])
    L(tl.outputs[0], mx.inputs[2])
    L(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m


class Grade:
    """Malha ns x nv que muda por quadro (nome com 'agua' = sem borrão)."""

    def __init__(s, nome, ns, nv, m, pai=None):
        s.ns, s.nv = ns, nv
        F = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(ns - 1) for j in range(nv - 1)]
        s.o = obj("agua" + nome, [(i * .01, j * .01, 0) for i in range(ns) for j in range(nv)], F, m, 0)
        s.o.parent = pai
        me = s.o.data
        me.shade_smooth()
        me.uv_layers.new(name="uv")
        s.idx = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", s.idx)
        me.attributes.new("mancha", "FLOAT", "POINT")

    def poe(s, co, u, v, mancha=None):
        me = s.o.data
        me.vertices.foreach_set("co", np.asarray(co, np.float32).ravel())
        uv = np.stack(np.broadcast_arrays(np.asarray(u)[:, None] / FOLHA, np.asarray(v)[None]), -1).reshape(-1, 2)
        me.uv_layers["uv"].data.foreach_set("uv", uv[s.idx].astype(np.float32).ravel())
        me.attributes["mancha"].data.foreach_set("value", np.zeros(s.ns * s.nv, np.float32) if mancha is None else mancha.astype(np.float32).ravel())
        me.update()


class Rolo:
    """Eixo em z, centro na origem. A fita sai do ângulo -90 (frente) indo pra -x."""
    NB = 84

    def __init__(s, M, papel, R=RP, A=AP, ns=90, ch=.0):
        s.R, s.A, s.ns = R, A - 2 * ch, ns
        s.r = vazio("rolo")
        s.g = vazio("giro", s.r)
        q, a = R - .012, A / 2
        s.p = [H.loft("miolo", [c_(FURO + .02, -a + .006), c_(q - .025 - ch, -a + .006), c_(q - ch * .3, -a + .022 + ch * .5), c_(q, -a + .022 + ch), c_(q, a - .022 - ch), c_(q - ch * .3, a - .022 - ch * .5), c_(q - .025 - ch, a - .006), c_(FURO + .02, a - .006)], M["miolo"], s.g, fecha=True, liso=50),
               H.loft("tubo", [c_(FURO, -a), c_(FURO + .026, -a), c_(FURO + .026, a), c_(FURO, a)], M["papelao"], s.g, fecha=True, liso=50)]
        s.f = Grade("fita", s.NB + ns, 22, papel, s.r)

    def pecas(s):
        return [*s.p, s.f.o]

    def fita(s, l, u0, curva=None, solta=None):
        """l = comprimento solto; u0 = posição da estampa na tangência; curva = pontos 2D saindo de (0,-R); solta(s) = deslocamento extra."""
        R = s.R
        sg = np.linspace(math.tau * R, 0, s.NB, endpoint=False)
        an = -math.pi / 2 + sg / R
        rr = R - .008 * sg / (math.tau * R)
        xb, yb = rr * np.cos(an), rr * np.sin(an)
        ss = np.linspace(0, l, s.ns)
        if curva is None:
            x, y = -ss, -R + .10 * ss ** 2 * (ss < 1.2) + (ss >= 1.2) * .144
        else:
            c = np.asarray(curva)
            ac = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
            x, y = np.interp(ss, ac, c[:, 0]), np.interp(ss, ac, c[:, 1])
        v = np.linspace(0, 1, s.f.nv)
        co = np.zeros((s.NB + s.ns, s.f.nv, 3))
        co[..., 0], co[..., 1], co[..., 2] = np.concatenate([xb, x])[:, None], np.concatenate([yb, y])[:, None], (v - .5) * s.A
        if solta is not None:
            co[s.NB:] += solta(ss, v)
        s.f.poe(co, np.concatenate([u0 + sg, u0 - ss]), v * s.A / AP)
        s.g.rotation_quaternion = Quaternion((0, 0, 1), -u0 / R)


def ondas(e, v, t, q=1.0):
    """Balanço da folha presa por um lado: e = 0 na raiz, 1 na ponta. Devolve (atraso no comprimento, normal)."""
    e, v = e[:, None], v[None]
    n = q * e ** 2 * (.17 * np.sin(4.2 * e - 11 * t + 1.6 * (1 - v)) + .05 * np.sin(9 * e - 17 * t))
    return q * .20 * (1 - v) ** 1.5 * e ** 2, n


class Folha:
    """Folha destacada."""

    def __init__(s, nome, m, n=30, nv=36):
        s.g = Grade(nome, n, nv, m)
        s.e, s.v = np.linspace(0, 1, n), np.linspace(0, 1, nv)

    def poe(s, p, q, dx=0, dn=0, u0=0.0, mancha=None, piso=None):
        X = np.broadcast_to(((s.e - .5) * FOLHA)[:, None] - dx, (s.g.ns, s.g.nv))
        Y = np.broadcast_to(((s.v - .5) * AP)[None], X.shape)
        Z = np.broadcast_to(np.asarray(dn, float), X.shape)
        m = np.array(q.to_matrix())
        co = np.stack([X, Y, Z], -1) @ m.T + np.array(p)
        if piso is not None:
            co[..., 2] = np.maximum(co[..., 2], piso)
        s.g.poe(co, u0 + FOLHA * (1 - s.e), s.v, mancha)
        s.g.o.hide_render = False


# ---------------------------------------------------------------- produto
class Suporte:
    """Base redonda, haste com topo chato e barrinha do lado. Origem no centro, no chão."""

    def __init__(s, m, M):
        s.r = vazio("suporte")
        s.b, s.h, s.l = vazio("base", s.r), vazio("haste", s.r), vazio("lado", s.r)
        H.loft("pes", [c_(.93, 0), c_(.93, .022)], M["borracha"], s.b)
        H.loft("base", [c_(.97, .016), c_(1.0, .030), c_(1.0, .078), c_(.985, .092), c_(.20, .095)], m, s.b, liso=40)
        H.loft("haste", [c_(.135, .09), c_(.135, .115), c_(.108, .125), c_(.108, 3.12)], m, s.h, liso=40)
        H.loft("topo", [c_(.10, 3.10), c_(.195, 3.115), c_(.212, 3.13), c_(.212, 3.185), c_(.198, 3.20), c_(.02, 3.203)], m, s.h, liso=40)
        H.loft("barra", [c_(.085, .09), c_(.085, 1.93), c_(.072, 1.945), c_(.01, 1.947)], m, s.l, liso=40)
        a = math.radians(-24)
        s.l.location = s.xl = Vector((.77 * math.cos(a), .77 * math.sin(a), 0))
        s.p = [o for o in s.r.children_recursive if o.type == "MESH"]

    def pecas(s):
        return s.p

    def zera(s):
        s.r.location, s.r.rotation_quaternion = (0, 0, 0), Quaternion()
        s.b.location, s.h.location, s.l.location = (0, 0, 0), (0, 0, 0), s.xl


def borda(a):
    """Contorno da poça (e da mancha)."""
    return 1 + .10 * np.sin(2 * a + .7) + .08 * np.sin(3 * a + 2.1) + .04 * np.sin(5 * a + 4.0)


def poca(M, r, asp=.72):
    n, V = 96, []
    for q, z in ((.35, .030), (.80, .029), (.93, .024), (.985, .013), (1.0, .002)):
        for j in range(n):
            a = math.tau * j / n
            k = r * q * float(borda(a))
            V.append((k * math.cos(a), asp * k * math.sin(a), z))
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(4) for j in range(n)] + [tuple(range(n))]
    return obj("poca", V, F, M["suco"], 180)


def materiais():
    M = P.materiais()
    ims = pinta()
    M["papel"] = mat_papel("papelt", ims[0], ims[2])
    M["higi"] = mat_papel("higi", ims[1], ims[2])
    M["miolo"] = mat("miolo", (.80, .79, .76), .95)
    nt = M["miolo"].node_tree
    co, w, bu = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeBump")
    w.wave_type, w.rings_direction = "RINGS", "Z"
    w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = 9, 1.0
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .5, .02
    nt.links.new(co.outputs["Object"], w.inputs["Vector"])
    nt.links.new(w.outputs[1], bu.inputs["Height"])
    nt.links.new(bu.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    M["papelao"] = mat("papelao", (.42, .27, .15), .9)
    M["borracha"] = mat("borracha", (.02, .02, .02), .8)
    M["dourado"] = mat("dourado", (.80, .47, .13), .25, Metallic=.62, Coat_Weight=.3, Coat_Roughness=.12)
    M["inoxs"] = mat("inoxs", (.62, .63, .65), .22, Metallic=.70, Coat_Weight=.3)
    M["pretos"] = mat("pretos", (.014, .014, .016), .32, Coat_Weight=.5, Coat_Roughness=.15)
    M["cremes"] = mat("cremes", (.80, .70, .54), .38, Coat_Weight=.3)
    M["suco"] = mat("suco", LARANJA, .12, Coat_Weight=.35, Coat_Roughness=.02, Specular_IOR_Level=.3, Emission_Color=(1, .30, 0, 1), Emission_Strength=.22)
    return M


def saboneteira(M, cor):
    it = P.Item("sabao")
    H.loft("corpo", [(.44, .44, .10, 0), (.50, .50, .12, .02), (.50, .50, .12, .72), (.44, .44, .12, .80), (.20, .20, .10, .84), (.20, .20, .10, .90)], M["l_" + cor], it.r, liso=50)
    H.loft("rosca", [c_(.12, .88), c_(.12, 1.0), c_(.04, 1.01), c_(.04, 1.18), c_(.085, 1.18), c_(.085, 1.25), c_(.02, 1.26)], M["dourado"], it.r, liso=40)
    K.tubo("bico", [(0, 0, 1.215), (-.25, 0, 1.215), (-.30, 0, 1.16)], .035, M["dourado"], it.r)
    return it


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.004, .030, .150, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.90, .94, 1, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.30, .55, 1), 330
    l["contra"].color, l["lado"].color = (1, .94, .84), (1, .97, .92)
    l["chave"].energy, l["frente"].energy = 520, 330


def cai(t, ti, h=3.0, g=30.0, q=1.0):
    """Altura de quem cai de h e chega em ti, com um quique."""
    tq = math.sqrt(2 * h / g)
    d = t - ti
    if d < 0:
        return max(0, h - g / 2 * max(0, tq + d) ** 2), d > -tq
    return max(0, q * d - 13 * d * d), True


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.s = {n: Suporte(M[n], M) for n in ("dourado", "inoxs", "pretos", "cremes")}
        s.ro = {n: Rolo(M, M["papel"]) for n in s.s}
        s.hig = [Rolo(M, M["higi"], .60, .98, 40, .05) for _ in range(3)]
        s.folha = Folha("folhac", M["papel"], 90, 120)
        s.voa = [Folha(f"voa{i}", M["papel"]) for i in range(8)]
        s.copo = P.louca(M, "caneca", "branco")
        s.suco = H.loft("suco", [c_(.150, .285), c_(.150, .29)], M["suco"], s.copo.r)
        s.p1, s.p2 = poca(M, .56), poca(M, .74)
        rnd = random.Random(6)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1)
        o = bpy.context.object
        bola = o.data
        bola.shade_smooth()
        bola.materials.append(M["suco"])
        bpy.data.objects.remove(o)
        s.gotas = [dict(o=poe_malha("gota", bola, None, None), v=Vector((-rnd.uniform(.5, 3.4), rnd.gauss(0, .9), rnd.uniform(.8, 4.2))), t=rnd.uniform(0, .10), r=rnd.uniform(.022, .065)) for _ in range(46)]
        s.sab = [saboneteira(M, "terra"), saboneteira(M, "verde")]
        s.toalha = [(P.roupa(M, c, 1.25, .95, sem=40 + i), .165 * i) for i, c in enumerate(("terra", "creme", "rosa"))]
        s.tudo = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "fundo"]

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        for x in s.s.values():
            x.zera()
        for r in [*s.ro.values(), *s.hig]:
            r.r.scale, r.r.rotation_quaternion = (1, 1, 1), Quaternion()
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=2.0):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    # ------------------------------------------------ cena A
    TB = .42      # o rolo bate na caneca

    def tomadaA(s, t):
        """O rolo foge desenrolando, derruba o suco, dá um salto e se encaixa em pé no suporte."""
        sp, ro = s.s["dourado"], s.ro["dourado"]
        s.liga([*sp.pecas(), *ro.pecas()])
        sx = Vector((.72, 1.25, 0))
        sp.r.location = sx
        v, tb = 2.0, s.TB
        xb, y0 = .26, -.85
        d = t - tb
        x = xb - v * min(d, 0)
        alto, tq1, g = 4.55, .52, 0
        g = 2 * alto / tq1 ** 2
        zf = ZR + AP / 2
        tq2 = math.sqrt(2 * (RP + alto - zf) / 38)
        chega = tq1 + tq2
        if d <= 0:
            p, til, giro = Vector((x, y0, RP + .004)), 0, 0
        else:
            z = RP + .004 + alto - g / 2 * (tq1 - d) ** 2 if d < tq1 else max(zf, RP + alto - 19 * (d - tq1) ** 2)
            m = suave((d - .10) / (tq1 - .04))
            if d > chega:
                e = d - chega
                z = zf + max(0, 1.5 * e - 13 * e * e)
            p = Vector((x, y0, 0)).lerp(sx, m)
            p.x += .35 * math.sin(math.pi * clamp(d / tq1)) * (1 - m)
            p.z = z
            til = suave((d - .12) / (tq1 - .12))
            giro = 0
            if d > chega - .1:
                giro = 5.2 * (1 - math.exp(-2.2 * (d - chega + .1)))
        q = Quaternion((1, 0, 0), math.pi / 2 * til) @ eixos((-1, 0, 0), (0, 0, 1), (0, 1, 0))
        ro.r.location, ro.r.rotation_quaternion = p, q @ Quaternion((0, 0, 1), -giro)
        l = 4.6 + v * min(d, 0)
        if d > 0:
            l = .20 + (l - .20) * (1 - suave(d / (tq1 * .92)))
        h = max(RP, p.z) if d > 0 else RP
        sob = h - RP
        gx = .55 + .8 * sob
        pts = K.bez((0, -RP, 0), (-.3 - .35 * sob, -RP - .05 * sob, 0), (-gx, -h + .006, 0), 24)
        c = [(a, b) for a, b, _ in pts]
        for k in range(1, 160):
            a = -gx - k * .05
            X = p.x - a
            c.append((a, -h + .006 + (.085 * max(0, math.sin(2.7 * X + .4)) ** 3 + .03 * max(0, math.sin(6.1 * X))) * clamp((-a - gx) / .5)))
        if d > .55:
            c = None
        ro.fita(l, l, c)
        # caneca e suco
        cr, e = s.copo, 2.0
        s.liga(cr.pecas())
        s.suco.hide_render = d > .05
        rc, cx = .165 * e, xb - RP - .165 * e - .02
        a = math.pi / 2 * clamp(d / .20) ** 1.6 if d > 0 else 0
        bal = .10 * math.exp(-(d - .2) * 5) * math.sin((d - .2) * 16) if d > .2 else 0
        desl = .06 * sai(d / .45, 2) if d > 0 else 0
        cr.r.scale = (e,) * 3
        qc = Quaternion((0, 1, 0), -a) @ Quaternion((0, 0, 1), math.radians(-62) + bal)
        cr.r.location, cr.r.rotation_quaternion = Vector((cx - rc - desl, y0 - .15, 0)) + Quaternion((0, 1, 0), -a) @ Vector((rc, 0, 0)), qc
        if d > .12:
            s.p1.hide_render = False
            k = sai((d - .12) / .75, 2.4)
            s.p1.scale = (max(.02, k), max(.02, k), .5 + .5 * k)
            s.p1.location = (cx - 2 * rc - desl - .20 - .16 * k, y0 - .20 - .30 * k, .003)
        for w in s.gotas:
            e_ = d - .10 - w["t"]
            if e_ < 0:
                continue
            z = .42 + w["v"].z * e_ - 8.5 * e_ * e_
            if z < .01:
                continue
            w["o"].hide_render = False
            w["o"].location, w["o"].scale = (cx - 2 * rc - .1 + w["v"].x * e_ * .55, y0 - .15 + w["v"].y * e_, z), (w["r"],) * 3
        k = suave(t / 2.6)
        i = d - chega
        tr = .06 * math.exp(-i * 10) * math.sin(i * 85) if i > 0 else 0
        s.mira(-14 + 12 * k, 21 - 6 * k, 15.0 - 1.0 * k, (-.05 - .13 * k, 0, 1.46 + .25 * math.sin(math.pi * clamp(d / 1.1)) + tr), 62, 0, .6, 2.6)

    # ------------------------------------------------ cena B
    def tomadaB(s, t):
        """O suporte se monta em três batidas e o rolo desce girando."""
        sp, ro = s.s["dourado"], s.ro["dourado"]
        tr = 0
        for v, ps, ti, h in ((sp.b, sp.p[:2], .10, 1.0), (sp.h, sp.p[2:4], .36, 2.6), (sp.l, sp.p[4:], .60, 2.6)):
            z, vis = cai(t, ti, h, 60, .8)
            vis = vis or v is sp.b
            for o in ps:
                o.hide_render = not vis
            b = sp.xl if v is sp.l else Vector((0, 0, 0))
            v.location = b + Vector((0, 0, z))
            if t > ti:
                tr += .035 * math.exp(-(t - ti) * 13) * math.sin((t - ti) * 85)
        z, vis = cai(t, 1.02, 3.6, 40, 1.3)
        for o in ro.pecas():
            o.hide_render = not vis
        ro.r.location = (0, 0, ZR + AP / 2 + z)
        d = t - .70
        ro.r.rotation_quaternion = Quaternion((0, 0, 1), -7.5 * (1 - math.exp(-1.7 * max(0, d))) + .9)
        ro.fita(.22, .22)
        if t > 1.02:
            tr += .05 * math.exp(-(t - 1.02) * 10) * math.sin((t - 1.02) * 85)
        sp.r.rotation_quaternion = Quaternion()
        k = suave(t / 2)
        s.mira(30 - 34 * k, 24 - 10 * k, 11.4 + .9 * k, (.0, 0, 1.28 + .16 * k + tr), 62, 0, .5, 1.6)

    # ------------------------------------------------ cena C
    def tomadaC(s, t):
        """Puxa, destaca, a folha tomba em cima do suco e bebe tudo."""
        sp, ro = s.s["dourado"], s.ro["dourado"]
        base = Vector((.72, .62, 0))
        sp.r.location = base
        s.liga([*sp.pecas(), *ro.pecas()])
        ro.r.location = base + Vector((0, 0, ZR + AP / 2))
        t0, tr, tl = .30, 1.08, 1.56
        resto = .12
        px, py = -.30, -1.58
        s.p2.location = (px, py, .003)
        # caneca caída
        cr, e = s.copo, 2.0
        s.liga(cr.pecas())
        s.suco.hide_render = True
        cr.r.scale = (e,) * 3
        cr.r.rotation_quaternion = Quaternion((0, 1, 0), -math.pi / 2) @ Quaternion((0, 0, 1), math.radians(-62))
        cr.r.location = Vector((1.76, py + .16, .33))
        if t < tr:
            u = clamp((t - t0) / (tr - t0 - .06))
            l = .25 + (FOLHA + resto - .25) * (1 - (1 - u) ** 2.2)
            l += .03 * math.sin(max(0, t - tr + .10) * 60) * (t > tr - .10)
            amp = .35 + .65 * clamp(l / FOLHA)

            def solta(ss, v):
                dx, n = ondas(np.clip((ss - resto) / max(.1, l - resto), 0, 1), v, t, amp * clamp(l / FOLHA))
                return np.stack([dx, n, np.zeros_like(n)], -1)
            ro.fita(l, l, [(0, -RP), (-4, -RP)], solta)
        else:
            d = t - tr
            ro.fita(resto, resto)
            ro.r.rotation_quaternion = Quaternion((0, 0, 1), .30 * math.exp(-d * 5) * math.sin(d * 20))
            u = clamp(d / (tl - tr))
            p0 = Vector((base.x - resto - FOLHA / 2, base.y - RP, ZR + AP / 2))
            pf = Vector((px, py, .034))
            k = suave(u * .92 + .08 * u)
            p = p0.lerp(pf, k)
            p.z = p0.z + (pf.z - p0.z) * u ** 2.3 + .45 * math.sin(math.pi * u) * (1 - u)
            p.y -= .30 * math.sin(math.pi * u)
            q = SAINDO.slerp(NO_CHAO, suave(u / .96))
            dx, n = ondas(s.folha.e, s.folha.v, t, (1 - u) ** 1.5)
            a, b = (s.folha.e[:, None] - .5) * 2, (s.folha.v[None] - .5) * 2
            pos = t - tl
            c = .42 * suave(u / .8) if pos < 0 else .42 * math.exp(-pos * 13)
            n = n + c * (.55 * a ** 2 + .75 * b ** 2) + .018 * u * np.sin(5 * a + 1) * np.sin(6 * b + 2 * a)
            man = None
            if pos > -.02:
                X, Y = b * AP / 2, -a * FOLHA / 2
                an = np.arctan2(Y / .72, X)
                r = np.hypot(X, Y / .72) / (.80 * borda(an) * (1 + .03 * np.sin(17 * an) + .02 * np.sin(31 * an)))
                rs = .15 + 1.0 * sai((pos + .02) / .62, 2.2)
                man = macio((rs - r) / .10) * (.80 + .20 * macio(1 - (rs - r) / .12))
            s.folha.poe(p, q, dx, n, 0, man, .012 if pos < 0 else .034)
        s.p2.hide_render = t > tl + .10
        s.p2.scale = (1, 1, 1)
        k, j = suave(t / 1.2), suave((t - 1.0) / 1.1)
        i = t - tr
        s.mira(-8 + 12 * k + 4 * j, 20 + 6 * j, 13.8 - .5 * k - .1 * j, (.06, -.2 - .2 * j, 1.05 - .28 * j), 62, 0, .8, 2.4)

    # ------------------------------------------------ cena D
    def tomadaD(s, t):
        """No banheiro: três rolos de papel higiênico caem um em cima do outro."""
        sp = s.s["cremes"]
        s.liga(sp.pecas())
        for it, x, y, g, e in ((s.sab[0], 1.42, .55, .5, 1.15), (s.sab[1], 1.62, -.35, .2, .95)):
            it.poe(9, 0, (x, y, 0), g, esc=e)
        for it, z in s.toalha:
            it.poe(9, 0, (-1.55, .75, z), .35)
        ch = (.22, .62, 1.02)
        zb, tr = ZR, 0
        for i, (ro, ti) in enumerate(zip(s.hig, ch)):
            z, vis = cai(t, ti, 4.4 - .5 * i, 44, 1.0)
            am = 1
            for tj in ch[i:]:
                if t > tj:
                    am -= (.12 if tj == ti else .06) * math.exp(-(t - tj) * 9) * math.cos((t - tj) * 30)
            for o in ro.pecas():
                o.hide_render = not vis
            alt = .98 * am
            ro.r.location = (0, 0, zb + alt / 2 + z)
            ro.r.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)
            zb += alt + .004
            d = t - 1.45 - .12 * i
            sentido = 1 if i % 2 == 0 else -1
            ro.r.rotation_quaternion = Quaternion((0, 0, 1), .25 + .2 * i + (sentido * math.tau * suave(d / .75) if d > 0 else 0))
            ro.fita(.24, .24 + .5 * i)
            if t > ti:
                tr += .04 * math.exp(-(t - ti) * 11) * math.sin((t - ti) * 85)
        k = suave(t / 2.4)
        s.mira(26 - 38 * k, 13 + 3 * k, 13.4 - 1.2 * k, (0, 0, 1.46 + tr), 62, 0, .5, 1.8)

    # ------------------------------------------------ cena E
    LUG = (("dourado", 1.12, -1.0), ("cremes", -1.15, .15), ("pretos", 1.02, 1.75), ("inoxs", -1.22, 2.35))

    SAI = dict(dourado=(-.12, 1.10), pretos=(.18, 1.40), inoxs=(.48, 1.70), cremes=(.78, 9))

    def tomadaE(s, t):
        """As quatro cores soltando folha pro alto."""
        for k, (n, x, y) in enumerate(s.LUG):
            sp, ro = s.s[n], s.ro[n]
            s.liga([*sp.pecas(), *ro.pecas()])
            sp.r.location = (x, y, 0)
            ro.r.location = (x, y, ZR + AP / 2)
            l, fe = .20, 9
            for j, t0 in enumerate(s.SAI[n]):
                te = t0 + .34
                f = s.voa[k * 2 + j]
                if t0 < t < te:
                    u = (t - t0) / .34
                    l = .20 + (FOLHA + .12 - .20) * (1 - (1 - u) ** 1.8)

                    def solta(ss, v, l=l):
                        dx, m = ondas(np.clip((ss - .12) / max(.1, l - .12), 0, 1), v, t, clamp(l / FOLHA))
                        return np.stack([dx, m, np.zeros_like(m)], -1)
                    ro.fita(l, l + .6 * k, [(0, -RP), (-4, -RP)], solta)
                elif t >= te:
                    d = fe = t - te
                    p = Vector((x - .12 - FOLHA / 2 + (1.1 * d * d - .4 * d if x < 0 else (-.55 if y < 0 else .35) * d), y - RP - .62 * sai(d / .30, 2) - .5 * d * d, ZR + AP / 2 + 3.6 * d + 4.6 * d * d))
                    q = Quaternion(Vector((.8, .25 * (-1) ** k, .3)).normalized(), 1.5 * d + .5 * d * d) @ SAINDO
                    dx, m = ondas(f.e, f.v, t, max(0, 1 - 2 * d))
                    a = (f.e[:, None] - .5) * 2
                    m = m + clamp(d * 4) * .20 * np.sin(3.0 * a + 14 * t + k) + clamp(d * 4) * .06 * np.sin(5 * f.v[None] + 9 * t)
                    if p.z < 9:
                        f.poe(p, q, dx, m, .6 * k)
            if l == .20:
                ro.fita(l, l + .6 * k)
                ro.r.rotation_quaternion = Quaternion((0, 0, 1), .30 * math.exp(-fe * 5) * math.sin(fe * 20))
        k = sai(t / 2.1, 1.4)
        s.mira(12 - 22 * k, 20 - 2 * k, 18.0 - 1.2 * k, (-.24, 0, 1.62), 62, 0, 1.2, 3.0)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
