"""Garra de cabelo com strass em 3D. Reusa ../escova-couro/cena.py (cabelo em fios) e garra.py (a peça, medida na foto).
O cabelo de cima tem três formas com os mesmos fios: rabo no elástico, solto e preso na garra; mudar é misturar pontos."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector


def _mod(nome, p):
    e = importlib.util.spec_from_file_location(nome, p)
    m = importlib.util.module_from_spec(e)
    e.loader.exec_module(m)
    return m


AQUI = Path(__file__).resolve().parent
S = _mod("escova3d", AQUI.parent / "escova-couro" / "cena.py")
Z = _mod("garra", AQUI / "garra.py")
P, H, B, K = S.P, S.H, S.B, S.K
clamp, suave, sai, mat, obj, vazio, nrm = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, S.nrm
CAB, EIX = S.CAB, S.EIXOS

FPS = 30
TOTAL = 333
CORTES = [("A", 0.0), ("B", 2.6), ("C", 4.4), ("D", 6.4), ("E", 7.7), ("G", 8.6), ("F", 9.2)]
EG = .70                                   # tamanho da garra perto da cabeça
OG = Vector((0, -1.70, 3.66))              # dobradiça da garra presa
QG = Matrix(((0, -1, 0), (0, 0, -1), (1, 0, 0))).to_quaternion()      # comprida na vertical, pegador pra fora
PE = np.array((0, -1.40, 3.78))            # onde o elástico aperta
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def catmull(Pk, n):
    """Pk (m, N, 3) -> (N, n, 3)."""
    m = len(Pk)
    q = np.concatenate([2 * Pk[:1] - Pk[1:2], Pk, 2 * Pk[-1:] - Pk[-2:-1]])
    t = np.linspace(0, m - 1 - 1e-6, n)
    i = t.astype(int)
    f = (t - i)[:, None, None]
    a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return (.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)).transpose(1, 0, 2)


def materiais():
    M = Z.materiais(mat)
    M["cabelo"] = S.mat_cabelo("cabelo", .60, .20)
    M["pele"] = mat("pele", (.70, .42, .30), .42, Subsurface_Weight=.3, Subsurface_Scale=.12)
    M["blusa"] = P.bump(mat("blusa", (.62, .46, .36), .85, Sheen_Weight=.5), 40, .35, .02)
    M["elast"] = P.bump(mat("elast", (.80, .10, .16), .6, Sheen_Weight=.4), 60, .3, .01)
    M["regua"] = mat("regua", (.86, .80, .66), .35, Coat_Weight=.6, Coat_Roughness=.08)
    M["tinta"] = mat("tinta", (.02, .035, .03), .5)
    return M


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.002, .070, .040, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .95, .90, 1), .5
    l = bpy.data.lights
    l["halo"].color = (.62, 1, .70)
    l["contra"].color, l["lado"].color = (1, .93, .82), (1, .96, .92)


def debaixo(n, k, sem):
    """Cabelo de baixo: nasce até a linha do meio preso, escorre rente à cabeça e cai nas costas."""
    g = np.random.default_rng(sem)
    az = g.uniform(-2.05, 2.05, n)                       # 0 = nuca
    h = g.uniform(-.55, .24, n) ** 1
    h = np.where(g.random(n) < .45, g.uniform(.08, .33, n), h) - .10 * np.clip(np.abs(az) - 1.0, 0, 1)
    v = g.random(n)
    z0 = CAB[2] + EIX[2] * h
    mec = ((az + 2.1) / 4.2 * 44).astype(int)
    fm, cm = g.uniform(0, 6.3, 50)[mec], g.uniform(-.12, .30, 50)[mec]
    fim = 1.02 + .22 * g.random(n) + cm - .10 * np.cos(az)
    j = np.linspace(0, 1, k)[None]
    z = z0[:, None] + (fim - z0)[:, None] * j
    zc = np.maximum(z, 3.28)
    ra = np.sqrt(np.clip(1 - ((zc - CAB[2]) / EIX[2]) ** 2, 0, 1))
    cai = np.clip((3.28 - z) / 2.2, 0, 1)
    ra = ra * (1 - .17 * sm(cai * 2.2) + .10 * cai)
    off = .012 + (.03 + .13 * v[:, None]) * sm((z0[:, None] - z) / .75)
    x, y = np.sin(az)[:, None], -np.cos(az)[:, None]
    p = np.stack([x * (EIX[0] * ra + off), y * (EIX[1] * ra + off), z], -1)
    p = S.fora(p.reshape(-1, 3), np.repeat(.03 + .10 * v, k), S.OMBRO_C, S.OMBRO_E * (.95, .92, 1)).reshape(n, k, 3)
    on = .045 * np.clip(cai * 1.6 - .2, 0, 1) * np.sin(z * 3.1 + fm[:, None])
    p[..., 0] += on
    cen = np.stack([[np.bincount(mec, p[:, i, a], 50) / np.maximum(np.bincount(mec, minlength=50), 1) for a in range(3)] for i in range(k)]).transpose(2, 0, 1)
    q = (np.clip((j - .35) / .65, 0, 1) ** 1.4 * .45)[..., None]
    p[..., :2] = (p * (1 - q) + cen[mec] * q)[..., :2]
    p += np.cumsum(g.normal(0, .0022, p.shape), 1)
    rr = np.repeat(g.uniform(.0050, .0085, n)[:, None], k, 1) * (1 - .75 * j ** 5)
    return p, rr


class Cima:
    """Metade de cima do cabelo (12 pontos no couro, o resto solto)."""
    NC, NS = 16, 24

    def __init__(s, Q, r, m):
        g = np.random.default_rng(5)
        n = len(Q)
        s.n, s.L = n, Q
        d = nrm((Q[:, 0] - CAB) / EIX)
        G_ = nrm(np.array((0, -.985, .16)))
        # direção de chegada em volta do ponto de encontro
        lat = d - (d @ G_)[:, None] * G_
        ex, ez = np.array((1.0, 0, 0)), np.cross((1.0, 0, 0), G_)
        ez = ez if ez[2] > 0 else -ez
        s.ang = np.arctan2(lat @ ez, lat @ ex)
        s.ca, s.sa = np.cos(s.ang), np.sin(s.ang)
        s.pol = np.arccos(np.clip(d @ G_, -1, 1))
        s.v, s.v2, s.v3 = g.random(n), g.random(n), g.random(n)
        s.d, s.g = d, G_
        s.fino = .35 + .65 * sm((d[:, 2] - .12) / .45)       # beirada de baixo rente, sem degrau
        s.atraso = g.uniform(0, .10, n)[:, None]
        s.j = np.linspace(0, 1, Q.shape[1])[None]
        s.mec = np.sin(s.ang * 23) * .5 + .5
        s.onda = g.uniform(0, 6.3, n)
        s.o = S.fios("agua_cima", Q, r, m)
        s.C = s.garra()

    def couro(s, alvo, off0, off1):
        """Arco pela cabeça da raiz até a direção alvo (N, 3)."""
        w = np.arccos(np.clip((s.d * alvo).sum(1), -1, 1))[:, None]
        w = np.maximum(w, 1e-3)
        t = np.linspace(0, 1, s.NC)[None]
        p = (np.sin((1 - t) * w)[..., None] * s.d[:, None] + np.sin(t * w)[..., None] * alvo[:, None]) / np.sin(w)[..., None]
        off = off0[:, None] * sm(t * 4) * (1 - t) + off1[:, None] * t
        return CAB + p * (EIX + .012 + off[..., None])

    def queda(s, a, b, k):
        """Rabo depois do aperto: a, b no disco (-1..1), k escala do volume."""
        cent = [((0, -1.66, 3.72), .20), ((0, -1.86, 3.42), .34), ((0, -1.84, 2.80), .42), ((0, -1.72, 2.10), .40), ((0, -1.62, 1.62), .30)]
        r = []
        for (x, y, z), q in cent:
            r.append(np.stack([x + a * q * k * 1.15, y - b * q * .62 * k, z + 0 * a], -1))
        r[-1][:, 2] += .55 * s.v3 + .10 * np.sin(s.ang * 9)
        r[-1][:, 0] *= .7
        return r

    def rabo(s, gordo=.105, t=0.0, balanca=0.0):
        """Presa no elástico: tudo chega em PE."""
        rr = np.sqrt(.12 + .88 * s.v)
        al = nrm(s.g + .13 * (s.ca[:, None] * np.array((1, 0, 0)) + s.sa[:, None] * np.array((0, 0, 1))))
        c = s.couro(al, (.02 + .10 * s.v) * s.fino, .05 + .05 * s.v)
        p0 = c[:, -1]
        a, b = s.ca * rr, s.sa * rr
        P0 = PE + np.stack([a * gordo, 0 * a, b * gordo], -1)
        # no rabo o fio de cima fica por fora
        k = [p0, P0 + (0, .07, 0), P0 + (0, -.07, 0)] + s.queda(a, b, 1.0)
        for i, q in enumerate(k[3:]):
            q[:, 0] += balanca * ((i + 1) / 5) ** 1.5
        q = catmull(np.stack(k), s.NS + 1)[:, 1:]
        jj = np.linspace(-.5, 1, s.NS)[None]
        q[..., 0] += .040 * np.clip(jj, 0, 1) * np.sin(jj * 8 + (np.floor(a * 6) * 1.9 + np.floor(b * 3))[:, None])
        return np.concatenate([c, q], 1)

    def garra(s):
        """Presa na garra: entra pelos lados e por cima, passa por dentro da casca e sai por baixo."""
        rr = np.sqrt(.08 + .92 * s.v)
        lado = np.sign(s.ca) * np.abs(s.ca) ** .7
        zs = OG.z + .12 + .50 * np.clip(s.sa, -.6, 1) * (.75 + .25 * s.v2)         # altura em que entra
        xs = .20 * lado * (1 - .45 * np.clip(s.sa, 0, 1) ** 3)
        dy = -np.sqrt(np.clip(1 - (xs / EIX[0]) ** 2 - ((zs - CAB[2]) / EIX[2]) ** 2, .02, 1))
        al = nrm(np.stack([xs / EIX[0], dy, (zs - CAB[2]) / EIX[2]], -1))
        c = s.couro(al, (.02 + .09 * s.v) * s.fino, .03 + .045 * s.v)
        p0 = c[:, -1]
        a = lado * rr
        b = s.v2 * 2 - 1
        zi = np.minimum(zs - .16, OG.z + .20 - .12 * s.v3)
        k = [p0,
             np.stack([a * .125, -1.36 - .075 * b, zi], -1),
             np.stack([a * .125, -1.38 - .080 * b, OG.z - .32 + 0 * a], -1),
             np.stack([a * .135, -1.385 - .070 * b, OG.z - .68 + 0 * a], -1),
             np.stack([a * .27, -1.42 - .12 * b, OG.z - 1.02 + 0 * a], -1),
             np.stack([a * .43, -1.50 - .13 * b, 2.15 + 0 * a], -1),
             np.stack([a * .44, -1.50 - .12 * b, 1.70 + 0 * a], -1),
             np.stack([a * .36, -1.48 - .09 * b, 1.05 + .50 * s.v3 + .10 * np.sin(a * 11)], -1)]
        q = catmull(np.stack(k), s.NS + 1)[:, 1:]
        on = .035 * np.sin(np.linspace(0, 7, s.NS)[None] + (np.floor(a * 5) * 1.7)[:, None]) * np.clip(np.linspace(-1.2, 1, s.NS), 0, 1)[None]
        q[..., 0] += on
        return np.concatenate([c, q], 1)

    def solto(s, vento=0.0, t=0.0):
        q = s.L.copy()
        q[..., 0] += vento * s.j ** 2 * np.sin(t * 5 + 2 * s.j)
        return q

    def mistura(s, A, B_, u, arco=.35, cauda=.40):
        """u 0..1; a ponta chega depois da raiz, num arco por fora."""
        v = np.clip(u * (1 + cauda + .10) - cauda * s.j - s.atraso, 0, 1)
        v = v * v * (3 - 2 * v)
        q = A * (1 - v[..., None]) + B_ * v[..., None]
        q[..., 1] -= np.sin(math.pi * v) * arco * (.15 + s.j)
        off = np.full(q.shape[0] * q.shape[1], .03)
        n = q.shape
        f = S.fora(q[:, :s.NC].reshape(-1, 3), off[:n[0] * s.NC], CAB, EIX).reshape(n[0], s.NC, 3)
        q[:, :s.NC] = f
        return q

    def poe(s, q):
        S.poe_fios(s.o, q)


class Fita:
    """Elástico: tubo de n pontos, fechado ou arrebentado."""

    def __init__(s, m, nome="agua_elast", n=90, a=12):
        s.n, s.a = n, a
        s.w = np.linspace(0, math.tau, a, endpoint=False)
        V = np.random.default_rng(0).random((n * a, 3))
        F = [(i * a + j, i * a + (j + 1) % a, (i + 1) * a + (j + 1) % a, (i + 1) * a + j) for i in range(n - 1) for j in range(a)]
        F += [tuple(reversed(range(a))), tuple(range((n - 1) * a, n * a))]
        s.o = obj(nome, V.tolist(), F, m, 180)

    def poe(s, C, r):
        t = nrm(np.gradient(C, axis=0))
        u = nrm(np.cross(t, np.array((.12, .97, .2))))
        w = np.cross(t, u)
        r = np.broadcast_to(np.asarray(r, float), (s.n,))
        V = C[:, None] + r[:, None, None] * (np.cos(s.w)[None, :, None] * u[:, None] + np.sin(s.w)[None, :, None] * w[:, None])
        s.o.data.vertices.foreach_set("co", V.astype("f4").ravel())
        s.o.data.update()
        s.o.hide_render = False


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.luzes = [(o, o.location.copy(), o.rotation_euler.to_quaternion()) for o in bpy.data.objects if o.type == "LIGHT"]
        s.en = {o.name: o.data.energy for o, _, _ in s.luzes}
        s.fundo = bpy.data.objects["fundo"]
        s.cam = B.camera()
        # cabelo
        Q, r, th = S.penteia(17000, 40, 1)
        d = nrm((Q[:, 0] - CAB) / EIX)
        cima = d[:, 2] > .19 - .10 * d[:, 1] + .045 * np.random.default_rng(7).normal(0, 1, len(d)) + .035 * np.sin(np.arctan2(d[:, 0], -d[:, 1]) * 9)
        s.QB, rb = debaixo(10500, 40, 4)
        s.baixo = S.fios("agua_baixo", s.QB, rb, M["cabelo"])
        s.cima = Cima(Q[cima], r[cima], M["cabelo"])
        s.corpo = s.busto(M)
        s.g1, s.g2 = Z.Garra(M), Z.Garra(M, "marrom")
        s.fita, s.fita2 = Fita(M["elast"]), Fita(M["elast"], "agua_elast2")
        s.prepara_mecha(M)
        s.regua = s.faz_regua(M)
        s.tudo = [s.baixo, s.cima.o, *s.corpo, s.fita.o, s.fita2.o, s.mec, *s.regua[1]]

    # ------------------------------------------------ objetos
    def busto(s, M):
        """Cabeça lisa (sem rosto), pescoço e blusa."""
        n, m = 96, 72
        a = np.linspace(0, math.tau, n, endpoint=False)
        e = np.linspace(.001, math.pi - .001, m)
        d = np.stack([np.sin(e)[:, None] * np.sin(a), -np.sin(e)[:, None] * np.cos(a), np.repeat(np.cos(e)[:, None], n, 1)], -1)
        p = d * EIX * .985
        b, fr = np.clip(-d[..., 2], 0, 1), np.clip(d[..., 1] * .5 + .5, 0, 1)
        p[..., 0] *= 1 - .30 * b ** 1.5
        p[..., 1] = p[..., 1] * (1 - .22 * b ** 2) + .26 * b ** 1.4 * fr
        p[..., 2] -= .24 * b ** 1.6 * fr
        gr = lambda i, j: [(q * j + w, q * j + (w + 1) % j, (q + 1) * j + (w + 1) % j, (q + 1) * j + w) for q in range(i - 1) for w in range(j)]
        cab = obj("cabeca", (p + CAB).reshape(-1, 3).tolist(), gr(m, n), M["pele"], 180)
        # couro cabeludo escuro por baixo dos fios
        cor = cab.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
        q = sm((.62 - d[..., 1] + np.clip(d[..., 2], -.2, 1) * .5) / .12) * sm((d[..., 2] + .45) / .15)
        C = np.array((.70, .42, .30, 1)) * (1 - q[..., None]) + np.array((.05, .022, .012, 1)) * q[..., None]
        cor.data.foreach_set("color", C.astype("f4").ravel())
        nt = M["pele"].node_tree
        at = nt.nodes.new("ShaderNodeVertexColor")
        at.layer_name = "cor"
        nt.links.new(at.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
        pele2 = mat("pele2", (.70, .42, .30), .42, Subsurface_Weight=.3, Subsurface_Scale=.12)
        pes = K.tubo("pescoco", [(0, .10, 1.7), (0, .06, 2.2), (0, .02, 2.7), (0, 0, 3.0)], .46, pele2, None)
        perf = [(.60, .52, 2.12), (.70, .60, 2.06), (.90, .66, 1.97), (1.15, .72, 1.86), (1.50, .80, 1.68), (1.78, .86, 1.40), (1.90, .88, 1.0), (1.92, .88, .4), (1.92, .88, -.6)]
        z, V = np.linspace(0, 1, 50), []
        px = [np.interp(z, np.linspace(0, 1, len(perf)), [q[i] for q in perf]) for i in range(3)]
        for x, y, zz in zip(*px):
            V += [(x * math.cos(math.tau * i / 72), .10 + y * math.sin(math.tau * i / 72), zz) for i in range(72)]
        return [cab, pes, obj("blusa", V, gr(50, 72), M["blusa"], 180)]

    def prepara_mecha(s, M):
        """Mecha grossa deitada em x, pra mordida de perto."""
        g = np.random.default_rng(11)
        n, k = 9000, 90
        a, rr = g.uniform(0, math.tau, n), np.sqrt(g.random(n))
        s.ma, s.mb = rr * np.cos(a), rr * np.sin(a)
        s.mx = np.linspace(-4.2, 4.2, k)[None] + g.uniform(-.04, .04, (n, 1))
        s.mf = g.uniform(0, 6.3, 24)[np.clip(((a / math.tau) * 24).astype(int), 0, 23)][:, None]
        s.mv = g.normal(0, 1, (n, 2))
        r = np.repeat(g.uniform(.0052, .0090, n)[:, None], k, 1)
        s.mec = S.fios("agua_mecha", s.mecha(0, 0, 0), r, M["cabelo"])

    def mecha(s, ap, osc, giro, zc=0.0):
        """ap 0..1 aperto no meio; osc sobe e desce; giro em volta de z."""
        x = s.mx
        w = np.exp(-(np.abs(x) / 1.18) ** 4)                       # dentro da garra
        ry, rz = .46 * (1 - ap * w) + .205 * ap * w, .40 * (1 - ap * w) + .215 * ap * w
        bojo = 1 + .14 * ap * np.exp(-((np.abs(x) - 1.75) / .40) ** 2)
        tw = .55 * x + .10 * np.sin(x * 2)
        a = s.ma[:, None] * np.cos(tw) - s.mb[:, None] * np.sin(tw)
        b = s.ma[:, None] * np.sin(tw) + s.mb[:, None] * np.cos(tw)
        y = a * ry * bojo + .020 * np.sin(x * 4 + s.mf) * (1 - w * ap)
        z = b * rz * bojo + .020 * np.cos(x * 3.4 + s.mf) * (1 - w * ap) - .42
        onda = osc * np.cos(np.clip(x * .42, -math.pi, math.pi))
        z = z + onda - .055 * np.maximum(0, np.abs(x) - .9) ** 2 * (1 - .3 * ap)
        c, q = math.cos(giro), math.sin(giro)
        return np.stack([x * c - y * q, x * q + y * c, z + zc], -1)

    def faz_regua(s, M):
        """Régua lisa de 12 cm; o zero fica na origem (2 unidades = 10 cm)."""
        v = vazio("regua")
        l = [H.loft("placa", [(2.62, .50, .05, 0), (2.64, .52, .06, .012), (2.64, .52, .06, .04), (2.60, .48, .05, .052)], M["regua"], v, liso=50)]
        l[0].location = (1.0, 0, 0)
        l.append(H.caixas("riscos", [(i * .02, .245 - q / 2, .053, .012 if i % 10 == 0 else .007, q, .004) for i in range(0, 101) for q in ((.17 if i % 10 == 0 else .12 if i % 5 == 0 else .075),)], M["tinta"], v))
        for i in range(0, 11):
            c = bpy.data.curves.new("n", "FONT")
            c.body, c.size, c.align_x, c.align_y, c.extrude = str(i), .17, "CENTER", "CENTER", .002
            c.offset = .004
            o = bpy.data.objects.new("n", c)
            bpy.context.collection.objects.link(o)
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            bpy.data.objects.remove(o)
            me.materials.clear()
            me.materials.append(M["tinta"])
            l.append(K.poe_malha("num", me, None, v, (i * .2, -.06, .054)))
        return v, l

    # ------------------------------------------------ apoio
    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        s.g1.some()
        s.g2.some()
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, *l):
        for o in l:
            o.hide_render = False

    def cabeca(s):
        s.liga(s.baixo, s.cima.o, *s.corpo)

    def luz(s, z, giro=0.0, **k):
        """Sobe as luzes e gira tudo (com o fundo) junto com a câmera."""
        q = Quaternion((0, 0, 1), giro)
        for o, p, r in s.luzes:
            o.location = q @ p + Vector((0, 0, z))
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = q @ r
            o.data.energy = s.en[o.name] * k.get(o.name, k.get("todas", 1))
        s.fundo.rotation_euler = (0, 0, giro)

    def mira(s, az, el, dist, alvo, z=0.0, lente=62, rolo=0, foco=None, f=2.6, **k):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = foco or dist - 1.4
        s.cam.data.dof.aperture_fstop = f
        s.luz(z, math.radians(az), **k)

    # ------------------------------------------------ cabeça
    TE, TB = .70, 1.96                       # elástico arrebenta, garra morde
    P0 = Vector((.60, -1.75, 4.98))
    Q0 = Quaternion((0, 0, 1), -.22) @ Quaternion((0, 1, 0), .26) @ Quaternion((1, 0, 0), .16)

    def camA(s, t, tr=0.0):
        k = suave(t / 2.6)
        s.mira(-15 + 55 * k, 7 - 1 * k, 10.0 - 1.4 * k, (.14 - .10 * k, -.55 - .20 * k, 3.74 - .10 * k + tr), 2.5)

    def anel(s, fita, t, raio, fino):
        """Elástico em volta do rabo, tremendo."""
        a = np.linspace(-math.pi / 2 + .02, 1.5 * math.pi - .02, fita.n)
        r = raio + .010 * np.sin(a * 5 + t * 70) * fino
        C = PE + np.stack([r * np.cos(a), .03 * np.sin(2 * a + 1) + .012 * np.sin(a * 7 - t * 60) * fino, r * np.sin(a)], -1)
        e = np.abs(np.angle(np.exp(1j * (a - .9))))
        fita.poe(C, .058 * (1 - (.18 + .50 * fino) * np.exp(-(e / .35) ** 2)))

    def tomadaA(s, t):
        """O elástico não aguenta, o cabelo desaba e a garra morde tudo."""
        s.cabeca()
        c = s.cima
        S.poe_fios(s.baixo, s.QB)
        d = t - s.TE
        if d < 0:
            u = clamp(t / s.TE)
            g = .115 + .050 * u * u + .006 * math.sin(t * 75) * u
            c.poe(c.rabo(g, t, .10 * math.sin(t * 9)))
            s.anel(s.fita, t, g + .045, .3 + .7 * u)
        else:
            u = clamp(d / .62)
            L = c.solto()
            q = c.mistura(c.rabo(.165, s.TE, .10 * math.sin(s.TE * 9)), L, u ** .8, .30, .45)
            e = max(0, d - .45)
            q[..., 0] += .14 * c.j ** 2 * math.sin(e * 9) * math.exp(-e * 2.5)
            if t > s.TB - .56:                       # junta antes de a garra fechar, senão o fio passa por cima dela
                q = c.mistura(q, c.C, clamp((t - s.TB + .56) / .50), .04, .30)
            c.poe(q)
            # tira arrebentada chicoteia e voa pra perto da câmera
            if d < .55:
                m = suave(d / .10)
                w = np.linspace(-1, 1, s.fita.n)
                a = -math.pi / 2 + (w + 1) * math.pi
                an = np.stack([.21 * np.cos(a), 0 * a, .21 * np.sin(a)], -1)
                st = np.stack([.62 * w, .10 * np.sin(w * 5 + d * 40), .16 * np.sin(w * 7 - d * 45) * (1 - d)], -1)
                C = an * (1 - m) + st * m
                gi = np.array(Quaternion((.2, 1, .1), 9 * d).to_matrix())
                C = C @ gi.T + PE + np.array((-1.9 * d, -5.2 * d, 3.0 * d - 6 * d * d))
                s.fita.poe(C, .052)
        # garra
        g = s.g1
        ti, tf = 1.02, s.TB - .12
        if t < ti:
            ab = 14 + 12 * math.sin(t * 11) + 10 * clamp((t - .7) / .15)
            p = s.P0 + Vector((0, 0, .05 * math.sin(t * 5)))
            if d > 0:
                p.z += .16 * math.sin(math.pi * clamp(d / .30))          # pulo de susto
            g.poe(p, s.Q0 @ Quaternion((0, 1, 0), .05 * math.sin(t * 7)), EG, clamp(ab, 0, 36))
        elif t < s.TB:
            u = clamp((t - ti) / (tf - ti))
            v = u * u * (3 - 2 * u)
            p = s.P0.lerp(OG, v) + Vector((.25, -.85, .10)) * math.sin(math.pi * v)
            g.poe(p, s.Q0.slerp(QG, suave(u * 1.15)), EG, 36 * (1 - clamp((t - s.TB + .10) / .10) ** 2))
        else:
            s.presa(g, t - s.TB)
        b = t - s.TB
        s.camA(t, .05 * math.exp(-b * 9) * math.sin(b * 85) if b > 0 else 0)
        g.brilha(t, s.cam, 1.0, .20, 1.3)

    def presa(s, g, b, q=None):
        """Garra mordendo o cabelo, com amassada depois da batida."""
        ab = 7 * math.exp(-b * 10) * abs(math.sin(b * 24)) if b >= 0 else 0
        am = 1 + .10 * math.exp(-b * 8) * math.cos(b * 26) if b >= 0 else 1
        g.poe(OG, QG, (EG * am, EG / math.sqrt(am), EG / math.sqrt(am)), ab)

    def tomadaB(s, t):
        """De lado, igual à foto: o cabelo balança e a garra nem sai do lugar."""
        s.cabeca()
        c = s.cima
        q = c.C.copy()
        w = .20 * math.sin(t * 7.2) * (1 - .35 * t / 1.8)
        k = np.clip((3.0 - q[..., 2]) / 1.6, 0, 1) ** 1.4 * (c.j > .4)
        q[..., 0] += w * k
        q[..., 1] -= .10 * k * (1 + math.sin(t * 7.2 + 1))
        c.poe(q)
        b = s.QB.copy()
        k = np.clip((2.9 - b[..., 2]) / 1.8, 0, 1) ** 1.5
        b[..., 0] += .6 * w * k
        S.poe_fios(s.baixo, b)
        s.g1.poe(OG, QG, EG, 0)
        k = suave(t / 1.8)
        s.mira(64 - 30 * k, 8 + 3 * k, 6.5 - .5 * k, (.0, -1.24, 3.62), 2.4, foco=5.6 - .5 * k, f=3.0)
        s.g1.brilha(t + 3, s.cam, 1.0, .17, 1.5)

    # ------------------------------------------------ mordida de perto
    def tomadaC(s, t):
        """Abriu (0,16), mordeu (0,60), puxão e nada solta (1,08)."""
        s.liga(s.mec)
        z0 = 3.0
        t1, t2, t3 = .10, .62, 1.08
        ab = 36 * B.mola((t - t1) * 1.6, 6, 1.6) if t > t1 else 0
        ab = min(ab, 37)
        alt = 1.30 - .20 * suave(t / .4)
        if t > .40:
            u = clamp((t - .40) / (t2 - .40))
            alt = 1.10 * (1 - u ** 2)
            if u > .72:
                ab = 36 * (1 - ((u - .72) / .28) ** 1.6)
        d = t - t2
        osc = am = 0
        ap = 0
        if d >= 0:
            ab = 5 * math.exp(-d * 11) * abs(math.sin(d * 25))
            osc = -.16 * math.exp(-d * 5) * math.sin(d * 17)
            am = .09 * math.exp(-d * 8) * math.cos(d * 26)
            ap = 1
            e = t - t3
            if e > 0:
                osc += .34 * math.exp(-e * 3.2) * math.sin(e * 15)
        else:
            ap = clamp((t - t2 + .055) / .055)
        g = math.radians(-62 + 74 * suave(t / 1.9))
        S.poe_fios(s.mec, s.mecha(ap, osc, g, z0))
        a = 1 + am
        s.g1.poe((0, 0, z0 + alt + osc), Quaternion((0, 0, 1), g), (1 / math.sqrt(a), 1 / math.sqrt(a), a), ab)
        k = suave(t / 2)
        tr = .05 * math.exp(-d * 9) * math.sin(d * 85) if d > 0 else 0
        s.mira(0, 12 - 6 * k, 8.4 - .5 * k, (0, 0, z0 - .02 + .18 * (1 - k) + tr), 2.0, foco=7.4 - .5 * k, f=2.6)
        s.g1.brilha(t + 6, s.cam, 1.0, .16, 1.4)

    # ------------------------------------------------ régua e brilho
    def tomadaD(s, t):
        """A garra cai em pé e a régua encosta: 10 cm."""
        t1 = .24
        d = t - t1
        z = .80
        if d < 0:
            z += 15 * d * d * 1.6
        else:
            z += .22 * abs(math.sin(d * 11)) * math.exp(-d * 6)
        am = 1 - .12 * math.exp(-d * 9) * math.cos(d * 27) if d > 0 else 1
        s.g1.poe((0, 0, z * (am if d > 0 else 1)), Quaternion(), (1 / math.sqrt(am), 1 / math.sqrt(am), am), 7 * math.exp(-d * 9) * abs(math.sin(d * 22)) if d > 0 else 6)
        v, l = s.regua
        s.liga(*l)
        u = t - .30
        x = -1.0 - 4.2 * (1 - B.mola(u * 2.0, 5.5, .8)) if u > 0 else -5.2
        v.location, v.rotation_quaternion = (x, -.66, .17), Quaternion((1, 0, 0), math.radians(48))
        k = suave(t / 1.4)
        s.mira(-13 + 17 * k, 17, 8.6 - .7 * k, (0, -.35, .62), 0, foco=7.8 - .7 * k, f=2.6)
        s.g1.brilha(t + 1, s.cam, 1.0, .15, 1.3)

    def tomadaE(s, t):
        """Luz baixa: o brilho corre pelas pedras, de uma ponta até a outra; depois vem a marrom."""
        k = t / .9
        x = -1.05 + 2.1 * k
        s.g1.poe((0, 0, 3.0), Quaternion((0, 0, 1), .30 - .55 * k) @ Quaternion((1, 0, 0), .12), 1, 0)
        s.mira(-8 + 14 * k, 10, 3.75, (-.42 + .84 * k, -.25, 2.68), 1.7, foco=3.35, f=4.0, rolo=-7 + 9 * k, todas=.42, contra=.9)
        s.g1.brilha(t, s.cam, 1.25, .105, 1.0, lambda q: math.exp(-((q - x) / .26) ** 2))

    def tomadaG(s, d):
        """As duas cores entram batendo os dentes."""
        for g, sg, tn in ((s.g2, -1, .05), (s.g1, 1, .08)):
            e = d + tn
            u = 1 - math.exp(-e * 9) * math.cos(e * 13)
            ab = 30 * abs(math.sin(d * 12.5)) * (d < .56)
            z = 3.02 - sg * .80
            g.poe((sg * 2.6 * (u - 1) * (1 if sg < 0 else -1) * -1 + .10 * sg, .2 * sg, z), Quaternion((0, 0, 1), -.30 * sg + .25 * d * sg) @ Quaternion((0, 1, 0), .10 * sg), .92, ab)
        k = suave(d / .6)
        s.mira(4 - 6 * k, 9, 8.2 - .4 * k, (0, 0, 2.90), 1.7, foco=7.4 - .4 * k, f=3.0, todas=.85)
        s.g1.brilha(d * 1.0 + 2, s.cam, 1.2, .20, 1.6)
        s.g2.brilha(d * 1.0 + 4, s.cam, 1.2, .20, 1.6)

    # ------------------------------------------------ fim
    def tomadaF(s, t):
        """Cabelo preso na marrom; o elástico tenta voltar, bate e cai fora; a clara volta pro lugar do quadro 0."""
        s.cabeca()
        c = s.cima
        t1 = .62
        d = t - t1
        q = c.C.copy()
        w = .05 * math.sin(t * 5) + (.12 * math.exp(-d * 3) * math.sin(d * 12) if d > 0 else 0)
        k = np.clip((3.0 - q[..., 2]) / 1.6, 0, 1) ** 1.4 * (c.j > .4)
        q[..., 0] += w * k
        c.poe(q)
        S.poe_fios(s.baixo, s.QB)
        am = 1 + (.09 * math.exp(-d * 8) * math.cos(d * 26) if d > 0 else 0)
        s.g2.poe(OG, QG, (EG * am, EG / math.sqrt(am), EG / math.sqrt(am)), 0)
        # elástico inteiro vem voando, amassa na garra e volta
        alvo = np.array((.0, -2.42, 3.70))
        ini = np.array((-1.5, -5.2, 4.9))
        if d < 0:
            u = clamp(t / t1)
            p = ini + (alvo - ini) * u + np.array((0, 0, .5 * math.sin(math.pi * u)))
            am_ = 0
        else:
            p = alvo + np.array((-1.6 * d, -2.6 * d, 1.9 * d - 6.5 * d * d))
            am_ = math.exp(-d * 5) * math.cos(d * 26)
        if p[2] > .4:
            a = np.linspace(-math.pi + .02, math.pi - .02, s.fita2.n)
            R = .27
            C = np.stack([R * np.cos(a) * (1 - .45 * am_), .02 * np.sin(3 * a), R * np.sin(a) * (1 + .35 * am_)], -1)
            gi = np.array((Quaternion((0, 0, 1), .5 + 5 * t) @ Quaternion((1, 0, 0), .3 + 3 * t)).to_matrix())
            s.fita2.poe(C @ gi.T + p, .055)
        u = clamp((t - .15) / .75)
        v = sai(u, 3)
        p = Vector((3.9, .6, 5.2)).lerp(s.P0, v)
        T = TOTAL / FPS - dict(CORTES)["F"]
        ab = 14 + 12 * math.sin((t - T) * 11)
        s.g1.poe(p + Vector((0, 0, .05 * math.sin((t - T) * 5))), s.Q0 @ Quaternion((0, 1, 0), .05 * math.sin((t - T) * 7) + 1.6 * (1 - v)), EG, clamp(ab, 0, 36))
        r = suave(t / T)
        s.mira(38 - 53 * r, 6 + 1 * r, 9.0 + 1.0 * r, (.04 + .10 * r, -.80 + .25 * r, 3.64 + .10 * r), 2.5)
        s.g1.brilha(t - T + 10, s.cam, 1.0, .20, 1.3)
        s.g2.brilha(t + 5, s.cam, 1.0, .20, 1.5)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
