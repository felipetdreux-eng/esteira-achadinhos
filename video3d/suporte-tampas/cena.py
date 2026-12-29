"""Suporte de tampas, pratos e livros (12 pinos + base vazada) em 3D. Reusa ../prateleira/cena.py e ../alho/cena.py."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
from mathutils import Euler, Quaternion, Vector

_e = importlib.util.spec_from_file_location("prat3d", Path(__file__).resolve().parents[1] / "prateleira" / "cena.py")
P = importlib.util.module_from_spec(_e)
_e.loader.exec_module(P)
H, B, K = P.H, P.B, P.K
clamp, suave, sai, mat, obj, vazio, poe_malha = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, K.poe_malha

FPS = 30
TOTAL = 351
CORTES = [("A", 0.0), ("B", 2.3), ("C", 4.9), ("D", 6.2), ("E", 7.5)]
COMP, PROF, ESP, ZB, ZT, NP = 3.0, 1.5, .17, .34, 1.04, 7     # comprimento, fundo, espessura da lateral, vão, topo do pino, pinos por lado
PASSO = (COMP - .26) / (NP - 1)
YT = PROF / 2 - ESP                                           # face de dentro da lateral
V = dict(t0=.45, dt=.31, desl=.24, cai=.36, yf=.284, ye=1.796, pulo=.17, ze=1.6, r0=.999, r1=.517)     # queda da cena A (afinado pra tampa não atravessar tampa)
ZARM, HARM, WARM = 2.45, 1.75, 3.0                            # armário de parede
c_ = lambda r, z: (2 * r, 2 * r, r, z)
eul = lambda x, y, z: Euler((math.radians(x), math.radians(y), math.radians(z))).to_quaternion()


def materiais():
    M = {}
    M["cinza"] = mat("cinza", (.215, .225, .24), .36, Coat_Weight=.25, Coat_Roughness=.25)
    M["aco"] = mat("aco", (.60, .61, .63), .20, Metallic=.75, Coat_Weight=.3)
    M["vidro"] = mat("vidro", (.62, .78, .80), .03, Alpha=.26, Coat_Weight=1.0, Coat_Roughness=.02)
    for n, c in dict(azul=(.02, .16, .42), mostarda=(.78, .36, .02), menta=(.10, .50, .40), branco=(.84, .83, .80), creme=(.80, .66, .46), ceu=(.18, .46, .70), coral=(.80, .14, .07), marinho=(.012, .035, .11)).items():
        M["l_" + n] = mat("l_" + n, c, .16, Coat_Weight=.8, Coat_Roughness=.05)
        M["c_" + n] = mat("c_" + n, c, .55, Coat_Weight=.15)
    M["ouro"] = mat("ouro", (.86, .56, .20), .2, Metallic=.8)
    M["papel"] = mat("papel", (.86, .80, .68), .8)
    M["preto"] = mat("preto", (.015, .015, .018), .25, Coat_Weight=.6)
    M["tela"] = mat("tela", (.02, .10, .30), .08, Coat_Weight=1.0, Emission_Color=(.10, .42, .95, 1), Emission_Strength=.55)
    M["icone"] = mat("icone", (1, 1, 1), .4, Emission_Color=(1, 1, 1, 1), Emission_Strength=.9)
    M["gota"] = mat("gota", (.93, .97, 1.0), .02, Alpha=.30, Coat_Weight=1.0, Coat_Roughness=.0, Specular_IOR_Level=1.0)
    M["poca"] = mat("poca", (.90, .95, 1.0), .02, Alpha=.16, Coat_Weight=1.0, Coat_Roughness=.0, Specular_IOR_Level=1.0)
    M["arm"] = mat("arm", (.012, .050, .085), .42, Coat_Weight=.25)
    M["armd"] = mat("armd", (.022, .080, .125), .55)
    M["madeira"] = mat("mad", (.40, .19, .075), .45, Coat_Weight=.2)
    return M


# ---------------------------------------------------------------- produto
def contorno():
    """Lateral vista de frente: base reta com 7 pinos que afinam, topo redondo e vão em U."""
    b, a, rt, rv = .125, .078, .070, .085      # meia largura na base e no topo, raio do topo, raio do vão
    pts = [(-COMP / 2, 0)]
    for i in range(NP):
        x = -COMP / 2 + .13 + PASSO * i
        esq = -COMP / 2 if i == 0 else x - b
        dir_ = COMP / 2 if i == NP - 1 else x + b
        if i:
            pts += [(esq - rv + rv * math.sin(g), ZB + rv - rv * math.cos(g)) for g in [math.pi / 2 * .93 * k / 8 for k in range(9)]]
        pts += [(x - a + rt - rt * math.cos(g), ZT - rt + rt * math.sin(g)) for g in [math.pi / 2 * k / 7 for k in range(8)]]
        pts += [(x + a - rt + rt * math.sin(g), ZT - rt + rt * math.cos(g)) for g in [math.pi / 2 * k / 7 for k in range(8)]]
        if i < NP - 1:
            pts += [(dir_ + rv - rv * math.sin(g), ZB + rv - rv * math.cos(g)) for g in [math.pi / 2 * .93 * (1 - k / 8) for k in range(9)]]
    return pts + [(COMP / 2, 0)]


def malha_suporte(M):
    pts = contorno()
    V, F, n = [], [], len(pts)
    for l in (-1, 1):
        b0 = len(V)
        for lado in (0, 1):
            for x, z in pts:
                afina = .045 * clamp((z - ZB) / (ZT - ZB))      # a face de fora inclina pra dentro
                y = PROF / 2 - (afina if lado == 0 else ESP - afina * .4)
                V.append((x, l * y, z))
        q = [tuple(range(b0, b0 + n)), tuple(reversed(range(b0 + n, b0 + 2 * n)))]
        q += [(b0 + (j + 1) % n, b0 + j, b0 + n + j, b0 + n + (j + 1) % n) for j in range(n)]
        F += q if l < 0 else [tuple(reversed(f)) for f in q]
    o = obj("lados", V, F, M["cinza"], 40)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    t = H.caixas("travessas", [(l * (COMP / 2 - .085), 0, ZB / 2 - .005, .17, PROF - 2 * ESP + .06, ZB - .01) for l in (-1, 1)], M["cinza"], None)
    ms = []
    for p, w in ((o, .022), (t, .022)):
        m = p.modifiers.new("b", "BEVEL")
        m.width, m.segments, m.limit_method, m.angle_limit = w, 3, "ANGLE", math.radians(50)
        m.use_clamp_overlap = True
        m2 = p.modifiers.new("n", "WEIGHTED_NORMAL")
        m2.keep_sharp = False
        p.data.shade_smooth()
        ms.append(bpy.data.meshes.new_from_object(p.evaluated_get(bpy.context.evaluated_depsgraph_get())))
        bpy.data.objects.remove(p)
    return ms


class Coisa:
    """Peça que fica num vão: origem no centro da borda, eixo local z = de frente."""

    def __init__(s, nome, sup, vao, raio, inc=4.0, giro=0.0):
        s.r = vazio(nome, sup.r)
        s.r.rotation_mode = "QUATERNION"
        s.sup, s.vao, s.raio, s.inc = sup, vao, raio, inc
        s.x = -COMP / 2 + .13 + PASSO * (vao + .5)
        s.z = ZB + math.sqrt(max(0, raio * raio - YT * YT)) + .012
        s.giro = giro
        s.pivo = s.z - ZB

    def pecas(s):
        if not hasattr(s, "lista"):                              # guarda antes de entrar gota no prato
            s.lista = [o for o in s.r.children_recursive if o.type == "MESH"]
        return s.lista

    def q(s, inc):
        return Quaternion((0, 1, 0), math.radians(90 - inc)) @ Quaternion((0, 0, 1), math.radians(s.giro))

    def final(s, bamba=0.0):
        """Encostada no pino de trás; bamba em graus."""
        i = s.inc + bamba
        a = math.radians(i)
        return Vector((s.x + .03 - s.pivo * math.sin(a), 0, ZB + s.pivo * math.cos(a) + .012)), s.q(i)

    def poe(s, d, alto=0.0, cai=True, vis=True, h=2.4, g=26.0, forca=1.0):
        """d = tempo desde a chegada no vão. Antes disso, cai reto; depois quica e bamboleia."""
        tq = math.sqrt(2 * h / g)
        bamba = 0
        if d < 0 and cai:
            vis = vis and d > -tq
            alto += h - g / 2 * (tq + d) ** 2
            bamba = -s.inc * clamp(-d / .10)
        elif d >= 0 and cai:
            alto += max(0, 1.15 * d - 13 * d * d) * forca
            bamba = -s.inc * math.exp(-d * 7) + 3.2 * forca * math.exp(-d * 6) * math.sin(d * 26)
            bamba = min(bamba, 2.2)
        p, q = s.final(bamba)
        s.r.location, s.r.rotation_quaternion = p + Vector((0, 0, alto)), q
        s.r.scale = (1, 1, 1)
        for o in s.pecas():
            o.hide_render = not vis


class Suporte:
    def __init__(s, M, ms):
        s.r = vazio("sup")
        s.r.rotation_mode = "QUATERNION"
        s.p = [poe_malha("sup", m, None, s.r) for m in ms]
        s.it = []

    def poe(s, loc=(0, 0, 0), yaw=0.0, am=1.0, q=None):
        s.r.location, s.r.rotation_quaternion = loc, (q or Quaternion()) @ Quaternion((0, 0, 1), math.radians(yaw))
        s.r.scale = (1 / math.sqrt(am), 1 / math.sqrt(am), am)
        for o in s.p:
            o.hide_render = False


def tampa(M, sup, vao, R, cor):
    """Tampa de panela com aro, corpo abaulado e pegador em arco."""
    c = Coisa("tampa", sup, vao, R, giro=(vao * 37) % 50 - 25)
    vid = cor == "vidro"
    m = M["vidro"] if vid else M["aco"] if cor == "aco" else M["l_" + cor]
    ar = M["aco"]
    K.tubo("aro", [((R - .03) * math.cos(math.tau * k / 96), (R - .03) * math.sin(math.tau * k / 96), 0) for k in range(97)], .030, ar if vid or cor == "aco" else m, c.r)
    h = .17 * R + .02
    pf = [((R - .035) * math.cos(a), h * math.sin(a) ** .9 if a else 0) for a in [math.pi / 2 * k / 14 for k in range(14)]] + [(.02, h)]
    if vid:
        H.loft("domo", [c_(max(r, .02), z) for r, z in pf], m, c.r, tampa0=False, liso=180)
    else:
        H.loft("domo", [c_(max(r, .02), z) for r, z in pf] + [c_(max(r - .02, .015), z - .022) for r, z in reversed(pf)], m, c.r, tampa0=False, tampa1=False, liso=180)
    pg = M["aco"] if vid or cor == "aco" else M["ouro"]
    w = .20 * R + .05
    for l in (-1, 1):
        H.loft("pe", [c_(.045, h - .03), c_(.052, h - .015), c_(.052, h + .008), c_(.03, h + .02)], pg, c.r, liso=40).location.x = l * w
    K.tubo("alca", [(w * math.cos(a) * (1 + .0 * a), 0, h + .135 * math.sin(a) ** .6) for a in [math.pi * k / 20 for k in range(21)]], .030, pg, c.r)
    if vid:
        H.loft("respiro", [c_(.035, h - .06), c_(.035, h - .02), c_(.02, h - .015)], M["aco"], c.r, liso=40).location = (0, .52 * R, 0)
    return c


def prato(M, sup, vao, R, cor, filete="ouro"):
    c = Coisa("prato", sup, vao, R)
    f = .10
    p = [(.02, -f + .012), (.56, -f + .012), (.60, -f), (.63, -f), (.66, -f + .014), (.80, -.040), (.985, -.004), (1.0, .006), (.99, .016), (.97, .014), (.80, -.018), (.68, -f + .042), (.62, -f + .030), (.02, -f + .030)]
    H.loft("prato", [c_(max(.012, r * R), z) for r, z in p], M["l_" + cor], c.r, liso=180)
    if filete:
        K.tubo("filete", [(R * .985 * math.cos(math.tau * k / 96), R * .985 * math.sin(math.tau * k / 96), .011) for k in range(97)], .013, M[filete] if filete in M else M["l_" + filete], c.r)
    c.zface = lambda r: -f + .031 if r < .62 * R else -f + .031 + (r / R - .62) / .37 * (f - .015)
    return c


def livro(M, sup, vao, alt, cor, faixa, esp=.17, inc=3.0):
    """Lombada virada pra -y, em pé no vão."""
    c = Coisa("livro", sup, vao, 1.0, inc=inc)
    v = vazio("lv", c.r)
    v.rotation_mode = "QUATERNION"
    v.rotation_quaternion = Quaternion((0, 1, 0), math.radians(-90))      # desfaz o eixo de prato
    c.pivo, c.z = alt / 2, ZB + alt / 2
    L, e = 1.36, .018
    def ch(o, w=.010, n=2):
        m = o.modifiers.new("b", "BEVEL")
        m.width, m.segments = w, n
        return o
    ch(H.caixas("capa", [(esp / 2 - e / 2, 0, 0, e, L, alt), (-esp / 2 + e / 2, 0, 0, e, L, alt), (0, -L / 2 + e / 2, 0, esp, e, alt)], M["c_" + cor], v))
    H.caixas("miolo", [(0, .01, 0, esp - 2 * e + .002, L - .05, alt - .06)], M["papel"], v)
    H.caixas("faixas", [(0, -L / 2 - .001, z * alt, esp * .84, .006, w) for z, w in ((.36, .022), (.31, .022), (-.36, .05))], M[faixa], v)
    H.caixas("titulo", [(esp / 2 + .001, 0, .18 * alt, .006, L * .56, .05), (esp / 2 + .001, 0, .10 * alt, .006, L * .36, .035), (esp / 2 + .001, 0, -.30 * alt, .006, L * .22, .03)], M[faixa], v)
    return c


def tablet(M, sup, vao):
    c = Coisa("tablet", sup, vao, 1.0, inc=9)
    v = vazio("tv", c.r)
    v.rotation_mode = "QUATERNION"
    v.rotation_quaternion = Quaternion((0, 1, 0), math.radians(-90))
    alt, L = 1.95, 1.40
    c.pivo, c.z = alt / 2, ZB + alt / 2
    def placa(nome, w, h, r, x0, x1, m, y=0, z=0, ch=.006):
        V, F, n = [], [], 0
        for q, x in ((ch, x0), (0, x0 + ch), (0, x1 - ch), (ch, x1)):
            pp = B.rr(w - 2 * q, h - 2 * q, max(.004, r - q), 10)
            n = len(pp)
            V += [(x, a + y, b + z) for a, b in pp]
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(3) for j in range(n)]
        F += [tuple(reversed(range(n))), tuple(range(3 * n, 4 * n))]
        o = obj(nome, V, F, m, 40)
        o.parent = v
    placa("corpo", L, alt, .10, -.035, .035, M["preto"], ch=.015)
    placa("tela", L - .12, alt - .12, .05, .030, .038, M["tela"], ch=.002)
    placa("hora", .62, .20, .04, .036, .042, M["icone"], 0, .52, .001)
    for i in range(4):
        for j in range(3):
            placa("ic", .19, .19, .05, .036, .042, M[("c_coral", "c_mostarda", "c_menta", "icone", "c_ceu")[(i * 2 + j) % 5]], -.42 + .28 * i, .12 - .30 * j, .001)
    return c


def armario(M):
    W, A, D, e, z, y0 = WARM, HARM, 1.95, .11, ZARM, 1.2
    yc = y0 - D / 2
    L = [H.caixas("casco", [(-W / 2 - e / 2, yc, z + A / 2, e, D, A + 2 * e), (W / 2 + e / 2, yc, z + A / 2, e, D, A + 2 * e), (0, yc, z - e / 2, W, D, e), (0, yc, z + A + e / 2, W, D, e)], M["arm"], None),
         H.caixas("costas", [(0, y0 - .03, z + A / 2, W, .05, A)], M["armd"], None)]
    portas = []
    for l in (-1, 1):
        v = vazio("dob")
        v.rotation_mode = "XYZ"
        v.location = (l * (W / 2 + e), y0 - D, z + A / 2)
        w = W / 2 + e - .01
        L.append(H.caixas("porta", [(-l * w / 2, -.035, 0, w, .07, A + 2 * e)], M["arm"], v))
        L.append(H.caixas("almof", [(-l * w / 2, -.075, 0, w - .34, .02, A - .16)], M["armd"], v))
        L.append(K.tubo("puxador", [(-l * (w - .10), -.08, -.55), (-l * (w - .10), -.15, -.52), (-l * (w - .10), -.15, -.22), (-l * (w - .10), -.08, -.19)], .022, M["ouro"], v))
        portas.append((l, v))
    for o in L:
        if o.name.startswith(("casco", "porta", "almof")):
            m = o.modifiers.new("b", "BEVEL")
            m.width, m.segments = .014, 2
    return L, portas


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.185, .007, .078, 1)
    nt["Roughness"].default_value = .45
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .92, .96, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .40, .70), 170
    l["contra"].color, l["lado"].color = (1, .92, .95), (1, .96, .94)
    l["chave"].energy, l["frente"].energy = 540, 380


def bate(d, q=.10, a=9, w=32):
    return 1 - q * math.exp(-d * a) * math.cos(d * w) if d > 0 else 1


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        ms = malha_suporte(M)
        s.s1, s.s2, s.s3 = Suporte(M, ms), Suporte(M, ms), Suporte(M, ms)
        # vão 0 = fundo (grande) ... 5 = frente (pequena)
        s.tampas = [tampa(M, s.s1, i, R, c) for i, (R, c) in enumerate(((1.14, "vidro"), (1.06, "azul"), (.97, "aco"), (.89, "mostarda"), (.81, "vidro"), (.73, "menta")))]
        s.pratos = [prato(M, s.s2, i, R, c, f) for i, (R, c, f) in enumerate(((1.12, "ceu", "branco"), (1.12, "branco", "ouro"), (1.0, "coral", "branco"), (.90, "branco", "ouro"), (.82, "menta", "branco"), (.74, "branco", "ouro")))]
        s.livros = [tablet(M, s.s3, 0), livro(M, s.s3, 1, 1.86, "marinho", "ouro"), livro(M, s.s3, 2, 1.70, "coral", "c_branco"), livro(M, s.s3, 3, 1.78, "creme", "c_marinho"), livro(M, s.s3, 4, 1.56, "menta", "c_branco"), livro(M, s.s3, 5, 1.46, "mostarda", "c_marinho")]
        s.arm, s.portas = armario(M)
        # parede da cena A
        pf = [(-9, 0), (.7, 0)] + [(.7 + .5 * math.sin(a), .5 - .5 * math.cos(a)) for a in [math.pi / 2 * i / 10 for i in range(1, 11)]] + [(1.2, 16)]
        V = [(x, y, z + .002) for y, z in pf for x in (-16, 16)]
        s.parede = obj("parede", V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pf) - 1)], bpy.data.materials["fundo"], 180)
        # degraus da cena final
        s.deg = [H.caixas("degrau", [(0, y, z / 2, 4.3, 2.5, z)], M["arm"], None) for y, z in ((1.45, 1.15),)]
        for o in s.deg:
            m = o.modifiers.new("b", "BEVEL")
            m.width, m.segments = .04, 3
        # água
        rnd = random.Random(8)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1)
        o = bpy.context.object
        bola = o.data
        bola.shade_smooth()
        bola.materials.append(M["gota"])
        bpy.data.objects.remove(o)
        s.chuva = [dict(o=poe_malha("chuva", bola, None, None), x=rnd.uniform(-1.35, 1.35), y=rnd.uniform(-.8, .8), f=rnd.random(), r=rnd.uniform(.016, .034), v=rnd.uniform(.9, 1.1)) for _ in range(120)]
        s.pingo = [dict(o=poe_malha("pingo", bola, None, None), x=rnd.uniform(-1.2, 1.2), y=rnd.uniform(-.45, .45), f=rnd.random(), r=rnd.uniform(.016, .03)) for _ in range(40)]
        s.salpico = [dict(o=poe_malha("salpico", bola, None, None), k=rnd.randrange(6), a=rnd.gauss(0, .75), f=rnd.random(), vx=rnd.uniform(-.9, .9), vy=rnd.uniform(-.6, .6), vz=rnd.uniform(1.0, 2.4), r=rnd.uniform(.009, .019)) for _ in range(90)]
        s.escorre = []
        for c in s.pratos:
            c.pecas()
        for i in range(230):
            k = 5 if i % 3 == 0 else i % 6
            c = s.pratos[k]
            s.escorre.append(dict(o=poe_malha("escorre", bola, None, c.r), c=c, y=rnd.uniform(-.9, .9) * c.raio, z=rnd.uniform(-.6, 1.0) * c.raio, v=rnd.choice((0, 0, .05, .5, .9)) * rnd.uniform(.7, 1.3), t=rnd.uniform(-.8, .7), r=rnd.uniform(.016, .042)))
        # poças
        s.poca = []
        for x, y, r in ((.15, -.15, 1.0), (-1.3, -1.25, .30), (1.2, -1.30, .24), (1.95, -.2, .20), (.3, -1.55, .16)):
            n, V, F = 72, [], []
            fz = [rnd.uniform(0, 6) for _ in range(3)]
            pr = [(.0, .024), (.5, .024), (.86, .022), (.95, .017), (1.0, .004)]
            for q, z in pr[1:]:
                for j in range(n):
                    a = math.tau * j / n
                    k = r * q * (1 + .10 * math.sin(2 * a + fz[0]) + .07 * math.sin(3 * a + fz[1]) + .035 * math.sin(7 * a + fz[2]))
                    V.append((1.45 * k * math.cos(a), k * math.sin(a), z))
            F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(3) for j in range(n)] + [tuple(reversed(range(n)))]
            F = [tuple(reversed(f)) for f in F]
            o = obj("poca", V, F, M["poca"], 180)
            o.location = (x, y, .003)
            s.poca.append(o)
        s.tudo = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "fundo"]

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        bpy.data.objects["topo"].location.y = -2.2 if nome == "A" else .8     # a parede da cena A cortava a luz
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=2.0):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    # ------------------------------------------------ cena A
    YAW, RK = -34, Vector((0, -2.55, 0))

    def tomadaA(s, t):
        """Porta aberta, a torre de tampas desaba do armário e cada uma cai no seu vão."""
        s.liga([*s.arm, s.parede])
        for l, v in s.portas:
            v.rotation_euler = (0, 0, l * math.radians(((100 if l < 0 else 108) + 5 * math.exp(-t * 3) * math.sin(t * 9 + .8))))
        ja = [t - (V['t0'] + V['dt'] * k) for k in range(6) if t > V['t0'] + V['dt'] * k]
        ult = min(ja) if ja else 0
        am = 1 - .035 * math.exp(-ult * 12) * math.cos(ult * 36) if ult > 0 else 1
        s.s1.poe(s.RK, s.YAW, am)
        qr = Quaternion((0, 0, 1), math.radians(s.YAW))
        iq = qr.inverted()
        z = ZARM + .05
        for i in range(6):                                  # i = vão; empilhadas da maior (baixo) pra menor
            c = s.tampas[i]
            for o in c.pecas():
                o.hide_render = False
            k = 5 - i                                       # ordem de saída: a de cima primeiro
            cheg = V['t0'] + V['dt'] * k
            desl, cai = V['desl'], V['cai']
            ini = cheg - cai - desl
            # pose na torre (mundo)
            bal = .05 * math.sin(t * 7 + i) * clamp((t - ini + .5) / .5) * (i / 5)
            p0 = Vector(((-1) ** i * .13 + bal * .6, .12 - .05 * i, z + .235 * i))
            q0 = eul((-1) ** i * 2.5, 3.5 * (-1) ** (i // 2), 40 * i)
            pf, qf = c.final(-c.inc)
            if t < ini:
                pw, qw = p0, q0
            elif t < cheg:
                u = clamp((t - ini) / desl)
                w = clamp((t - ini - desl) / cai)
                fim = s.RK + qr @ pf
                y = p0.y + (fim.y - p0.y) * (clamp((t - ini) / (desl + cai * V['yf'])) ** V['ye'])
                x = p0.x + (fim.x - p0.x) * suave(clamp((t - ini - desl * .55) / (cai * .85)))
                zz = p0.z + (V['pulo'] + (.14 if i == 0 else 0)) * math.sin(math.pi * clamp((t - ini) / (desl * 1.3)))  + (fim.z - p0.z) * w ** V['ze']
                pw = Vector((x, y, zz))
                qw = q0.slerp(qr @ qf, suave(clamp((t - ini - desl * V['r0']) / (desl * (1 - V['r0']) + cai * V['r1']))))
            if t < cheg:
                c.r.location, c.r.rotation_quaternion, c.r.scale = iq @ (pw - s.RK), iq @ qw, (1, 1, 1)
            else:
                c.poe(t - cheg)
        k = suave(t / 2.3)
        tr = .035 * math.exp(-ult * 14) * math.sin(ult * 80) if ult > 0 else 0
        s.mira(9 - 5 * k, 7 + 2 * k, 16.7 - 1.3 * k, (.03, -1.2, 1.86 - .12 * k + tr), 62, 0, 1.2, 2.8)

    # ------------------------------------------------ cena B
    def tomadaB(s, t):
        """Suporte vazio cai e gira; as tampas entram em rajada; uma sobe, dá uma volta e volta pro lugar."""
        ti = .20
        d = t - ti
        h = 2.0 * (1 - clamp(t / ti) ** 2) if t < ti else max(0, 1.5 * d - 13 * d * d) if d < .116 else 0
        chega = [1.0 + .10 * i for i in range(6)]
        am = bate(d, .10) if d > 0 else 1
        for c in chega:
            am -= .02 * math.exp(-(t - c) * 14) * math.cos((t - c) * 38) if t > c else 0
        yaw = -75 + 48 * suave(t / 1.15) - 5 * t
        s.s1.poe((0, 0, h), yaw, am)
        for i, c in enumerate(s.tampas):
            c.poe(t - chega[i], h=3.0)
            if i == 3 and t > 1.72:
                u = clamp((t - 1.72) / .74)
                p, q = c.final(-c.inc * clamp(u * 12))
                if u < 1:
                    sobe = suave(u / .42) if u < .42 else 1 - clamp((u - .50) / .50) ** 2.2
                    g = suave((u - .27) / .42)
                    c.r.location = p + Vector((0, 0, 2.10 * sobe))
                    c.r.rotation_quaternion = Quaternion((0, 0, 1), math.tau * g) @ q
                else:
                    c.poe(t - 1.72 - .74)
        k = suave(t / 2.6)
        q = suave((t - .7) / .7)
        tr = .05 * math.exp(-max(0, d) * 10) * math.sin(d * 85) if d > 0 else 0
        s.mira(-4 + 14 * k, 25 - 9 * k, 10.8 + .9 * q, (0, 0, .50 + .50 * q + tr), 62, 0, .5, 1.6)

    # ------------------------------------------------ cena C
    def tomadaC(s, t):
        """Pratos molhados em pé: a água escorre e passa pela base vazada."""
        yaw = -38 + 9 * t
        s.s2.poe((0, 0, 0), yaw)
        for c in s.pratos:
            c.poe(5)
        qr = Quaternion((0, 0, 1), math.radians(yaw))
        for g in s.chuva:
            T = .62 / g["v"]
            tt = t + .3 + g["f"] * T
            ph = tt / T % 1
            if math.floor(tt / T) * T - g["f"] * T > .75:
                continue
            z = 5.0 - 5.6 * ph * (.55 + .45 * ph)
            i = clamp((g["x"] + COMP / 2 - .13) / PASSO, 0, 5.99)
            c = s.pratos[int(i)]
            raio2 = c.raio ** 2 - g["y"] ** 2
            lim = c.z + math.sqrt(raio2) if raio2 > 0 else .05
            if z < lim:
                continue
            g["o"].hide_render = False
            g["o"].location = qr @ Vector((g["x"], g["y"], z))
            g["o"].scale = (g["r"] * .72, g["r"] * .72, g["r"] * 2.6)
        for g in s.salpico:
            T = .34
            tt = t + g["f"] * T
            e = tt % T
            if tt - e > .85:
                continue
            c = s.pratos[g["k"]]
            a = clamp(g["a"], -1.1, 1.1)
            p = Vector((c.x + g["vx"] * e, math.sin(a) * c.raio + (g["vy"] + math.sin(a) * .8) * e, c.z + math.cos(a) * c.raio + .03 + g["vz"] * e - 7 * e * e))
            g["o"].hide_render = False
            g["o"].location, g["o"].scale = qr @ p, (g["r"],) * 3
        for g in s.pingo:
            T = .20
            tt = t + g["f"] * T
            e = tt % T
            z = .30 - 13 * e * e
            if z < .03:
                continue
            g["o"].hide_render = False
            g["o"].location, g["o"].scale = qr @ Vector((g["x"], g["y"], z)), (g["r"], g["r"], g["r"] * 1.5)
        for g in s.escorre:
            e = t - g["t"]
            if e < 0:
                continue
            c = g["c"]
            z = g["z"] - g["v"] * (e + .06 * math.sin(e * 17 + g["y"] * 9))
            r = math.hypot(g["y"], z)
            if r > .93 * c.raio:
                continue
            nasce = min(1, e / .08)
            # no prato em pé, "pra baixo" é +x local
            g["o"].hide_render = False
            g["o"].location = (-z, g["y"], c.zface(r) + .003)
            rr = g["r"] * nasce
            g["o"].scale = (rr * (1 + .9 * min(1, g["v"])), rr, rr * .55)
        for o, esc in zip(s.poca, (1, .9, 1, .8, 1)):
            o.hide_render = False
            k = .62 + .38 * suave((t + .25) / 1.4)
            o.scale = (k * esc, k * esc, 1)
        k = suave(t / 1.5)
        s.mira(12 - 8 * k, 17 - 3 * k, 11.4 - .6 * k, (-.05, 0, .92), 62, 0, 1.0, 1.8)

    # ------------------------------------------------ cena D
    def tomadaD(s, t):
        """Na mesa: tablet e livros caem em fila."""
        ch = [.14 + .125 * i for i in range(6)]
        am = 1
        for c in ch:
            am -= .03 * math.exp(-(t - c) * 13) * math.cos((t - c) * 36) if t > c else 0
        s.s3.poe((0, 0, 0), -45 + 14 * suave(t / 1.4), am)
        for c, x in zip(s.livros, ch):
            c.poe(t - x, h=2.8)
        k = suave(t / 1.4)
        s.mira(4 + 6 * k, 19 - 4 * k, 11.5 - .5 * k, (0, 0, .85), 62, 0, .8, 1.8)

    # ------------------------------------------------ cena E
    def tomadaE(s, t):
        """Degrau com dois suportes: tudo entra no ritmo e pula em onda."""
        s.liga(s.deg)
        for n, (sp, its, (y, z)) in enumerate(((s.s2, s.pratos, (1.45, 1.15)), (s.s1, s.tampas, (-1.2, 0)))):
            ts = .16 + .14 * n
            d = t - ts
            tq = .36
            h = 2.6 * (1 - clamp((d + tq) / tq) ** 2) if d < 0 else max(0, 1.2 * d - 13 * d * d) if d < .093 else 0
            ch = [.62 + .30 * n + .085 * i for i in range(6)]
            am = bate(d, .08)
            for c in ch:
                am -= .02 * math.exp(-(t - c) * 14) * math.cos((t - c) * 38) if t > c else 0
            sp.poe((0, y, z + h), -30 + 3 * math.sin(t * 1.1 + n), am)
            if d < -tq:
                for o in sp.p:
                    o.hide_render = True
            for i, c in enumerate(its):
                pulo, mx = 0, 0
                for tb in (2.0, 3.0):
                    e = t - tb - .09 * i - .16 * n
                    if 0 < e < .40:
                        pulo = .42 * math.sin(math.pi * e / .40)
                    elif .40 <= e:
                        mx = e - .40
                if pulo or mx:
                    if pulo:
                        c.poe(5, alto=pulo)
                    else:
                        p, q = c.final(1.6 * math.exp(-mx * 7) * math.sin(mx * 26))
                        c.r.location, c.r.rotation_quaternion = p, q
                        s.liga(c.pecas())
                else:
                    c.poe(t - ch[i], h=2.6)
        k = sai(t / 4.2, 1.4)
        s.mira(20 - 26 * k, 13 - 1 * k, 17.0 - .9 * k, (-.08, 0, 1.42), 62, 0, 1.2, 3.2)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
