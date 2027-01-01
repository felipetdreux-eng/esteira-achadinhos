"""Tapete felpudo por conta: casca fina + fios pintados pelo desenho (arte.npz), que dobra, ondula, molha e amassa por parâmetro.
Serve pra qualquer tapete ou pano com estampa: troque só a arte e o contorno (MX, MY, RC)."""
import math
from pathlib import Path

import bpy
import numpy as np

A = np.load(Path(__file__).resolve().parent / "arte.npz")
COR, ALT = (A["cor"] / 255.0) ** 2.2, A["alt"] / 255.0
MX, MY, RC = 1.5, .9, .86               # meia largura, meia altura, raio do canto
NY, NX, ESP = 91, 181, .030
Y = MY * np.sin(np.linspace(-1, 1, NY) * math.pi / 2)
U = np.sin(np.linspace(-1, 1, NX) * math.pi / 2) * .35 + np.linspace(-1, 1, NX) * .65
SF = np.linspace(-MY, MY, 361)


def meia(y):
    q = np.clip(np.abs(y) - (MY - RC), 0, RC)
    return MX - RC + np.sqrt(np.maximum(RC * RC - q * q, 0))


def borda(x, y):
    """Distância até a beira."""
    qx, qy = np.maximum(np.abs(x) - (MX - RC), 0), np.maximum(np.abs(y) - (MY - RC), 0)
    return RC - np.hypot(qx, qy)


def le(M, x, y):
    """Lê a arte no ponto (x, y) do tapete."""
    h, w = M.shape[:2]
    i = np.clip(((MY - y) / (2 * MY) * h).astype(int), 0, h - 1)
    j = np.clip(((x + MX) / (2 * MX) * w).astype(int), 0, w - 1)
    return M[i, j]


XR, YR = U[None] * meia(Y)[:, None], np.repeat(Y[:, None], NX, 1)
GROSSO = np.sqrt(np.clip(1 - (1 - np.clip(borda(XR, YR) / .05, 0, 1)) ** 2, 0, 1))


