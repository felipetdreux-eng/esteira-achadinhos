"""Carrinho organizador de 4 andares com rodinhas em 3D. Reusa ../prateleira-pia/cena.py (frasco, rolo) e ../prateleira/cena.py (roupa, planta)."""
import importlib.util
import math
import random
from pathlib import Path

import bpy
from mathutils import Euler, Quaternion, Vector

_e = importlib.util.spec_from_file_location("pratpia", Path(__file__).resolve().parents[1] / "prateleira-pia" / "cena.py")
R = importlib.util.module_from_spec(_e)
_e.loader.exec_module(R)
P, H, B, K = R.P, R.H, R.B, R.K
clamp, suave, sai, mat, obj, vazio, Item, chanfra, batida = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio, P.Item, R.chanfra, R.batida

FPS = 30
TOTAL = 330
CORTES = [("A", 0.0), ("B", 3.0), ("C", 5.6), ("D", 6.5), ("E", 7.5), ("F", 9.0)]
W, D, ALT, PASSO = 2.0, 1.22, .36, .98            # bandeja: largura, fundo, altura; distância entre andares
TZ = [.36 + PASSO * i for i in range(4)]          # base de cada bandeja
PX, PY = W / 2 - .045, D / 2 - .045               # colunas nos cantos
PISO = .045
RODA = .135
c_ = lambda r, z: (2 * r, 2 * r, r, z)
V = Vector
QX, QY, QZ = (lambda a: Quaternion((1, 0, 0), a)), (lambda a: Quaternion((0, 1, 0), a)), (lambda a: Quaternion((0, 0, 1), a))
TB, G = .85, 45.0                                 # batida na cadeira; gravidade dos voos
CAD = V((-1.05, .0, 0))
ASSENTO = 1.76


def materiais():
    M = R.materiais()
    M["plast"] = mat("plast", (.80, .80, .79), .30, Coat_Weight=.35, Coat_Roughness=.15)
    M["furo"] = mat("furo", (.20, .19, .20), .7)
    M["pneu"] = mat("pneu", (.022, .022, .025), .42, Coat_Weight=.2)
    M["cubo"] = mat("cubor", (.10, .10, .11), .35, Coat_Weight=.3)
    M["pag"] = mat("pag", (.84, .78, .66), .8)
    for n, c in dict(petroleo=(.0, .13, .16), mostarda=(.72, .33, .02), marinho=(.015, .04, .15), coral=(.78, .13, .05), gelo=(.80, .80, .76), folha=(.05, .24, .09), ceu=(.10, .36, .62)).items():
        M["b_" + n] = mat("b_" + n, c, .42, Coat_Weight=.35, Coat_Roughness=.2)
    M["ouro"] = mat("ouro", (.86, .56, .20), .3, Metallic=.6)
    M["maq"] = mat("maq", (.74, .76, .78), .28, Coat_Weight=.4)
    M["maqe"] = mat("maqe", (.05, .06, .08), .10, Coat_Weight=1.0)
    M["cromo"] = mat("cromo", (.55, .56, .58), .18, Metallic=.7, Coat_Weight=.5)
    M["gel"] = mat("gel", (.0, .16, .19), .30, Coat_Weight=.6, Coat_Roughness=.1)
    return M


