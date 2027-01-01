"""Organizador de joias de parede em acrílico (formato absurdo): o nozinho do colar vira novelo gigante e engole a cama."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

_e = importlib.util.spec_from_file_location("pecas", Path(__file__).resolve().parent / "pecas.py")
A = importlib.util.module_from_spec(_e)
_e.loader.exec_module(A)
H, B, K = A.H, A.B, A.K
clamp, suave, sai, vazio = B.clamp, B.suave, B.sai, K.vazio

FPS = 30
TOTAL = 360
CORTES = [("A", 0.0), ("B", 2.2), ("C", 4.0), ("D", 6.0), ("F", 7.0), ("G", 7.8), ("E", 8.7)]
qx, qy, qz = (lambda a, v=v: Quaternion(v, a) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
TAMPO = 1.5
ZC, ZB = 5.42, 4.45                 # altura das duas réguas na porta
# tipo, queda (metade do comprimento), pingente
COLARES = [("perola", 1.50, None), ("ouro", 1.98, "E"), ("rosa", 1.22, "estrela"), ("perolinha", 1.55, None), ("ourobola", 1.18, "flor"), ("prata", 1.48, "gota"), ("ouro", 1.98, "D"), ("bronze", 1.34, None)]
ARGOLAS = ["turquesa", "turquesa", "prata", "prata", "ouro", "ouro", "grossa", "esmeralda"]
ORDEM = [3, 0, 6, 4, 1, 7, 2, 5]
R0 = 1.08
T0 = [.66 + .165 * ORDEM.index(k) for k in range(8)]
VOO = .46


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.062, .092, .060, 1)
    nt["Roughness"].default_value = .5
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .97, .90, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.85, 1, .62), 260
    l["contra"].color, l["lado"].color = (1, .92, .80), (1, .96, .92)
    l["chave"].energy, l["frente"].energy = 600, 330


def bate(d, a=.13, k=10, w=30):
    return 1 - a * math.exp(-d * k) * math.cos(d * w) if d >= 0 else 1.0


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = A.materiais()
        estudio()
        s.luz = {o.name: o.location.copy() for o in bpy.data.objects if o.type == "LIGHT"}
        bpy.data.objects["frente"].visible_glossy = False     # senão a régua vira um espelho branco
        s.cam = B.camera()
        s.og = [A.Organizador(M), A.Organizador(M)]
        s.no, s.giga = A.Novelo(M, "no", 2.1, .40), A.Novelo(M, "giga", 1.0, .84)
        s.colar = [A.Colar(M, t, 2 * q) for t, q, _ in COLARES]
        s.ping = []
        for t, q, p in COLARES:
            s.ping.append(None if p is None else A.meio_coracao(M, -1 if p == "E" else 1) if p in "ED" else A.pingente(M, p))
        s.arg = [A.argola(M, a) for a in ARGOLAS]
        s.cor = [A.coracao_cheio(M) for _ in range(4)]
        for o in s.cor:
            o.rotation_mode = "QUATERNION"
        s.porta, s.comoda = A.porta(M), A.comoda(M)
        # caixinha de joias atrás
        s.cx = [A.bisel(H.caixas("cxj", [(0, 0, .19, 2.2, .62, .38)], M["r_rosa"], None), .04, 4), A.bisel(H.caixas("cxt", [(0, 0, .41, 2.26, .68, .07)], M["ouro"], None), .02)]
        for o in s.cx:
            o.location = (0, .55, TAMPO)
        # colares que o nó puxa na cena A
        s.suga = []
        for i, (tp, comp, pts, t0, v) in enumerate((
                ("perola", 2.3, [(-3.2, -.10, .05), (-2.0, -.55, .05), (-1.2, -.30, .05), (-.55, -.45, .05)], -.75, 2.4), ("ouro", 2.4, [(3.2, -.5, .04), (2.0, -.15, .04), (1.25, -.62, .04), (.6, -.40, .04)], -.55, 2.5),
                ("rosa", 2.2, [(-3.0, -.85, .03), (-1.7, -.80, .03), (-.9, -.92, .03), (-.35, -.75, .03)], .05, 2.7), ("turquesa", 2.2, [(3.0, -.80, .03), (1.8, -.90, .03), (1.0, -.70, .03), (.45, -.72, .03)], .30, 2.7),
                ("prata", 2.0, [(-3.1, .15, .03), (-2.0, -.05, .03), (-1.3, -.15, .03), (-.6, -.25, .03)], .62, 3.0), ("bronze", 2.0, [(3.2, .05, .04), (2.1, -.35, .04), (1.3, -.20, .04), (.6, -.28, .04)], .82, 3.0))):
            s.suga.append((A.Colar(M, tp, comp), np.array(pts) + (0, 0, TAMPO), t0, v))
        # coisas no chão da cena B: (peça, x, y, giro, deitado, escala)
        N = A.NV
        s.chao = [(N.frasco(M), -.55, 1.55, .3, 0, .95), (N.batom(M), .50, .95, 1.0, 1, 1.0), (N.creme(M), -.35, .15, -.6, 1, .9), (N.compacto(M), .55, -.45, .4, 2, .9), (N.batom(M), -.75, -.75, 2.4, 1, 1.0), (N.frasco(M), .15, -1.35, 0, 0, .9)]
        s.cama, s.camap, s.trav = A.cama(M)
        s.some = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "fundo"]
        s.rola_tab()

    def liga(s, l, v=True):
        for o in l:
            o.hide_render = not v

    def pose(s, f):
        bpy.context.scene.cycles.transparent_max_bounces = 48
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        s.liga(s.some, False)
        for n, p in s.luz.items():
            bpy.data.objects[n].location = p
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.4, f=2.4):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def sobe_luz(s, dz, dy=0.0):
        for n in s.luz:
            bpy.data.objects[n].location.z += dz
            bpy.data.objects[n].location.y += dy

    # ------------------------------------------------------------ A
    def tomadaA(s, t):
        """O nozinho suga os colares e incha a cada um."""
        s.liga(s.comoda)
        s.liga(s.cx)
        cheg, r, pulo, am = [], .46, 0.0, 1.0
        for c, pts, t0, v in s.suga:
            te = t0 + 1.0 + c.comp / v                # quando a última conta entra
            cheg.append(te)
            r += .050 * B.mola(max(0, t - te) * 1.6, 6, 1.6) if t > te else 0
            am -= .16 * math.exp(-(t - te) * 9) * math.cos((t - te) * 30) if t > te else 0
        r *= 1 + .03 * math.sin(t * 17)
        u = clamp((t - 1.80) / .55)
        pulo = 2.2 * u * u + 0                         # no fim ele salta pra fora do quadro
        am *= 1 - .16 * math.sin(math.pi * clamp((t - 1.58) / .24)) + .18 * u
        c0 = Vector((0, -.45, TAMPO + r * .97 * am + pulo))
        q = qz(.9 * t + .25 * math.sin(t * 9)) @ qx(-.9 * t + .2 * math.sin(t * 11)) @ qy(.3)
        s.no.poe(c0, q, r, am)
        for c, pts, t0, v in s.suga:
            C = A.liso(np.vstack([pts, [(c0.x * .5 + pts[-1][0] * .35, -.45, TAMPO + r * .9), (0, -.45, TAMPO + r)]]))
            L = A.compr(C)
            fr = L * clamp((t - t0) / 1.0) ** 1.0 if t < t0 + 1.0 else L + (t - t0 - 1.0) * v
            X, m = c.em(C, fr)
            if m.any():
                c.linha(X, m)
        # o organizador assiste em cima da caixinha
        z = TAMPO + .445 + .20
        h = sum(.10 * math.sin(math.pi * clamp((t - te - .03) / .20)) for te in cheg if te < 2)
        s.og[0].poe((.12 * math.sin(t * 2), .62, z + h), qz(.05 * math.sin(t * 5)) @ qy(.03 * math.sin(t * 7)))
        k = suave(t / 2.2)
        s.sobe_luz(1.3)
        s.mira(-13 + 17 * k, 17 - 3 * k, 10.1 - .9 * k, (0, -.1, 2.12 + .05 * k), 62, 2 - 2 * k, .7)

    # ------------------------------------------------------------ B
    YB = (4.1, -1.9)

    def bola_b(s, t):
        """Posição, giro e raio do novelo rolando pra câmera."""
        u = clamp(t / 1.8)
        r = 1.05 + .55 * u
        y = s.YB[0] + (s.YB[1] - s.YB[0]) * (u * .75 + .25 * u * u)
        sobe = sum(.15 * math.exp(-((y - c[2]) / .30) ** 2) for c in s.chao)
        i = u * 300
        a = float(np.interp(i, np.arange(301), s.giro_b))
        return Vector((.18 * math.sin(3 * u), y, r * .98 + sobe)), qz(.25 * math.sin(2.2 * u)) @ qx(a), r

    def rola_tab(s):
        s.giro_b = np.zeros(301)
        for i in range(1, 301):
            u0, u1 = (i - 1) / 300, i / 300
            y = lambda u: s.YB[0] + (s.YB[1] - s.YB[0]) * (u * .75 + .25 * u * u)
            s.giro_b[i] = s.giro_b[i - 1] + (y(u0) - y(u1)) / (1.05 + .55 * (u0 + u1) / 2)
        s.t_chao = []
        for c in s.chao:                               # instante em que a bola passa por cima
            ts = np.linspace(0, 1.8, 400)
            ys = [s.bola_b(x)[0].y for x in ts]
            s.t_chao.append(float(np.interp(-c[2] - .12, [-v for v in ys], ts)))

    def tomadaB(s, t):
        loc, q, r = s.bola_b(t)
        s.giga.poe(loc, q, r)
        for (it, x, y, g, d, e), ta in zip(s.chao, s.t_chao):
            base = Matrix.Translation((x, y, {0: 0, 1: .13 * e, 2: .11 * e}[d])) @ (qz(g) @ (qx(-math.pi / 2) if d else Quaternion())).to_matrix().to_4x4() @ Matrix.Scale(e, 4)
            if t > ta:
                l0, q0, r0 = s.bola_b(ta)
                rel = (Matrix.Translation(l0) @ q0.to_matrix().to_4x4()).inverted() @ base
                rel.translation *= r / r0 * (1 - .10 * clamp((t - ta) / .2))
                base = Matrix.Translation(loc) @ q.to_matrix().to_4x4() @ rel
            l, qq, sc = base.decompose()
            it.r.location, it.r.rotation_quaternion, it.r.scale = l, qq, sc
            s.liga(it.pecas)
        k = suave(t / 1.8)
        tr = .035 * math.sin(t * 47) * (.3 + k)
        s.sobe_luz(.5)
        s.mira(20 - 13 * k, 13 - 4 * k, 12.6 + 1.2 * k, (0, 0, 1.75 + tr), 62, -3 + 4 * k, 1.0 + 1.4 * k, 3.2)

    # ------------------------------------------------------------ C
    TC, RC, PULA, CAI = .42, 1.34, .84, 1.42

    def tomadaC(s, t):
        """Cai na cama, mastiga e sai com ela de chapéu."""
        R, hc = s.RC, .62
        z_em = hc + R * .74                            # centro da bola quando está afundada na cama
        d = t - s.TC
        am, giro = 1.0, 0.0
        if d < 0:
            u = t / s.TC
            loc = Vector((-4.2 * (1 - u), .1, z_em + 5.2 * (1 - u) - 1.2 * (1 - u) ** 2 + .0))
            giro = -2.2 * (1 - u)
        elif t < s.PULA:
            am = 1 - .24 * math.exp(-d * 7) * math.cos(d * 26) - .14 * math.sin(math.pi * clamp((t - s.PULA + .2) / .2))
            loc = Vector((0, .1, hc + R * (.74 - (1 - am))))
        elif t < s.CAI:
            u = (t - s.PULA) / (s.CAI - s.PULA)
            loc = Vector((0, .1 - .2 * u, z_em + (R * .97 - z_em) * u + 4 * 1.25 * u * (1 - u)))
            giro = math.pi * suave(u * .96 + .02)
            am = 1 + .08 * math.sin(math.pi * u)
        else:
            e = t - s.CAI
            am = 1 - .20 * math.exp(-e * 8) * math.cos(e * 27)
            loc = Vector((0, -.1, R * .97 * am))
            giro = math.pi + .10 * math.exp(-e * 3) * math.sin(e * 13)
        q = qy(giro)
        s.giga.poe(loc, q, R, am)
        if t < s.PULA:
            k = bate(d, .10) if d > 0 else 1
            s.cama.matrix_world = Matrix.Diagonal((1, 1, k, 1)) @ qz(.35).to_matrix().to_4x4()
        else:
            s.cama.matrix_world = Matrix.Translation(loc) @ Matrix.Diagonal((1 / math.sqrt(am), 1 / math.sqrt(am), am, 1)) @ q.to_matrix().to_4x4() @ Matrix.Translation((0, 0, -z_em)) @ qz(.35).to_matrix().to_4x4()
        s.liga(s.camap)
        # travesseiros: na cama, voam no impacto e caem no chão
        for i, o in enumerate(s.trav):
            l = -1 if i == 0 else 1
            p0 = Vector((-.40 + l * .44 * math.cos(.35), .90 + l * .44 * math.sin(.35), .84))
            q0 = qz(.35) @ qx(.22)
            if d > 0:
                v = Vector((l * 1.9 - .1, -1.5 - .3 * i, 6.3 + .9 * i))
                tq = (v.z + math.sqrt(v.z ** 2 + 2 * 14 * (p0.z - .14))) / 14
                e = min(d, tq)
                p0 = p0 + v * e - Vector((0, 0, 7 * e * e))
                q0 = Quaternion((1, l * .6, .3), (math.tau if i else -math.tau) * suave(e / tq)) @ qx(-.22 * e / tq) @ q0
                if d > tq:
                    p0.z = .14 + max(0, .9 * (d - tq) - 7 * (d - tq) ** 2)
            o.location, o.rotation_quaternion = p0, q0
        s.liga(s.trav)
        k = suave(t / 2)
        tr = sum(.07 * math.exp(-(t - x) * 9) * math.sin((t - x) * 80) for x in (s.TC, s.CAI) if t > x)
        s.sobe_luz(.8)
        s.mira(-17 + 27 * k, 15 - 5 * k, 14.3 - .3 * k, (0, 0, 1.85 + tr), 62, 0, 1.0, 3.2)

    # ------------------------------------------------------------ D
    def regua(s, t):
        """As duas réguas chegam voando e estalam na porta."""
        out = []
        for i, (o, z, ta, l) in enumerate(((s.og[0], ZC, .22, -1), (s.og[1], ZB, .40, 1))):
            u = clamp((t - ta + .30) / .30)
            v = (1 - u) ** 1.6
            loc = Vector((l * 3.4 * v, -2.6 * v, z + .9 * v))
            q = qz(l * .9 * v) @ qy(l * 2.4 * v)
            d = t - ta
            if d > 0:
                q = qx(-.10 * math.exp(-d * 11) * abs(math.sin(d * 36)))
            tre = sum(.016 * math.exp(-(t - T0[k] - VOO * .6) * 12) * math.sin((t - T0[k] - VOO * .6) * 60) for k in range(8) if t > T0[k] + VOO * .6)
            loc.z += tre * i
            o.poe(loc, q)
            out.append(loc.z)
        return out

    def raio_d(s, t):
        n = sum(suave((t - T0[k] - .02) / (VOO * .8)) for k in range(8)) / 8
        n = max(n * .93, 0) + .07 * suave((t - max(T0) - .1) / .25)
        return R0 * (1 - n) ** .5 if n < .999 else 0.0

    def bola_d(s, t):
        r = s.raio_d(t)
        u = clamp(t / .58)
        x = 4.3 * (1 - u) * (1 - .25 * u)
        y = -1.55
        bat = .10 * math.exp(-(t - .58) * 7) * math.sin((t - .58) * 24) if t > .58 else 0
        gira = -4.3 / R0 * (1 - (1 - u) * (1 - .25 * u))
        # desenrola cada vez mais rápido
        v = max(0, t - .66)
        return Vector((x + bat, y, max(.02, r * .98))), qx(-(5.0 * v + 5.5 * v * v)) @ qy(gira), r

    def queda(s, k, tau, base=0.0):
        """Balanço depois de pendurar."""
        return base + .13 * (1 if k % 2 else -1) * math.exp(-2.6 * tau) * math.cos(7.5 * tau + .6)

    def tomadaF(s, t):
        s.tomadaD(t + 1.0, "F")

    def tomadaG(s, t):
        s.tomadaD(t + 1.8)

    def tomadaD(s, t, cam=None):
        s.liga(s.porta)
        zs = s.regua(t)
        loc, q, r = s.bola_d(t)
        if r > .03:
            s.giga.poe(loc, q, r)
        for k, c in enumerate(s.colar):
            tt = t - T0[k]
            if tt <= 0:
                continue
            x, zv = A.Organizador.xg(k), zs[1] + A.VALE[1]
            w = A.LG / 2 + c.r + .012
            l0, _, _ = s.bola_d(T0[k] + .15)
            topo = l0 + Vector((x * .2, -.25, .35))
            C = A.liso([tuple(l0), tuple(topo), ((x - w) * .8 + l0.x * .2, -1.5, 3.4), (x - w * 1.1, -.55, zv - .25), (x - w, A.VALE[0] - .03, zv - .02), (x - w * .5, A.VALE[0], zv + c.r), (x, A.VALE[0], zv + c.r + .01), (x + w * .5, A.VALE[0], zv + c.r),
                        (x + w, A.VALE[0], zv - .05), (x + w, A.VALE[0], zv - c.comp / 4), (x + w * .8, A.VALE[0], zv - c.comp / 2)], 400)
            i = int(np.argmin(np.abs(C - np.array((x, A.VALE[0], zv + c.r + .01))).sum(1)))
            Sp = A.compr(C[:i + 1])
            fim = Sp + c.comp / 2
            X, m = c.em(C, fim * (1 - (1 - clamp(tt / VOO)) ** 1.35))
            Hh = A.pendurado(c, x, zs[1], s.queda(k, max(0, tt - VOO)), .0)
            kk = sm((tt - .60 * VOO - .10 * np.clip((c.s - c.comp / 2) / c.comp, 0, 1)) / .26)[:, None]
            kk = np.where((c.s < c.comp / 2)[:, None], sm((tt - .72 * VOO) / (.28 * VOO)), kk)
            c.linha(X * (1 - kk) + Hh * kk, m | (kk[:, 0] > .02))
            s.poe_ping(k, (X * (1 - kk) + Hh * kk)[0], clamp(tt / .12))
        s.argolas(t, zs[0])
        s.sobe_luz(2.0)
        if cam == "F":                                  # de perto e de lado: dá pra ver o V
            k = (t - 1.0) / .8
            s.mira(40 - 9 * k, 15 - 3 * k, 6.3 - .25 * k, (.05, -.25, ZB - .12), 62, 0, .2, 2.0)
            return
        k = suave(t / 2.7)
        tr = sum(.035 * math.exp(-(t - x) * 12) * math.sin((t - x) * 80) for x in (.22, .40) if t > x)
        s.mira(-15 + 19 * k, 4 + 1 * k, 14.0 - 1.1 * k, (0, -.2, 3.25 + tr + .20 * k), 62, 0, .6, 3.2)

    def argolas(s, t, zr):
        for k, (R, p, ap) in enumerate(s.arg):
            ta = 1.02 + .13 * ((k * 3) % 8)
            tt = (t - ta) / .42
            x = A.Organizador.xg(k)
            fim = Vector((x, A.VALE[0], zr + A.VALE[1] + ap))
            l0, _, r = s.bola_d(ta)
            if tt <= 0:
                R.location, R.rotation_quaternion = l0, Quaternion()
                continue
            u = clamp(tt)
            alto = fim + Vector((0, -.45, .42))
            if u < .8:
                a = u / .8
                loc = l0.lerp(alto, a) + Vector((0, -1.1, .9)) * math.sin(math.pi * a) * .6
            else:
                a = (u - .8) / .2
                loc = alto.lerp(fim, a * a)
            e = (t - ta - .42)
            q = qy((1 - u) * 9) @ qz((1 - u) * 5) if u < 1 else qy(.55 * math.exp(-4 * e) * math.sin(14 * e + k))
            R.location, R.rotation_quaternion = loc, q
            s.liga(p)

    def poe_ping(s, k, p, esc=1.0, giro=0.0):
        if s.ping[k] is None:
            return
        R, pc = s.ping[k]
        tp = COLARES[k][2]
        v = Vector(p)
        if tp in ("E", "D"):
            l = -1 if tp == "E" else 1
            v = v - qy(giro) @ Vector((l * .145, 0, .27 * .80 + .036 - .01))
        v.y -= .02
        R.location, R.rotation_quaternion, R.scale = v, qy(giro), (max(.01, esc),) * 3
        s.liga(pc)

    # ------------------------------------------------------------ E
    CLIQUE = 1.86
    ALVO = .318

    def paquera(s, t, l):
        """Ângulo dos dois apaixonados: chamam, erram por pouco e se encontram."""
        pts = [(0, 0), (.45, -.02), (.80, .13), (1.05, -.04), (1.38, .24), (1.56, .17), (s.CLIQUE, s.ALVO), (9, s.ALVO)]
        for (a, x), (b, y) in zip(pts, pts[1:]):
            if t < b:
                return x + (y - x) * suave((t - a) / (b - a))
        return s.ALVO

    def tomadaE(s, t):
        """Cada um no seu gancho; dois se esticam até o coração fechar."""
        s.liga(s.porta)
        s.og[0].poe((0, 0, ZC)), s.og[1].poe((0, 0, ZB))
        d = t - s.CLIQUE
        for k, c in enumerate(s.colar):
            x = A.Organizador.xg(k)
            tau = t + 2.7 - T0[k] - VOO
            if COLARES[k][2] in ("E", "D"):
                l = 1 if COLARES[k][2] == "E" else -1
                a = s.paquera(t, l)
                jun = .022 * math.sin(d * 4.2) * min(1, d * 2) if d > 0 else 0
                ang = l * a + jun + s.queda(k, tau) * (1 - clamp(t / .5))
                X = A.pendurado(c, x, ZB, ang, 0, .17 * clamp(a / .12), 1 - .5 * clamp(a / .3))
                c.linha(X)
                pul = 1 + .14 * math.exp(-d * 6) * math.cos(d * 20) if d > 0 else 1
                s.poe_ping(k, X[0], pul, l * (.35 * a * (1 - clamp((t - 1.56) / .3))) + 0)
            else:
                lado = 1 if x > 0 else -1
                susto = lado * .055 * math.exp(-d * 3) * abs(math.sin(d * 9)) if d > 0 else 0
                X = A.pendurado(c, x, ZB, s.queda(k, tau) + .012 * math.sin(t * 2.3 + k) - susto)
                c.linha(X)
                s.poe_ping(k, X[0])
        s.argolas(t + 2.7, ZC)
        if d > 0:
            for i, o in enumerate(s.cor):
                e = d - .06 - .16 * i
                if e < 0:
                    continue
                u = e / 1.15
                if u > 1:
                    continue
                o.location = ((-.30, .34, -.12, .20)[i] + .07 * math.sin(e * 6 + i), -.75, 2.62 + 1.25 * u)
                o.scale = ((.8, 1.0, .65, .8)[i] * math.sin(math.pi * clamp(u * .94 + .06)) ** .5,) * 3
                o.rotation_quaternion = qy(.3 * math.sin(e * 5 + i))
                o.hide_render = False
        k = suave(t / 3.3)
        s.sobe_luz(2.0)
        s.mira(16 - 20 * k, 6 - 2 * k, 11.6 - 1.0 * k, (0, -.2, 3.98 - .16 * k), 62, 0, .4, 3.0)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
