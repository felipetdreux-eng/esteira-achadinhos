"""Escova em formato de ovo (medida nas fotos), pente que quebra, porta-ovo e caixa de ovos.
`Ovo`: eixo comprido em z (ponta fina pra cima), casca pra -y, cerdas pra +y; meia largura .95, meia altura 1.25."""
import math

import bpy
import numpy as np

CORES = {"lilas": ((.36, .205, .46), (.135, .035, .50), (.42, .25, .86)),
         "menta": ((.215, .60, .575), (.05, .36, .60), (.28, .68, .86)),
         "rosa": ((.74, .42, .47), (.80, .17, .17), (.95, .42, .38))}
COMPR = .47                                    # comprimento da cerda


def contorno(f):
    return .95 * np.cos(f) * (1 - .15 * np.sin(f)), 1.25 * np.sin(f)


def lugares():
    """Cerdas em anéis ovais, como na foto."""
    P = []
    for i, ro in enumerate((.845, .745, .645, .545, .445, .345, .245, .145, .05)):
        f = np.linspace(0, math.tau, 2000)
        x, z = contorno(f)
        s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))] * ro
        n = max(3, round(s[-1] / .125))
        g = np.interp((np.arange(n) + .5 * (i % 2)) / n * s[-1], s, f)
        x, z = contorno(g)
        P.append(np.c_[x * ro, z * ro])
    return np.concatenate(P)


CERDAS = lugares()


def cor_vertice(o, C):
    a = o.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.c_[C, np.ones(len(C))].astype("f4").ravel())


