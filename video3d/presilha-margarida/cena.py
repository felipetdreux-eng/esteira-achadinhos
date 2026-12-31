"""Mini presilhas de margarida em 3D. Reusa ../garra-strass/cena.py (cabelo em fios, cabeça de costas) e flor.py (a peça, medida na foto).
Trança de verdade: três mechas de fios que se cruzam; `trança(solta, ...)` desmancha e aperta por altura."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

AQUI = Path(__file__).resolve().parent


def _mod(nome, p):
    e = importlib.util.spec_from_file_location(nome, p)
    m = importlib.util.module_from_spec(e)
    e.loader.exec_module(m)
    return m


GS = _mod("garracena", AQUI.parent / "garra-strass" / "cena.py")
FL = _mod("flor", AQUI / "flor.py")
GA, S, P, H, B, K = GS.Z, GS.S, GS.P, GS.H, GS.B, GS.K
clamp, suave, sai, mat, obj, vazio, nrm, sm, catmull = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, S.nrm, GS.sm, GS.catmull
CAB, EIX = S.CAB, S.EIXOS

FPS = 30
TOTAL = 330
CORTES = [("A", 0.0), ("B", 2.7), ("C", 5.1), ("F", 6.8), ("D", 7.6), ("E", 9.1)]
FUNDO = (.215, .056, .058)
NCH, ECH = 46, .30                          # presilhas da chuva e tamanho
CORES = list(FL.CORES)
NC, NT = 14, 84                             # pontos no couro e na trança
eul = lambda x, y, z: Quaternion((0, 0, 1), z) @ Quaternion((0, 1, 0), y) @ Quaternion((1, 0, 0), x)


def bandeja(m):
    """Bandeja oval branca, como na foto."""
    L = [(3.0, 2.5, 1.2, .0), (3.3, 2.8, 1.35, .02), (3.56, 3.06, 1.5, .16), (3.66, 3.16, 1.55, .34), (3.62, 3.12, 1.53, .37), (3.54, 3.04, 1.49, .36), (3.42, 2.92, 1.43, .18), (3.2, 2.7, 1.32, .08), (2.9, 2.4, 1.2, .07)]
    return H.loft("bandeja", L, m, None, liso=60)


def materiais():
    M = {k: FL.acrilico(mat, "ac_" + k, c) for k, c in FL.CORES.items()}
    M["macro"] = FL.acrilico(mat, "ac_macro", FL.CORES["azul"], .02)
    M["cabelo"] = S.mat_cabelo("cabelo", .52, .20)
    M["pele"] = mat("pele", (.70, .42, .30), .42, Subsurface_Weight=.3, Subsurface_Scale=.12)
    M["blusa"] = P.bump(mat("blusa", (.80, .76, .70), .85, Sheen_Weight=.5), 40, .35, .02)
    M["mola"] = mat("mola", (.78, .78, .80), .18, Metallic=1.0)
    M["elast"] = P.bump(mat("elast", (.80, .76, .70), .6, Sheen_Weight=.4), 60, .3, .01)
    M["prato"] = mat("prato", (.84, .81, .79), .35, Coat_Weight=.4, Coat_Roughness=.15)
    return M


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value, nt["Roughness"].default_value = (*FUNDO, 1), .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .95, .93, 1), .6
    l = bpy.data.lights
    l["halo"].color = (1, .80, .72)
    l["contra"].color, l["lado"].color = (1, .93, .88), (1, .96, .94)


# ---------------------------------------------------------------- cabelo
class Cabelo:
    """Fios da cabeça toda que se juntam num ponto; dali saem em trança ou em coque."""
    TOPO, FIM = 2.92, .62                    # altura em que a trança começa e onde fica o elástico
    PASSO = 1.02                             # altura de uma volta completa da trança

    def __init__(s, n, sem, m):
        g = np.random.default_rng(sem)
        d = nrm(g.normal(0, 1, (n * 4, 3)))
        rosto = (d[:, 1] > .42) & (d[:, 2] < .52)
        baixo = d[:, 2] < -.62 + .25 * np.abs(d[:, 0])
        d = d[~rosto & ~baixo][:n]
        s.n, s.d = len(d), d
        n = s.n
        s.v, s.v2, s.v3, s.v4 = g.random((4, n))
        s.k = g.integers(0, 3, n)                                  # mecha da trança
        lado = np.arctan2(d[:, 0], .6)                             # quem nasce na direita entra pela direita
        o = np.argsort(lado + g.normal(0, .35, n))
        s.k[o] = np.repeat((0, 1, 2), n // 3 + 1)[:n]
        s.a = g.uniform(0, math.tau, n)
        s.r = np.sqrt(s.v)
        s.mec = np.sin(np.arctan2(d[:, 0], d[:, 2]) * 21)
        s.j = np.linspace(0, 1, NT)
        # rebeldes: saem da trança num ponto e espetam pro lado
        s.reb = g.random(n) < .085
        s.r0 = g.uniform(.04, .80, n)
        gr = np.minimum((34 * g.random(n)).astype(int), 33)                                  # espetam em tufinhos
        s.r0 = np.where(s.reb, np.linspace(.03, .86, 34)[gr] + g.normal(0, .006, n), s.r0)
        sg = np.where(gr % 2 == 0, 1.0, -1.0)
        s.rd = nrm(np.stack([sg * (1 + 0 * s.v), -.75 + g.normal(0, .30, 34)[gr] + 0 * s.v, g.uniform(-.25, .75, 34)[gr]], -1) + g.normal(0, .035, (n, 3)) * (1 + 3 * (g.random((n, 1)) < .12)))
        s.rl = g.uniform(.40, .92, 34)[gr] * g.uniform(.82, 1.06, n)
        s.rf = g.uniform(0, 6.3, 34)[gr]
        r = np.repeat(g.uniform(.0052, .0088, n)[:, None], NC + NT, 1)
        r[s.reb, NC:] *= .62 * (1 - .85 * s.j ** 3)
        s.ruido = np.cumsum(g.normal(0, .0016, (n, NT, 3)), 1)
        s.fio_c = g.uniform(.90, 1.06, n)
        s.gT, s.gQ = s.couro((0, -.93, -.50)), s.couro((0, -.80, .52), .05)
        s.o = S.fios("agua_cabelo", np.concatenate([s.gT, np.repeat(s.gT[:, -1:], NT, 1)], 1), r, m)

    def couro(s, alvo, abre=.085):
        """Arco pela cabeça da raiz até o ponto de encontro."""
        G = nrm(np.array(alvo, float))
        lat = nrm(s.d - (s.d @ G)[:, None] * G)
        al = nrm(G + abre * lat * np.sqrt(.15 + .85 * s.v)[:, None])
        w = np.maximum(np.arccos(np.clip((s.d * al).sum(1), -1, 1)), 1e-3)[:, None]
        t = np.linspace(0, 1, NC)[None]
        p = (np.sin((1 - t) * w)[..., None] * s.d[:, None] + np.sin(t * w)[..., None] * al[:, None]) / np.sin(w)[..., None]
        off = .02 + (.022 + .05 * s.v2 + .016 * s.mec)[:, None] * sm(t * 3) + .05 * s.v[:, None] * t
        return CAB + p * (EIX + .01 + off[..., None])

    def eixo(s, z, osc):
        """Meio da trança em cada altura (cai pelas costas)."""
        q = np.clip((s.TOPO - z) / (s.TOPO - s.FIM), 0, 1.3)
        y = -1.13 - .13 * np.sin(np.clip(q * 2.6, 0, math.pi)) - .10 * q
        x = osc * q ** 1.6
        return x, y

    def tranca(s, gordo, osc=0.0, reb=None, t=0.0, pinca=(), fim=None):
        """gordo(q): 1 firme, 1,6 frouxa. reb(q): 0..1 quanto o tufo daquela altura espeta. pinca: [(x, z, raio, força)]."""
        j = s.j[None]
        comp = s.TOPO - s.FIM
        z = s.TOPO - j * comp * (1 + .16 * s.fio_c[:, None] - .06)
        q = (s.TOPO - z) / comp
        fi = math.tau * (s.TOPO - z) / s.PASSO + s.k[:, None] * math.tau / 3 + .4
        G_ = gordo(np.clip(q, 0, 1))
        nasce = sm(q / .10)
        preso = np.exp(-((q - 1) / .035) ** 2)                      # elástico na ponta
        rabo = np.clip((q - 1) / .14, 0, 1)
        am = nasce * (1 - .92 * sm((q - .90) / .10)) * (1 - .12 * q)
        cx = .215 * np.sin(fi) * am * (.75 + .25 * G_)
        cy = .115 * np.sin(2 * fi) * am * (.8 + .2 * G_)
        R = (.158 * (1 - .15 * q) * G_) * (.62 + .38 * nasce) * (1 - .55 * preso) * (1 - .25 * sm((q - .92) / .08)) * (1 + .3 * np.sin(math.pi * rabo) - .55 * rabo ** 2)
        a = s.a[:, None] + 1.1 * fi * 0 + 2.2 * q
        # seção: elipse, mais larga na diagonal da mecha
        ux = s.r[:, None] * np.cos(a) * R * 1.06
        uy = s.r[:, None] * np.sin(a) * R * .92
        ex, ey = s.eixo(z, osc)
        x, y = ex + cx + ux, ey + cy + uy
        zz = z + .30 * ux * np.cos(fi) * am
        p = np.stack([x, y, zz], -1) + s.ruido * (.6 + .9 * (G_ - 1))[..., None]
        for px, pz, pr, k in pinca:                                 # a presilha afunda o cabelo
            w = np.exp(-(((p[..., 0] - px) / pr) ** 2 + ((p[..., 2] - pz) / (pr * .8)) ** 2) ** 2) * k
            fr = -(p[..., 1] - ey)
            p[..., 1] += w * np.clip(fr + .02, 0, 1) * .75
            p[..., 0] -= w * (p[..., 0] - px) * .10
        if reb is not None:
            I = np.where(s.reb)[0]
            f = np.asarray(reb(s.r0[I]))[:, None]
            u = np.clip((j - s.r0[I][:, None]) / (1 - s.r0[I][:, None]), 0, 1)
            i0 = np.clip((s.r0[I] * (NT - 1)).astype(int), 0, NT - 2)
            b0 = p[I, i0][:, None]
            L = s.rl[I][:, None, None]
            uu = u[..., None]
            tre = (.05 * np.sin(t * 13 + s.rf[I]))[:, None, None]
            alvo = b0 + s.rd[I][:, None] * L * uu + np.array((0, 0, -1.0)) * L * .95 * uu ** 2 + np.array((1.0, 0, .4)) * (tre * uu ** 1.5 + .06 * np.sin(uu * 5 + s.rf[I][:, None, None]) * uu)
            fora = (j >= s.r0[I][:, None])[..., None]
            k = f[..., None] * fora
            p[I] = p[I] * (1 - k) + alvo * k
        return s.liga(s.gT, p, .10)

    def liga(s, c, p, emenda):
        """Emenda couro e trança sem quina (Hermite nos primeiros pontos)."""
        i = max(3, int(emenda * NT))
        u = (np.arange(i) / i)[None, :, None]
        a, d = c[:, -1:], (c[:, -1:] - c[:, -2:-1]) * 2.2
        b, f = p[:, i:i + 1], (p[:, i + 1:i + 2] - p[:, i:i + 1]) * i
        p[:, :i] = a * (2 * u ** 3 - 3 * u ** 2 + 1) + d * (u ** 3 - 2 * u ** 2 + u) + b * (3 * u ** 2 - 2 * u ** 3) + f * (u ** 3 - u ** 2)
        return np.concatenate([c, p], 1)

    NQ = nrm(np.array((0, -.80, .52)))
    CQ = CAB + NQ * EIX * 1.02 + NQ * .10
    EX = np.array((1.0, 0, 0))
    EZ = np.cross(NQ, EX) * -1

    def coque(s, am=1.0, gira=0.0):
        """Corda de fios enrolada em espiral: 2,6 voltas, de fora pra dentro e pra cima."""
        j = s.j[None]
        fi = math.tau * 2.55 * j ** .92 + .6 + gira
        rm = (.50 - .40 * j ** 1.15)
        h = .10 + .34 * j ** 1.1
        r = .185 * (1 - .15 * j) * s.r[:, None]
        a = s.a[:, None] + 5.0 * j
        rr_ = (rm + r * np.cos(a)) * (1 + .5 * (1 - am))
        hh = (h + r * np.sin(a) * 1.05) * am
        p = s.CQ + (rr_ * np.cos(fi))[..., None] * s.EX + (rr_ * np.sin(fi))[..., None] * s.EZ + hh[..., None] * s.NQ + s.ruido * .8
        return s.liga(s.gQ, p, .07)

    def poe(s, q):
        S.poe_fios(s.o, q)
        s.o.hide_render = False


# ---------------------------------------------------------------- filme
def gira_para(n, dentes):
    """Quaternion em que a flor (+y) olha pra n e os dentes (-z) apontam pra dentes."""
    n = Vector(n).normalized()
    z = -Vector(dentes)
    z = (z - n * z.dot(n)).normalized()
    x = n.cross(z)
    return Matrix((x, n, z)).transposed().to_quaternion()


class Filme:
    # presilhas na trança: (altura, lado, instante da mordida, cor)
    TR = [(2.70, 1, .98, "rosa"), (2.36, -1, 1.18, "amarelo"), (2.02, 1, 1.38, "azul"), (1.68, -1, 1.58, "laranja"), (1.34, 1, 1.78, "lilas"), (1.02, -1, 1.98, "vermelho"), (.76, 1, 2.16, "verde")]
    ET = .225
    # onde ficam voando antes: x, y, z
    AR = [(.88, -1.6, 2.98), (-.92, -1.6, 2.72), (.98, -1.7, 2.16), (-.98, -1.8, 1.94), (.94, -1.9, 1.52), (-.90, -1.8, 1.16), (.84, -1.9, .92)]

    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.luzes = [(o, o.location.copy(), o.rotation_euler.to_quaternion()) for o in bpy.data.objects if o.type == "LIGHT"]
        s.en = {o.name: o.data.energy for o, _, _ in s.luzes}
        s.fundo = bpy.data.objects["fundo"]
        s.cam = B.camera()
        s.cab = Cabelo(15000, 1, M["cabelo"])
        s.corpo = s.costas(M)
        s.f = [s.flor(c) for *_, c in s.TR]
        s.fm = FL.Flor(GA, vazio, M, "macro", M["mola"])
        s.f2 = [s.flor(c) for c in [q[3] for q in s.TR] + ["pink", "claro", "azul", "amarelo"]]
        s.chuva = [s.flor(CORES[(i * 5 + i // 9) % 9]) for i in range(NCH)]
        s.band = bandeja(M["prato"])
        s.elast = K.tubo("elast", [(.085 * math.cos(a), .075 * math.sin(a), .012 * math.sin(3 * a)) for a in np.linspace(0, math.tau, 40)], .040, M["elast"], None)
        s.prepara_mecha(M)
        d = AQUI / "chuva.npz"
        s.ch = np.load(d) if d.exists() else None
        s.tudo = [s.cab.o, *s.corpo, s.band, s.elast, s.mec]
        s.flores = s.f + s.f2 + s.chuva + [s.fm]

    prepara_mecha, mecha = GS.Filme.prepara_mecha, GS.Filme.mecha
    luz, mira, liga = GS.Filme.luz, GS.Filme.mira, GS.Filme.liga

    def costas(s, M):
        """Cabeça da garra-strass com ombros de verdade (gola fechada, sem fundo aparecendo)."""
        cab, pes, blu = GS.Filme.busto(s, M)
        bpy.data.objects.remove(blu)
        perf = [(.40, .40, 2.44), (.475, .47, 2.45), (.485, .48, 2.40), (.50, .49, 2.30), (.60, .52, 2.20), (.82, .57, 2.09), (1.10, .62, 1.96), (1.36, .66, 1.78), (1.53, .68, 1.50), (1.58, .69, 1.1), (1.52, .69, .4), (1.42, .68, -.4), (1.40, .68, -3.4)]
        q = catmull(np.array(perf)[:, None, :], 90)[0]
        V = [(x * math.copysign(abs(math.cos(a)) ** .86, math.cos(a)), .02 + y * math.sin(a), z) for x, y, z in q for a in np.linspace(0, math.tau, 80, endpoint=False)]
        F = [(i * 80 + j, i * 80 + (j + 1) % 80, (i + 1) * 80 + (j + 1) % 80, (i + 1) * 80 + j) for i in range(89) for j in range(80)]
        return [cab, pes, obj("blusa", V, F, M["blusa"], 180)]

    def flor(s, c):
        return FL.Flor(GA, vazio, s.M, c, s.M["mola"])

    def pose(s, f):
        bpy.context.scene.cycles.transparent_max_bounces = 24
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        for o in s.flores:
            o.some()
        s.fundo.location.z = 0 if nome in "BC" else -3.2       # chão some nas cenas com pessoa
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    # ------------------------------------------------ trança
    def voando(s, i, t, az):
        """Borboleteando na frente: abre e fecha as pétalas."""
        x, y, z = s.AR[i]
        cam_ = Quaternion((0, 0, 1), math.radians(az))
        p = Vector((0, -1.0, 0)) + cam_ @ Vector((x + .05 * math.sin(t * 3.1 + i * 2), y, z + .06 * math.sin(t * 4.3 + i * 1.7)))
        lado_ = 1 if x > 0 else -1
        q = gira_para((-.35 * lado_ + .15 * math.sin(t * 2.7 + i), -1, .30 + .15 * math.sin(t * 3.3 + 2 * i)), (-lado_ * .8, 0, -.7 + .2 * math.sin(t * 2.2 + i)))
        return p, cam_ @ q, 9 + 9 * math.sin(t * 15 + i * 1.3)

    def casa(s, i, osc):
        z, l, *_ = s.TR[i]
        ex, ey = s.cab.eixo(np.array(z), osc)
        p = Vector((float(ex) + l * .15, float(ey) - .235, z + .075))
        q = gira_para((l * .30, -1, .16), (-l * .85, .0, -.52))
        return p, q

    def camA(s, t, tr=0.0):
        k = suave(t / 2.8)
        s.mira(-14 + 30 * k, 5, 9.7 - 1.5 * k, (0, -1.0, 2.36 - .32 * k + tr), 1.4, foco=8.0 - 1.4 * k, f=4.0)

    def tomadaA(s, t):
        """A trança solta fios por todo lado; as flores mordem de cima pra baixo e ela aperta."""
        s.liga(*s.corpo)
        tq = np.array([(Cabelo.TOPO - z) / (Cabelo.TOPO - Cabelo.FIM) for z, *_ in s.TR])
        tb = np.array([b for _, _, b, _ in s.TR])

        def firme(q):                                               # 0 frouxa, 1 já presa
            tm = np.interp(q, tq, tb, left=tb[0] - .02, right=tb[-1] + .12)
            d = (t - tm + .05) / .16
            return sm(d)

        def reb(q):
            nasce = sm((t + .30 - .75 * np.abs(q - .35)) / .28)     # tufos vão pulando pra fora
            pulo = 1 + .28 * np.exp(-np.clip(t + .30 - .75 * np.abs(q - .35), 0, 9) * 6) * np.sin(t * 30 + q * 20)
            return nasce * pulo * (1 - firme(q)) + .03
        gordo = lambda q: 1 + (.34 + .20 * suave(t / .9)) * (1 - firme(q)) * (.4 + .6 * np.sin(math.pi * np.clip(q * .9 + .08, 0, 1)))
        ult = max([b for b in tb if t >= b], default=None)
        osc = .05 * math.sin(t * 5)
        if ult is not None:
            osc += .05 * math.exp(-(t - ult) * 6) * math.sin((t - ult) * 30)
        pin = []
        for i, (z, l, b, _) in enumerate(s.TR):
            if t > b - .04:
                p, _q = s.casa(i, osc)
                pin.append((p.x, z, .22, clamp((t - b + .04) / .05)))
        s.cab.poe(s.cab.tranca(gordo, osc, reb, t, pin))
        s.poe_elast(osc)
        for i, f in enumerate(s.f):
            b = s.TR[i][2]
            p0, q0, a0 = s.voando(i, t, -14 + 30 * suave(t / 2.8))
            p1, q1 = s.casa(i, osc)
            u = clamp((t - b + .42) / .42)
            if u <= 0:
                f.poe(p0, q0, s.ET * 1.04, clamp(a0, 0, 26))
            elif u < 1:
                v = u * u * (3 - 2 * u)
                p = p0.lerp(p1, v) + Vector((.16 * s.TR[i][1], -.35, .14)) * math.sin(math.pi * v)
                f.poe(p, q0.slerp(q1, suave(u * 1.2)), s.ET * 1.04, 32 * (1 - clamp((u - .84) / .16) ** 2) * min(1, .4 + u * 2))
            else:
                s.presa(f, p1, q1, s.ET, t - b)
        tr = sum(.022 * math.exp(-(t - b) * 11) * math.sin((t - b) * 85) for b in tb if t > b)
        s.camA(t, tr)

    def presa(s, f, p, q, e, d):
        am = 1 + .24 * math.exp(-d * 9) * math.cos(d * 27)
        f.poe(p, q, (e * am, e / math.sqrt(am), e * am), 9 * math.exp(-d * 11) * abs(math.sin(d * 24)))

    def poe_elast(s, osc):
        ex, ey = s.cab.eixo(np.array(Cabelo.FIM), osc)
        s.liga(s.elast)
        s.elast.location = (float(ex), float(ey), Cabelo.FIM)

    # ------------------------------------------------ chuva
    VEL = .68

    def tomadaB(s, t):
        """Chuva de flores coloridas na bandeja."""
        s.liga(s.band)
        P_, Q_ = s.ch["p"], s.ch["q"]
        x = clamp(8 + t * FPS * s.VEL, 0, len(P_) - 1.001)
        i, fr = int(x), x - int(x)
        for k, f in enumerate(s.chuva):
            p = Vector(P_[i, k].tolist()).lerp(Vector(P_[i + 1, k].tolist()), fr)
            q = Quaternion(Q_[i, k].tolist()).slerp(Quaternion(Q_[i + 1, k].tolist()), fr)
            f.poe(p, q, ECH, 0, p.z < 6)
        k = suave(t / 2.2)
        s.mira(-22 + 34 * k, 38 + 14 * k, 10.2 - 1.9 * k, (0, 0, .85 - .45 * k), 0, foco=9.4 - 1.7 * k, f=5.0)

    # ------------------------------------------------ mordida de perto
    T1, T2, T3 = .28, .76, 1.18

    def tomadaC(s, t):
        """Abriu, mordeu, ficou: puxão na mecha e a flor nem se mexe."""
        s.liga(s.mec)
        z0 = 3.0
        t1, t2, t3 = s.T1, s.T2, s.T3
        ab = min(34, 32 * B.mola((t - t1) * 1.6, 6, 1.6)) if t > t1 else 2 + 2 * math.sin(t * 20)
        alt = 1.62 - .10 * suave(t / .4) + .03 * math.sin(t * 6)
        if t > t2 - .30:
            u = clamp((t - t2 + .30) / .30)
            alt = alt * (1 - u ** 2)
            if u > .72:
                ab = 32 * (1 - ((u - .72) / .28) ** 1.6)
        d = t - t2
        osc = am = ap = 0
        if d >= 0:
            ab = 5 * math.exp(-d * 11) * abs(math.sin(d * 25))
            osc = -.16 * math.exp(-d * 5) * math.sin(d * 17)
            am = .10 * math.exp(-d * 8) * math.cos(d * 26)
            ap = 1
            e = t - t3
            if e > 0:
                osc += .36 * math.exp(-e * 3.0) * math.sin(e * 15)
        else:
            ap = clamp((t - t2 + .055) / .055)
        g = math.radians(-64 + 78 * suave(t / 1.5))
        q = s.mecha(ap, osc, g, z0)
        S.poe_fios(s.mec, q)
        a = 1 + am
        s.fm.poe((0, 0, z0 + alt + osc + .14), Quaternion((0, 0, 1), g), (1 / math.sqrt(a), 1 / math.sqrt(a), a), ab)
        k = suave(t / 2)
        tr = .05 * math.exp(-d * 9) * math.sin(d * 85) if d > 0 else 0
        s.mira(0, 14 - 4 * k, 9.6 - 1.0 * k, (0, 0, z0 + .30 - .28 * k + tr), 2.0, foco=8.4 - .9 * k, f=3.2)

    # ------------------------------------------------ trança pronta, de perto
    def tomadaF(s, t):
        s.liga(*s.corpo)
        osc = .16 * math.sin(t * 7)
        s.florida(osc, t)
        k = t / .8
        s.mira(-46 + 38 * k, 8, 4.7, (0, -1.16, 2.42 - 1.15 * suave(k)), 1.2, foco=4.45, f=5.0)

    def florida(s, osc, t):
        pin = []
        for i in range(7):
            p, q = s.casa(i, osc)
            pin.append((p.x, s.TR[i][0], .22, 1))
            s.f[i].poe(p, Quaternion((0, 1, 0), -.25 * osc * (3 - s.TR[i][0]) / 2) @ q, s.ET, 0)
        s.cab.poe(s.cab.tranca(lambda q: 1 + 0 * q, osc, lambda q: .03 + 0 * q, t, pin))
        s.poe_elast(osc)

    # ------------------------------------------------ coque
    def tomadaD(s, t):
        """Coque: as flores estouram uma a uma em volta, feito coroa."""
        s.liga(*s.corpo)
        c = s.cab
        am = 1 - .05 * sum(math.exp(-(t - .12 - .10 * i) * 10) * math.cos((t - .12 - .10 * i) * 28) for i in range(11) if t > .12 + .10 * i)
        c.poe(c.coque(am))
        n = 11
        for i, f in enumerate(s.f2):
            d = t - .12 - .10 * i
            a = math.radians(100) + math.tau * i / n
            rad = Vector((math.cos(a) * c.EX + math.sin(a) * c.EZ).tolist())
            N = Vector(c.NQ.tolist())
            nor = (rad * .72 + N * .80).normalized()
            p1 = Vector(c.CQ.tolist()) + rad * .76 + N * .13
            q1 = gira_para(nor, -rad * .8 - N * .5)
            if d < 0:
                u = clamp(1 + d / .26)
                if u <= 0:
                    continue
                p = p1 + nor * 2.6 * (1 - u * u)
                f.poe(p, Quaternion(nor, 2.5 * (1 - u)) @ q1, .235, 32 * (1 - clamp((u - .8) / .2)))
            else:
                s.presa(f, p1, q1, .235, d)
        k = suave(t / 1.8)
        s.mira(-26 + 42 * k, 24 - 4 * k, 7.6 - .7 * k, (0, -1.0, 3.84), 2.6, foco=6.4 - .7 * k, f=4.0)

    # ------------------------------------------------ fim
    def tomadaE(s, t):
        """A trança florida balança; outras flores chegam pros lugares do quadro 0."""
        T = TOTAL / FPS - dict(CORTES)["E"]
        s.liga(*s.corpo)
        osc = .30 * math.sin(t * 5.2 + .6) * (1 - .8 * suave(t / T))
        s.florida(osc, t)
        az = 26 - 40 * suave(t / T)
        for i in range(7):
            f = s.f2[i]
            u = sai(clamp((t - .15 - .09 * i) / .8), 3)
            if t < .15 + .09 * i:
                continue
            p0, q0, a0 = s.voando(i, t - T, az)
            l = 1 if s.AR[i][0] > 0 else -1
            f.poe(p0 + Quaternion((0, 0, 1), math.radians(az)) @ Vector((l * 1.6, -.4, .9)) * (1 - u), Quaternion((0, 1, 0), l * 2.4 * (1 - u)) @ q0, s.ET * 1.04, clamp(a0, 0, 26))
        r = suave(t / T)
        s.mira(26 - 40 * r, 5, 8.0 + 1.7 * r, (0, -1.0, 2.02 + .34 * r), 1.4, foco=6.4 + 1.6 * r, f=4.0)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