class Carro:
    def __init__(s, M, nome):
        s.r = vazio(nome)
        s.t, s.rod = [], []
        q = lambda x, z: (W - 2 * x, D - 2 * x, .17 - x * .5, z)
        for k in range(4):
            v = vazio("andar", s.r)
            H.loft("band", [q(.07, 0), q(.045, .02), q(.012, ALT - .06), q(-.012, ALT - .045), q(-.012, ALT - .008), q(-.004, ALT), q(.026, ALT), q(.034, ALT - .012), q(.06, PISO + .06), q(.09, PISO + .012), q(.14, PISO)], M["plast"], v, liso=50)
            # flores furadas no fundo
            Vv, F = [], []
            for i in range(9):
                for j in range(5):
                    x, y = (i - 4) * .185 + (.09 if j % 2 else -.0) - .045, (j - 2) * .185
                    for p in range(4):
                        a = math.pi / 4 + math.pi / 2 * p
                        cx, cy, b = x + .036 * math.cos(a), y + .036 * math.sin(a), len(Vv)
                        for g in range(10):
                            u, w = .026 * math.cos(math.tau * g / 10), .012 * math.sin(math.tau * g / 10)
                            Vv.append((cx + u * math.cos(a) - w * math.sin(a), cy + u * math.sin(a) + w * math.cos(a), PISO + .002))
                        F.append(tuple(range(b, b + 10)))
            obj("furos", Vv, F, M["furo"], 0).parent = v
            for lx in (-1, 1):
                for ly in (-1, 1):
                    x, y = lx * PX, ly * PY
                    H.loft("manga", [c_(.080, -.03), c_(.094, -.02), c_(.099, ALT + .012), c_(.090, ALT + .025)], M["plast"], v, liso=40).location = (x, y, 0)
                    if k:
                        H.loft("poste", [c_(.076, -PASSO + ALT + .03), c_(.076, -.02)], M["plast"], v, liso=60).location = (x, y, 0)
            if k == 3:                             # alça em arco de cada lado
                for lx in (-1, 1):
                    h, r = .50, .20
                    pts = [(lx * PX, -PY, ALT), (lx * PX, -PY, ALT + h - r)]
                    pts += [(lx * PX, -PY + r - r * math.cos(a), ALT + h - r + r * math.sin(a)) for a in [math.pi / 2 * i / 10 for i in range(1, 11)]]
                    pts += [(x, -y, z) for x, y, z in reversed(pts)]
                    K.tubo("alca", pts, .078, M["plast"], v)
            v.location.z = TZ[k]
            s.t.append(v)
        for lx in (-1, 1):
            for ly in (-1, 1):
                v = vazio("rodizio", s.t[0])
                v.location = (lx * (PX - .03), ly * (PY - .03), 0)
                H.loft("pino", [c_(.05, -.07), c_(.05, .0)], M["cromo"], v)
                H.loft("capa", [(.16, .22, .05, -.20), (.19, .25, .07, -.17), (.19, .24, .08, -.10), (.13, .14, .06, -.055)], M["pneu"], v, liso=50)
                e = vazio("eixo", v)
                e.location = (0, .06, RODA - TZ[0])
                for l in (-1, 1):
                    o = H.loft("roda", [c_(.10, -.035), c_(RODA - .012, -.035), c_(RODA, -.022), c_(RODA, .022), c_(RODA - .012, .035), c_(.10, .035)], M["pneu"], e, liso=35)
                    o.rotation_euler = Euler((0, math.radians(90), 0))
                    o.location.x = l * .115
                    H.caixas("raio", [(l * .152, 0, 0, .012, .17, .035), (l * .152, 0, 0, .012, .035, .17)], M["cubo"], e)
                    o = H.loft("calota", [c_(.045, -.012), c_(.04, .012)], M["cromo"], e, liso=35)
                    o.rotation_euler = Euler((0, math.radians(90), 0))
                    o.location.x = l * .155
                s.rod.append((v, e))
        s.p_ = [o for o in s.r.children_recursive if o.type == "MESH"]

    def pecas(s):
        return s.p_

    def poe(s, loc=(0, 0, 0), yaw=0.0, vira=0.0, rola=0.0, q=None):
        for o in s.p_:
            o.hide_render = False
        s.r.location, s.r.rotation_quaternion = loc, (q or Quaternion()) @ QZ(yaw)
        for k, v in enumerate(s.t):
            v.location, v.rotation_quaternion = (0, 0, TZ[k]), Quaternion()
        for i, (v, e) in enumerate(s.rod):
            v.rotation_quaternion = QZ((vira[i] if isinstance(vira, (list, tuple)) else vira) - yaw)
            e.rotation_quaternion = QX(rola)