class Tapete:
    def __init__(s, m, costas, n=300000):
        V = np.concatenate([XR.ravel()[:, None], YR.ravel()[:, None], 0 * XR.ravel()[:, None]], 1)
        a = np.arange(NY * NX).reshape(NY, NX)
        f = np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], -1).reshape(-1, 4)
        k = NY * NX
        b0 = np.concatenate([a[0, :-1], a[1:, -1], a[-1, 1:][::-1], a[:-1, 0][::-1]])
        b1 = np.concatenate([a[0, 1:], a[1:, -1] * 0, a[-1, :-1][::-1], a[:-1, 0][::-1] * 0])
        anel = np.concatenate([a[0], a[1:, -1], a[-1, :-1][::-1], a[1:-1, 0][::-1]])
        lado = np.stack([anel, anel + k, np.roll(anel, -1) + k, np.roll(anel, -1)], -1)
        F = np.concatenate([f, f[:, ::-1] + k, lado])
        me = bpy.data.meshes.new("agua_tapete")
        me.from_pydata(np.concatenate([V, V]).tolist(), [], F.tolist())
        me.materials.append(m)
        me.materials.append(costas)
        ix = np.zeros(len(F), int)
        ix[len(f):2 * len(f)] = 1
        me.polygons.foreach_set("material_index", ix)
        me.shade_smooth()
        s.at = me.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
        uv = me.uv_layers.new(name="uv")
        vi = np.empty(len(me.loops), int)
        me.loops.foreach_get("vertex_index", vi)
        P2 = np.concatenate([V[:, :2], V[:, :2]])
        uv.data.foreach_set("uv", P2[vi].astype(np.float32).ravel())
        s.o = bpy.data.objects.new("agua_tapete", me)
        bpy.context.collection.objects.link(s.o)
        # fios
        g = np.random.default_rng(4)
        x, y = g.uniform(-MX, MX, int(n * 1.25)), g.uniform(-MY, MY, int(n * 1.25))
        ok = borda(x, y) > .006
        x, y = x[ok][:n], y[ok][:n]
        n = len(x)
        s.x, s.y = x, y
        s.fi = (np.arcsin(np.clip(y / MY, -1, 1)) / (math.pi / 2) + 1) / 2 * (NY - 1)
        uu = np.clip(x / np.maximum(meia(y), 1e-6), -1, 1)
        s.fj = np.interp(uu, U, np.arange(NX))
        s.fi, s.fj = np.clip(s.fi, 0, NY - 1.001), np.clip(s.fj, 0, NX - 1.001)
        s.h = le(ALT, x + g.normal(0, .002, n), y + g.normal(0, .002, n))
        s.cor = le(COR, x + g.normal(0, .0015, n), y + g.normal(0, .0015, n)) * g.uniform(.74, 1.12, n)[:, None]
        s.c = (.018 + .014 * s.h) * g.uniform(.78, 1.10, n)
        s.t = g.normal(0, .36, (n, 3))
        s.t2 = g.normal(0, .50, (n, 3))
        c = bpy.data.hair_curves.new("agua_felpa")
        c.add_curves([4] * n)
        c.materials.append(m)
        s.f = bpy.data.objects.new("agua_felpa", c)
        bpy.context.collection.objects.link(s.f)
        r = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")
        r.data.foreach_set("value", np.repeat(np.array([[1, .95, .8, .35]]) * .0052, n, 0).astype(np.float32).ravel())
        s.cf = c.attributes.new("cor", "FLOAT_COLOR", "CURVE")
        s.pecas = [s.o, s.f]
        s.base = le(COR, XR, YR)
        s.rel = le(ALT, XR, YR)

    def centro(s, c, th):
        """Linha do meio: c = ponto de y=0 no mundo (x, y, z); th(y) = inclinação em graus."""
        a = np.radians(th(SF)) + 0 * SF
        d = SF[1] - SF[0]
        cy, cz = np.cumsum(np.cos(a)) * d, np.cumsum(np.sin(a)) * d
        i = len(SF) // 2
        cy, cz = cy - cy[i], cz - cz[i]
        return lambda y: (c[1] + np.interp(y, SF, cy), c[2] + np.interp(y, SF, cz), np.interp(y, SF, a))

    def poe(s, c=(0, 0, 0), th=lambda y: 0 * y, onda=None, molha=None, aperta=None, torce=None, chao=True):
        """onda(x, y) = deslocamento na normal; molha(x, y) 0..1; aperta(x, y) 0..1 (fio deitado); torce(x, y) = desliza em x."""
        cy, cz, a = s.centro(c, th)(Y)
        o = onda(XR, YR) if onda else 0 * XR
        X = c[0] + XR + (torce(XR, YR) if torce else 0)
        M = np.stack([X, cy[:, None] - np.sin(a)[:, None] * o, cz[:, None] + np.cos(a)[:, None] * o], -1)
        if chao:
            M[..., 2] = np.maximum(M[..., 2], ESP + .002)
        n = np.cross(np.gradient(M, axis=1), np.gradient(M, axis=0))
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
        ap = aperta(XR, YR) if aperta else 0 * XR
        T = M + n * ((ESP + .085 * s.rel) * GROSSO * (1 - .35 * ap))[..., None]
        B = M - n * (ESP * GROSSO)[..., None]
        if chao:
            B[..., 2] = np.maximum(B[..., 2], .001)
        me = s.o.data
        me.vertices.foreach_set("co", np.concatenate([T, B]).astype(np.float32).ravel())
        me.update()
        mo = molha(XR, YR) if molha else 0 * XR
        C = np.ones((2, NY, NX, 4))
        C[:, ..., :3] = s.base * (.80 - .30 * mo)[..., None]
        s.at.data.foreach_set("color", C.astype(np.float32).ravel())
        # fios: interpola a grade
        i, j = s.fi.astype(int), s.fj.astype(int)
        u, v = (s.fi - i)[:, None], (s.fj - j)[:, None]
        mix = lambda G: (G[i, j] * (1 - v) + G[i, j + 1] * v) * (1 - u) + (G[i + 1, j] * (1 - v) + G[i + 1, j + 1] * v) * u
        p, nn = mix(T), mix(n)
        L = s.c[:, None]
        apf = aperta(s.x, s.y)[:, None] if aperta else 0
        mof = molha(s.x, s.y)[:, None] if molha else 0 * L
        L = L * (1 - .25 * mof)
        d = nn * (1 - .80 * apf) + s.t * (1 - .5 * mof)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
        q = np.stack([p - nn * .006, p + d * L * .45, p + d * L * .80 + s.t2 * L * .18, p + d * L * .95 + s.t2 * L * .48], 1)
        s.f.data.position_data.foreach_set("vector", q.astype(np.float32).ravel())
        cc = np.ones((len(L), 4))
        cc[:, :3] = s.cor * (1 - .36 * mof)
        s.cf.data.foreach_set("color", cc.astype(np.float32).ravel())
        s.f.data.update_tag()

    def topo(s, x, y):
        """Altura aproximada da ponta dos fios com o tapete no chão."""
        return 2 * ESP + .085 * le(ALT, np.asarray(x, float), np.asarray(y, float)) + .02
