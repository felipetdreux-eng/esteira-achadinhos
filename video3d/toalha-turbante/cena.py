"""Toalha turbante de microfibra em 3D. Reusa ../escova-couro/cena.py (cabelo em fios, metaball) e turbante.py (pano felpudo por conta)."""
import importlib.util
import math
import random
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
T = _mod("turbante", AQUI / "turbante.py")
P, H, B, K = S.P, S.H, S.B, S.K
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio
nrm, CAB, EIXOS = S.nrm, S.CAB, S.EIXOS

FPS = 30
TOTAL = 336
CORTES = [("A", 0.0), ("B", 2.4), ("C", 5.2), ("D", 7.2), ("E", 9.0)]
CORES = dict(rosa=(.88, .27, .35), lilas=(.47, .30, .70), bege=(.54, .38, .27), salvia=(.33, .46, .37), azul=(.20, .30, .78))


def felpudo(nome, cor):
    """Pano: cor, brilho de felpa e manchinhas claras e escuras."""
    m = mat(nome, cor, .95, Sheen_Weight=.55, Sheen_Roughness=.45)
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    b = nt.nodes["Principled BSDF"]
    b.inputs["Sheen Tint"].default_value = (*[min(1, c * .6 + .4) for c in cor], 1)
    rgb = N("ShaderNodeRGB")
    rgb.name = "tinta"
    rgb.outputs[0].default_value = (*cor, 1)
    mu = N("ShaderNodeHueSaturation")
    mu.name = "molhado"
    L(rgb.outputs[0], mu.inputs["Color"])
    L(mu.outputs[0], b.inputs["Base Color"])
    return m


def pinta(m, cor, valor=1.0):
    n = m.node_tree.nodes
    n["tinta"].outputs[0].default_value = (*cor, 1)
    n["molhado"].inputs["Value"].default_value = valor
    n["Principled BSDF"].inputs["Sheen Tint"].default_value = (*[min(1, c * .6 + .4) for c in cor], 1)


class Malha:
    """Grade que muda de forma por quadro, com felpa."""

    def __init__(s, nome, G, m, n=0, comp=.05, fecha=True, i0=0, raio=.0046):
        nv, npp = G.shape[:2]
        s.o = obj("agua_" + nome, G.reshape(-1, 3).tolist(), T.faces(nv, npp, fecha).tolist(), m, 180)
        s.f = s.c = None
        if n:
            s.f = T.Felpa((nv, npp), n, 5, comp, fecha, i0).repeso(G)
            Q = s.f.fios(G)
            r = np.repeat(np.array([[1.0, .8, .25]]) * raio, n, 0)
            s.c = S.fios("agua_felpa_" + nome, Q, r, m)
        s.pecas = [s.o] + ([s.c] if s.c else [])

    def poe(s, G):
        s.o.data.vertices.foreach_set("co", G.astype(np.float32).ravel())
        s.o.data.update()
        if s.f:
            S.poe_fios(s.c, s.f.fios(G))


class Cabo:
    """Elástico: tubo por pontos, refeito por quadro."""

    def __init__(s, m, n=48, r=.030):
        s.n, s.r = n, r
        s.o = obj("agua_elastico", [(0, 0, 0)] * (n * 10), T.faces(n + 1, 10).tolist() and [tuple(int(x) % (n * 10) for x in f) for f in T.faces(n + 1, 10)], m, 180)
        s.o.data.shade_smooth()

    def poe(s, C):
        t = nrm(np.roll(C, -1, 0) - np.roll(C, 1, 0))
        a = nrm(np.cross(t, np.array((.3, 1, .2))))
        b = np.cross(t, a)
        w = np.linspace(0, math.tau, 10, endpoint=False)
        V = C[:, None] + s.r * (np.cos(w)[None, :, None] * a[:, None] + np.sin(w)[None, :, None] * b[:, None])
        s.o.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
        s.o.data.update()


def botao(M):
    """Botão de madeira em forma de ursinho, como na foto. Face pra +z."""
    r = vazio("botao")
    H.loft("bt", [S.c_(.15, 0), S.c_(.168, .015), S.c_(.17, .045), S.c_(.15, .068), S.c_(.05, .074)], M["pau"], r, liso=60)
    for l in (-1, 1):
        o = H.loft("or", [S.c_(.055, .005), S.c_(.066, .015), S.c_(.066, .045), S.c_(.05, .062)], M["pau"], r, liso=60)
        o.location = (l * .125, .125, 0)
        o = H.loft("furo", [S.c_(.019, .066), S.c_(.019, .0765)], M["furo"], r, liso=60)
        o.location = (l * .05, .0, 0)
    H.loft("foc", [S.c_(.034, .066), S.c_(.030, .078)], M["foc"], r, liso=60).location = (0, -.065, 0)
    return r