def livro(M, cor, alt, esp, fx):
    """Em pé, lombada virada pra -y, base em z=0."""
    it = Item("livro")
    L, e = .86, .016
    chanfra(H.caixas("capa", [(esp / 2 - e / 2, 0, alt / 2, e, L, alt), (-esp / 2 + e / 2, 0, alt / 2, e, L, alt), (0, -L / 2 + e / 2, alt / 2, esp, e, alt)], M["b_" + cor], it.r), .006, 2)
    H.caixas("miolo", [(0, .015, alt / 2, esp - 2 * e + .002, L - .05, alt - .04)], M["pag"], it.r)
    H.caixas("faixa", [(0, -L / 2 - .001, alt * z, esp * .8, .005, w) for z, w in ((.82, .03), (.76, .012), (.18, .05))], M[fx], it.r)
    H.caixas("tit", [(l * (esp / 2 + .001), -.02, alt * .66, .004, L * .55, .06) for l in (-1, 1)] + [(l * (esp / 2 + .001), -.02, alt * .52, .004, L * .35, .03) for l in (-1, 1)], M[fx], it.r)
    it.esp, it.alt = esp, alt
    return it


def lapis(M):
    it = Item("lapis")
    H.loft("copo", [c_(.15, 0), c_(.165, .012), c_(.175, .36), c_(.168, .37), c_(.160, .355), c_(.150, .04)], M["l_mostarda"], it.r, liso=50)
    rnd = random.Random(2)
    for i, c in enumerate(("coral", "ceu", "folha", "marinho", "coral", "gelo")):
        a = math.tau * i / 6 + .3
        p0, p1 = V((-.05 * math.cos(a), -.05 * math.sin(a), .05)), V((.17 * math.cos(a), .17 * math.sin(a), .62 + rnd.uniform(-.05, .10)))
        d = (p1 - p0).normalized()
        K.tubo("lp", [tuple(p0), tuple(p1)], .024, M["b_" + c], it.r)
        K.tubo("pt", [tuple(p1), tuple(p1 + d * .07)], .023, M["pag"], it.r, .004)
    return it


def cadeira(M):
    """Cadeira de madeira com roupa jogada no encosto."""
    c = vazio("cadeira")
    m = M["madeira"]
    a = ASSENTO
    H.loft("ass", [(1.56, 1.42, .16, a - .13), (1.62, 1.48, .18, a - .11), (1.62, 1.48, .18, a - .02), (1.56, 1.42, .16, a)], m, c, liso=45)
    for lx in (-1, 1):
        K.tubo("perna", [(lx * .66, -.58, a - .10), (lx * .74, -.68, 0)], .075, m, c, .05)
        K.tubo("perna", [(lx * .66, .60, a - .10), (lx * .74, .78, 0)], .075, m, c, .05)
        K.tubo("enc", [(lx * .68, .62, a - .05), (lx * .70, .70, a + .9), (lx * .70, .80, a + 1.75)], .068, m, c)
        K.tubo("trav", [(lx * .70, -.63, .75), (lx * .70, .69, .75)], .040, m, c)
    for z, y in ((a + 1.62, .785), (a + 1.10, .725), (a + .60, .672)):
        chanfra(H.caixas("ripa", [(0, y, z, 1.40, .07, .26)], m, c), .03)
    for x0, cor, w, fr, tr, sem in ((-.30, "azul", .74, .95, .70, 1), (.36, "verde", .56, 1.20, .5, 5)):
        rnd = random.Random(sem)
        f = [rnd.uniform(0, 6) for _ in range(4)]
        z0, r, yb = a + 1.77, .075, .785
        cam = [(yb - r - .035 - .05 * (i / 16), z0 - fr * (1 - i / 16) - 0) for i in range(16)]
        cam += [(yb - r * math.cos(g) * 1.3, z0 + r * math.sin(g)) for g in [math.pi * i / 10 for i in range(11)]]
        cam += [(yb + r + .035, z0 - tr * i / 10) for i in range(1, 11)]
        nv, Vv = 34, []
        for i, (y, z) in enumerate(cam):
            solto = clamp((z0 - z) / .5)
            for j in range(nv + 1):
                u = 2 * j / nv - 1
                dob = (.055 * math.sin(u * 7 + f[0]) + .025 * math.sin(u * 15 + f[1])) * solto
                Vv.append((x0 + u * w / 2 * (1 - .05 * solto) + .03 * math.sin(z * 4 + f[2]) * solto, y - abs(dob) - dob * .4 * (1 if y < yb else -1) if y < yb else y + abs(dob), z + (.06 * math.sin(u * 3 + f[3]) * solto if i in (0, len(cam) - 1) else 0)))
        o = obj("pano", Vv, [(i * (nv + 1) + j, i * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j) for i in range(len(cam) - 1) for j in range(nv)], M["r_" + cor], 180)
        o.modifiers.new("s", "SOLIDIFY").thickness = .035
        o.modifiers.new("u", "SUBSURF").render_levels = 1
        o.parent = c
    return c


