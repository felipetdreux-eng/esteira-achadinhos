"""Clipe ajusta-cintura (grampo de arame com duas bolinhas) numa calça jeans. Reusa ../alho/cena.py."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

_e = importlib.util.spec_from_file_location("alho3d", Path(__file__).resolve().parents[1] / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K = H.B, H.K
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio

FPS = 30
TOTAL = 420
CORTES = [("A", 0.0), ("B", 2.2), ("C", 4.6), ("D", 6.8), ("E", 8.4), ("F", 9.9)]

ZB, HB = 4.0, .46          # base e altura do cós
AX, BY = 2.0, 1.12         # meia largura e meio fundo da cintura folgada
T = .07                    # grossura do jeans
FUNDA = .76                # profundidade da dobra
N = 560                    # pontos por volta
QUEDA = .42                # quanto a calça larga escorrega


def mola(d, a=9, w=26):
    return math.exp(-a * d) * math.cos(w * d) if d > 0 else 1.0


# ------------------------------------------------------------ calça
def jeans(nome, escuro, claro):
    m = mat(nome, claro, .9, Sheen_Weight=.25)
    nt = m.node_tree
    co, mp, wv, no, no2, soma, rp, bu = (nt.nodes.new(x) for x in (
        "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeTexNoise",
        "ShaderNodeMath", "ShaderNodeValToRGB", "ShaderNodeBump"))
    mp.inputs["Rotation"].default_value = (0, math.radians(38), math.radians(20))
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 9.0, 1.6
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 26, 3
    no2.inputs["Scale"].default_value = 1.7
    soma.operation = "MULTIPLY_ADD"
    soma.inputs[1].default_value = .55
    nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs[0], wv.inputs["Vector"])
    nt.links.new(co.outputs["Object"], no.inputs["Vector"])
    nt.links.new(co.outputs["Object"], no2.inputs["Vector"])
    nt.links.new(wv.outputs[0], soma.inputs[0])
    nt.links.new(no.outputs[0], soma.inputs[2])
    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MULTIPLY_ADD"
    mx.inputs[1].default_value = 1.1
    nt.links.new(no2.outputs[0], mx.inputs[0])
    nt.links.new(soma.outputs[0], mx.inputs[2])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = .9, 1.9
    nt.links.new(mx.outputs[0], mr.inputs["Value"])
    nt.links.new(mr.outputs[0], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].color, e[1].color = (*escuro, 1), (*claro, 1)
    p = nt.nodes["Principled BSDF"]
    nt.links.new(rp.outputs[0], p.inputs["Base Color"])
    nt.links.new(soma.outputs[0], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .35, .012
    nt.links.new(bu.outputs[0], p.inputs["Normal"])
    return m


def volta(a, b, d):
    """Contorno da cintura (anti-horário) com a dobra pra dentro no meio das costas. Devolve pontos e normais pra fora."""
    g, rc = min(.04, d / 4 + .004), min(.09, d / 3 + .004)
    if d < .02:
        t = np.linspace(0, math.tau, 1400)
        P = np.c_[a * np.cos(t), b * np.sin(t)]
    else:
        x0 = g + rc
        t0 = math.acos(x0 / a)
        t = np.linspace(0, t0, 260)
        p1 = np.c_[a * np.cos(t), b * np.sin(t)]
        y = p1[-1, 1]
        u = np.linspace(math.pi / 2, math.pi, 30)
        c1 = np.c_[g + rc + rc * np.cos(u), y - rc + rc * np.sin(u)]
        fim = y - max(d, rc + .002)
        l1 = np.c_[np.full(80, g), np.linspace(y - rc, fim, 80)]
        u = np.linspace(0, -math.pi, 40)
        s = np.c_[g * np.cos(u), fim + g * np.sin(u)]
        l2 = l1[::-1] * [-1, 1]
        c2 = c1[::-1] * [-1, 1]
        t = np.linspace(math.pi - t0, math.tau, 780)
        p2 = np.c_[a * np.cos(t), b * np.sin(t)]
        P = np.vstack([p1, c1[1:], l1[1:], s[1:], l2[1:], c2[1:], p2[1:]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    u = np.linspace(0, s[-1], N, endpoint=False)
    Q = np.c_[np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])]
    tg = np.roll(Q, -1, 0) - np.roll(Q, 1, 0)
    tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-9
    return Q, np.c_[tg[:, 1], -tg[:, 0]]


def aperto(q):
    """Quanto a cintura encolhe quando a sobra vai pra dobra."""
    per = math.pi * (3 * (AX + BY) - math.sqrt((3 * AX + BY) * (AX + 3 * BY)))
    return 1 - 2 * FUNDA * q / per


class Calca:
    def __init__(s, M):
        me = bpy.data.meshes.new("agua_calca")
        for k in ("fora", "dentro", "linha", "latao", "fundo_c", "couro"):
            me.materials.append(M[k])
        s.o = bpy.data.objects.new("agua_calca", me)
        bpy.context.collection.objects.link(s.o)
        s.chave = None

    def anel(s, z, q):
        """z relativo à base do cós."""
        cai = 1 - suave(-z / 1.0) if z < 0 else 1.0
        k = 1 - (1 - aperto(q)) * (cai * .75 + .25)
        h = 1 + .045 * math.sin(math.pi / 2 * clamp(-z / 1.0)) 
        d = FUNDA * q * cai
        P, Nn = volta(AX * k * h, BY * k * h, d)
        w = suave((-z - .6) / .65)
        if w > 0:  # embaixo o quadril encosta por dentro nas pernas, sem degrau
            kp = 1 - (1 - aperto(q)) * .25
            cx, rx, ry = .99 * kp, 1.05 * kp, 1.0 * kp
            x = np.clip(P[:, 0], -(cx + rx - .012), cx + rx - .012)
            u = np.clip((np.abs(x) - cx) / rx, 0, 1)
            alvo = ry * np.sqrt(1 - u * u) * .975
            meio = np.clip(1 - np.abs(x) / cx, 0, 1)
            alvo = alvo * (1 - .2 * meio)
            y = np.sign(P[:, 1]) * np.minimum(np.abs(P[:, 1]), alvo)
            P = np.c_[P[:, 0] * (1 - w) + x * w, P[:, 1] * (1 - w) + y * w]
        return P, Nn

    def forma(s, q):
        if s.chave is not None and abs(q - s.chave) < 1e-4:
            return
        s.chave = q
        V, F, Mi = [], [], []

        def grade(linhas, m, fecha=True, inv=False):
            base, n, L = len(V), len(linhas[0]), len(linhas)
            for l in linhas:
                V.extend(map(tuple, l))
            for i in range(L - 1):
                for j in range(n if fecha else n - 1):
                    a, b = base + i * n + j, base + i * n + (j + 1) % n
                    f = (a, b, b + n, a + n)
                    F.append(f[::-1] if inv else f)
                    Mi.append(m)

        def lin(P, z):
            return np.c_[P, np.full(len(P), ZB + z)]
        zs = [HB, HB * .66, HB * .33, 0, -.12, -.25, -.4, -.55, -.7, -.85, -1.0, -1.15, -1.3, -1.45]
        A = {z: s.anel(z, q) for z in zs}
        fora = [lin(A[z][0] + A[z][1] * T / 2, z) for z in zs[::-1]]
        dentro = [lin(A[z][0] - A[z][1] * T / 2, z) for z in zs[::-1]]
        grade(fora, 0)
        grade(dentro, 1, inv=True)
        P, Nn = A[HB]
        grade([fora[-1], lin(P + Nn * T * .25, HB + .028), lin(P - Nn * T * .25, HB + .028), dentro[-1]], 0)
        fundo = lin((A[-1.45][0] - A[-1.45][1] * T) * [1, 1], -1.42)
        c = len(V)
        V.extend(map(tuple, fundo))
        V.append((0, 0, ZB - 1.55))
        for j in range(N):
            F.append((c + j, c + (j + 1) % N, c + N))
            Mi.append(4)
        # ressalto do cós e pespontos
        for z, P_, N_ in ((0, *A[0]),):
            grade([lin(P_ + N_ * (T / 2 + .001), z - .03), lin(P_ + N_ * (T / 2 + .022), z), lin(P_ + N_ * (T / 2 + .001), z + .02)], 0)

        def ponto(z, lado, alt):
            P_, N_ = s.anel(z, q)
            Q = P_ + N_ * lado * (T / 2 + .008)
            for i in range(0, N - 4, 7):
                grade([lin(Q[i:i + 5], z - alt), lin(Q[i:i + 5], z + alt)], 2, fecha=False, inv=lado < 0)
        for z in (HB - .06, .07):
            ponto(z, 1, .012)
            ponto(z, -1, .012)
        # passantes
        for ang in (-132, -48, 32, 148):
            d = np.array((math.cos(math.radians(ang)) / 1, math.sin(math.radians(ang))))
            P_, N_ = A[HB]
            i = int(np.argmax((P_ / (np.linalg.norm(P_, axis=1)[:, None] + 1e-9)) @ d))
            larg = 7
            idx = [(i + k) % N for k in range(-larg, larg + 1)]
            cols = []
            for z, e in ((-.07, .0), (-.04, .07), (HB * .5, .085), (HB + .0, .07), (HB + .035, .0)):
                p_, n_ = A[0] if z < HB * .4 else A[HB]
                cols.append(lin(p_[idx] + n_[idx] * (T / 2 + .004 + e), z))
            grade(cols, 0, fecha=False)
            for k in (2, -3):
                j = idx[k]
                grade([lin(A[HB][0][[j, (j + 1) % N]] + A[HB][1][[j, (j + 1) % N]] * (T / 2 + .094), z) for z in (.02, HB - .04)], 2, fecha=False)
        # frente: botão, braguilha e bolsos (presos na superfície)
        fundos = {}

        def frente(x, z, e=.008):
            zk = round(z, 2)
            if zk not in fundos:
                P_, _ = s.anel(zk, q)
                m = P_[:, 1] < 0
                o = np.argsort(P_[m, 0])
                fundos[zk] = (P_[m, 0][o], P_[m, 1][o])
            xs, ys = fundos[zk]
            return (x, float(np.interp(x, xs, ys)) - T / 2 - e, ZB + z)

        def costura(pts, alt=.013):
            pts = np.array(pts, float)
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
            u = 0.0
            while u < d[-1] - .06:
                seg = [(np.interp(v, d, pts[:, 0]), np.interp(v, d, pts[:, 1])) for v in (u, u + .045, u + .09)]
                dx, dz = seg[2][0] - seg[0][0], seg[2][1] - seg[0][1]
                nx, nz = -dz / (math.hypot(dx, dz) + 1e-9) * alt, dx / (math.hypot(dx, dz) + 1e-9) * alt
                grade([[frente(x - nx, z - nz) for x, z in seg], [frente(x + nx, z + nz) for x, z in seg]], 2, fecha=False, inv=False)
                u += .14
        for l in (-1, 1):
            curva = [(l * (.62 + 1.25 * t ** 1.7), -.04 - .72 * math.sin(t * math.pi / 2) + .12 * t ** 3) for t in np.linspace(0, 1, 30)]
            costura(curva)
            costura([(x, z - .07) for x, z in curva])
        costura([(.04, -.05), (.04, -1.3)])
        costura([(.30 - .26 * t ** 3, -.05 - 1.0 * t) for t in np.linspace(0, 1, 30)])
        c = Vector(frente(.0, HB * .5, .045))
        for r0, r1, y0, y1, m in ((0, .13, -.035, -.035, 3), (.13, .165, -.035, -.012, 3), (.165, .165, -.012, .045, 3),
                                  (0, .06, -.05, -.05, 4)):
            grade([[(c.x + r * math.cos(a), c.y + y, c.z + r * math.sin(a)) for a in np.linspace(0, math.tau, 32, endpoint=False)]
                   for r, y in ((r0 + 1e-4, y0), (r1, y1))], m)
        # pernas
        for l in (-1, 1):
            k = 1 - (1 - aperto(q)) * .25
            aneis, cost = [], []
            for i in range(32):
                u = i / 31
                z = -1.2 - 5.75 * u
                entra = .9 + .1 * suave(u / .1)
                rx = (1.05 - .36 * u) * k * entra
                ry = (1.0 - .32 * u) * k * entra
                cx = l * (.99 + .30 * u)
                a = np.linspace(0, math.tau, 64, endpoint=False)
                ruga = 1 + .012 * math.sin(u * 37 + l) + .010 * math.sin(u * 61) * np.cos(a * 3 + u * 9)
                aneis.append(np.c_[cx + rx * ruga * np.cos(a), ry * ruga * np.sin(a), np.full(64, ZB + z)])
                th = math.radians(-90 + l * 68)
                cost.append([(cx + (rx + .02) * math.cos(th + e), (ry + .02) * math.sin(th + e), ZB + z) for e in (-.011, .011)])
            grade(aneis[::-1], 0)
            grade(cost[::-1], 2, fecha=False)
        me = s.o.data
        me.clear_geometry()
        me.from_pydata(V, [], F)
        me.polygons.foreach_set("material_index", np.array(Mi, dtype=np.int32))
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(50))
        me.update()


# ------------------------------------------------------------ o clipe
def catmull(pts, n=10):
    p = [pts[0]] + pts + [pts[-1]]
    r = []
    for i in range(1, len(p) - 2):
        a, b, c, d = (Vector(q) for q in p[i - 1:i + 3])
        for k in range(n):
            t = k / n
            r.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3))
    r.append(Vector(pts[-1]))
    return [tuple(v) for v in r]


def clipe(m, usado=False):
    """Base do laço em z=0, bolinhas em z=1.1, deitado no plano XZ."""
    r = vazio("clipe")
    colo, boca, bola = (.145, .165, .30) if usado else (.054, .14, .225)
    lado = [(boca * .0, 0, .0), (boca * .62, 0, .025), (boca, 0, .13), (boca * .9, 0, .30), ((boca + colo) / 2, 0, .50),
            (colo, 0, .68), (colo, 0, .76), (colo + (bola - colo) * .35, 0, .87), (bola, 0, 1.07)]
    pts = [(-x, y, z) for x, y, z in lado[:0:-1]] + lado
    K.tubo("arame", catmull(pts), .036 if usado else .027, m, r)
    for l in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=.095 if usado else .088, location=(l * bola, 0, 1.085))
        o = bpy.context.object
        o.data.shade_smooth()
        o.data.materials.append(m)
        o.parent = r
    return r


def materiais():
    M = {}
    M["fora"] = jeans("fora", (.010, .030, .075), (.060, .125, .235))
    M["dentro"] = jeans("dentro", (.060, .100, .170), (.170, .240, .340))
    M["fundo_c"] = mat("fundo_c", (.020, .045, .095), .95)
    M["linha"] = mat("linha", (.62, .30, .045), .6)
    M["latao"] = mat("latao", (.45, .25, .09), .28, Metallic=1.0)
    M["couro"] = mat("couro", (.20, .08, .02), .6)
    M["ouro"] = mat("ouro", (.80, .47, .14), .17, Metallic=1.0)
    M["prata"] = mat("prata", (.50, .53, .58), .17, Metallic=1.0)
    M["grafite"] = mat("grafite", (.10, .092, .09), .20, Metallic=1.0)
    for n, c, f in (("guia", (1, .95, .85), 1.4), ("seta", (1, .62, .01), .9)):
        M[n] = mat(n, c, .4, Emission_Strength=f)
        M[n].node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*c, 1)
    return M


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.185, .010, .052, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .90, .92, 1), .48
    bpy.data.objects["fundo"].location.z = -3.2
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .55, .62), 260
    l["contra"].color, l["lado"].color = (1, .86, .90), (.92, .96, 1)
    l["chave"].energy, l["frente"].energy = 600, 320


def seta(M):
    """Seta chata apontando pra +x, ponta em x=0."""
    c = [(0, 0), (-.30, .24), (-.30, .09), (-.74, .09), (-.74, -.09), (-.30, -.09), (-.30, -.24)]
    V = [(x, -.04, z) for x, z in c] + [(x, .04, z) for x, z in c]
    F = [tuple(range(7)), tuple(range(13, 6, -1))] + [(i, i + 7, (i + 1) % 7 + 7, (i + 1) % 7) for i in range(7)]
    return obj("seta", V, F, M["seta"], 0)


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.calca = Calca(M)
        s.herois = [clipe(M[c]) for c in ("ouro", "prata", "grafite")]
        s.usado = clipe(M["ouro"], True)
        cores = ("ouro", "prata", "grafite")
        s.kit = [clipe(M[cores[i // 4]]) for i in range(12)]
        s.guia = []
        k = aperto(1) - .012
        for i in range(56):
            pts = [(AX * k * math.cos(a) * .985, BY * k * math.sin(a) * .975, 0) for a in
                   (math.tau * (i + j / 10) / 56 for j in range(0, 6))]
            K.tubo("guia", pts, .017, M["guia"], None)
            o = [o for o in bpy.data.objects if o.name.startswith("guia")][-1]
            o.visible_shadow = False
            s.guia.append(o)
        s.setas = [seta(M) for _ in range(2)]
        s.tudo = [o for r in [*s.herois, s.usado, *s.kit] for o in r.children_recursive] + s.guia + s.setas + [s.calca.o]

    def liga(s, *raizes):
        for r in raizes:
            for o in [r, *r.children_recursive]:
                o.hide_render = False

    def poe(s, r, loc, esc=1.0, giro=0.0, tomba=0.0, pino=None, sq=1.0):
        """pino: ponto local (altura) que fica em loc."""
        q = Quaternion((0, 0, 1), giro) @ Quaternion((0, 1, 0), tomba)
        e = Vector((esc / math.sqrt(sq), esc / math.sqrt(sq), esc * sq))
        r.rotation_quaternion, r.scale = q, e
        r.location = Vector(loc) - q @ Vector((0, 0, (pino or 0) * e.z))
        s.liga(r)

    def mira(s, az, el, dist, alvo, rolo=0, perto=.6, f=1.4, lente=62):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def guias(s, z, some_costas=False, esc=1.0, t=0.0):
        for i, o in enumerate(s.guia):
            a = math.tau * (i + .25) / 56
            o.hide_render = some_costas and math.sin(a) > .9 and abs(math.cos(a)) < .2
            o.location = (0, 0, z)
            o.scale = (esc, esc, 1)

    def veste(s, q, dz=0.0, sq=1.0):
        s.calca.forma(q)
        o = s.calca.o
        o.hide_render = False
        o.location = (0, 0, dz + ZB * (1 - sq))
        o.scale = (1 / math.sqrt(sq), 1 / math.sqrt(sq), sq)

    def clipe_no_lugar(s, dz=0.0, alto=0.0, sq=1.0):
        k = aperto(1)
        y = BY * k - FUNDA * .88
        s.poe(s.usado, (0, y, ZB + HB + .36 + alto + dz), 1.15, tomba=math.pi, pino=0, sq=sq)

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def tomadaA(s, t):
        """Calça folgada escorrega duas vezes; o clipe espera em cima."""
        dz, sq = 0.0, 1.0
        for t0, h in ((.38, .26), (1.22, QUEDA - .26)):
            d = t - t0
            if d > 0:
                dz -= h * min(1, (d / .16) ** 2)
            if d > .16:
                sq *= 1 - .035 * math.exp(-(d - .16) * 9) * math.cos((d - .16) * 30)
        s.veste(0, dz, sq)
        s.guias(ZB + HB + .02)
        s.poe(s.herois[1], (0, 0, 6.40 + .07 * math.sin(t * 3.1)), 2.0, .55 * math.sin(t * 1.7 - .5), .16 + .05 * math.sin(t * 2.3), pino=.55)
        k = suave(t / 2.3)
        tr = sum(.035 * math.exp(-(t - a) * 11) * math.sin((t - a) * 80) for a in (.54, 1.38) if t > a)
        s.mira(-12 + 20 * k, 25 + 4 * k, 16.6 - 1.4 * k, (0, 0, 5.45 + tr), 0, 1.0, 1.1)

    def tomadaB(s, t):
        """Os três acabamentos caem e quicam."""
        for i, (c, x) in enumerate(zip(s.herois, (-1.36, 0, 1.36))):
            t0 = .08 + .22 * i
            d = t - t0
            q = clamp(1 + d / .30)
            z = 1.75 + 3.6 * (1 - q * q) if d < 0 else 1.75 + max(0, 1.9 * d - 8 * d * d)
            sq = 1 - .14 * math.exp(-d * 10) * math.cos(d * 32) if d > 0 else 1.05
            giro = .42 * math.sin((t - t0) * 2.2) + (2.6 * min(0, d))
            tomba = (x * .10) * (1 - .6 * suave((t - 1.2) / .8)) + (.5 * min(0, d))
            if d > -.29:
                s.poe(c, (x, 0 if i == 1 else .25, z), 2.35, giro, tomba, sq=sq)
        k = suave(t / 2.4)
        tr = sum(.04 * math.exp(-(t - a) * 12) * math.sin((t - a) * 85) for a in (.08, .30, .52) if t > a)
        s.mira(-9 + 18 * k, 9 - 3 * k, 16.8 - 1.4 * k, (0, 0, 3.05 + tr), 0, .2, 1.6)

    def tomadaC(s, t):
        """A sobra vira dobra por dentro e a cintura fecha na medida."""
        q = suave((t - .45) / 1.15)
        s.veste(q, 0)
        s.guias(ZB + HB + .02, q > .05)
        y = BY * aperto(q) - .30
        for l, o in zip((-1, 1), s.setas):
            if t < 1.85:
                o.hide_render = False
                vai = suave((t - .45) / 1.15)
                o.location = (l * (.62 - .46 * vai + .05 * math.sin(t * 11) * (1 - vai)), y, ZB + HB + .36)
                o.rotation_euler = (0, 0, 0 if l < 0 else math.pi)
                e = sai((t - .1) / .3) * (1 - suave((t - 1.62) / .2))
                o.scale = (e, e, e)
        k = suave(t / 2.2)
        s.mira(-30 + 26 * k, 40 - 3 * k, 12.4 - 2.0 * k, (0, .45, 4.18), 0, .1, 1.3)

    def tomadaD(s, t):
        """O clipe desce por cima da dobra e trava."""
        ti = .72
        if t < ti - .2:
            alto = 1.55 - .18 * suave(t / (ti - .2)) + .03 * math.sin(t * 9)
        elif t < ti:
            alto = 1.37 * (1 - ((t - ti + .2) / .2) ** 2)
        else:
            alto = -.07 * math.exp(-(t - ti) * 9) * math.sin((t - ti) * 34)
        d = t - ti
        s.veste(1, -.035 * math.exp(-d * 9) * math.sin(d * 30) if d > 0 else 0)
        s.clipe_no_lugar(0, alto)
        k = suave(t / 1.6)
        tr = .035 * math.exp(-d * 11) * math.sin(d * 85) if d > 0 else 0
        s.mira(-34 + 58 * k, 36 - 3 * k, 9.3 - 1.2 * k, (0, .45, 4.62 - .32 * suave((t - .4) / .5) + tr), 0, .05, 1.1)

    def tomadaE(s, t):
        """Puxa pra cima: agora fica no lugar."""
        ti = .34
        if t < ti:
            dz = -QUEDA * (1 - suave((t - .08) / (ti - .08)))
            sq = 1
        else:
            d = t - ti
            dz = .11 * math.exp(-d * 8) * math.sin(d * 24)
            sq = 1
        s.veste(1, dz)
        s.clipe_no_lugar(dz)
        s.guias(ZB + HB + .02, True)
        k = suave(t / 1.5)
        s.mira(20 - 34 * k, 31 - 3 * k, 14.6 - 1.0 * k, (0, 0, 4.25), 0, .4, 1.3)

    def tomadaF(s, t):
        """O kit voa pro lugar e gira em onda."""
        rnd = random.Random(5)
        for i, c in enumerate(s.kit):
            col, lin = i % 4, i // 4
            x, z = (col - 1.5) * 1.12, 5.35 - 1.85 * lin
            t0 = .10 + .085 * i
            d = t - t0
            de = Vector((0, 0, -5.5 - rnd.uniform(0, .6)))
            u = sai((t - t0 + .34) / .40, 3)
            if t < t0 - .34:
                continue
            p = Vector((x, 0, z)) + de * (1 - u)
            sq = 1 - .16 * math.exp(-(d - .06) * 10) * math.cos((d - .06) * 30) if d > .06 else 1
            giro = (1 - u) * 3.0 + .34 * math.sin(t * 2.6 - col * .7 - lin * .5)
            onda = t - (2.15 + .09 * (col + lin))
            giro += math.tau * suave(onda / .65)
            p.z += .09 * math.sin(t * 3.4 - col * .8 - lin) * clamp(d)
            s.poe(c, p, 1.48, giro, 0, pino=.55, sq=sq)
        k = t / 4.1
        s.mira(-8 + 16 * suave(k), 5, 17.6 - 1.6 * k, (0, 0, 3.55), 0, .1, 2.0)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
