"""Pente aplicador de óleo em 3D. Reusa ../escova-couro/cena.py (cabelo em fios, metaballs; traz prateleira, alho, cereja e potes) e pente.py."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector


def _mod(nome, p):
    e = importlib.util.spec_from_file_location(nome, Path(__file__).resolve().parent / p)
    m = importlib.util.module_from_spec(e)
    e.loader.exec_module(m)
    return m


E = _mod("escova3d", "../escova-couro/cena.py")
N = _mod("pente3d", "pente.py")
P, H, B, K = E.P, E.H, E.B, E.K
clamp, suave, sai, mat, obj, vazio, nrm = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, E.nrm
CAB, EIXOS, COROA = E.CAB, E.EIXOS, E.COROA

FPS = 30
TOTAL = 336
CORTES = [("A", 0.0), ("B", 2.3), ("C", 4.7), ("D", 6.6), ("E", 9.1)]
DX, PONTA, RB = np.array(N.DX), N.PONTA, N.RB
MEIO = Vector((1.238, 0, PONTA))            # meio da fila de bolinhas
ZB = 2.6                                    # altura do couro na cena de perto
V3 = Vector


def orienta(cabo, dentes):
    """Quaternion: x do pente na direção do cabo, dentes (-z) na direção dada."""
    x = V3(cabo).normalized()
    z = -V3(dentes)
    z = (z - x * z.dot(x)).normalized()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed().to_quaternion()


suave_ = lambda x: x * x * (3 - 2 * x)


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.075, .012, .270, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.93, .90, 1, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.62, .45, 1), 380
    l["contra"].color, l["lado"].color = (1, .90, .76), (1, .95, .90)
    l["chave"].energy, l["contra"].energy = 560, 640


def sup(x, y):
    """Altura do couro cabeludo de perto."""
    return ZB - .10 * np.maximum(0, np.abs(x) - .9) ** 2 - .035 * (y - .5) ** 2


class Frasco:
    """Frasco de óleo sem marca. Boca em (0,0,0), corpo pra -z."""

    def __init__(s, M):
        s.r = vazio("frasco")
        c = E.c_
        H.loft("vidro", [c(.02, -1.62), c(.36, -1.62), c(.42, -1.57), c(.43, -1.45), c(.43, -.62), c(.40, -.50), c(.28, -.38), c(.17, -.31), c(.155, -.22), c(.155, -.02), c(.14, .0), c(.11, .0), c(.10, -.05)], M["ambar"], s.r, liso=50)
        H.loft("anel", [c(.175, -.24), c(.185, -.23), c(.185, -.19), c(.175, -.18)], M["ouro"], s.r, liso=40)
        H.loft("rotulo", [c(.437, -1.32), c(.440, -1.31), c(.440, -.80), c(.437, -.79)], M["rotulo"], s.r, tampa0=False, tampa1=False, liso=60)
        H.loft("faixa", [c(.442, -1.12), c(.443, -1.12), c(.443, -1.0), c(.442, -1.0)], M["ouro"], s.r, tampa0=False, tampa1=False, liso=60)
        s.pecas = [o for o in s.r.children_recursive if o.type == "MESH"]


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = N.materiais(B)
        M["cabelo"] = E.mat_cabelo("cabelo", .80)
        M["pele"] = P.bump(mat("pele", (.80, .50, .42), .42, Subsurface_Weight=.35, Subsurface_Scale=.12), 30, .12, .02)
        M["roupao"] = P.bump(mat("roupao", (.80, .76, .72), .95, Sheen_Weight=.6), 34, .8, .03)
        M["ambar"] = mat("ambar", (.17, .040, .004), .06, Coat_Weight=1.0, Coat_Roughness=.03, Emission_Color=(1, .25, .01, 1), Emission_Strength=.035)
        M["ouro"] = mat("ouro", (.95, .62, .20), .2, Metallic=1.0)
        M["rotulo"] = mat("rotulo", (.86, .82, .74), .5)
        estudio()
        s.luzes = [(o, o.location.copy()) for o in bpy.data.objects if o.type == "LIGHT"]
        s.cam = B.camera()
        s.p = N.Pente(B, K, M)
        s.fr = Frasco(M)
        s.cg = N.Contagotas(B, K, M)
        s.g = g = np.random.default_rng(7)
        s.cabeca_(M, g)
        s.macro_(M, g)
        s.ol = E.Mole("oleo_m", M["fio_ol"], 2200, .034)
        s.pi = E.Mole("oleo_p", M["fio_ol"], 90, .020)
        s.tudo = [*s.cabeca, *s.p.pecas, *s.fr.pecas, *s.cg.pecas, *s.macro]

    def cabeca_(s, M, g):
        s.Q, r, th = E.penteia(17000, 40, 1)
        s.fios = E.fios("agua_fios", s.Q, r, M["cabelo"])
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=40, radius=1)
        cr = bpy.context.object
        cr.name = "cranio"
        cr.location, cr.scale = CAB, EIXOS * .995
        cr.data.materials.append(mat("couro", (.06, .028, .018), .8))
        cr.data.shade_smooth()
        V, n = [], 72
        perf = [(.50, .46, 2.25), (.62, .56, 2.12), (.70, .62, 2.02), (.82, .66, 1.95), (1.15, .74, 1.86), (1.55, .84, 1.70), (1.88, .92, 1.42), (2.02, .95, 1.0), (2.05, .95, .4), (2.05, .95, -.1)]
        for x, y, z in perf:
            V += [(x * math.cos(math.tau * i / n), .15 + y * math.sin(math.tau * i / n), z) for i in range(n)]
        F = [(q * n + i, (q + 1) * n + i, (q + 1) * n + (i + 1) % n, q * n + (i + 1) % n) for q in range(len(perf) - 1) for i in range(n)]
        co = obj("roupao", V, F, M["roupao"], 180)
        co.modifiers.new("s", "SUBSURF").render_levels = 1
        go = K.tubo("gola", [(.66 * math.cos(a), .15 + .62 * math.sin(a), 2.10 + .06 * math.sin(a)) for a in np.linspace(0, math.tau, 60)], .15, M["roupao"], None)
        s.cabeca = [s.fios, cr, co, go]
        cima = np.where(th < .22)[0]
        s.cf = s.Q[cima]
        s.cn = nrm((s.cf - CAB) / EIXOS ** 2)
        x9, y9 = s.cf[:, 9, 0], s.cf[:, 9, 1]
        s.rios = [(int(np.argmin((x9 - x) ** 2 + (y9 + 1.2) ** 2 * .5)), v) for x, v in
                  ((-.05, 1.0), (-.55, .62), (.42, 1.2), (-.85, .85), (.75, .5), (.20, .42), (-.30, 1.35), (1.0, .95), (.58, .75), (-.68, 1.1), (-.18, .7), (.08, 1.5))]
        # caminho dos riozinhos colado na camada de fora do cabelo
        R3 = s.Q.reshape(-1, 3)
        s.cam_rio = []
        for gi, v in s.rios:
            c = s.cf[gi] + s.cn[gi] * .035
            for i in range(6, len(c)):
                m = (np.abs(R3[:, 0] - c[i, 0]) < .05) & (np.abs(R3[:, 2] - c[i, 2]) < .05)
                if m.sum() > 20:
                    c[i, 1] = min(c[i, 1], np.percentile(R3[m, 1], 3) - .02)
            c[7:-1, 1] = (c[6:-2, 1] + c[7:-1, 1] * 2 + c[8:, 1]) / 4
            s.cam_rio.append(c)
        # fio arrepiado: cada um vai pro seu lado
        n = len(s.Q)
        s.arr = nrm(g.normal(0, 1, (n, 3))) * (g.random(n) ** 3 * .30)[:, None]
        s.arf = g.uniform(0, 6.3, n)
        s.teta = np.arctan2(-(s.Q[..., 1]), s.Q[..., 2] - CAB[2])
        s.teta = np.where(s.teta < -2.2, s.teta + math.tau, s.teta)

    # ------------------------------------------------ couro de perto
    def macro_(s, M, g):
        n, k = 6200, 26
        x0, y0 = g.uniform(-2.7, 2.7, n), g.uniform(-4.4, 5.4, n)
        u = np.linspace(0, 1, k)[None]
        comp = g.uniform(1.0, 2.0, n)[:, None]
        alt = (.03 + .20 * g.random(n) ** 1.3)[:, None]
        s.mx = x0[:, None] + 0 * u
        s.mw = g.uniform(.03, .16, n)[:, None] * np.sin(u * g.uniform(2, 6, n)[:, None] + g.uniform(0, 6.3, n)[:, None]) * np.minimum(1, u * 6) + g.normal(0, .16, n)[:, None] * u
        s.my = y0[:, None] + comp * u
        s.mz = alt * np.sin(np.clip(u * 1.25, 0, 1) * math.pi / 2) - .02 * (u < .01)
        r = np.repeat(g.uniform(.0050, .0088, n)[:, None], k, 1) * (1 - .8 * u ** 4)
        s.mf = E.fios("agua_macro", np.stack([s.mx, s.my, s.mz], -1), r, M["cabelo"])
        a, b = 90, 110
        X, Y = np.meshgrid(np.linspace(-6, 6, a), np.linspace(-6.5, 8, b))
        V = np.stack([X, Y, sup(X, Y)], -1).reshape(-1, 3)
        s.mp = obj("agua_pele", [tuple(v) for v in V], [(j * a + i, j * a + i + 1, (j + 1) * a + i + 1, (j + 1) * a + i) for j in range(b - 1) for i in range(a - 1)], M["pele"], 180)
        s.ny, s.na = 170, 9
        F = [(q * s.ny * s.na + j * s.na + i, q * s.ny * s.na + j * s.na + i + 1, q * s.ny * s.na + (j + 1) * s.na + i + 1, q * s.ny * s.na + (j + 1) * s.na + i)
             for q in range(7) for j in range(s.ny - 1) for i in range(s.na - 1)]
        s.tr = obj("agua_trilho", [(0, 0, 0)] * (7 * s.ny * s.na), [], M["fio_ol"], 0)
        s.tr.data.clear_geometry()
        s.tr.data.from_pydata([(0, 0, 0)] * (7 * s.ny * s.na), [], F)
        s.tr.data.materials.clear()
        s.tr.data.materials.append(M["fio_ol"])
        s.tr.data.shade_smooth()
        s.macro = [s.mf, s.mp, s.tr]

    def penteado(s, cx, cy, ini=None, baixo=1.0):
        """Fios na frente do pente: bagunçados. Atrás: alinhados, com 7 risquinhos abertos."""
        X, Y = s.mx + s.mw, s.my
        w = np.clip((cy + .16 - Y) / .34, 0, 1)
        w = w * w * (3 - 2 * w)
        if ini is not None:
            w = w * suave_(np.clip((Y - ini + 1.0) / 1.0, 0, 1))
        X = X * (1 - w * .9) + (s.mx + s.mw * .12) * w * .9
        i = np.clip(np.round((s.mx - cx - (DX[0] - MEIO.x)) / .256), 0, 6)
        xi = cx + DX[0] - MEIO.x + .256 * i
        d = s.mx - xi
        dentro = np.abs(d) < .128
        lado = np.where(d >= 0, 1.0, -1.0)
        novo = xi + lado * (.062 + np.abs(d) * (.128 - .062) / .128)
        X = np.where(dentro, X * (1 - w) + novo * w, X)
        Z = s.mz * (1 - .55 * w) * baixo
        E.poe_fios(s.mf, np.stack([X, Y, sup(X, Y) + Z], -1))

    def trilhos(s, cx, y0, y1, gordo=1.0, atraso=None):
        V = np.empty((7, s.ny, s.na, 3))
        a = np.linspace(0, math.pi, s.na)
        for q in range(7):
            ya = y0 + .28 * math.sin(q * 2.4)
            yb = max(y1, ya + .001)
            y = np.linspace(ya, yb, s.ny)
            L = np.clip((y - ya) / .10, 0, 1) ** .5 * np.clip((yb - y) / .02 + .3, 0, 1)
            w = (.040 + .006 * np.sin(y * 9 + q * 1.7) + .004 * np.sin(y * 23 + q)) * gordo * L
            w = w + .024 * gordo * np.exp(-((y - yb + .02) / .07) ** 2) * clamp((y1 - ya) / .1)
            x = cx + DX[q] - MEIO.x + .006 * np.sin(y * 3.1 + q)
            V[q, :, :, 0] = x[:, None] + w[:, None] * np.cos(a)
            V[q, :, :, 1] = y[:, None]
            V[q, :, :, 2] = sup(x, y)[:, None] - .004 + w[:, None] * .75 * np.sin(a)
        s.tr.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
        s.tr.data.update()

    # ------------------------------------------------ apoio
    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        s.ol.o.hide_render = s.pi.o.hide_render = True
        s.p.tampa(0)
        s.p.gira(0)
        bpy.context.scene.cycles.transparent_max_bounces = 40
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, *l):
        for o in l:
            o.hide_render = False

    def sobe_luz(s, z):
        for o, p in s.luzes:
            o.location = p + V3((0, 0, z))

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, foco=None, f=2.4):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist if foco is None else (s.cam.location - V3(foco)).length
        s.cam.data.dof.aperture_fstop = f

    def ancora(s, alvo, q, esc, ponto=MEIO):
        """Põe o pente de modo que 'ponto' (local) caia em 'alvo'."""
        s.p.poe(V3(alvo) - q @ (V3(ponto) * esc), q, esc)

    # ------------------------------------------------ A e E: cabeça
    TB = 1.22                                    # pente bate no frasco
    ESCP = .60

    def frasco(s, t):
        """Despeja (t=0 é o quadro 0); leva a pancada em TB."""
        boca, q0 = V3((-.12, -.36, 5.52)), Quaternion((0, 1, 0), math.radians(116)) @ Quaternion((0, 0, 1), .4)
        gl = .05 * math.sin(t * 15) * (t > 0)
        q = Quaternion((0, 1, 0), gl) @ q0
        loc = boca + V3((0, 0, .03 * math.sin(t * 7.5)))
        if t < 0:                                # entra (fim do vídeo)
            u = suave(1 + (t + .36) / .5)
            loc = loc + V3((-2.6, 0, .9)) * (1 - u)
            q = Quaternion((0, 1, 0), -1.0 * (1 - u)) @ q
        d = t - s.TB
        if d > 0:
            loc = loc + V3((-7.5 * d, -.8 * d, 7.0 * d - 9 * d * d))
            q = Quaternion((.25, -1, .1), 13 * d) @ q
        s.fr.r.location, s.fr.r.rotation_quaternion = loc, q
        s.liga(*s.fr.pecas)
        return boca

    def derrama(s, t):
        """Óleo caindo na coroa e escorrendo por cima do cabelo."""
        topo = CAB + COROA / np.linalg.norm(COROA / EIXOS) * 1.10
        boca = np.array((-.10, -.36, 5.50))
        C, R = [], []
        ini, fim = -.34, s.TB + .02
        for k in range(70):                      # fio
            u = k / 69
            atr = .26 * math.sqrt(u)
            if ini + atr < t < fim + atr:
                p = boca * (1 - u) + topo * u
                p = p + np.array((.05 * math.sin(math.pi * u) + .014 * math.sin(t * 21 + u * 8), .0, .10 * u * (1 - u) * 2))
                C.append(p)
                R.append(.090 - .026 * u)
        enc = clamp((t - ini - .22) / .8)
        for k in range(44):                      # poça na coroa
            a = k * 2.4
            r = .36 * math.sqrt(k / 44) * (.35 + .65 * enc)
            d = nrm(COROA + np.array((r * math.cos(a), r * math.sin(a) - .05, 0)))
            C.append(CAB + d / np.linalg.norm(d / EIXOS) + nrm(d / EIXOS) * .15)
            R.append(.150 * enc)
        nk = s.cf.shape[1]
        for j, (gi, v) in enumerate(s.rios):
            comp = min(3.7, v * 3.0 * clamp((t + .22) / 2.4) ** .9)
            for q in np.arange(.10, comp, .038):
                u = q / 4.0 * (nk - 1)
                i0 = int(u)
                if i0 >= nk - 2:
                    break
                p = s.cam_rio[j][i0] * (1 - u + i0) + s.cam_rio[j][i0 + 1] * (u - i0)
                C.append(p)
                R.append(.056 + .046 * clamp(1 - (comp - q) / .14) + .012 * math.sin(q * 17 + j))
        s.ol.poe(C, R)

    def parada(s, t):
        return V3((1.52, -1.75, 5.72 + .05 * math.sin(t * 4.2))), orienta((.10, 0, -1), (-1, -.18, 0)), s.ESCP

    def camA(s, t, tr=0.0):
        k = suave(t / 2.3) if t > 0 else 0
        s.mira(-10 + 15 * k, 7 + 3 * k, 13.4 - 1.5 * k, (.22 + .03 * k, 0, 4.72 - .20 * k + tr), 62, 0, (.2, -1.5, 4.6), 3.2)

    def tomadaA(s, t):
        """Óleo despejado na cabeça toda; o pente dá uma pancada no frasco."""
        s.sobe_luz(2.5)
        s.liga(*s.cabeca, *s.p.pecas)
        E.poe_fios(s.fios, s.Q)
        s.frasco(t)
        s.derrama(t)
        loc, q, e = s.parada(t)
        d = t - s.TB
        if d < 0:
            r = suave((t - .72) / .30)                               # recua
            b = clamp((t - 1.04) / (s.TB - 1.04)) ** 2               # bate
            x = .34 * r * (1 - b) - 1.02 * b
            a = -.30 * r * (1 - b) + .42 * b
        else:
            v = 1 - B.mola(d * .9, 4.2, 1.0)
            x = -.55 - .47 * v
            a = .10 + .32 * v
        q = Quaternion((0, 1, 0), -a) @ q
        s.p.poe(loc + V3((x, .10 * (x < 0), .10 * abs(x))), q, e)
        s.p.enche(.90, .10 * math.exp(-max(0, d) * 3) * math.sin(d * 16) if d > 0 else 0)
        s.camA(t, .06 * math.exp(-max(0, d) * 9) * math.sin(d * 80) if d > 0 else 0)

    def tomadaE(s, t):
        """O pente desliza pela cabeça, o cabelo assenta; frasco volta e emenda no quadro 0."""
        s.sobe_luz(2.5)
        s.liga(*s.cabeca, *s.p.pecas)
        dur = TOTAL / FPS - dict(CORTES)["E"]
        tp = 1.05                                                    # fim da penteada
        th = -.62 + 1.42 * suave((t + .12) / (tp + .12))
        onda = th if t < tp else th + 6.5 * (t - tp)
        w = np.clip((onda + .05 - s.teta) / .45, 0, 1)
        w = w * w * (3 - 2 * w)
        am = np.minimum(np.arange(s.Q.shape[1]) / 39, 1)[None] ** .8 * (1 - w)
        ond = am * (1 + .35 * np.sin(np.arange(s.Q.shape[1])[None] * .16 + s.arf[:, None]))
        E.poe_fios(s.fios, s.Q + ond[..., None] * s.arr[:, None])

        def toque(th):
            d = np.array((0, -math.sin(th), math.cos(th)))
            p = CAB + d / np.linalg.norm(d / EIXOS)
            return V3(p), V3(nrm(d / EIXOS))
        esc = .50
        p, n = toque(th)
        q = orienta(V3((1, -.80, .16)), -n + V3((0, .25, -1.1 * max(0, math.sin(th)))))
        s.ancora(p + n * .10 + V3((-.06, 0, 0)), q, esc)
        lb, qb = s.p.r.location.copy(), s.p.r.rotation_quaternion.copy()
        if t > tp:
            u = suave((t - tp) / .75)
            l1, q1, e1 = s.parada(t - dur)
            s.p.poe(lb.lerp(l1, u) + V3((-.75, -.5, .25)) * math.sin(math.pi * u), qb.slerp(q1, u), esc + (e1 - esc) * u)
        s.p.enche(.72 + .18 * suave((t - tp) / .9))
        # risquinhos dourados onde passou
        C, R = [], []
        for i in range(7):
            for a in np.arange(-.45, min(th, 1.15), .030):
                idade = t - tp
                k = clamp(1 - max(0, idade - .15 - .15 * a) / .55)
                if k <= 0:
                    continue
                pp, nn = toque(a)
                x = (DX[i] - MEIO.x) * esc * .80 - .06
                pp = np.array(pp) + np.array((x, 0, 0))
                r = (pp - CAB) / EIXOS
                pp = CAB + r / np.linalg.norm(r) * EIXOS
                C.append(pp + np.array(nn) * .135)
                R.append(.046 * k)
        if t - dur > -.90:
            s.frasco(t - dur)
            if t - dur > -.36:
                s.derrama(t - dur)
            else:
                s.ol.poe(C, R)
        else:
            s.ol.poe(C, R)
        k = suave(t / dur)
        s.mira(-26 + 16 * k, 24 - 17 * k, 10.8 + 2.6 * k, (.70 - .48 * k * k, 0, 4.72), 62, 0, (.2, -1.0 - .5 * k, 4.6), 3.2)

    # ------------------------------------------------ B: trilhos
    def tomadaB(s, t):
        """De perto: o pente abre sete caminhos e deixa sete fios de óleo na raiz."""
        s.sobe_luz(1.9)
        s.liga(*s.macro, *s.p.pecas)
        y = -1.55 + 3.1 * suave((t + .35) / 2.9)
        s.penteado(0, y)
        s.trilhos(0, -3.0, y - .02)
        q = orienta((1, -.0, .05), (0, .16, -1))
        s.ancora((0, y, float(sup(0, y)) + .012), q, 1)
        s.p.gira(-(y + 3) / RB)
        s.p.enche(.95 - .05 * t, .03 * math.sin(t * 7), t)
        k = suave(t / 2.4)
        s.mira(-38 + 26 * k, 33 - 5 * k, 8.3 + .3 * k, (.12, y * .62 - .25, ZB + .42), 62, -3 + 5 * k, (0, y - .1, ZB + .3), 2.8)

    # ------------------------------------------------ C: enche
    def tomadaC(s, t):
        """O conta-gotas enche a câmara; o nível sobe dente por dente e a tampinha fecha."""
        s.sobe_luz(2.2)
        s.liga(*s.p.pecas)
        tf = 1.42                                                    # tampa fecha
        am = .03 * math.exp(-max(0, t - tf) * 7) * math.sin((t - tf) * 45) if t > tf else 0
        q = Quaternion((0, 1, 0), am) @ orienta((-.30, 0, -1), (-1, 0, .30))
        e = 1.0
        s.p.poe(V3((-.02, 0, 5.62)), q, e)
        s.p.tampa(118 * (1 - clamp((t - tf + .13) / .13) ** 2))
        u = clamp((t + .10) / 1.35)
        niv = .10 + .84 * (u + .02 * math.sin(u * 40))
        s.p.enche(clamp(niv, 0, .95), .05 * math.sin(t * 17) * math.exp(-max(0, t - 1.2) * 4), t)
        boca = q @ V3((.03, 0, -.35)) * e + s.p.r.location
        # conta-gotas
        sai_ = suave((t - 1.18) / .35)
        b0 = boca + V3((.10, 0, .52)) + V3((1.6, 0, 1.3)) * sai_
        s.liga(*s.cg.pecas)
        s.cg.r.location, s.cg.r.rotation_quaternion = b0, Quaternion((0, 1, 0), math.radians(38))
        s.cg.r.scale = (.92,) * 3
        s.cg.aperta(suave(t / .9) * (1 - sai_), 1 - .85 * u)
        C, R = [], []
        fundo = boca + V3((0, 0, -.25))
        for k in range(48):
            v = k / 47
            atr = .16 * math.sqrt(v)
            if t < 1.08 + atr:
                C.append(b0.lerp(fundo, v) + V3((-.05 * math.sin(math.pi * v * .5) + .008 * math.sin(t * 25 + v * 9), 0, 0)))
                R.append(.052 + .016 * math.sin(v * 9 - t * 30) + .02 * (1 - v))
        s.pi.poe(C, R)
        k = suave(t / 2.0)
        s.mira(-16 + 30 * k, 12 - 6 * k, 9.0 - .5 * k, (-.62, 0, 4.72), 62, 0, (0, -.1, 4.7), 2.8)

    # ------------------------------------------------ D: bolinha
    def tomadaD(s, t):
        """Bem de perto: encosta, a bolinha gira e o óleo sai."""
        s.sobe_luz(1.9)
        s.liga(*s.macro, *s.p.pecas)
        ti = .42
        d = max(0, t - ti)
        alt = .34 * (1 - clamp((t - .12) / (ti - .12)) ** 2)
        y0 = -.55
        y = y0 + 1.75 * suave((d + .15) / 2.5) - 1.75 * suave(.06) + .12 * d
        s.penteado(0, y if t > ti else y0 - .05, y0 - .08, .62)
        s.trilhos(0, y0 - .05, y - .015 if t > ti else y0 - .049, 1.12 * clamp(d / .2) + .001)
        q = orienta((1, 0, .0), (0, .10, -1))
        s.ancora((0, y, float(sup(0, y)) + .010 + alt), q, 1)
        s.p.gira(-(y - y0) / RB - 5 * min(t, ti))
        s.p.enche(.88, 0, t)
        x0 = DX[1] - MEIO.x
        k = suave(t / 2.5)
        s.mira(-46 + 24 * k, 15 + 9 * k, 3.1 + .7 * k, (x0 + .17, y - .22, ZB + .22), 62, 3 - 5 * k, (x0 + .1, y - .05, ZB + .1), 5.0)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