def canto(M):
    """Máquina de lavar e geladeira com um vão no meio."""
    L = []
    x = -.80 - 1.15
    L.append(chanfra(H.caixas("maq", [(x, 0, 1.72, 2.30, 2.3, 3.3)], M["maq"], None), .07, 4))
    L.append(chanfra(H.caixas("painel", [(x, -1.16, 3.08, 2.1, .04, .38)], M["l_branco"], None), .015))
    for r0, r1, y, m in ((.80, .62, -1.20, "cromo"), (.64, .0, -1.17, "maqe")):
        n, Vv = 64, []
        pf = [(r0, 0), (r0, -.05), ((r0 + r1) / 2, -.09), (max(r1, .01), -.06), (max(r1, .01), 0)]
        for r, dy in pf:
            Vv += [(x + r * math.cos(math.tau * i / n), y + dy, 1.62 + r * math.sin(math.tau * i / n)) for i in range(n)]
        L.append(obj("porta", Vv, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(4) for i in range(n)], M[m], 50))
    for dx, r in ((.75, .11), (.42, .07)):
        o = H.loft("botao", [c_(r, 0), c_(r, .06), c_(r - .02, .075)], M["cromo"], None, liso=40)
        o.rotation_euler, o.location = Euler((math.radians(90), 0, 0)), (x + dx, -1.18, 3.08)
        L.append(o)
    L.append(H.caixas("visor", [(x - .45, -1.185, 3.08, .60, .01, .17)], M["maqe"], None))
    x = .80 + 1.2
    L.append(chanfra(H.caixas("gel", [(x, .06, 1.75, 2.4, 2.2, 3.28), (x, .06, 4.42, 2.4, 2.2, 1.96)], M["gel"], None), .08, 4))
    L.append(K.tubo("pux", [(x - .92, -1.04, 2.0), (x - .92, -1.17, 2.06), (x - .92, -1.17, 2.95), (x - .92, -1.04, 3.0)], .035, M["cromo"], None))
    L.append(K.tubo("pux", [(x - .92, -1.04, 3.72), (x - .92, -1.17, 3.78), (x - .92, -1.17, 4.4), (x - .92, -1.04, 4.46)], .035, M["cromo"], None))
    return L


def estudio():
    B.estudio()
    nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
    nt["Base Color"].default_value = (.215, .026, .080, 1)
    nt["Roughness"].default_value = .5
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = (1, .92, .95, 1), .5
    l = bpy.data.lights
    l["halo"].color, l["halo"].energy = (1, .62, .78), 330
    l["contra"].color, l["lado"].color = (1, .92, .94), (.96, .96, 1)
    l["chave"].energy, l["frente"].energy = 560, 300
    for o in bpy.data.objects:                    # cena alta: luz sobe junto
        if o.type == "LIGHT" and o.name != "halo":
            o.location.z += 1.6
            o.location.x *= 1.15


