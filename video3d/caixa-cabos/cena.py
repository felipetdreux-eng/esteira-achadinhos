"""Caixa organizadora de cabos (22 vãos) em 3D. Reusa ../alho/cena.py. O ninho vem de ninho.npz (feito por ninho.py)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

AQUI = Path(__file__).resolve().parent
_e = importlib.util.spec_from_file_location("alho3d", AQUI.parent / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B, K = H.B, H.K
clamp, suave, sai, mat, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 342
CORTES = [("A", 0.0), ("B", 2.9), ("C", 5.8), ("D", 7.3), ("E", 9.1)]
RF, LADOS = .030, 10            # raio do fio
ALT = 1.0                       # altura da caixa
CORES = dict(branco=(.80, .81, .82), coral=(.80, .085, .045), amarelo=(.86, .43, .015), lilas=(.36, .20, .78), rosa=(.86, .16, .34), ceu=(.10, .42, .85), laranja=(.88, .20, .015), ouro=(.66, .42, .17))


# ------------------------------------------------ fio
def tubo_pts(C, r=RF):
    """Vértices do tubo em volta da linha C (n,3)."""
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    a = np.array([1., 0, 0]) if abs(T[0, 0]) < .8 else np.array([0, 1., 0])
    n = a - T[0] * (a @ T[0])
    n /= np.linalg.norm(n)
    Nn = np.empty_like(C)
    for i, t in enumerate(T):
        n = n - t * (n @ t)
        n /= np.linalg.norm(n) + 1e-9
        Nn[i] = n
    Bn = np.cross(T, Nn)
    ang = np.arange(LADOS) * math.tau / LADOS
    return (C[:, None] + r * (np.cos(ang)[None, :, None] * Nn[:, None] + np.sin(ang)[None, :, None] * Bn[:, None])).reshape(-1, 3), T


def malha_fio(n, m, comp):
    L = LADOS
    F = [(i * L + j, i * L + (j + 1) % L, (i + 1) * L + (j + 1) % L, (i + 1) * L + j) for i in range(n - 1) for j in range(L)]
    me = bpy.data.meshes.new("fio")
    me.from_pydata([(0, 0, 0)] * (n * L), [], F)
    uv = me.uv_layers.new(name="uv")
    q = np.array([(((j + dj) / L), (i + di) / (n - 1) * comp) for i in range(n - 1) for j in range(L) for di, dj in ((0, 0), (0, 1), (1, 1), (1, 0))], dtype=np.float32)
    uv.data.foreach_set("uv", q.ravel())
    me.shade_smooth()
    me.materials.append(m)
    return me


def poe_vertices(me, V):
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.update()


def malhas_plugue(M, cor):
    """Ponta do cabo: sai pra +z, começa em z=0."""
    raiz = vazio("tmp")
    H.loft("alivio", [(.075, .075, .037, -.03), (.085, .080, .038, .03), (.10, .085, .040, .05)], M["f_" + cor + "_liso"], raiz, liso=50)
    H.loft("corpo", [(.10, .075, .034, .045), (.150, .095, .044, .062), (.158, .100, .046, .09), (.158, .100, .046, .25), (.148, .092, .042, .268)], M["f_" + cor + "_liso"], raiz, liso=50)
    H.loft("metal", [(.112, .046, .022, .26), (.112, .046, .022, .385), (.104, .038, .018, .392), (.092, .026, .012, .392), (.092, .026, .012, .31)], M["metal"], raiz, liso=40)
    ms = [o.data for o in raiz.children]
    for o in list(raiz.children):
        bpy.data.objects.remove(o)
    bpy.data.objects.remove(raiz)
    return ms


def reamostra(P, s0, s1, n):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    q = np.linspace(s0, s1, n)
    return np.stack([np.interp(q, s, P[:, k]) for k in range(3)], 1)


def compr(P):
    return float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())


def bezier(a, b, c, d, n=40):
    t = np.linspace(0, 1, n)[:, None]
    a, b, c, d = (np.asarray(x, float) for x in (a, b, c, d))
    return a * (1 - t) ** 3 + 3 * b * t * (1 - t) ** 2 + 3 * c * t * t * (1 - t) + d * t ** 3


def rolinho(sem, grande=False, voltas=None):
    """Linha do cabo enrolado em pé num vão (centro do vão = 0,0). Começa na ponta de cima e entra enrolando."""
    rnd = random.Random(sem)
    a, wx = (.225, .165) if grande else (.158, .110)
    voltas = voltas or (6 if grande else 5)
    zb, zt = .09, 1.17 + rnd.uniform(-.05, .05) + (.06 if grande else 0)
    P, n = [], 56 * voltas
    f1 = rnd.uniform(0, 6)
    for i in range(n + 1):
        u = i / 56
        ang = math.tau * u
        v = int(u)
        jt = .055 * math.sin(v * 2.3 + f1)
        z1 = zt + jt
        h = (z1 - zb) / 2 - a
        # pista: dois lados retos e dois arcos; ang 0 = lado -y descendo
        per = 4 * h + math.tau * a
        s = (u % 1) * per
        if s < h:
            y, z = -a, -s
        elif s < h + math.pi * a:
            q = (s - h) / a
            y, z = -a * math.cos(q), -h - a * math.sin(q)
        elif s < 3 * h + math.pi * a:
            y, z = a, -h + (s - h - math.pi * a)
        elif s < 3 * h + math.tau * a:
            q = (s - 3 * h - math.pi * a) / a
            y, z = a * math.cos(q), h + a * math.sin(q)
        else:
            y, z = -a, h - (s - 3 * h - math.tau * a)
        x = -wx + 2 * wx * u / voltas
        P.append((x + .010 * math.sin(ang * 1.0 + f1), y * (1 - .06 * abs(math.sin(v * 1.7 + f1))), (z1 + zb) / 2 + z))
    P = np.array(P)
    topo = np.array([-wx + .015, -a * .55, 1.30 + rnd.uniform(0, .12)])
    sobe = bezier(topo, topo - [0, 0, .28], P[0] + [0, 0, .40], P[0], 24)
    P = np.r_[sobe[:-1], P]
    # tira os degraus da emenda entre voltas
    for _ in range(3):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    if rnd.random() < .5:
        P[:, 0] *= -1
    return P


class Fio:
    """Cabo que muda de forma: linha + dois plugues."""

    def __init__(s, M, cor, comp, n, plug, pai=None):
        s.n, s.r = n, vazio("fio", pai)
        s.o = poe_malha("fio", malha_fio(n, M["f_" + cor], comp), None, s.r)
        s.p = [vazio("pl", s.r) for _ in range(2)]
        for v in s.p:
            for me in plug[cor]:
                poe_malha("plug", me, None, v)
        s.lista = [o for o in s.r.children_recursive if o.type == "MESH"]

    def forma(s, C):
        V, T = tubo_pts(C)
        poe_vertices(s.o.data, V)
        for v, p, t in ((s.p[0], C[0], -T[0]), (s.p[1], C[-1], T[-1])):
            v.location = p
            v.rotation_quaternion = Vector(t).to_track_quat("Z", "Y")

    def ponta(s, x):
        """A ponta de dentro some quando entra no vão (senão fura a parede na curva)."""
        for o in s.p[1].children:
            o.hide_render = not x

    def liga(s, x=True):
        for o in s.lista:
            o.hide_render = not x


# ------------------------------------------------ caixa
class Caixa:
    """Fileira de trás com vãos maiores; as duas da frente com vãos menores. Frente pra -y."""

    def __init__(s, M, nt=6, nf=8):
        s.r = vazio("caixa")
        W, e = nf * .40, .032
        s.vaos = []
        for cont, y, d in ((nt, .50, .66), (nf, -.08, .50), (nf, -.58, .50)):
            w = W / cont
            for i in range(cont):
                x = -W / 2 + w * (i + .5)
                a, b, r = w + .012, d + .012, .095
                q = lambda k, z: (a - 2 * k, b - 2 * k, max(.02, r - k), z)
                o = H.loft("vao", [q(.03, .0), q(.008, .012), q(0, .04), q(0, ALT - .012), q(.006, ALT), q(e - .006, ALT), q(e, ALT - .012), q(e, .07), q(e + .03, .045)], M["preto"], s.r, liso=40)
                o.location = (x, y, 0)
                s.vaos.append(Vector((x, y, 0)))
        s.p = [o for o in s.r.children_recursive if o.type == "MESH"]

    def poe(s, loc=(0, 0, 0), yaw=0.0, am=1.0):
        s.r.location, s.r.rotation_quaternion = loc, Quaternion((0, 0, 1), math.radians(yaw))
        s.r.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)
        for o in s.p:
            o.hide_render = False


class Solto:
    """Peça rígida num vão: cai, quica, pula."""

    def __init__(s, cx, vao):
        s.r, s.base = vazio("peca", cx.r), cx.vaos[vao]
        s.vao = vao

    def fecha(s):
        s.lista = [o for o in s.r.children_recursive if o.type == "MESH"]
        return s

    def poe(s, d=9.0, alto=0.0, h=2.6, g=30.0, folga=.9, giro=0.0):
        tq = math.sqrt(2 * h / g)
        vis = d > -tq
        if d < 0:
            alto += h - g / 2 * max(0, tq + d) ** 2
        else:
            alto += max(0, folga * d - 13 * d * d)
        s.r.location = s.base + Vector((0, 0, alto))
        s.r.rotation_quaternion = Quaternion((0, 0, 1), giro)
        for o in s.lista:
            o.hide_render = not vis


def carregador(M, cx, vao):
    s = Solto(cx, vao)
    a, b = .425, .50
    q = lambda k, z: (a - 2 * k, b - 2 * k, .11 - k * .6, z)
    H.loft("corpo", [q(.03, .10), q(.008, .115), q(0, .15), q(0, 1.24), q(.010, 1.268), q(.035, 1.285), q(.06, 1.288)], M["carreg"], s.r, liso=50)
    usbc = [(.150, .050, .024, 1.2885), (.150, .050, .024, 1.291), (.128, .030, .014, 1.291), (.128, .030, .014, 1.2895)]
    H.loft("aro", usbc, M["metal"], s.r).location = (0, .08, 0)
    H.loft("furo", [(.128, .030, .014, 1.2890), (.128, .030, .014, 1.2902)], M["furo"], s.r).location = (0, .08, 0)
    if vao == 0:
        H.loft("usba", [(.190, .080, .012, 1.2885), (.190, .080, .012, 1.291)], M["metal"], s.r).location = (0, -.08, 0)
        H.loft("usbb", [(.168, .058, .006, 1.2905), (.168, .058, .006, 1.2925)], M["furo"], s.r).location = (0, -.08, 0)
        H.loft("lingua", [(.140, .022, .004, 1.292), (.140, .022, .004, 1.294)], M["laranja"], s.r).location = (0, -.07, 0)
    return s.fecha()


def materiais():
    M = {}
    M["preto"] = mat("preto", (.013, .013, .015), .42, Specular_IOR_Level=.6, Coat_Weight=.25, Coat_Roughness=.3)
    M["metal"] = mat("metal", (.70, .71, .73), .22, Metallic=.85)
    M["carreg"] = mat("carreg", (.84, .84, .83), .28, Coat_Weight=.4, Coat_Roughness=.12)
    M["furo"] = mat("furo", (.01, .01, .012), .5)
    M["laranja"] = mat("laranja", (.75, .06, .01), .4)
    for i, (n, c) in enumerate(CORES.items()):
        M["f_" + n + "_liso"] = mat("fl_" + n, c, .30, Coat_Weight=.5, Coat_Roughness=.12)
        m = M["f_" + n] = mat("f_" + n, c, .40, Coat_Weight=.35, Coat_Roughness=.2)
        if n in ("ouro", "ceu", "coral", "lilas"):      # trançado
            m.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0
            m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .7
            nt = m.node_tree
            uv, mp, ck = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexChecker")
            mp.inputs["Scale"].default_value = (10, 42, 1)
            mp.inputs["Rotation"].default_value = (0, 0, .0)
            ck.inputs["Scale"].default_value = 1
            ck.inputs["Color1"].default_value = (*c, 1)
            ck.inputs["Color2"].default_value = (*[x * .55 for x in c], 1)
            nt.links.new(uv.outputs["UV"], mp.inputs[0])
            nt.links.new(mp.outputs[0], ck.inputs[0])
            nt.links.new(ck.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return M


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.0, .098, .100, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.92, 1, .98, 1), .6
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.35, .95, .95), 260
    l["contra"].color, l["lado"].color = (1, .97, .92), (1, .98, .95)
    l["chave"].energy, l["frente"].energy, l["contra"].energy = 560, 340, 620


def bate(d, q=.10, a=9, w=32):
    return 1 - q * math.exp(-d * a) * math.cos(d * w) if d > 0 else 1


# cor de cada vão (0-5 trás, 6-13 meio, 14-21 frente); 0 e 1 são carregadores
COR22 = ["", "", "ouro", "branco", "coral", "ceu", "amarelo", "lilas", "branco", "rosa", "laranja", "ceu", "ouro", "coral",
         "branco", "coral", "ceu", "ouro", "rosa", "amarelo", "lilas", "branco"]
NINHO = [5, 15, 17, 19, 21, 7, 10, 13]          # vãos que recebem os 8 cabos do ninho (o primeiro segura o ninho no alto)
PUXA = 18


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        plug = {c: malhas_plugue(M, c) for c in CORES}
        s.cx, s.cp = Caixa(M), Caixa(M, 3, 4)
        s.rol, s.linha = {}, {}
        for v in range(2, 22):
            s.linha[v] = rolinho(v, v < 6)
            s.rol[v] = s.parado(M, plug, s.cx, v, COR22[v], s.linha[v])
        s.carg = [carregador(M, s.cx, 0), carregador(M, s.cx, 1)]
        s.rolp = [s.parado(M, plug, s.cp, v, c, rolinho(60 + v, v < 3)) for v, c in ((1, "ouro"), (2, "rosa"), (3, "branco"), (4, "ceu"), (6, "amarelo"), (7, "coral"), (9, "lilas"), (10, "branco"))]
        s.cargp = carregador(M, s.cp, 0)
        # ninho
        P = np.load(AQUI / "ninho.npz")["p"].astype(float) * np.array([1.46, 1.30, 1.36])
        P[..., 2] = np.where(P[..., 2] < -1.15, -1.15 + .45 * (P[..., 2] + 1.15), P[..., 2])     # pontas não encostam na caixa
        s.prepara_ninho(M, plug, P)
        s.fpux = Fio(M, COR22[PUXA], 12, 400, plug)
        s.tudo = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "fundo"]

    def parado(s, M, plug, cx, v, cor, C):
        q = Solto(cx, v)
        f = Fio(M, cor, compr(C), 300, plug, q.r)
        f.forma(reamostra(C, 0, compr(C), 300))
        for o in list(f.p[1].children):
            bpy.data.objects.remove(o)
        return q.fecha()

    # ------------------------------------------------ o ninho escorre pelos próprios caminhos
    ZN, YAW = 3.30, -28

    def prepara_ninho(s, M, plug, P):
        topo = max(range(8), key=lambda k: P[k, 0, 2] - .5 * np.linalg.norm(P[k, 0, :2]))
        P = P[[topo] + [k for k in range(8) if k != topo]]
        a = math.radians(s.YAW)
        gira = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        bocas = [np.array(s.cx.vaos[v]) @ gira.T for v in NINHO]
        resto = list(range(1, 8))
        ordem = [0]                                      # cabo -> vão: o mais perto, pra não cruzar
        for j in range(1, 8):
            k = min(resto, key=lambda k: np.linalg.norm(P[k, -1, :2] * [2.2, 1.4] - bocas[j][:2]))
            resto.remove(k)
            ordem.append(k)
        s.nin = []
        for j, k in enumerate(ordem):
            v = NINHO[j]
            T = P[k]
            if j == 0:                                   # este sobe pra fora do quadro
                d = T[0] - T[2]
                d /= np.linalg.norm(d)
                sobe = bezier([0, 0, 4.6], [0, 0, 2.2], T[0] + d * .7, T[0], 90)
                T = np.r_[sobe[:-1], T]
            C = s.linha[v] @ gira.T + bocas[j]
            f = Fio(M, COR22[v], compr(T), 420 if j else 520, plug)
            s.nin.append(dict(f=f, T=T, C=C, L=compr(C), j=j))

    def balanco(s, T, t):
        """O ninho pendurado: dois trancos pra cima e um balanço."""
        piv = np.array([0, 0, 4.6])
        ang = .085 * math.sin(t * 4.3 + .6) * math.exp(-t * .5)
        an2 = .06 * math.sin(t * 3.1)
        z = -.30 * math.exp(-t * 5.0) * math.cos(t * 7)
        for t1 in (.55, .95):
            d = t - t1
            if d > 0:
                z += .30 * math.exp(-d * 6) * math.sin(d * 17)
        c, q = math.cos(ang), math.sin(ang)
        X = T - piv
        X = np.c_[X[:, 0] * c + X[:, 2] * q, X[:, 1], -X[:, 0] * q + X[:, 2] * c]
        c, q = math.cos(an2), math.sin(an2)
        X = np.c_[X[:, 0] * c - X[:, 1] * q, X[:, 0] * q + X[:, 1] * c, X[:, 2]]
        # estica um pouco no tranco
        X[:, 2] *= 1 + .10 * z
        return X + piv + [0, 0, s.ZN + z]

    SAI, DUR = 1.05, .82

    def quando(s, j):
        return s.SAI + (.085 * (j - 1) if j else .60)

    def tomadaA(s, t):
        fim = [t - (s.quando(n["j"]) + s.DUR) for n in s.nin]
        am = 1 - sum(.018 * math.exp(-d * 13) * math.cos(d * 38) for d in fim if d > 0)
        s.cx.poe((0, 0, 0), s.YAW, am)
        for n in s.nin:
            n["f"].liga()
            T = s.balanco(n["T"], t)
            d0 = T[-1] - T[-3]
            d0 /= np.linalg.norm(d0)
            m = n["C"][0]
            liga = bezier(T[-1], T[-1] + d0 * .5, m + [0, 0, .7], m, 40)
            P = np.r_[T, liga[1:], n["C"][1:]]
            tot, LT = compr(P), compr(T)
            u = clamp((t - s.quando(n["j"])) / s.DUR)
            u = u ** 1.7 * (1.45 - .45 * u ** 2)
            u = min(1, u)
            # o comprimento passa do que tinha no ninho pro do rolinho enquanto corre
            L = LT + (n["L"] - LT) * u
            frente = LT + (tot - LT) * u
            n["f"].forma(reamostra(P, max(0, frente - L), frente, n["f"].n))
            n["f"].ponta(frente < LT + compr(liga) + .10)
        k = suave(t / 2.9)
        ult = max([d for d in fim if d > 0] or [0])
        s.mira(5 - 9 * k, 19 + 6 * k, 13.7 - 1.0 * k * k, (0, -.1, 1.92 - .50 * k), 62, 0, 1.0, 2.6)

    # ------------------------------------------------ cascata nos vãos
    def tomadaB(s, t):
        ordem = [14, 6, 16, 8, 2, 18, 9, 3, 20, 11, 4, 12]
        ti = {v: .16 + .125 * i for i, v in enumerate(ordem)}
        am = 1 - sum(.020 * math.exp(-(t - c) * 14) * math.cos((t - c) * 38) for c in ti.values() if t > c)
        # tudo pula junto no fim
        tp = 2.02
        d = t - tp
        pulo = .34 * math.sin(math.pi * d / .40) if 0 < d < .40 else 0
        if d > .40:
            am -= .08 * math.exp(-(d - .40) * 10) * math.cos((d - .40) * 32)
        s.cx.poe((0, 0, pulo), s.YAW - 6 + 14 * suave(t / 2.9), am)
        for v, q in s.rol.items():
            e = d - .04
            a = .22 * math.sin(math.pi * e / .50) if 0 < e < .50 else 0
            q.poe(t - ti[v] if v in ti else 9, a, h=2.9)
        k = suave(t / 2.9)
        s.mira(-6 + 12 * k, 45 - 9 * k, 12.5 - 1.0 * k, (0, -.05, .66), 62, 0, .6, 2.2)

    # ------------------------------------------------ carregadores
    def tomadaC(s, t):
        ts = (.30, .68)
        am = 1 - sum(.035 * math.exp(-(t - c) * 11) * math.cos((t - c) * 34) for c in ts if t > c)
        s.cx.poe((0, 0, 0), 18, am)
        for q in s.rol.values():
            a = 0
            for c in ts:
                e = t - c - .02 - .05 * (q.base - s.cx.vaos[0]).length
                if 0 < e < .26:
                    a += .10 * math.sin(math.pi * e / .26)
            q.poe(9, a)
        for q, c in zip(s.carg, ts):
            q.poe(t - c, h=2.2, folga=.55)
        k = suave(t / 1.5)
        s.mira(-14 + 12 * k, 40 - 5 * k, 8.7 - .7 * k, (-.62, .02, .70), 62, 0, .5, 1.8)

    # ------------------------------------------------ puxa um só
    def tomadaD(s, t):
        yaw = -20
        s.cx.poe((0, 0, 0), yaw, bate(t - .16, .02))
        for v, q in s.rol.items():
            q.poe(9 if v != PUXA else -9)
        for q in s.carg:
            q.poe(9)
        a = math.radians(yaw)
        gira = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        C = (s.linha[PUXA] + np.array(s.cx.vaos[PUXA])) @ gira.T
        m = C[0]
        # caminho: dentro do vão -> boca -> laço no ar -> sai por cima
        ar = [m]
        n = 160
        for i in range(1, n + 1):
            u = i / n
            z = m[2] + 6.2 * u
            ar.append([m[0] * (1 - suave(u * 2.2)) + .0, m[1] - .15 * suave(u * 3), z])
        # laço
        cz, R = m[2] + 1.75, .62
        reto = bezier(m, m + [0, 0, .9], [R, m[1] - .25, cz - .75], [R, m[1] - .25, cz], 50)
        q = np.linspace(0, 1, 110)
        volta = np.c_[R * np.cos(q * math.tau * 1.25), m[1] - .25 - .28 * q, cz + R * np.sin(q * math.tau * 1.25)]
        p1 = volta[-1]
        sobe = bezier(p1, p1 + [-.9, 0, 0], p1 + [-.55, -.05, .5], p1 + [-.1, -.05, 3.2], 60)
        P = np.r_[C[::-1], reto[1:], volta[1:], sobe[1:]]
        L, tot = compr(C), compr(P)
        s.fpux.liga()
        u = clamp((t - .10) / 1.62)
        and_ = (tot - L) * (.35 * u + .65 * suave(u))
        X = reamostra(P, and_, and_ + L, s.fpux.n)
        s.fpux.forma(X[::-1])
        s.fpux.ponta(and_ > compr(C) + .25)
        k = suave(t / 1.8)
        s.mira(-6 + 13 * k, 22 - 3 * k, 12.9 - .4 * k, (0, -.1, 1.47), 62, 0, .9, 2.4)

    # ------------------------------------------------ final: as duas caixas
    def tomadaE(s, t):
        """Os rolinhos fazem onda; no fim alguém puxa o azul pra cima e emenda com o começo."""
        tp = 1.38
        for cx, x, y, yaw, ti in ((s.cx, -.12, .75, s.YAW + 6, .0), (s.cp, .42, -1.45, -22, .20)):
            d = t - ti
            h = 1.6 * (1 - clamp((d + .1) / .28) ** 2) if d < .18 else 0
            cx.poe((x, y, h), yaw + 3 * t, bate(d - .18, .09))
        for q, w in [(q, 0) for q in [*s.carg, *s.rol.values()]] + [(q, 1) for q in [s.cargp, *s.rolp]]:
            a = 0
            for t0 in (.58, 1.36):
                e = t - t0 - .13 * (q.base.x + 1.6 * (1 - w)) - .10 * w
                if 0 < e < .42:
                    a += (.55 if q not in (s.carg[0], s.carg[1], s.cargp) else .28) * math.sin(math.pi * e / .42)
            q.poe(-9 if q is s.rol[5] and t >= tp else 9, a)
        if t >= tp:
            a = math.radians(s.YAW + 6 + 3 * t)
            gira = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            C = (s.linha[5] + np.array(s.cx.vaos[5])) @ gira.T + [-.12, .75, 0]
            m = C[0]
            P = np.r_[C[::-1], bezier(m, m + [0, 0, 1], m + [-.25, 0, 3], m + [-.5, 0, 6], 60)[1:]]
            f, L = s.nin[0]["f"], compr(C)
            q = (t - tp) / .9
            q = 4.6 * q * q
            f.liga()
            f.forma(reamostra(P, q, q + L, f.n)[::-1])
            f.ponta(False)
        k = suave(t / 2.3)
        s.mira(-6 + 11 * k, 30 - 9 * k, 12.6 + 1.0 * k, (0, -.35, .62 + .44 * k), 62, 0, .9, 2.6)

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


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