def mat_cor(mat, nome, **k):
    m = mat(nome, (1, 1, 1), **k)
    nt = m.node_tree
    v = nt.nodes.new("ShaderNodeVertexColor")
    v.layer_name = "cor"
    nt.links.new(v.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def grade(i, j, b=0):
    return [(b + q * j + w, b + q * j + (w + 1) % j, b + (q + 1) * j + (w + 1) % j, b + (q + 1) * j + w) for q in range(i - 1) for w in range(j)]


class Ovo:
    def __init__(s, B, vazio, cor):
        casca, base, ponta = CORES[cor]
        s.r = vazio("ovo")
        s.r.rotation_mode = "QUATERNION"
        nf = 128
        f = np.linspace(0, math.tau, nf, endpoint=False)
        cx, cz = contorno(f)
        perf = []
        for a in np.linspace(.004, math.pi / 2, 56):
            ro, y = math.sin(a), -.74 * math.cos(a)
            k = math.exp(-((y + .17) / .012) ** 2)          # risco da emenda, paralelo à borda
            perf.append((ro * (1 - .014 * k), y))
        for y in (-.03, .03):
            perf.append((1.0, y))
        perf += [(.998, .065), (.988, .085), (.970, .094), (.950, .090), (.938, .075), (.934, .05), (.933, .03)]
        V = [(x * ro, y, z * ro) for ro, y in perf for x, z in zip(cx, cz)]
        m = B.mat("casca_" + cor, casca, .24, Coat_Weight=.7, Coat_Roughness=.08, Subsurface_Weight=.12, Subsurface_Scale=.06)
        F = grade(len(perf), nf) + [tuple(range(nf))]
        o1 = B.obj("casca", V, F, m, 50)
        perf = [(ro, .035 - .05 * (1 - ro ** 2)) for ro in np.linspace(.94, .01, 24)]
        m2 = B.mat("fundo_" + cor, [(a + b) / 2 for a, b in zip(base, ponta)], .38, Coat_Weight=.25, Coat_Roughness=.2)
        o2 = B.obj("miolo", [(x * ro, y, z * ro) for ro, y in perf for x, z in zip(cx, cz)], grade(24, nf) + [tuple(range(23 * nf, 24 * nf))], m2, 180)
        # cerdas: pino que afina e acaba em bolinha
        est = [(.030, -.03), (.026, .04), (.0225, .18), (.0195, .32), (.018, .40), (.0215, .435), (.018, .458), (.006, COMPR)]
        n, a = 8, np.linspace(0, math.tau, 8, endpoint=False)
        V, s.alt, s.dono, C = [], [], [], []
        b0, p0 = np.array(base), np.array(ponta)
        for j, (x, z) in enumerate(CERDAS):
            ro2 = (x / .95) ** 2 + (z / 1.25) ** 2
            y0 = .035 - .05 * (1 - min(1, ro2))
            for r, h in est:
                V += [(x + r * math.cos(q), y0 + h, z + r * math.sin(q)) for q in a]
                s.alt += [max(0, h)] * n
                s.dono += [j] * n
                C += [b0 * (1 - h / COMPR) + p0 * max(0, h / COMPR)] * n
        L = len(est)
        F = []
        for j in range(len(CERDAS)):
            b = j * L * n
            F += grade(L, n, b) + [tuple(b + (L - 1) * n + i for i in range(n))]
        m3 = mat_cor(B.mat, "cerda_" + cor, rough=.26, Coat_Weight=.4, Coat_Roughness=.1, Subsurface_Weight=.25, Subsurface_Scale=.05)
        s.ce = B.obj("agua_cerda", V, F, m3, 180)
        cor_vertice(s.ce, np.clip(np.array(C), 0, 1))
        s.V0, s.alt, s.dono = np.array(V), np.array(s.alt), np.array(s.dono)
        s.p = [o1, o2, s.ce]
        for o in s.p:
            o.parent = s.r

    def entorta(s, d):
        """d (n, 2) ou (2,): quanto a ponta de cada cerda anda em x e z."""
        d = np.broadcast_to(np.asarray(d, float), (len(CERDAS), 2))[s.dono]
        k = (s.alt / COMPR) ** 1.7
        V = s.V0.copy()
        V[:, 0] += d[:, 0] * k
        V[:, 2] += d[:, 1] * k
        V[:, 1] -= (d ** 2).sum(1) * k / COMPR * .5
        s.ce.data.vertices.foreach_set("co", V.astype("f4").ravel())
        s.ce.data.update()

    def poe(s, loc, q, e=1.0):
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, q, e if hasattr(e, "__len__") else (e,) * 3
        for o in s.p:
            o.hide_render = False

    def some(s):
        for o in s.p:
            o.hide_render = True


class Pente:
    """Pente deitado em x, dentes pra -z; duas metades e dentes que voam."""
    N, PAS = 19, .082

    def __init__(s, B, vazio, m):
        s.g, s.p = [vazio("pente0"), vazio("pente1")], []
        for v in s.g:
            v.rotation_mode = "QUATERNION"
        L = s.N * s.PAS / 2 + .03
        for k, v in enumerate(s.g):
            sg = -1 if k == 0 else 1
            # dorso com a quebra torta
            V, F = [], []
            xs = np.linspace(0, 1, 16)
            for x in xs:
                h = .30 * (1 - .55 * max(0, (x - .80) / .20) ** 2.2)
                for q in range(16):
                    a = math.tau * q / 16
                    yy = .050 * math.copysign(abs(math.cos(a)) ** .6, math.cos(a))
                    zz = h * .5 + h * .5 * math.copysign(abs(math.sin(a)) ** .6, math.sin(a))
                    V.append((sg * (x * L + (1 - x) ** 6 * (.035 * math.sin(zz * 42) + .02) * sg), yy, zz))
            F = grade(16, 16) + [tuple(range(16)), tuple(range(240, 256))]
            o = B.obj("dorso", V, F, m, 50)
            o.parent = v
            s.p.append(o)
        s.dentes = []
        for i in range(s.N):
            x = (i - (s.N - 1) / 2) * s.PAS
            V = []
            for r, z in ((.024, .02), (.024, -.15), (.021, -.40), (.016, -.56), (.005, -.60)):
                V += [(r * math.cos(a), 1.5 * r * math.sin(a), z) for a in np.linspace(0, math.tau, 10, endpoint=False)]
            o = B.obj("dente", V, grade(5, 10) + [tuple(range(40, 50))], m, 60)
            o.rotation_mode = "QUATERNION"
            solto = abs(i - (s.N - 1) / 2) < 3.2
            if not solto:
                o.parent = s.g[0 if x < 0 else 1]
                o.location = (x, 0, 0)
            s.dentes.append((o, x, solto))
            s.p.append(o)


def porta_ovo(H, m, m2, pai):
    """Coluna de cenário com o copinho de ovo em cima (boca em z=0)."""
    c = lambda r, z: (2 * r, 2 * r, r, z)
    a = H.loft("copinho", [c(.30, -.62), c(.335, -.60), c(.33, -.56), c(.16, -.48), c(.12, -.40), c(.17, -.33), c(.36, -.24), c(.475, -.10), c(.50, .0), c(.495, .025), c(.47, .03), c(.45, .0), c(.40, -.10), c(.25, -.20), c(.02, -.24)], m, pai, liso=60)
    b = H.loft("coluna", [c(.50, -5), c(.50, -.70), c(.49, -.64), c(.46, -.62)], m2, pai, liso=40)
    return [a, b]


def caixa_ovos(B, m, P=1.0, nx=3, ny=2):
    """Bandeja de polpa (campo de altura) com a tampa aberta atrás."""
    k = 44
    X, Y = np.linspace(-nx * P / 2, nx * P / 2, nx * k + 1), np.linspace(-ny * P / 2, ny * P / 2, ny * k + 1)
    x, y = np.meshgrid(X, Y, indexing="ij")
    fx, fy = (x / P + nx / 2) % 1 - .5, (y / P + ny / 2) % 1 - .5
    fx[-1], fy[:, -1] = .5, .5
    r = np.hypot(fx, fy)
    z = .05 + .46 * np.clip((r - .20) / .30, 0, 1) ** 1.35 + .26 * np.clip((r - .53) / .17, 0, 1) ** 1.2
    dentro = np.minimum(nx * P / 2 - np.abs(x), ny * P / 2 - np.abs(y))
    z = np.where(dentro < .06, np.minimum(z, .50), z)
    V = np.stack([x, y, z], -1).reshape(-1, 3).tolist()
    n = len(Y)
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(X) - 1) for j in range(n - 1)]
    o = B.obj("bandeja", V, F, m, 180)
    w, d = nx * P, ny * P
    l = lambda e, z, r=.12: (w + e, d + e, r, z)
    saia = B.loft("saia", [l(-.02, .50), l(.10, .52), l(.16, .50), l(.15, .46), l(.05, .44), l(-.14, .0), l(-.20, .0), l(-.02, .44)], m, fecha=True, liso=50)
    tampa = B.loft("tampa", [l(.14, .0), l(.15, .05), l(.06, .07), l(-.16, .62, .2), l(-.30, .70, .2), l(-.34, .66, .2), l(-.24, .58, .2), l(.0, .03)], m, tampa0=False, tampa1=True, liso=50)
    tampa.location = (0, ny * P / 2 + .10, .52)
    tampa.data.transform(__import__("mathutils").Matrix.Translation((0, d / 2, 0)))
    tampa.rotation_euler = (math.radians(104), 0, 0)
    return [o, saia, tampa]