def arco(p0, p1, T, t, g=G):
    """Voo balístico de p0 a p1 em T segundos; no chão da chegada, junta no fim."""
    u = t / T
    h = sai(u, 1.7)
    vz = (p1.z - p0.z) / T + g * T / 2
    return V((p0.x + (p1.x - p0.x) * h, p0.y + (p1.y - p0.y) * h, p0.z + vz * t - g * t * t / 2))


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        estudio()
        s.cam = B.camera()
        s.c1, s.c2 = Carro(M, "c1"), Carro(M, "c2")
        s.cad = cadeira(M)
        s.cadp = [o for o in s.cad.children_recursive if o.type == "MESH"]
        s.canto = canto(M)
        s.it = []                                  # it, andar, lugar no andar, giro, lugar na cadeira, giro, chegada, escala
        I = QZ(0)

        def poe(it, k, p1, q1, p0, q0, T, esc=1.0, **e):
            s.it.append(dict(it=it, k=k, p1=V(p1) + V((0, 0, PISO + .004)), q1=q1, p0=V(p0) + V((0, 0 if e.get("frente") else .15, 0)), q0=q0, T=T, esc=esc, **e))
        et = .84
        ht = .183 * et
        cores = ("azul", "creme", "verde", "branco"), ("creme", "terra", "branco", "azul")
        for l in (0, 1):
            for j in range(4):
                x = (-.45, .45)[l]
                poe(P.roupa(M, cores[l][j], sem=3 * l + j), 0, (x, 0, ht * j), I, ((-.40, .42)[l], -.12, ASSENTO + ht * j), QZ((.05, -.06)[l] * (1 if j % 2 else -1)), .40 + .045 * j + .02 * l, et)
        topo = ASSENTO + ht * 4 + .012
        x, z = -.80, topo
        zs = []
        for i, (cor, alt, esp, fx) in enumerate((("petroleo", .78, .20, "ouro"), ("mostarda", .70, .15, "b_gelo"), ("marinho", .80, .22, "ouro"), ("gelo", .74, .16, "b_coral"), ("coral", .66, .19, "b_gelo"), ("folha", .78, .16, "ouro"), ("ceu", .72, .21, "b_gelo"), ("marinho", .64, .14, "b_mostarda"))):
            b = livro(M, cor, alt, esp, fx)
            x += esp / 2
            # deitado: capa pra cima, lombada pra frente
            q0 = QZ((.16, -.30, .10, .38, -.20, .26, -.42, .2)[i]) @ QY(math.radians(90))
            of = V((-alt / 2, 0, esp / 2))
            off = (.0, .10, -.06, .08, -.12, .06, -.10, .04)[i]
            poe(b, 1, (x, .02, 0), I, V((-.42 + off, -.10, z)) + QZ((.16, -.30, .10, .38, -.20, .26, -.42, .2)[i]) @ of, q0, .74 + .03 * i, 1.0, livro=i)
            z += esp + .004
            x += esp / 2 + .012
        poe(P.louca(M, "planta", "branco"), 3, (-.50, .03, 0), I, (-.45, -.08, z), I, 1.33, 1.12)
        rl = 1.18
        poe(R.rolo(M), 2, (-.66, .02, 0), I, (.31, .07, topo), I, 1.05, rl)
        poe(R.rolo(M), 2, (-.27, .02, 0), I, (.70, .07, topo), I, 1.08, rl)
        fe = 1.18
        poe(R.frasco(M, "ceu", True), 2, (.085, .02, 0), QZ(.0), (.32, -.27, topo), QZ(.2), 1.11, fe)
        poe(R.frasco(M, "mostarda"), 2, (.415, .0, 0), QZ(0), (.67, -.27, topo), QZ(-.1), 1.14, fe)
        poe(R.frasco(M, "menta"), 2, (.742, .0, 0), QZ(0), (.70, .07, topo + .578), QZ(-.2), 1.17, fe, solto=1)
        poe(P.louca(M, "caneca", "azul"), 3, (.18, -.08, 0), QZ(-.7), (.31, .07, topo + .575), QZ(.9), 1.39, 1.15)
        poe(lapis(M), 3, (.62, .05, 0), QZ(0), (.46, -.52, ASSENTO + .004), I, 1.45, 1.1, frente=1)
        s.tudo = [*s.c1.pecas(), *s.c2.pecas(), *s.cadp, *s.canto, *[o for d in s.it for o in d["it"].pecas()]]
        s.pk = [d["it"].pecas() for d in s.it]

    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, perto=.6, f=2.4):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = dist - perto
        s.cam.data.dof.aperture_fstop = f

    def solta(s, i, p, q, am=1.0):
        for o in s.pk[i]:
            o.hide_render = False
        d = s.it[i]
        d["it"].r.location, d["it"].r.rotation_quaternion = p, q
        e = d["esc"]
        d["it"].r.scale = (e / math.sqrt(am), e / math.sqrt(am), e * am)

    def carga(s, loc, yaw, inc=(0, 0), pulo=None, so=None):
        """Tudo no lugar dentro do carrinho; inc = inclinação (eixo x, eixo y do mundo); pulo(k, i) = (altura, amasso)."""
        qc = QZ(yaw)
        for i, d in enumerate(s.it):
            if so is not None and d["k"] not in so:
                continue
            h, am = pulo(d["k"], i) if pulo else (0, 1)
            q = (QX(inc[0]) @ QY(inc[1])) if d["k"] in (2, 3) else Quaternion()
            z = abs(inc[0]) * .12 + abs(inc[1]) * .16 if d["k"] in (2, 3) else 0
            s.solta(i, V(loc) + qc @ (d["p1"] + V((0, 0, TZ[d["k"]]))) + V((0, 0, h + z)), q @ qc @ d["q1"], am)

    # ------------------------------------------------ bagunça na cadeira (vale pra t negativo: fim do vídeo)
    YC = math.radians(-14)

    def torto(s, t):
        return .075 * math.sin(6.2 * t + .4) + .05 * suave(t / TB)

    def bagunca(s, i, t, dz=0.0, sh=1.0):
        d = s.it[i]
        p, q = d["p0"].copy(), d["q0"]
        a = s.torto(t) * clamp((p.z - ASSENTO - .1) / 1.2) * sh
        p.x -= a * max(0, p.z - ASSENTO)
        q = QY(-a) @ q
        if d.get("solto") and t > -.22:            # frasco escorrega do monte e cai na frente
            tq = t + .22
            fim = .60
            u = min(1, tq / fim)
            p = V((p.x + .55 * u, p.y - 1.10 * u, 0))
            z0 = d["p0"].z
            p.z = z0 + 3.4 * tq - (z0 + 3.4 * fim - .17) / fim ** 2 * tq * tq if tq < fim else .17 + max(0, 2.4 * (tq - fim) - 14 * (tq - fim) ** 2)
            q = QZ(.5 * u) @ QX(1.571 * suave(clamp(u * 1.4 - .4))) @ d["q0"]
        elif d.get("solto"):
            pass
        return CAD + QZ(s.YC) @ p + V((0, 0, dz)), QZ(s.YC) @ q

    X0 = 1.60

    def carro_x(s, t):
        if t < 0:
            return s.X0 + 1.5 * (t / 1.35) ** 2
        u = t / TB
        if t < TB:
            return s.X0 - .62 * u ** 4
        v = -.62 * 4 / TB                          # segue no embalo e para no centro
        d = t - TB
        x0 = s.X0 - .62
        return x0 * math.exp(-d * 7) * math.cos(d * 5) + (v + 7 * x0) * d * math.exp(-d * 9)

    def camA(s, t):
        k = suave(t / 3.0)
        s.mira(-9 + 15 * k, 9 + 4 * k, 17.0 - 3.6 * suave((t - 1.2) / 1.7), (.22 * (1 - k), 0, 2.38 - .20 * k), 62)

    def tomadaA(s, t):
        """Cadeira lotada balança; o carrinho bate, tudo voa e cai cada coisa no seu andar."""
        d = t - TB
        x = s.carro_x(t)
        s.c1.poe((x, 0, 0), 0, math.radians(90), x / RODA)
        TA = (None, .62, .95, 1.26)                # chegada de cada bandeja
        imp = []
        for o in s.cadp:
            o.hide_render = d > .6
        if d < 0:
            s.cad.location, s.cad.rotation_quaternion = CAD, QZ(s.YC)
            s.cad.scale = (1, 1, 1)
            for i in range(len(s.it)):
                s.solta(i, *s.bagunca(i, t))
        else:
            s.cad.location = CAD + V((-11 * d, .3 * d, 3.2 * d - 8 * d * d + .5 * d))
            s.cad.rotation_quaternion = QY(-2.6 * d) @ QZ(s.YC - 2.0 * d)
            for k in (1, 2, 3):
                T = TA[k]
                imp.append(T)
                if d < T:
                    p0, p1 = V((s.X0 - .62, 0, TZ[k])), V((0, 0, TZ[k]))
                    p = arco(p0, p1, T, d)
                    s.c1.t[k].location = p - V((x, 0, 0))
                    w = math.sin(math.pi * clamp(d / T)) * clamp((T - d) / .25)
                    s.c1.t[k].rotation_quaternion = QY((.35, -.3, .3)[k - 1] * w) @ QZ((.9, -1.1, .8)[k - 1] * w)
                else:
                    e = d - T
                    s.c1.t[k].location.z = TZ[k] + max(0, .8 * e - 14 * e * e)
            for i, c in enumerate(s.it):
                T = c["T"]
                p1 = c["p1"] + V((0, 0, TZ[c["k"]]))
                if d < T:
                    p0, q0 = s.bagunca(i, TB)
                    u = d / T
                    p = arco(p0, p1, T, d)
                    g = Quaternion(V((math.sin(i * 2.1), math.cos(i * 3.7), .3)).normalized(), math.tau * (1 if i % 2 else -1) * (0 if c["k"] == 0 or "livro" in c else 1) * suave(u))
                    s.solta(i, p, g @ q0.slerp(c["q1"], suave(u * 1.15)), 1.04)
                else:
                    e = d - T
                    b = 0
                    for Tj in TA[1:]:              # cada bandeja que cai sacode o que está embaixo
                        if d > Tj and Tj > T:
                            r = d - Tj
                            b += max(0, .7 * r - 9 * r * r) if TA.index(Tj) > c["k"] else 0
                    s.solta(i, p1 + V((x, 0, max(0, .9 * e - 13 * e * e) + b)), c["q1"], batida(e, .16, 10, 32))
        s.camA(t)
        tr = 0
        for ti, a in ((0, .09), (.62, .05), (.95, .05), (1.26, .06)):
            if d > ti:
                tr += a * math.exp(-(d - ti) * 9) * math.sin((d - ti) * 80)
        s.cam.location.z += tr

    def tomadaB(s, t):
        """Desce de perto, andar por andar; cada um dá um pulinho quando a câmera passa."""
        yaw = math.radians(16 - 11 * t)
        s.c1.poe((0, 0, 0), yaw, yaw + .4)

        def pulo(k, i):
            ti = .22 + .52 * (3 - k) + .018 * (i % 8)
            e = t - ti
            if e < 0:
                return 0, 1
            if e < .26:
                return .17 * math.sin(math.pi * e / .26), 1.03
            return 0, batida(e - .26, .13, 10, 32)
        s.carga((0, 0, 0), yaw, pulo=pulo)
        k = suave((t + .10) / 2.75)
        s.mira(-20 + 26 * k, 24 - 16 * k, 9.0 - .6 * k, (0, 0, 4.05 - 2.95 * k), 62, 3 - 3 * k, .6, 1.6)

    def tomadaC(s, t):
        """Rodinhas de perto: rola e vira na hora."""
        u = clamp(t / .9)
        x = -1.5 + 2.6 * suave(clamp(t / .62)) if t < .62 else 1.1
        y = -1.15 * suave((t - .55) / .5)
        vira = math.radians(-90) + math.radians(90) * suave((t - .42) / .22)
        loc = (x, y, 0)
        s.c1.poe(loc, 0, [vira + .10 * math.sin(9 * t + i) * (1 - u) for i in range(4)], -(x - y) / RODA)
        s.carga(loc, 0, (0, .05 * math.sin(t * 8)))
        k = suave(u)
        s.mira(-22 + 12 * k, 7, 5.3, (x * .8 - .62, y * .7 - .3, .62), 62, -3 + 4 * k, .7, 1.2)

    def tomadaD(s, t):
        """Gira 360 no lugar."""
        u = clamp(t / .97)
        g = u * u * (3 - 2 * u)
        yaw = math.tau * g * 1.0 + .25
        w = 6 * u * (1 - u) / .97
        s.c1.poe((0, 0, 0), yaw, 0, math.tau * g * 8)
        for (v, _), (lx, ly) in zip(s.c1.rod, ((-1, -1), (-1, 1), (1, -1), (1, 1))):    # rodas na tangente do giro
            v.rotation_quaternion = QZ(math.atan2(ly * PY, lx * PX) + math.pi)
        s.carga((0, 0, 0), yaw, (0, .03 * w * math.sin(t * 14)))
        k = suave(u)
        s.mira(-6 + 12 * k, 19 - 5 * k, 15.3 - .7 * k, (0, 0, 2.15), 62, 0, .6)

    def tomadaE(s, t):
        """Entra de lado no vão entre a máquina e a geladeira."""
        for o in s.canto:
            o.hide_render = False
        ti = .72
        u = clamp(t / ti)
        y = -5.6 * (1 - u) ** 1.0 * (1 - .35 * u) if t < ti else 0
        y -= .10 * abs(math.sin((t - ti) * 13)) * math.exp(-(t - ti) * 7) if t > ti else 0
        x = .55 * (1 - suave(t / .42))
        yaw = math.radians(90) - .45 * (1 - suave(t / .42))
        loc = (x, y - .08, 0)
        inc = -.10 * math.exp(-(t - ti) * 6) * math.cos((t - ti) * 20) if t > ti else .05 * u
        s.c1.poe(loc, yaw, math.radians(180), y / RODA)
        s.carga(loc, yaw, (inc, 0))
        k = suave(t / 1.5)
        s.mira(16 - 14 * k, 15 - 4 * k, 16.6 - 1.6 * k, (0, -.4, 2.30), 62, 0, 1.6)

    def tomadaF(s, t):
        """O carrinho cheio vai embora, cai outra cadeira lotada e chega outro carrinho: emenda no quadro 0."""
        fim = TOTAL / FPS - dict(CORTES)["F"]
        tn = t - fim
        TS = .50                                   # some
        if t < TS:
            u = max(0, t - .05)
            x = -28 * u * u
            s.c1.poe((x, 0, 0), 0, math.radians(-90), -x / RODA)
            s.carga((x, 0, 0), 0, (0, -.10 * clamp(u / .2)))
        tc = 1.0                                   # cadeira bate no chão
        d = t - tc
        if t >= TS:
            h = 30 * (.25 - (.5 + d) ** 2) if d < 0 else 0
            am = batida(d, .06, 9, 34)
            for o in s.cadp:
                o.hide_render = False
            s.cad.location, s.cad.rotation_quaternion, s.cad.scale = CAD + V((0, 0, h)), QZ(s.YC), (1, 1, am)
            for i, c in enumerate(s.it):
                p, q = s.bagunca(i, tn, h)
                if d > 0:
                    r = (c["p0"].z - ASSENTO) * .035
                    p.z += r * 6 * d * math.exp(-d * 5) * abs(math.sin(d * 16)) if not (c.get("solto") and tn > -.22) else 0
                    p.z -= (1 - am) * ASSENTO if not (c.get("solto") and tn > -.22) else 0
                s.solta(i, p, q)
        else:
            s.cad.location, s.cad.scale = CAD + V((0, 0, 9)), (1, 1, 1)
        if tn > -1.98:
            x = s.carro_x(tn)
            s.c2.poe((x, 0, 0), 0, math.radians(90), x / RODA)
        k = suave((t - .3) / (fim - .3))
        s.mira(2 - 11 * k, 12 - 3 * k, 15.6 + 1.4 * k, (.22 * k, 0, 2.30 + .08 * k), 62)
        if d > 0:
            s.cam.location.z += .08 * math.exp(-d * 9) * math.sin(d * 80)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