def materiais():
    M = {}
    M["cabelo"] = S.mat_cabelo("cabelo", .86, .14)
    M["agua"] = mat("agua", (.86, .96, 1.0), .0, True, Transmission_Weight=1.0, IOR=1.33)
    M["pele"] = mat("pele", (.70, .42, .30), .40, Subsurface_Weight=.30, Subsurface_Scale=.12, Coat_Weight=.15, Coat_Roughness=.3)
    m = M["manequim"] = mat("manequim", (.70, .42, .30), .40, Subsurface_Weight=.30, Subsurface_Scale=.12, Coat_Weight=.15, Coat_Roughness=.3)
    at = m.node_tree.nodes.new("ShaderNodeVertexColor")
    at.layer_name = "cor"
    m.node_tree.links.new(at.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    m = P.bump(mat("roupao", (.80, .78, .74), .95, Sheen_Weight=.5), 34, .8, .03)
    nt = m.node_tree                          # costas molhadas
    at = nt.nodes.new("ShaderNodeVertexColor")
    at.layer_name = "cor"
    nt.links.new(at.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    M["roupao"] = m
    M["pau"] = mat("pau", (.62, .36, .16), .45, Coat_Weight=.4, Coat_Roughness=.2)
    M["furo"], M["foc"] = mat("furo", (.05, .025, .012), .7), mat("foc", (.80, .56, .32), .5)
    M["elast"] = mat("elast", (.80, .30, .36), .6)
    M["branco"] = mat("louca", (.86, .84, .80), .14, Coat_Weight=.9, Coat_Roughness=.05)
    M["cafe"] = mat("cafe", (.045, .016, .006), .06, Coat_Weight=1.0)
    M["capa"] = mat("capa", (.82, .42, .03), .35, Coat_Weight=.4)
    M["pag"] = P.bump(mat("pag", (.86, .82, .72), .7), 60, .3, .01, True)
    return M


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.006, .115, .215, 1)
    nt["Roughness"].default_value = .42
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (.92, .96, 1, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (.45, .85, 1), 380
    l["contra"].color, l["lado"].color = (1, .95, .88), (1, .97, .94)
    l["chave"].energy, l["contra"].energy = 540, 600


def molha(M):
    """Cabelo molhado: mechas finas e coladas, mais curto que o seco."""
    Q, r, th = S.penteia(17000, 40, 1, 3.15)
    g = np.random.default_rng(8)
    n, k, _ = Q.shape
    ph = np.arctan2(Q[:, 12, 0], -Q[:, 12, 1])
    mec = np.clip(((ph + math.pi) / math.tau * 74 + (th > .8) * 74).astype(int), 0, 147)
    cen = np.zeros((148, k, 3))
    cnt = np.maximum(np.bincount(mec, minlength=148), 1)
    for a in range(3):
        for i in range(k):
            cen[:, i, a] = np.bincount(mec, Q[:, i, a], 148) / cnt
    s = np.linspace(0, 1, k)[None]
    j = (np.clip((s - .10) / .75, 0, 1) ** .8 * .74)[..., None]
    c = cen[mec]
    # não deixa a média afundar na cabeça
    c = S.fora(c.reshape(-1, 3), np.full(n * k, .05), CAB, EIXOS).reshape(n, k, 3)
    Q = Q * (1 - j) + c * j
    b = np.clip((3.5 - Q[..., 2]) / 1.0, 0, 1)
    Q[..., 0] *= 1 - .17 * b
    pontas = cen[:, -1] * [.83, 1, 1]
    return Q, r * 1.05, th, pontas[np.bincount(mec, minlength=148) > 40]


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.luzes = [(o, o.location.copy()) for o in bpy.data.objects if o.type == "LIGHT"]
        s.cam = B.camera()
        g = np.random.default_rng(3)
        # ---- cabelo e manequim
        s.Q, r, th, s.pontas = molha(M)
        s.fios = S.fios("agua_fios", s.Q, r, M["cabelo"])
        s.prepara_sobe(g)
        s.corpo = s.busto(M)
        # ---- toalha vestida
        for n, c in CORES.items():
            M["t_" + n] = felpudo("t_" + n, c)
        s.tm = M["t_rosa"]
        s.tur = Malha("turbante", T.vestido(1, 1), s.tm, 170000, .034, i0=1, raio=.0036)
        s.bot = botao(M)
        s.ela = Cabo(M["elast"])
        s.tpecas = s.tur.pecas + [o for o in s.bot.children_recursive if o.type == "MESH"] + [s.ela.o]
        # ---- toalha aberta
        Tr, Fr = T.aberta()
        s.ab = vazio("agua_aberta")
        s.abm = [Malha("folha", T.grossa(Tr), s.tm, 60000, .042), Malha("capuz", T.grossa(Fr), s.tm, 40000, .042)]
        for m in s.abm:
            for o in m.pecas:
                o.parent = s.ab
        s.bab = botao(M)
        s.bab.parent = s.ab
        s.abpecas = [o for o in s.ab.children_recursive if o.type != "EMPTY"]
        # ---- rolinhos
        s.rolos = []
        R0 = T.rolo()
        for n in ("rosa", "salvia", "bege", "lilas"):
            v = vazio("rolo")
            m = Malha("rolo_" + n, R0, M["t_" + n], 80000, .052, raio=.0044)
            for o in m.pecas:
                o.parent = v
            s.rolos.append((v, m.pecas))
        s.poca(M)
        # ---- gotas
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=1)
        me = bpy.context.object.data
        me.shade_smooth()
        me.materials.append(M["agua"])
        bpy.data.objects.remove(bpy.context.object)
        s.gotas = [K.poe_malha("gota", me, None, None) for _ in range(150)]
        # ---- xícara e livro
        s.cx = vazio("xicara")
        c_ = S.c_
        H.loft("corpo", [c_(.20, 0), c_(.25, .02), c_(.30, .08), c_(.32, .50), c_(.31, .52), c_(.295, .50), c_(.285, .09), c_(.2, .05)], M["branco"], s.cx, liso=50)
        H.loft("cafe", [c_(.293, .40), c_(.294, .42)], M["cafe"], s.cx)
        K.tubo("asa", [(.30 + .17 * math.sin(math.pi * k / 14), 0, .12 + .28 * k / 14) for k in range(15)], .036, M["branco"], s.cx)
        s.lv = vazio("livro")
        s.livro(M)
        s.tudo = [s.fios, *s.corpo, *s.tpecas, *s.abpecas, *[o for _, p in s.rolos for o in p], s.ag, *s.gotas, *[o for v in (s.cx, s.lv) for o in v.children_recursive if o.type == "MESH"]]

    # ------------------------------------------------ objetos
    def livro(s, M):
        """Livro aberto, páginas pra -y."""
        for l in (-1, 1):
            H.caixas("capa", [(l * .40, .035, 0, .80, .03, 1.10)], M["capa"], s.lv).rotation_euler = (0, 0, l * .22)
            V, F = [], []
            for i in range(17):
                u = i / 16
                y = -.02 - .10 * math.sin(math.pi * min(1, u * 1.15)) ** .7 * (1 - .4 * u) - .17 * u * 0
                V += [(l * u * .74, y, -.51), (l * u * .74, y, .51), (l * u * .74, .02, -.51), (l * u * .74, .02, .51)]
            for i in range(16):
                a, b = 4 * i, 4 * i + 4
                F += [(a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2), (a, a + 2, b + 2, b), (a + 1, b + 1, b + 3, a + 3)]
            F.append((64, 66, 67, 65))
            o = obj("pag", V, F, M["pag"], 40)
            o.parent = s.lv
            o.rotation_euler = (0, 0, l * .22)

    def busto(s, M):
        """Cabeça lisa de vitrine (sem rosto), pescoço e roupão."""
        n, m = 96, 72
        a = np.linspace(0, math.tau, n, endpoint=False)
        e = np.linspace(.001, math.pi - .001, m)
        d = np.stack([np.sin(e)[:, None] * np.sin(a), -np.sin(e)[:, None] * np.cos(a), np.repeat(np.cos(e)[:, None], n, 1)], -1)
        p = d * EIXOS * .985
        b = np.clip(-d[..., 2], 0, 1)
        fr = np.clip(d[..., 1] * .5 + .5, 0, 1)
        p[..., 0] *= 1 - .30 * b ** 1.5
        p[..., 1] = p[..., 1] * (1 - .22 * b ** 2) + .26 * b ** 1.4 * fr
        p[..., 2] -= .24 * b ** 1.6 * fr
        cab = obj("cabeca", (p + CAB).reshape(-1, 3).tolist(), T.faces(m, n).tolist(), M["manequim"], 180)
        at = cab.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
        lim = np.interp(a, T.PH, T.psi_barra()) - .16
        q = np.clip((lim[None] - e[:, None]) / .05, 0, 1)[..., None]
        C = np.array((.70, .42, .30, 1)) * (1 - q) + np.array((.035, .017, .010, 1)) * q
        at.data.foreach_set("color", C.astype(np.float32).ravel())
        pes = K.tubo("pescoco", [(0, .06, 1.7), (0, .05, 2.2), (0, .02, 2.7), (0, 0, 3.0)], .47, M["pele"], None)
        V, N_ = [], 72
        perf = [(.60, .54, 2.20), (.66, .60, 2.10), (.80, .66, 1.98), (1.15, .74, 1.86), (1.55, .84, 1.70), (1.88, .92, 1.42), (2.02, .95, 1.0), (2.05, .95, .4), (2.05, .95, -.1)]
        z = np.linspace(0, 1, 60)
        px = [np.interp(z, np.linspace(0, 1, len(perf)), [q[i] for q in perf]) for i in range(3)]
        for x, y, zz in zip(*px):
            V += [(x * math.cos(math.tau * i / N_), .12 + y * math.sin(math.tau * i / N_), zz) for i in range(N_)]
        o = obj("roupao", V, T.faces(60, N_).tolist(), M["roupao"], 180)
        at = o.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
        for i, (x, y, zz) in enumerate(V):
            q = 0
            if y < .1:
                for j, c in enumerate(s.pontas):
                    q = max(q, 1 - max(0, (abs(x - c[0]) / .12) ** 2 + (max(0, c[2] - .35 - .5 * abs(math.sin(j * 7.7)) - zz) / .25) ** 2 - .4)) if zz < c[2] + .5 else q
            q = suave(q) * clamp((1.95 - zz) / .3) * clamp((zz - .15 - .12 * math.sin(x * 7)) / .5)
            at.data[i].color = (.80 - .40 * q, .78 - .36 * q, .74 - .30 * q, 1)
        gola = K.tubo("gola", [(.66 * math.cos(w), .12 + .62 * math.sin(w), 2.08 + .07 * math.sin(w)) for w in np.linspace(0, math.tau, 60)], .16, mat("gola", (.80, .78, .74), .95, Sheen_Weight=.5), None)
        return [cab, pes, o, gola]

    def poca(s, M):
        """Água no chão: some por onde o rolo passa."""
        s.nx, s.ny = 170, 110
        x, y = np.linspace(-2.7, 2.7, s.nx), np.linspace(-1.9, 1.5, s.ny)
        s.px, s.py = np.meshgrid(x, y)
        c = np.full_like(s.px, -9.0)
        g = np.random.default_rng(12)
        for _ in range(34):
            a, b, r = g.uniform(-1.15, 1.15), g.uniform(-1.45, 1.25), g.uniform(.10, .42)
            c = np.logaddexp(9 * c, 9 * (r - np.hypot(s.px - a, s.py - b))) / 9
        s.campo = c
        G = np.stack([s.px, s.py, 0 * s.px], -1)
        s.ag = obj("agua_poca", G.reshape(-1, 3).tolist(), T.faces(s.ny, s.nx, False).tolist(), M["agua"], 180)

    def poe_poca(s, t, bordas):
        """bordas: lista de (y0, y1, x, sentido): seco onde o rolo já passou."""
        c = s.campo + .03 * np.sin(s.px * 5 + t * 8) * np.sin(s.py * 6 - t * 7)
        for y0, y1, xb, sg in bordas:
            c = np.minimum(c, (xb - s.py) * sg)
        h = .15 * np.sqrt(np.clip(c / .22, 0, 1) * (2 - np.clip(c / .22, 0, 1)))
        h = np.where(h > .004, h + .012 * np.sin(s.px * 9 - t * 12) * np.sin(s.py * 8 + t * 9) * np.clip(c * 4, 0, 1), -.03)
        G = np.stack([s.px, s.py, h], -1)
        s.ag.data.vertices.foreach_set("co", G.astype(np.float32).ravel())
        s.ag.data.update()

    # ------------------------------------------------ apoio
    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        s.vira(Quaternion())
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def vira(s, q, tudo=True):
        """Gira cabeça e roupão em volta do pescoço."""
        pv = Vector((0, .02, 2.45))
        for o in (s.corpo if tudo else s.corpo[:1]):
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = q
            o.location = pv - q @ pv

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def sobe_luz(s, z, giro=0.0):
        q = Quaternion((0, 0, 1), giro)
        for o, p in s.luzes:
            if o.name == "halo":
                o.location = p + Vector((0, 0, z))
                continue
            o.location = q @ p + Vector((0, 0, z))
            if not hasattr(s, "rl"):
                s.rl = {}
            r0 = s.rl.setdefault(o.name, o.rotation_euler.to_quaternion())
            o.rotation_euler = (q @ r0).to_euler()

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.9, f=2.2):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    # ------------------------------------------------ cabelo
    def prepara_sobe(s, g):
        """Cabelo juntado num rabo pra cima: cada fio contorna a cabeça até o alto e sobe torcido."""
        n, k, _ = s.Q.shape
        raiz = s.Q[:, 0]
        d = nrm((raiz - CAB) / EIXOS)
        pol = np.arccos(np.clip(d[:, 2], -1, 1))
        az = np.arctan2(d[:, 0], -d[:, 1])
        L = np.linalg.norm(np.diff(s.Q, axis=1), axis=-1).sum(1)
        u = np.linspace(0, 1, k)[None] * L[:, None]
        arco = np.maximum(.05, pol - .20) * 1.12           # caminho pela cabeça
        a = np.clip(u / arco[:, None], 0, 1)
        q = pol[:, None] * (1 - a) + .20 * a
        off = .04 + .10 * a * g.random(n)[:, None]
        U = np.stack([np.sin(q) * np.sin(az)[:, None] * (EIXOS[0] + off), -np.sin(q) * np.cos(az)[:, None] * (EIXOS[1] + off), np.cos(q) * (EIXOS[2] + off)], -1) + CAB
        alto = np.maximum(0, u - arco[:, None]) * .80
        s.atraso = g.uniform(0, .16, n)[:, None]
        rr = (.10 + .24 * np.sqrt(g.random(n)))[:, None] * np.interp(alto, (0, .4, 1.3, 2.6), (.95, .85, .55, .25)) * (1 - .85 * np.linspace(0, 1, k)[None] ** 3)
        w = az[:, None] + 2.6 * alto
        up = np.stack([rr * np.sin(w), -rr * np.cos(w), CAB[2] + (EIXOS[2] + .10) * math.cos(.20) + alto], -1)
        m = np.clip(alto / .25, 0, 1)[..., None]
        s.QU = U * (1 - m) + up * m

    def cabelo(s, u, t=0.0):
        """u 0 = caído, 1 = pra cima; a ponta vem atrasada, num arco por fora."""
        if u <= 0:
            Q = s.Q.copy()
            sw = np.linspace(0, 1, Q.shape[1])[None] ** 2
            Q[..., 0] += .035 * sw * math.sin(t * 5.2)
            S.poe_fios(s.fios, Q)
            return
        k = s.Q.shape[1]
        sg = np.linspace(0, 1, k)[None]
        v = np.clip(u * 1.61 - .45 * sg - s.atraso, 0, 1)
        v = v * v * (3 - 2 * v)
        Q = s.Q * (1 - v[..., None]) + s.QU * v[..., None]
        fora = np.sin(np.pi * v) * (.15 + .75 * sg)
        rad = nrm(s.Q[:, 14] * [1, 1, 0] + [0, -.25, 0])[:, None]
        Q = Q + rad * fora[..., None]
        off = np.full(Q.shape[0] * k, .05)
        Q = np.where((v > 0)[..., None], S.fora(Q.reshape(-1, 3), off, CAB, EIXOS).reshape(Q.shape), Q)
        S.poe_fios(s.fios, Q)

    # ------------------------------------------------ turbante
    def turbante(s, cor, tw, k, dz=0.0, am=1.0, prende=1.0, balanco=0.0, mole=0.0, gira=0.0, folga=0.0, inc=None, valor=1.0):
        """prende: 0 = elástico solto na ponta, 1 = no botão. inc = Quaternion em volta do pescoço."""
        s.liga(s.tpecas)
        pinta(s.tm, CORES[cor], valor)
        c = CORES[cor]
        s.M["elast"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*[x * .42 for x in c], 1)
        G = T.vestido(tw, k, balanco, mole, gira, folga)
        G0 = G
        if am != 1 or dz:
            G = G.copy()
            zb = 3.2
            G[..., 2] = zb + (G[..., 2] - zb) * am + dz
            G[..., :2] = G[..., :2] / math.sqrt(am)
        R = Matrix.Identity(3) if inc is None else inc.to_matrix()
        pv = np.array((0, .02, 2.45))
        gir = lambda p: (p - pv) @ np.array(R).T + pv
        p, n = T.nuca(G)
        n = (n if n[1] < 0 else -n) @ np.array(R).T
        G, p = gir(G), gir(p)
        s.tur.poe(G)
        up = Vector((0, 0, 1)) if inc is None else R @ Vector((0, 0, 1))
        z = Vector(n)
        x = up.cross(z).normalized()
        y = z.cross(x)
        s.bot.rotation_quaternion = Matrix((x, y, z)).transposed().to_quaternion()
        s.bot.location = Vector(p) + z * .035
        s.bot.scale = (1.15,) * 3
        # elástico
        ult = G[-1].mean(0)
        ant = G[-14].mean(0)
        d = nrm(ult - ant)
        pb = np.array(s.bot.location) + np.array(z) * .055
        w = np.linspace(0, math.tau, s.ela.n, endpoint=False)
        lado = np.array(x)
        def laco(centro, eixo, larg, comp):
            return centro + np.outer(np.cos(w) * comp, eixo) + np.outer(np.sin(w) * larg, lado)
        solto = laco(ult + d * .20, d, .13, .26)
        e = nrm(pb - ult)
        dist = np.linalg.norm(pb - ult)
        fio = laco(ult + e * (dist + .10) / 2, e, .255, (dist + .38) / 2)
        q = clamp(prende)
        s.ela.poe(solto * (1 - q) + fio * q)
        return G, p, n

    # ------------------------------------------------ gotas
    def gota(s, i, p, r, alonga=1.0):
        o = s.gotas[i]
        o.hide_render = False
        o.location, o.scale = p, (r / math.sqrt(alonga), r / math.sqrt(alonga), r * alonga)

    def pinga(s, t, ate=9.0, i0=0):
        """Gotas crescem nas pontas das mechas e caem."""
        i = i0
        for j, c in enumerate(s.pontas):
            if c[1] > .2 or j % 2:
                continue
            for m in range(4):
                T0 = .62
                fase = (j * .377) % 1 * T0
                e = t + fase - m * T0 + T0
                if e < 0 or t - max(0, e - .26) > ate or i >= 95:
                    continue
                x, y, z = c[0], min(c[1] - .10, -.95), c[2] - .02
                r = .082 * (1 + .5 * ((j * .71) % 1))
                if e < .26:
                    s.gota(i, (x, y, z - .05 * e / .26), r * (e / .26) ** .5, 1.15)
                else:
                    q = e - .26
                    zz = z - .05 - 13 * q * q
                    if zz < .05:
                        continue
                    s.gota(i, (x, y, zz), r, 1 + min(.9, q * 3.2))
                i += 1
        return i

    # ------------------------------------------------ cenas
    X0 = -.62                 # a cabeça fica à esquerda no quadro 0

    PAIRA = (Vector((1.66, -.75, 5.50)), .66)

    def aberta(s, t, loc, q, esc, forca=1.0):
        s.liga(s.abpecas)
        Tr, Fr = T.aberta(t, forca)
        s.abm[0].poe(T.grossa(Tr))
        s.abm[1].poe(T.grossa(Fr))
        s.ab.location, s.ab.rotation_quaternion, s.ab.scale = loc, q, (esc,) * 3
        m = Fr[62, 30]
        s.bab.location = Vector(m) + Vector((0, -.075, 0))
        s.bab.rotation_quaternion = Quaternion((1, 0, 0), math.pi / 2)
        s.bab.scale = (1.3,) * 3

    def paira(s, t):
        p, e = s.PAIRA
        s.aberta(t, p + Vector((0, 0, .07 * math.sin(4.2 * t))), Quaternion((0, 1, 0), .10 + .05 * math.sin(3.1 * t)) @ Quaternion((0, 0, 1), .18 + .10 * math.sin(2.6 * t)), e)

    def tomadaA(s, t):
        """Cabelo pingando; o cabelo sobe, a toalha cai em cima, torce e prende."""
        s.sobe_luz(2.5)
        s.liga(s.corpo)
        ti, d = 1.10, t - 1.10
        s.toque = ti
        if t < 1.09:
            s.liga([s.fios])
            s.cabelo(clamp((t - .46) / .52), t)
        i = s.pinga(t, .50)
        if t < .52:
            pinta(s.tm, CORES["rosa"])
            s.paira(t)
        elif t < .84:                                # sai por cima
            u = (t - .52) / .32
            p, e = s.PAIRA
            s.aberta(t, p + Vector((-1.4 * u * u, 0, -.55 * math.sin(math.pi * min(1, u * 2.2)) * (u < .46) + 6.5 * u ** 2.4)), Quaternion((0, 1, 0), .10 - .7 * u) @ Quaternion((0, 0, 1), .2 + 2.4 * u), e)
            pinta(s.tm, CORES["rosa"])
        if t >= .84:
            u = clamp((t - .84) / (ti - .84))
            dz = 5.2 * (1 - u * u)
            am = 1.06 if d < 0 else 1 - .20 * math.exp(-d * 9) * math.cos(d * 30)
            tw = B.mola(max(0, t - 1.22) * 1.9, 5, .9) if t > 1.22 else 0
            k = clamp((t - 1.60) / .40)
            pr = suave((t - 1.95) / .10)
            s.turbante("rosa", min(1.08, tw), k, dz, am, pr, .25 * math.sin(max(0, d) * 9) * math.exp(-max(0, d) * 2) * (1 - k), .25 * (1 - tw) * (1 - k), 0, .10 * (1 - min(1, tw)))
        # respingo quando a toalha chega e torce
        if d > 0:
            g = random.Random(4)
            for m in range(45):
                a, v, vz, r = g.uniform(0, math.tau), g.uniform(1.2, 3.4), g.uniform(1.0, 4.6), g.uniform(.02, .055)
                q = d - g.uniform(0, .05)
                z = 3.3 + vz * q - 9 * q * q
                if q > 0 and z > .03 and 104 + m < 150:
                    s.gota(104 + m, ((1.25 + v * q) * math.sin(a), -(1.35 + v * q) * math.cos(a), z), r)
        k = suave(clamp((t - .35) / 1.6))
        tr = .06 * math.exp(-max(0, d) * 9) * math.sin(d * 80) if d > 0 else 0
        s.mira(-3 + 9 * k, 8 + 2 * k, 15.2 - 2.2 * k, (.55 * (1 - k), 0, 4.05 + .30 * k + tr), 62, 0, .9, 2.6)

    def tomadaB(s, t):
        """Devagar: veste, torce e o elástico entra no botão. A câmera dá a volta da testa até a nuca."""
        s.liga(s.corpo)
        # tempos da voz: veste .02, torce 1.38, prende 1.96, botão 2.28
        ti = 0
        d = t - ti
        dz = 0
        am = 1 - .17 * math.exp(-d * 7) * math.cos(d * 26)
        tw = suave((t - 1.25) / .62)
        k = clamp((t - 1.72) / .52)
        pr = suave((t - 2.20) / .14)
        v = suave((t - .45) / 1.75)
        az = 208 - 200 * v
        s.turbante("lilas", tw, k, dz, am, pr, .30 * math.sin(d * 8) * math.exp(-max(0, d) * 1.8) * (1 - tw), .22 * (1 - tw), -1.2 * (1 - suave((t - 1.25) / .8)), .08 * (1 - tw), Quaternion((0, 0, 1), -math.radians(az)))
        s.vira(Quaternion((0, 0, 1), -math.radians(az)))
        s.sobe_luz(2.5)
        z = suave((t - 1.75) / .7)
        batida = t - 2.30
        tr = .035 * math.exp(-max(0, batida) * 12) * math.sin(batida * 90) if batida > 0 else 0
        s.mira(0, 7 + 4 * v, 12.6 - 5.6 * z, (0, 0, 4.75 - 1.35 * z + tr), 62, 0, .9 + .35 * z, 2.6)

    def tomadaC(s, t):
        """Rolinhos passam na poça e a água some."""
        s.sobe_luz(0)
        s.liga([s.ag])
        C = 1.22
        R = .548 * C
        u = clamp((t - .12) / 1.55)
        yc = 1.55 - 3.35 * (u * .55 + .45 * suave(u))
        for k, (v, pc) in enumerate(s.rolos):
            s.liga(pc)
            if k == 0:
                v.location, v.scale = (0, yc, R + .01), (1.10, C, C)
                v.rotation_quaternion = Quaternion((1, 0, 0), yc / -R + 2.2)
            else:                                       # os outros esperam atrás, como na foto
                v.location, v.scale = ((k - 2) * 1.34, 3.1, R + .01), (.62, C, C)
                v.rotation_quaternion = Quaternion((0, 0, 1), math.pi / 2) @ Quaternion((1, 0, 0), 1.2 * k)
        pinta(s.M["t_rosa"], CORES["rosa"], 1 - .28 * u)
        s.poe_poca(t, [(-9, 9, yc, 1)])
        k = suave(t / 2)
        s.mira(-24 + 14 * k, 31 - 3 * k, 12.2 - .7 * k, (.16 * k, .15, .55), 62, 0, .3, 2.6)

    def tomadaD(s, t):
        """Mãos livres: a cabeça dança com o turbante firme; café e livro aparecem."""
        s.liga(s.corpo)
        s.sobe_luz(2.5)
        k = suave(t / 1.8)
        gz = Quaternion((0, 0, 1), -math.radians(200 - 40 * k))
        a = .10 * math.sin(t * 7.4)
        inc = Quaternion((0, 1, 0), a) @ Quaternion((1, 0, 0), .04 * math.sin(t * 14.8))
        inc = inc @ gz
        s.turbante("rosa", 1, 1, inc=inc)
        s.vira(gz)
        s.vira(inc, False)
        s.mira(-6 + 12 * k, 6, 12.9 - .5 * k, (0, 0, 3.95), 62, 0, .8, 2.6)
        for v, t0, x, z, g in ((s.cx, .10, 1.14, 2.35, .3), (s.lv, .52, -1.12, 2.72, 0)):
            u = B.mola(max(0, t - t0) * 1.5, 5, 1.2) if t > t0 else 0
            if u <= .02:
                continue
            s.liga([o for o in v.children_recursive if o.type == "MESH"])
            v.scale = (max(.02, u * (1.15 if v is s.cx else .78)),) * 3
            v.location = (x, -1.15, z + .10 * math.sin(t * 7.4 + x))
            v.rotation_quaternion = Quaternion((0, 0, 1), .25 * math.sin(t * 3.7 + x) - .1 * x) @ Quaternion((1, 0, 0), .10)

    def tomadaE(s, t):
        """As cores trocam na batida; a toalha voa, o cabelo cai e volta a pingar."""
        s.sobe_luz(2.5)
        s.liga(s.corpo)
        tz = TOTAL / FPS - 9.0                          # fim da cena = quadro 0
        troca = (("rosa", 0), ("salvia", .24), ("bege", .48), ("azul", .72), ("lilas", .96), ("rosa", 1.18))
        ts = 1.50
        cor, tc = [(c, a) for c, a in troca if t >= a - 1e-6][-1]
        r = t - tz                                      # tempo da cena A (negativo)
        if t < ts + .30:
            d = t - tc
            am = 1 - .10 * math.exp(-d * 12) * math.cos(d * 34)
            u, sol = clamp((t - ts) / .28), clamp((t - ts + .20) / .20)
            s.turbante(cor, 1 - suave(sol), 1 - sol, 6.2 * u * u, am + .1 * u, 1 - clamp(sol * 4), folga=.10 * sol)
        c = 1 - clamp((t - ts - .10) / .46)
        if t > ts:
            s.liga([s.fios])
            s.cabelo(c, r)
        if r > -.20:
            s.pinga(r)
        if t > ts + .30:                                # desce aberta no lugar do quadro 0
            u = clamp((t - ts - .22) / (tz - ts - .24))
            p, e = s.PAIRA
            pinta(s.tm, CORES["rosa"])
            h = 5.5 * (1 - sai(u, 2.6))
            s.aberta(r, p + Vector((0, 0, h + .07 * math.sin(4.2 * r))), Quaternion((0, 1, 0), .10 + .05 * math.sin(3.1 * r)) @ Quaternion((0, 0, 1), .18 + .10 * math.sin(2.6 * r) + 1.2 * (1 - sai(u, 2))), e)
        k = 1 - suave(clamp((t - 1.0) / 1.15))
        s.mira(-3 + 9 * k, 8 + 2 * k, 15.2 - 2.2 * k, (.55 * (1 - k), 0, 4.05 + .30 * k), 62, 0, .9, 2.6)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
