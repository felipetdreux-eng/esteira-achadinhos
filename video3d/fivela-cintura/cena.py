"""Clipe que ajusta a cintura da calça em 3D. Reusa ../alho/cena.py (que traz manga, cereja e potes)."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("alho3d", Path(__file__).resolve().parents[1] / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K = H.B, H.K
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio

FPS = 30
TOTAL = 414
CORTES = [("A", 0.0), ("B", 2.1), ("C", 4.5), ("D", 6.7), ("E", 8.3), ("F", 9.9)]
# calça (m = volta do tecido a partir do botão, v = descida a partir do cós)
M_, COS, GANCHO, PERNA = 6.6, .50, 1.55, 2.15
ALT = GANCHO + PERNA
SP, FUNDO, ESP = 1.40, .70, .05       # onde nasce a prega, quanto ela engole de cada lado, espessura do jeans
MX = M_ + 2.0                          # largura da textura
passo = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


# ---------------------------------------------------------------- jeans
def pinta():
    """Textura do jeans: cor e relevo (sarja, lavagem, costuras, bolsos)."""
    R = 330
    nx, ny = int(MX * R), int((ALT + .1) * R)
    U, V = np.meshgrid((np.arange(nx) + .5) / R, (np.arange(ny) + .5) / R)
    rng = np.random.default_rng(3)

    def nuvem(px, py):
        g = rng.random((int(ny / py) + 3, int(nx / px) + 3))
        y, x = np.arange(ny) / py, np.arange(nx) / px
        i, j = y.astype(int), x.astype(int)
        fy, fx = passo(y - i)[:, None], passo(x - j)[None]
        i, j = i[:, None], j[None]
        return (g[i, j] * (1 - fx) + g[i, j + 1] * fx) * (1 - fy) + (g[i + 1, j] * (1 - fx) + g[i + 1, j + 1] * fx) * fy
    fino, risco, grande = nuvem(2, 2), nuvem(3, 60), nuvem(130, 170) * .6 + nuvem(50, 70) * .4
    sarja = .5 + .5 * np.sin(math.tau * (U * 34 + V * 34) + 1.2 * fino)
    lav = .30 * grande + .16 * risco + .10 * fino
    for c in (-1, 1):                                   # coxa mais clara na frente e atrás
        for base in (0, M_ / 2):
            q = (U - base - c * .85 + M_ / 2) % M_ - M_ / 2
            lav += .26 * np.exp(-(q / .48) ** 2 - ((V - 1.95) / .75) ** 2) * (U < M_)
    w = np.clip(.10 + lav + .28 * (sarja - .5), 0, 1)[..., None]
    cor = np.array((.014, .040, .105)) * (1 - w) + np.array((.20, .32, .47)) * w
    alt = .45 * sarja + .15 * fino

    def dist(pts):
        """Distância e comprimento andado até uma linha quebrada."""
        d, s, ac = np.full(U.shape, 9.0, np.float32), np.zeros(U.shape, np.float32), 0
        for (a, b), (c, e) in zip(pts, pts[1:]):
            L = math.hypot(c - a, e - b)
            x0, x1 = (max(0, int((f(a, c) + g) * R)) for f, g in ((min, -.09), (max, .09)))
            y0, y1 = (max(0, int((f(b, e) + g) * R)) for f, g in ((min, -.09), (max, .09)))
            q = np.s_[y0:y1, x0:x1]
            u = np.clip(((U[q] - a) * (c - a) + (V[q] - b) * (e - b)) / L ** 2, 0, 1)
            k = np.hypot(U[q] - a - u * (c - a), V[q] - b - u * (e - b))
            m = k < d[q]
            d[q][m], s[q][m] = k[m], (ac + u * L)[m]
            ac += L
        return d, s

    def voltas(pts):
        return [[(x + k, y) for x, y in pts] for k in (0, M_)]

    def vinco(pts, f=.6, lg=.012):
        nonlocal cor, alt
        for p in voltas(pts):
            d, _ = dist(p)
            k = np.exp(-(d / lg) ** 2)
            cor = cor * (1 - f * k[..., None])
            alt = alt - 1.6 * k + .5 * np.exp(-((d - .04) / .02) ** 2)

    def linha(pts, cls=(.60, .27, .045)):
        nonlocal cor, alt
        for p in voltas(pts):
            d, s = dist(p)
            ponto = np.abs((s / .085) % 1 - .5)
            k = np.clip((.0125 - np.maximum(d, (ponto - .27) * .085)) / .004, 0, 1)
            sulco = np.exp(-(d / .024) ** 2)[..., None] * .35
            cor = cor * (1 - sulco)
            cor = cor * (1 - k[..., None]) + np.array(cls) * k[..., None]
            alt = alt * (1 - k) + 2.2 * k - .5 * sulco[..., 0]
    e = -.05
    linha([(e, .055), (M_, .055)])
    linha([(e, COS - .045), (M_, COS - .045)])
    vinco([(e, COS + .008), (M_, COS + .008)], .75, .016)
    for m in (M_ / 4, -M_ / 4, M_ / 2):                 # costuras laterais e de trás
        vinco([(m, COS), (m, ALT if m != M_ / 2 else GANCHO)])
        linha([(m + .045, COS + .04), (m + .045, ALT if m == M_ / 2 else 1.25)])
    vinco([(0, 0), (0, GANCHO + .05)], .7)              # vista do zíper
    for g in (0, .055):
        linha([(-.27 - g, COS + .03)] + [(-(.27 + g) * math.cos(a), 1.12 + (.24 + g) * math.sin(a)) for a in np.linspace(0, math.pi / 2, 12)])
    for l in (-1, 1):
        arco = [(l * (.74 + .91 * math.sin(a)), 1.08 - .58 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 18)]
        vinco(arco, .7, .014)
        for g in (.04, .09):
            linha([(l * (.74 - g + (.91 + g) * math.sin(a)), 1.08 + g - (.58 + g * .2) * math.cos(a)) for a in np.linspace(0, math.pi / 2, 18)])
        c = M_ / 2 + l * .78                              # bolso de trás
        for g in (0, .05):
            linha([(c - .42 + g, 1.0 + g), (c - .39 + g, 1.46 - g * .6), (c, 1.60 - g), (c + .39 - g, 1.46 - g * .6), (c + .42 - g, 1.0 + g), (c - .42 + g, 1.0 + g)])
        vinco([(c - .44, .98), (c - .41, 1.48), (c, 1.62), (c + .41, 1.48), (c + .44, .98), (c - .44, .98)], .5)
        linha([(M_ / 2, .88), (M_ / 2 + l * M_ / 4, .70)])
    linha([(e, ALT - .16), (MX - .5, ALT - .16)])
    for g in (-.042, .042):                              # tira do passante
        linha([(M_ + 1.75 + g, 0), (M_ + 1.75 + g, 1.0)])
    ims = []
    for n, a in (("cor", cor), ("relevo", np.repeat((alt[..., None] + 2) / 5, 3, 2))):
        im = bpy.data.images.new(n, nx, ny, float_buffer=True)
        im.colorspace_settings.name = "Non-Color"
        px = np.ones((ny, nx, 4), np.float32)
        px[..., :3] = np.clip(a[::-1], 0, 1)
        im.pixels.foreach_set(px.ravel())
        im.update()
        im.pack()
        ims.append(im)
    return ims


def jeans(nome, ims, avesso):
    m = mat(nome, (.1, .2, .4), .86, Sheen_Weight=.12, Specular_IOR_Level=.25)
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    tx = [nt.nodes.new("ShaderNodeTexImage") for _ in ims]
    for t, i in zip(tx, ims):
        t.image, t.extension, t.interpolation = i, "EXTEND", "Cubic"
    bu = nt.nodes.new("ShaderNodeBump")
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .55, .035
    nt.links.new(tx[1].outputs[0], bu.inputs["Height"])
    nt.links.new(bu.outputs[0], p.inputs["Normal"])
    if avesso:
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.inputs[0].default_value = .62
        mx.inputs[7].default_value = (.40, .47, .54, 1)
        nt.links.new(tx[0].outputs[0], mx.inputs[6])
        nt.links.new(mx.outputs[2], p.inputs["Base Color"])
    else:
        nt.links.new(tx[0].outputs[0], p.inputs["Base Color"])
    return m


def poe_uv(me, uv):
    l = me.uv_layers.new(name="uv")
    idx = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", idx)
    q = np.asarray(uv)[idx] / (MX, ALT + .1)
    q[:, 1] = 1 - q[:, 1]
    l.data.foreach_set("uv", q.astype(np.float32).ravel())


def elipse(per, asp, n=720):
    """Contorno (n pontos por comprimento igual) partindo da frente e indo pra -x."""
    a = np.linspace(0, math.tau, 2881)
    x, y = -np.sin(a), -asp * np.cos(a)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    k, t = per / s[-1], np.linspace(0, s[-1], n + 1)
    return np.interp(t, s, x) * k, np.interp(t, s, y) * k


def contorno(per, asp, sp, d, h, sig, ms, gira=0.0):
    """Volta do tecido com uma prega pra dentro (fundura d, meia abertura h), sem esticar o pano."""
    P = per - 2 * d
    ex, ey = elipse(P, asp)
    pos = lambda q: np.stack([np.interp((q + gira * d) % P, np.linspace(0, P, len(ex)), c) for c in (ex, ey)], -1)
    N = 1800
    mm = np.arange(N) * per / N
    s = mm - sp
    q0 = sp - d
    p = pos(np.where(s < 0, mm, mm - 2 * d))
    if d > 1e-4:
        tg = pos(q0 + .02) - pos(q0 - .02)
        tg /= np.hypot(*tg)
        dn = np.array((tg[1], -tg[0]))
        if dn @ pos(q0) > 0:
            dn = -dn
        a = np.abs(s)
        dentro = a < d + h
        fd = np.where(a < h, d, d - (a - h))
        q = pos(q0) + np.clip(s, -h, h)[:, None] * tg + fd[:, None] * dn
        p = np.where(dentro[:, None], q, p)
    fr = np.fft.rfftfreq(N, per / N)
    p = np.fft.irfft(np.fft.rfft(p, axis=0) * np.exp(-2 * (math.pi * fr * sig) ** 2)[:, None], N, axis=0)
    p = np.vstack([p, p[:1]])
    e = np.append(mm, per)
    return np.stack([np.interp(ms, e, p[:, i]) for i in (0, 1)], -1)


class Calca:
    def __init__(s, M):
        s.r = vazio("calca")
        a = [np.linspace(0, SP - .85, 14)[:-1], np.linspace(SP - .85, SP + .85, 130)[:-1], np.linspace(SP + .85, M_ / 2, 30)[:-1], np.linspace(M_ / 2, M_, 90)[:-1]]
        s.ms = np.concatenate(a)
        s.n, s.nb = len(s.ms), int(np.argmin(abs(s.ms - M_ / 2)))
        s.vs = np.concatenate([np.linspace(0, COS, 13), np.linspace(COS + .018, GANCHO, 28)])
        nr, n, nb, kb, npn = len(s.vs), s.n, s.nb, 22, 44
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(nr - 1) for j in range(n)]
        uv = [(m, v) for v in s.vs for m in s.ms]
        base = (nr - 1) * n
        s.pt = nr * n                                    # ponte do gancho
        uv += [(M_ + .2 + 1.2 * k / kb, GANCHO + .1) for k in range(1, kb)]
        # emenda da volta: coluna extra só na textura não dá; a emenda fica no zíper (escondida pela vista)
        pt = list(range(s.pt, s.pt + kb - 1))
        s.lacos = [[base + j for j in range(0, nb + 1)] + pt, [base + j % n for j in range(nb, n + 1)] + pt[::-1]]
        s.pern = []
        c = s.pt + kb - 1
        for l, la in enumerate(s.lacos):
            q, ant = len(la), la
            nfora = q - (kb - 1)
            for i in range(1, npn + 1):
                v = GANCHO + PERNA * i / npn
                atual = list(range(c, c + q))
                for k in range(q):
                    if k < nfora:
                        mu = s.ms[la[k] - base]
                        mu = M_ if (l == 1 and k == nfora - 1) else mu
                    else:
                        mu = M_ + .2 + 1.2 * ((k - nfora + 1) / kb)
                    uv.append((mu, v))
                F += [(ant[k], ant[(k + 1) % q], atual[(k + 1) % q], atual[k]) for k in range(q)]
                ant = atual
                c += q
        s.nv, s.kb, s.npn, s.nr = c, kb, npn, nr
        me = bpy.data.meshes.new("agua_calca")
        me.from_pydata([(0, 0, 0)] * c, [], F)
        s.o = bpy.data.objects.new("agua_calca", me)
        bpy.context.collection.objects.link(s.o)
        me.materials.append(M["jeans"])
        me.materials.append(M["avesso"])
        # a face que fecha a volta usa m = M_ (não volta a textura inteira)
        poe_uv(me, uv)
        lay = me.uv_layers[0].data
        for p in me.polygons:
            us = [lay[i].uv[0] for i in p.loop_indices]
            if max(us) - min(us) > .5:
                for i in p.loop_indices:
                    if lay[i].uv[0] < .3:
                        lay[i].uv[0] += M_ / MX
        me.shade_smooth()
        md = s.o.modifiers.new("s", "SOLIDIFY")
        md.thickness, md.offset, md.material_offset, md.material_offset_rim, md.use_even_offset = ESP, -1, 1, 0, False
        s.o.parent = s.r
        # passantes, botão e rebites colados no tecido
        s.pas = []
        for k, m in enumerate((.56, -.56, 2.42, -2.42, M_ / 2)):
            nz, nw = 16, 5
            f = [(i * nw + j, i * nw + j + 1, (i + 1) * nw + j + 1, (i + 1) * nw + j) for i in range(nz) for j in range(nw - 1)]
            ob = obj("agua_passante", [(0, 0, 0)] * ((nz + 1) * nw), f, M["jeans"], 0)
            if len(ob.data.polygons) != len(f):
                ob.data.clear_geometry()
                ob.data.from_pydata([(i, j, 0) for i in range(nz + 1) for j in range(nw)], [], f)
            poe_uv(ob.data, [(M_ + 1.75 + .16 * (j / (nw - 1) - .5), .1 + .7 * i / nz) for i in range(nz + 1) for j in range(nw)])
            ob.data.shade_smooth()
            t = ob.modifiers.new("s", "SOLIDIFY")
            t.thickness, t.offset = .035, 0
            b = ob.modifiers.new("b", "BEVEL")
            b.width, b.segments = .010, 2
            ob.parent = s.r
            s.pas.append((ob, m % M_, nz, nw))
        c_ = lambda r, z: (2 * r, 2 * r, r, z)
        s.bot = []
        for nome, m, v, e in (("botao", 0, .25, 1), ("reb", .72, .56, .27), ("reb", 1.60, 1.06, .27), ("reb", -.72, .56, .27), ("reb", -1.60, 1.06, .27)):
            ob = H.loft(nome, [c_(.115, .0), c_(.125, .018), c_(.125, .040), c_(.108, .056), c_(.092, .046), c_(.05, .046), c_(.036, .058), c_(.01, .062)], M["cobre"], s.r, liso=40)
            ob.rotation_mode = "QUATERNION"
            ob.scale = (e, e, e if e == 1 else .5)
            s.bot.append((ob, m % M_, v))
        s.pecas = [s.o, *[p[0] for p in s.pas], *[b[0] for b in s.bot]]

    def amostra(s, m, v):
        """Ponto, normal e eixos do tecido em (m, v)."""
        def pt(m, v):
            i = int(clamp(np.searchsorted(s.vs, v) - 1, 0, s.nr - 2))
            u = (v - s.vs[i]) / (s.vs[i + 1] - s.vs[i])
            e = np.append(s.ms, M_)
            r = [np.array([np.interp(m % M_, e, np.append(s.G[k, :, c], s.G[k, 0, c])) for c in range(3)]) for k in (i, i + 1)]
            return Vector(r[0] * (1 - u) + r[1] * u)
        p = pt(m, v)
        dx, dz = (pt(m - .04, v) - pt(m + .04, v)).normalized(), (pt(m, max(0, v - .04)) - pt(m, v + .04)).normalized()
        nn = dx.cross(dz).normalized()
        return p, nn, dx, dz

    def forma(s, prega=0.0, abre=.012, asp=0.0, puxa=0.0, onda=0.0, fase=0.0, sig=None, gira=.12):
        """prega 0..1; asp muda o oval do cós; puxa = frente esticada pra fora; onda = balanço do pano;
        gira = quem fica parado quando fecha (0 = frente, 1 = costas)."""
        G = np.empty((s.nr, s.n, 3))
        d0 = FUNDO * max(0, prega)
        for i, v in enumerate(s.vs):
            fd = float(1 - passo((v - .62) / .80))
            solto = float(1 - passo((v - .1) / 1.25))
            d = d0 * fd
            h = min(abre + .05 * float(passo((v - .7) / .6)), max(.02, d * .9 + .02))
            per = M_ * (.985 + .045 * float(passo((v - .3) / .8)))
            sg = (sig or .034) + .07 * float(passo((v - .66) / .6))
            p = contorno(per, (.66 + .06 * float(passo((v - .3) / .8))) * (1 + asp * solto), SP * per / M_, d, h, sg, s.ms * per / M_, gira)
            t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
            n2 = np.stack([t[:, 1], -t[:, 0]], -1)
            n2 /= np.maximum(np.hypot(n2[:, 0], n2[:, 1]), 1e-6)[:, None]
            if (n2 * p).sum() < 0:
                n2 = -n2
            m = s.ms
            fora = .028 * float(v <= COS)                # cós mais grosso
            baixo = float(passo((v - COS) / .5))
            rug = .016 * baixo * np.sin(m * 5.2 + v * 6 + 1) * np.sin(m * 2.1 - v * 4) + .010 * baixo * np.sin(m * 9.5 - v * 11) + .004 * np.sin(m * 7 + v * 5)
            rug += onda * solto * .05 * np.sin(m * 3 * math.tau / M_ - fase)
            p = p + n2 * (fora + rug)[:, None]
            G[i, :, :2] = p
            G[i, :, 1] -= puxa * solto * np.exp(-(np.minimum(m, M_ - m) / .80) ** 2)
            G[i, :, 2] = ALT - v + solto * (.05 * p[:, 1] + onda * .05 * np.sin(m * 2 * math.tau / M_ - fase * .8))
        s.G = G
        V = np.empty((s.nv, 3))
        V[:s.pt] = G.reshape(-1, 3)
        base = (s.nr - 1) * s.n
        fr, tr = V[base].copy(), V[base + s.nb].copy()
        k = np.arange(1, s.kb) / s.kb
        V[s.pt:s.pt + s.kb - 1] = tr * (1 - k)[:, None] + fr * k[:, None]
        V[s.pt:s.pt + s.kb - 1, 2] -= .30 * np.sin(math.pi * k) ** .7
        c = s.pt + s.kb - 1
        for l, la in enumerate(s.lacos):
            P0, q = V[la], len(la)
            nf = q - (s.kb - 1)
            seg = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P0[:nf, :2], axis=0).T))])
            ang = np.concatenate([np.radians(-12 + 204 * seg / seg[-1]), np.radians(192 + 156 * k)])
            sx = 1 if l == 0 else -1
            if l:
                ang = np.concatenate([np.radians(192 - 204 * seg / seg[-1]), np.radians(-12 - 156 * k)])
            for i in range(1, s.npn + 1):
                w = i / s.npn
                r = .665 - .035 * w
                e = math.sin(math.pi / 2 * min(1, w * 1.5)) ** .8
                cx = -sx * (.655 + .10 * w)
                T = np.stack([cx - sx * r * np.sin(ang), -r * np.cos(ang)], -1)
                rr = 1 + .022 * np.sin(ang * 3 + w * 7 + l) * math.sin(w * 9 + 1) + .016 * np.sin(ang * 2 - w * 17 + 2 * l)
                T = (T - (cx, 0)) * rr[:, None] + (cx, 0)
                V[c:c + q, :2] = P0[:, :2] * (1 - e) + T * e
                V[c:c + q, 2] = P0[:, 2] * (1 - w)
                c += q
        s.o.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
        s.o.data.update()
        for ob, m, nz, nw in s.pas:
            W = []
            for i in range(nz + 1):
                u = i / nz
                p, nn, dx, dz = s.amostra(m, clamp(-.005 + (COS + .10) * u, 0, 9))
                h = .022 + .055 * math.sin(math.pi * u) ** .35
                W += [p + nn * h - dx * (.16 * (j / (nw - 1) - .5)) for j in range(nw)]
            ob.data.vertices.foreach_set("co", np.array(W, np.float32).ravel())
            ob.data.update()
        for ob, m, v in s.bot:
            p, nn, dx, dz = s.amostra(m, v)
            ob.location = p + nn * .002
            ob.rotation_quaternion = Matrix((dx, dz, nn)).transposed().to_quaternion()

    def eixo_prega(s, prega=1.0):
        """Ponto da prega no cós (topo), direção pra dentro e tangente, no espaço da calça."""
        i = int(np.argmin(abs(s.ms - SP)))
        ponta = Vector(s.G[4, i])
        a, b = (Vector(s.G[4, int(np.argmin(abs(s.ms - (SP + k * FUNDO * prega * .9))))]) for k in (-1, 1))
        boca = (a + b) / 2
        dn = (ponta - boca)
        dn.z = 0
        dn.normalize()
        return boca, dn, Vector((-dn.y, dn.x, 0))


# ---------------------------------------------------------------- clipe
RF, RB = .027, .068      # arame e bolinha (clipe com comprimento 1)


class Clipe:
    """Origem no alto do laço, pernas pra -z, bolinhas embaixo; abre no eixo x."""
    NS = 14

    def __init__(s, M, cor):
        s.r = vazio("clipe")
        s.np = 90
        n = s.NS
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(s.np - 1) for j in range(n)]
        bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=RB)
        o = bpy.context.object
        s.bola = np.array([v.co[:] for v in o.data.vertices])
        fb = [tuple(p.vertices) for p in o.data.polygons]
        bpy.data.objects.remove(o)
        c = s.np * n
        for l in (0, 1):
            F += [tuple(c + l * len(s.bola) + q for q in f) for f in fb]
        me = bpy.data.meshes.new("clipe")
        me.from_pydata(np.zeros((c + 2 * len(s.bola), 3)).tolist(), [], F)
        me.materials.append(M[cor])
        me.shade_smooth()
        s.o = bpy.data.objects.new("clipe_m", me)
        bpy.context.collection.objects.link(s.o)
        s.o.parent = s.r
        s.k = None
        s.abre(0)

    def abre(s, k):
        """k = quanto cada perna se afasta no pescoço."""
        if s.k == k:
            return
        s.k = k
        n, r0 = RF + .002 + k, .066 + .15 * k
        q = [(n + .155, -1 + RB), (n, -.765), (r0, -r0)] + [(r0 * math.cos(a), -r0 + r0 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 12)[1:]]
        q = np.array(q + [(-x, z) for x, z in reversed(q[:-1])])
        L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        t = np.linspace(0, L[-1], 700)
        p = np.stack([np.interp(t, L, q[:, i]) for i in (0, 1)], -1)
        w = np.exp(-.5 * (np.arange(-30, 31) * (t[1]) / .018) ** 2)
        w /= w.sum()
        g = np.pad(p, ((30, 30), (0, 0)), mode="reflect", reflect_type="odd")
        p = np.stack([np.convolve(g[:, i], w, "valid") for i in (0, 1)], -1)
        p = np.stack([np.interp(np.linspace(0, L[-1], s.np), t, p[:, i]) for i in (0, 1)], -1)
        tg = np.gradient(p, axis=0)
        tg /= np.hypot(*tg.T)[:, None]
        a = np.arange(s.NS) * math.tau / s.NS
        V = np.empty((s.np, s.NS, 3))
        V[..., 0] = p[:, :1] - tg[:, 1:] * RF * np.cos(a)
        V[..., 2] = p[:, 1:] + tg[:, :1] * RF * np.cos(a)
        V[..., 1] = RF * np.sin(a)
        V = np.vstack([V.reshape(-1, 3)] + [s.bola + (l * (n + .155), 0, -1 + RB) for l in (1, -1)])
        s.o.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
        s.o.data.update()


def materiais():
    M = {}
    ims = pinta()
    M["jeans"], M["avesso"] = jeans("jeans", ims, False), jeans("avesso", ims, True)
    M["cobre"] = mat("cobre", (.62, .30, .13), .28, Metallic=1.0)
    M["ouro"] = mat("ouro", (1.0, .64, .27), .24, Metallic=1.0)
    M["prata"] = mat("prata", (.86, .87, .89), .18, Metallic=1.0)
    M["grafite"] = mat("grafite", (.13, .13, .145), .16, Metallic=1.0, Coat_Weight=.4, Coat_Roughness=.05)
    return M


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.175, .006, .050, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .86, .90, 1), .55
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .45, .62), 420
    l["contra"].color, l["lado"].color = (1, .90, .86), (1, .95, .93)
    l["chave"].energy = 600


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.luz = [(o, o.location.copy()) for o in bpy.data.objects if o.type == "LIGHT"]
        s.c = Calca(M)
        s.lugar = {}
        for g in (.575, .12):
            s.c.forma(1.0, gira=g)
            s.lugar[g] = s.c.eixo_prega()
        s.dn = s.lugar[.575][1]
        s.giro_dentro = math.atan2(-1, 0) - math.atan2(s.dn.y, s.dn.x)   # prega no fundo, apontando pra câmera
        cores = ("ouro", "prata", "grafite")
        s.cl = [Clipe(M, cores[i % 3]) for i in range(12)]
        # retalho de jeans da cena final
        nx, ny = 40, 50
        V, F, uv = [], [], []
        s.RW, s.RH = 3.10, 4.10
        for j in range(ny + 1):
            for i in range(nx + 1):
                x, y = (i / nx - .5) * s.RW, (j / ny - .5) * s.RH
                V.append((x, y, .09 + .012 * math.sin(x * 3 + y * 2) + .008 * math.sin(y * 5 - x)))
                uv.append((M_ * .5 + .04 + 1.48 * (i / nx), 1.70 + 1.80 * (j / ny)))
        F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
        s.ret = obj("retalho", V, F, M["jeans"], 180)
        poe_uv(s.ret.data, np.array(uv))
        s.ret.modifiers.new("s", "SOLIDIFY").thickness = .08
        M["linha"] = mat("linha", (.62, .28, .05), .6)
        z = lambda x, y: .098 + .012 * math.sin(x * 3 + y * 2) + .008 * math.sin(y * 5 - x)
        P = []
        for g in (.10, .17):
            a, b = s.RW / 2 - g, s.RH / 2 - g
            P += [(x, l * b, z(x, l * b), .085, .024, .022) for l in (-1, 1) for x in np.arange(-a, a, .125)]
            P += [(l * a, y, z(l * a, y), .024, .085, .022) for l in (-1, 1) for y in np.arange(-b, b, .125)]
        s.pesp = H.caixas("pesponto", P, M["linha"], None)
        b = s.pesp.modifiers.new("b", "BEVEL")
        b.width, b.segments = .008, 2

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in [*s.c.pecas, *[c.o for c in s.cl], s.ret, s.pesp]:
            o.hide_render = True
        s.c.r.location, s.c.r.rotation_quaternion, s.c.r.scale = (0, 0, 0), Quaternion(), (1, 1, 1)
        dz = 0 if nome in "BF" else 1.6
        for o, p in s.luz:
            o.location = p + Vector((0, 0, dz))
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=1.8):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    ESC = .84                      # tamanho do clipe usado na calça

    def no_cos(s, c, sobe, gira, fundo):
        """Clipe montado na prega; sobe = altura acima da posição final."""
        c.o.hide_render = False
        e = s.ESC
        fica = (ESP + .012 + RF * e) / e - RF
        boca, dn, tg = s.lugar[gira]
        # o pescoço abre quando chega no tecido
        abre = fica * clamp((.10 + .765 * e - sobe) / .07)
        c.abre(round(abre, 5))
        q = s.c.r.rotation_quaternion
        p = boca + dn * fundo
        p.z = ALT + .11 + sobe + .05 * boca.y
        c.r.location = Vector(s.c.r.location) + q @ p
        x, y = tg, Vector((0, 0, 1)).cross(tg)
        c.r.rotation_quaternion = q @ Matrix((x, y, Vector((0, 0, 1)))).transposed().to_quaternion()
        c.r.scale = (e,) * 3

    def tomadaA(s, t):
        """Cintura sobrando: a frente é puxada, solta e balança; o clipe vem descendo."""
        s.liga(s.c.pecas)
        ts = .95
        if t < ts:
            p, o, a = .34 + .30 * suave(t / .6), .35, 0
        else:
            d = t - ts
            b = math.exp(-d * 3.0)
            p, o, a = .64 * b * math.cos(d * 15), .35 + 1.0 * b, .16 * b * math.sin(d * 15)
        s.c.forma(0, puxa=p, onda=o, fase=t * 6, asp=a)
        s.c.r.rotation_quaternion = Quaternion((0, 0, 1), .10 * math.sin(t * 2.0))
        c = s.cl[0]
        c.o.hide_render = False
        c.abre(round(.03 + .03 * math.sin(t * 9), 5))
        c.r.scale = (1.40,) * 3
        c.r.location = (.45 - .15 * t, -.1, ALT + 1.42 - .07 * t)
        c.r.rotation_quaternion = Quaternion((0, 0, 1), -.5 + 1.5 * t) @ Quaternion((0, 1, 0), .30)
        k = suave(t / 2.1)
        s.mira(-14 + 20 * k, 25 - 5 * k, 13.2 - 1.7 * k, (0, 0, 3.45), 62, 0, .7, 2.4)

    def tomadaB(s, t):
        """Três clipes caem em pé nas bolinhas, abrem com o tranco e pulam girando."""
        e = 1.62
        for i, (x, y, ti) in enumerate(((0, -.35, .20), (-.74, .30, .50), (.74, .30, .80))):
            c = s.cl[i]
            tq, g = .36, 34.0
            d = t - ti
            if d < -tq:
                continue
            c.o.hide_render = False
            z, giro, ab = 0, 0, 0
            if d < 0:
                z = g / 2 * (tq * tq - (tq + d) ** 2)
                giro = 2.6 * d
            else:
                ab = .16 * math.exp(-d * 6) * abs(math.cos(d * 21))
                tb = .30
                if d < tb:
                    z = 1.1 * 4 * d / tb * (1 - d / tb) * .22
            # segundo pulo com volta inteira
            t2 = 1.42 + .17 * i
            d2 = (t - t2) / .46
            if 0 < d2 < 1:
                z = 3.0 * d2 * (1 - d2)
                giro = math.tau * suave(d2)
            elif d2 >= 1:
                q = (d2 - 1) * .46
                ab = .14 * math.exp(-q * 6) * abs(math.cos(q * 21))
            c.abre(round(ab, 5))
            c.r.scale = (e,) * 3
            c.r.location = (x, y, e + z)
            c.r.rotation_quaternion = Quaternion((0, 0, 1), giro + (0, .35, -.35)[i])
        k = suave(t / 2.4)
        s.mira(-16 + 26 * k, 11 - 2 * k, 9.2 - 1.1 * k, (0, 0, .92), 62, 0, .35, 1.3)

    def dentro(s, extra=0.0):
        s.c.r.rotation_quaternion = Quaternion((0, 0, 1), s.giro_dentro + extra)

    def tomadaC(s, t):
        """Vista por dentro do cós: a sobra vira uma dobra e a cintura encolhe."""
        s.liga(s.c.pecas)
        u = suave((t - .25) / 1.15)
        m = t - 1.40
        k = u if m < 0 else 1 - .05 * math.exp(-m * 7) * math.sin(m * 24)
        ab = .012 + .24 * (1 - suave((t - .75) / .75))
        s.c.forma(k, gira=.575, abre=ab, onda=.5 * (1 - u) + (.25 * math.exp(-m * 5) if m > 0 else 0), fase=t * 5, sig=.034 + 1.0 * (ab - .012))
        s.dentro(-.22 + .22 * suave(t / 2.2))
        k = suave(t / 2.2)
        s.mira(-9 + 9 * k, 42 - 4 * k, 10.6 - 1.7 * k, (0, .05 + .1 * k, ALT - .62), 62, 0, -.3, 2.6)

    def tomadaD(s, t):
        """O clipe desce e abraça a dobra."""
        s.liga(s.c.pecas)
        tc = .85
        if t < .34:
            sobe = 1.02 - .32 * suave(t / .34)
        elif t < tc:
            sobe = .70 * (1 - ((t - .34) / (tc - .34)) ** 1.8)
        else:
            sobe = 0
        d = t - tc
        tr = math.exp(-max(0, d) * 9) * math.sin(d * 34) if d > 0 else 0
        s.c.forma(1 - .03 * tr, gira=.575, onda=.10 + .5 * abs(tr), fase=t * 5)
        s.dentro(.04 * math.sin(t * 2))
        s.c.r.location = (0, 0, -.07 * tr)
        s.no_cos(s.cl[0], sobe, .575, .40)
        k = suave(t / 1.6)
        s.mira(-26 + 16 * k, 38 + 6 * k, 7.4 - 1.5 * k, (0, .12, ALT - .16 - .12 * k), 62, 0, -.1, 2.0)

    def tomadaE(s, t):
        """De frente: larga, o clipe entra e a cintura fecha na hora; a calça pula e não cai."""
        s.liga(s.c.pecas)
        ts = .30
        d = t - ts
        if d < 0:
            s.c.forma(0, puxa=.34, onda=.8, fase=t * 8)
        else:
            u = min(1.12, B.mola(d * 1.9, 5.5, 1.5))
            s.c.forma(min(u, 1.08), onda=.5 * math.exp(-d * 5), fase=t * 8, puxa=.34 * math.exp(-d * 14))
        z = 0
        q = (d - .50) / .40
        if 0 < q < 1:
            z = 1.6 * q * (1 - q)
        s.c.r.location = (0, 0, z)
        s.c.r.rotation_quaternion = Quaternion((0, 0, 1), .10 + .42 * suave((t - .2) / 1.4))
        if t > ts - .14:
            s.no_cos(s.cl[0], 1.1 * clamp(-d / .14) ** .7, .12, .20)
        k = suave(t / 1.6)
        s.mira(-8 + 10 * k, 19 - 3 * k, 11.9 - 1.7 * k, (0, 0, 2.75 + .12 * k), 62, 0, .8, 2.6)

    def tomadaF(s, t):
        """O kit cai no jeans, uma peça por vez, e faz a ola."""
        s.liga([s.ret, s.pesp])
        for i, c in enumerate(s.cl):
            col, lin = i % 3, i // 3
            ti = .16 + .085 * i
            tq = .30
            d = t - ti
            if d < -tq:
                continue
            c.o.hide_render = False
            z, gi = 0, 0
            if d < 0:
                z = 22 * (tq * tq - (tq + d) ** 2)
                gi = 3.0 * d
            else:
                z = max(0, 1.7 * d - 11 * d * d)
            for to in (1.65, 2.98):
                q = (t - to - .11 * lin - .05 * col) / .52
                if 0 < q < 1:
                    z += 2.6 * q * (1 - q)
                    gi += math.tau * suave(q)
            ab = .06 * math.exp(-max(0, d) * 6) * abs(math.cos(d * 20)) if d > 0 else 0
            c.abre(round(ab, 5))
            e = .86
            y = (1.5 - lin) * .95
            c.r.scale = (e,) * 3
            R = Quaternion((0, 1, 0), gi) @ Quaternion((1, 0, 0), -math.pi / 2)
            c.r.rotation_quaternion = R
            c.r.location = ((col - 1) * .95, y + e / 2, .105 + RB * e + z)
        k = sai(t / 3.9, 1.3)
        s.mira(-7 + 13 * k, 60 - 5 * k, 12.0 - .9 * k, (0, -.1, .15), 62, 0, .1, 2.2)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
