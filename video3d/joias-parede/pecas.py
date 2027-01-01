"""Peças do organizador de joias de parede: `Organizador` (régua de acrílico com 8 ganchos em V), `Novelo` (bola de colares embolados, de novelo.npz),
`Colar` (corrente ou contas que correm por qualquer linha e ficam penduradas), `meio_coracao`, argolas, `cama`, `porta` de guarda-roupa."""
import importlib.util
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

AQUI = Path(__file__).resolve().parent


def _mod(nome, rel):
    e = importlib.util.spec_from_file_location(nome, AQUI.parent / rel)
    m = importlib.util.module_from_spec(e)
    e.loader.exec_module(m)
    return m


P = _mod("prat3d", "prateleira/cena.py")
LV = _mod("livro3d", "porta-joias-tecido/livro.py")
PT = _mod("pente3d", "pente-oleo/pente.py")
NV = _mod("nec3d", "necessaire/pecas.py")
H, B, K, G = P.H, P.B, P.K, P.G
clamp, suave, sai, mat, vazio = B.clamp, B.suave, B.sai, B.mat, K.vazio
c_ = lambda r, z: (2 * r, 2 * r, r, z)
TIPOS = {"perola": (.046, .092), "perolinha": (.027, .056), "ouro": (.024, .060), "rosa": (.024, .050), "prata": (.022, .056), "ourobola": (.023, .048), "bronze": (.030, .062), "turquesa": (.027, .056)}
NOMES = list(TIPOS)
ELO = {"ouro", "prata"}


def nrm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def materiais():
    M = P.materiais()
    M |= NV.materiais()
    M["perola"] = M["perolinha"] = mat("perola", (.84, .77, .69), .20, Coat_Weight=1.0, Coat_Roughness=.05, Sheen_Weight=.15)
    M["ouro"] = mat("ouroj", (.86, .50, .14), .20, Metallic=1.0)
    M["ourobola"] = M["ouro"]
    M["prata"] = mat("prataj", (.74, .74, .76), .18, Metallic=1.0)
    M["rosa"] = mat("rosaj", (.80, .30, .30), .22, Coat_Weight=.8)
    M["bronze"] = mat("bronzej", (.38, .20, .065), .24, Metallic=.9)
    M["turquesa"] = mat("turq", (.01, .42, .42), .18, Coat_Weight=1.0)
    M["esmeralda"] = mat("esm", (.02, .22, .03), .12, Coat_Weight=1.0)
    M["coracao"] = mat("corac", (.62, .006, .030), .16, Coat_Weight=1.0, Coat_Roughness=.04)
    M["brilho"] = mat("coracb", (.80, .03, .08), .3, Emission_Color=(1, .05, .12, 1), Emission_Strength=.7)
    M["miolo"] = mat("miolon", (.10, .055, .030), .8)
    M["acril"] = PT.mat_claro("acril", 1.0)
    M["acrilp"] = PT.mat_claro("acrilp", .45)
    n = mat("nogueira", (.2, .1, .05), .40, Coat_Weight=.2, Coat_Roughness=.25)
    nt = n.node_tree
    co, mp, no, rp = (nt.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeValToRGB"))
    mp.inputs["Scale"].default_value = (9, 9, .55)
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 2.0, 7, .6
    e = rp.color_ramp.elements
    e[0].position, e[1].position = .30, .72
    e[0].color, e[1].color = (.105, .046, .021, 1), (.215, .105, .052, 1)
    nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs[0], no.inputs["Vector"])
    nt.links.new(no.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    M["nogueira"] = n
    M["lencol"] = P.bump(mat("lencol", (.80, .77, .72), .85, Sheen_Weight=.3), 3, .10, .03)
    M["coberta"] = P.bump(mat("coberta", (.58, .13, .12), .85, Sheen_Weight=.4), 3, .15, .04)
    return M


# ---------------------------------------------------------------- malha rápida
def malha(nome, V, Q, m, pai=None, viva=False):
    """Só quadriláteros, direto do numpy."""
    V, Q = np.asarray(V, "f4"), np.asarray(Q, "i4")
    me = bpy.data.meshes.new(("agua_" if viva else "") + nome)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(Q.size)
    me.loops.foreach_set("vertex_index", Q.ravel())
    me.polygons.add(len(Q))
    me.polygons.foreach_set("loop_start", np.arange(0, Q.size, 4, dtype="i4"))
    me.update(calc_edges=True)
    me.materials.append(m)
    me.shade_smooth()
    o = bpy.data.objects.new(me.name, me)
    bpy.context.collection.objects.link(o)
    o.rotation_mode, o.parent = "QUATERNION", pai
    return o


def conta(tipo, r, sp, fina=1):
    """Vértices de uma conta ou elo no eixo (t, u, w) e as faces."""
    if tipo in ELO:
        a = np.linspace(0, math.tau, 12, endpoint=False)
        co, la = sp * 1.42, sp * .90
        V, F = LV.tubo(np.c_[co / 2 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8, la / 2 * np.sin(a), 0 * a], sp * .15, 6, True)
        return V, np.array(F)
    nl, nc = (9, 14) if fina else (7, 9)
    th, ph = np.meshgrid(np.linspace(.02, math.pi - .02, nl), np.linspace(0, math.tau, nc, endpoint=False), indexing="ij")
    return np.stack([np.cos(th), np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph)], -1).reshape(-1, 3) * r, LV.quad(nl, nc)


def eixos(X, tipo):
    t = nrm(np.gradient(X, axis=0))
    ref = np.array((.13, 1, .07))
    u = nrm(np.cross(t, ref))
    w = np.cross(t, u)
    if tipo in ELO:
        g = np.where(np.arange(len(X)) % 2, 1, -1)[:, None] * math.pi / 4
        u, w = np.cos(g) * u + np.sin(g) * w, -np.sin(g) * u + np.cos(g) * w
    return t, u, w


def veste(X, tipo, V0):
    t, u, w = eixos(X, tipo)
    return (X[:, None] + V0[None, :, 0:1] * t[:, None] + V0[None, :, 1:2] * u[:, None] + V0[None, :, 2:3] * w[:, None]).reshape(-1, 3)


class Novelo:
    def __init__(s, M, nome, esc, nucleo=.84):
        s.r = vazio("nov")
        d = np.load(AQUI / "novelo.npz")
        mal = {}
        k = 0
        while f"p/{nome}/{k}" in d:
            X, tp = d[f"p/{nome}/{k}"].astype(float) / 8000, NOMES[int(d[f"t/{nome}/{k}"])]
            V0, F0 = conta(tp, TIPOS[tp][0] * esc, TIPOS[tp][1] * esc, nome == "no")
            mal.setdefault(tp, []).append((veste(X, tp, V0), (F0[None] + np.arange(len(X))[:, None, None] * len(V0)).reshape(-1, 4)))
            k += 1
        s.p = []
        for tp, l in mal.items():
            b, V, F = 0, [], []
            for v, f in l:
                V.append(v), F.append(f + b)
                b += len(v)
            s.p.append(malha("nov_" + tp, np.concatenate(V), np.concatenate(F), M[tp], s.r))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=nucleo)
        o = bpy.context.object
        o.data.shade_smooth()
        o.data.materials.append(M["miolo"])
        o.parent = s.r
        s.p.append(o)

    def poe(s, loc, q, esc, am=1.0):
        """am = amasso na vertical (peso)."""
        s.r.matrix_world = Matrix.Translation(loc) @ Matrix.Diagonal((esc / math.sqrt(am), esc / math.sqrt(am), esc * am, 1)) @ q.to_matrix().to_4x4()
        for o in s.p:
            o.hide_render = False


class Colar:
    """n contas; `linha(X)` põe cada conta num ponto, `corre(C, frente)` faz andar pelo caminho C (frente = quanto a ponta já andou)."""

    def __init__(s, M, tipo, comp):
        s.tipo, (s.r, s.sp) = tipo, TIPOS[tipo]
        s.n = int(round(comp / s.sp)) + 1
        s.comp = (s.n - 1) * s.sp
        s.V0, F0 = conta(tipo, s.r, s.sp)
        F = (F0[None] + np.arange(s.n)[:, None, None] * len(s.V0)).reshape(-1, 4)
        s.o = malha("colar_" + tipo, np.zeros((s.n * len(s.V0), 3)), F, M[tipo], None, True)
        s.s = np.arange(s.n) * s.sp             # 0 = ponta da frente

    def linha(s, X, mostra=None):
        V = veste(X, s.tipo, s.V0)
        if mostra is not None:                  # conta que ainda não saiu vira um ponto
            V = np.where(np.repeat(mostra, len(s.V0))[:, None], V, np.repeat(X, len(s.V0), 0))
        me = s.o.data
        me.vertices.foreach_set("co", V.astype("f4").ravel())
        me.update()
        s.o.hide_render = False

    def em(s, C, frente):
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
        q = np.clip(frente - s.s, 0, d[-1])
        return np.c_[[np.interp(q, d, C[:, k]) for k in range(3)]].T, (frente - s.s > 0) & (frente - s.s < d[-1] - 1e-4)


def compr(C):
    return float(np.linalg.norm(np.diff(C, axis=0), axis=1).sum())


def liso(P_, n=160):
    """Catmull passando pelos pontos, com espaço igual."""
    P_ = np.asarray(P_, float)
    Q = np.vstack([2 * P_[0] - P_[1], P_, 2 * P_[-1] - P_[-2]])
    L = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        L.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    L = np.vstack(L + [P_[-1:]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
    q = np.linspace(0, s[-1], n)
    return np.c_[[np.interp(q, s, L[:, k]) for k in range(3)]].T


# ---------------------------------------------------------------- organizador
LARG, NG, PASSO = 2.46, 8, .30
VALE = (-.205, .075)                # (y, z) do fundo do V, onde a joia apoia
LG = .105                           # largura do gancho


class Organizador:
    """Régua em pé, costas em y=0, centro em z=0. Gancho k em x = xg(k)."""

    def __init__(s, M):
        s.r = vazio("org")
        H.caixas("fitac", [(0, -.012, -.03, LARG * .92, .024, .20)], M["acrilp"], s.r)
        pl = H.caixas("placa", [(0, -.055, -.02, LARG, .062, .36)], M["acril"], s.r)
        # perfil do gancho: V com braços grossos
        e = .058
        A, V_, T = np.array((-.03, .235)), np.array((VALE[0], VALE[1] - e)), np.array((-.455, .335))
        def lado(a, b, k):
            d = (b - a) / np.linalg.norm(b - a)
            return np.array((-d[1], d[0])) * k
        n1, n2 = lado(A, V_, e), lado(V_, T, e)
        m = (n1 + n2) / (1 + n1 @ n2 / e ** 2)
        pr = [A + n1, V_ + m, T + n2, T - n2, V_ - m, A - n1]
        s.g = []
        for k in range(NG):
            x = s.xg(k)
            V = [(x - LG / 2, *p) for p in pr] + [(x + LG / 2, *p) for p in pr]
            F = [(0, 1, 4, 5), (1, 2, 3, 4), (11, 10, 7, 6), (10, 9, 8, 7)] + [(i, i + 6, (i + 1) % 6 + 6, (i + 1) % 6) for i in range(6)]
            o = B.obj("gancho", V, F, M["acril"], 20)
            o.parent = s.r
            s.g.append(o)
        for o in [pl, *s.g]:
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(o.data)
            b = o.modifiers.new("b", "BEVEL")
            b.width, b.segments = .010, 2
        s.p = [o for o in s.r.children_recursive if o.type == "MESH"]

    @staticmethod
    def xg(k):
        return (k - (NG - 1) / 2) * PASSO

    def poe(s, loc, q=Quaternion(), esc=1.0):
        s.r.location, s.r.rotation_quaternion, s.r.scale = loc, q, (esc,) * 3
        for o in s.p:
            o.hide_render = False


def pendurado(c, x, z, ang=0.0, curva=0.0, frente=0.0, abre=1.0):
    """Pontos das contas do colar `c` pendurado no gancho: x do gancho, z do fundo do V. ang = balanço; curva = a ponta atrasa; frente = afasta da porta."""
    s, L = c.s, c.comp
    w = LG / 2 + c.r + .012
    top = c.r
    # meia volta por cima do gancho, depois duas pernas que se juntam embaixo
    a = math.pi * w / 2
    d = s - L / 2                         # <0 perna direita (ponta), >0 esquerda
    ad, lado = np.abs(d), np.where(d < 0, 1.0, -1.0)
    th = np.clip(ad / w, 0, math.pi / 2)
    X = lado * w * np.sin(th)
    Z = top - w * (1 - np.cos(th))
    q = np.clip(ad - a, 0, None)
    Z = Z - q
    Lp = L / 2 - a
    u = np.clip(q / Lp, 0, 1)
    X = X * (1 - u ** 7) * (1 + .10 * abre * np.sin(math.pi * u))
    al = ang + curva * u ** 1.5
    Zr = Z - top
    Xr, Zr = X * np.cos(al) - Zr * np.sin(al), X * np.sin(al) + Zr * np.cos(al)
    return np.stack([x + Xr, VALE[0] - frente * u ** .4, z + VALE[1] + top + Zr], -1)


def meio_coracao(M, lado, r=.27):
    """Metade de um coração com corte em zigue-zague no meio; centro do coração inteiro na origem. lado -1 = metade esquerda."""
    R = vazio("mc")
    def cont(k, folga):
        """Contorno da metade esquerda, pontos espaçados (ponto colado estraga a quina), e a volta em zigue-zague."""
        a = np.linspace(0, math.pi, 400)
        x, z = -r * k * 16 * np.sin(a) ** 3 / 17, r * k * ((13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) / 17 + .08)
        d = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
        q = np.linspace(0, d[-1] * .975, 20)
        L = [(min(float(u), -folga), float(v)) for u, v in zip(np.interp(q, d, x), np.interp(q, d, z))]
        return L + [((m if i % 2 else -m) - folga, -.135 + .045 * i) for i, m in enumerate((.016, .030, .038, .036, .026))]
    base, esm = cont(1.0, .003), cont(.84, .009)
    if lado > 0:                                              # espelha e inverte o zigue-zague pra encaixar
        def dir_(k, folga):
            L = cont(k, folga)
            n = len(L) - 5
            return [(-x, z) for x, z in L[:n]] + [(x + 2 * folga, z) for x, z in L[n:]]
        base, esm = dir_(1.0, .003), dir_(.84, .009)
    chapa("mcb", base, -.035, .035, M["ouro"], R, .005)
    chapa("mce", esm, -.048, -.030, M["coracao"], R, .004)
    K.tubo("mcaro", [(lado * .145 + .036 * math.cos(math.tau * i / 20), 0, r * .80 + .036 * math.sin(math.tau * i / 20)) for i in range(21)], .010, M["ouro"], R)
    return R, [o for o in R.children_recursive if o.type == "MESH"]


def chapa(nome, pts, y0, y1, m, pai, bis=.014):
    n = len(pts)
    V = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    ar = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    F = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    if ar < 0:
        F = [tuple(reversed(f)) for f in F]
    o = B.obj(nome, V, F, m, 30)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method, b.angle_limit = bis, 2, "ANGLE", math.radians(35)
    o.parent = pai
    return o


def coracao_cheio(M, r=.13):
    V, F = LV.coracao((0, 0, 0), r, .030)
    o = LV.obj("corc", np.c_[V[:, 0], V[:, 2], V[:, 1]], F, M["brilho"], None, 180)
    return o


def pingente(M, qual):
    """Penduricalho com o topo na origem, de frente pra -y."""
    R = vazio("ping")
    gira = lambda V: np.c_[V[:, 0], -V[:, 2], V[:, 1]]
    if qual == "estrela":
        V, F = LV.estrela((0, -.115, 0), .105, .036)
        LV.obj("e", gira(V), F, M["rosa"], R, 0)
    elif qual == "flor":
        V, F = LV.flor((0, -.12, 0), .115, .045, .022)
        LV.obj("f", gira(V), F, M["ouro"], R, 40)
    elif qual == "gota":
        V, F = LV.bolinha((0, 0, 0), .075, 24, (1, .8, 1.35))
        V[:, 2] -= .12
        LV.obj("g", V, F, M["turquesa"], R, 180)
    return R, [o for o in R.children_recursive if o.type == "MESH"]


def argola(M, qual):
    """Joia que fica no gancho de cima. Origem = ponto de apoio (topo por dentro)."""
    R = vazio("arg")
    if qual in ("ouro", "prata", "grossa"):
        r, f = (.125, .019) if qual != "grossa" else (.115, .030)
        K.tubo("a", [(r * math.sin(math.tau * i / 40), 0, -r + r * math.cos(math.tau * i / 40)) for i in range(41)], f, M["prata" if qual == "prata" else "ouro"], R)
        ap = f
    else:
        ap = .010
        K.tubo("h", [(.066 * math.sin(math.tau * i / 30), 0, -.066 + .066 * math.cos(math.tau * i / 30)) for i in range(31)], ap, M["ouro"], R)
        m = M["turquesa" if qual == "turquesa" else "esmeralda"]
        V, F = LV.bolinha((0, 0, 0), .060, 20, (1, .6, 1))
        LV.obj("b", V + np.array((0, 0, -.20)), F, m, R, 180)
        V, F = LV.bolinha((0, 0, 0), .075, 20, (.9, .6, 1.45))
        LV.obj("b", V + np.array((0, 0, -.36)), F, m, R, 180)
        K.tubo("c", [(.062 * math.cos(math.tau * i / 24), 0, -.20 + .062 * math.sin(math.tau * i / 24)) for i in range(25)], .010, M["ouro"], R)
    return R, [o for o in R.children_recursive if o.type == "MESH"], ap


# ---------------------------------------------------------------- móveis
def bisel(o, w=.02, n=3):
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = w, n
    return o


def porta(M, L=3.5, A=6.75, y=0.0):
    """Guarda-roupa: porta lisa com moldura; a frente da porta fica em y=0."""
    os = [H.caixas("corpo", [(0, .56, A / 2 + .05, L, 1.0, A - .1)], M["nogueira"], None),
          H.caixas("porta", [(0, .035, A / 2 + .05, L - .10, .07, A - .24)], M["nogueira"], None),
          H.caixas("topo", [(0, .50, A + .05, L + .16, 1.22, .13)], M["nogueira"], None), H.caixas("rodape", [(0, .58, .06, L - .1, .9, .12)], M["nogueira"], None)]
    return [bisel(o, .022) for o in os]


def comoda(M, L=3.1, A=1.5, P_=2.0):
    os = [H.caixas("corpo", [(0, 0, A / 2 + .04, L, P_, A - .18)], M["nogueira"], None), H.caixas("tampo", [(0, 0, A - .06, L + .14, P_ + .14, .12)], M["nogueira"], None)]
    os += [H.caixas("gav", [((i - .5) * L / 2 * .97, -P_ / 2 - .02, A * .46, L / 2 * .92, .06, A * .62)], M["nogueira"], None) for i in (0, 1)]
    os = [bisel(o, .02) for o in os]
    for i in (0, 1):
        o = H.loft("puxador", [c_(.030, 0), c_(.030, .05), c_(.062, .07), c_(.066, .10), c_(.05, .125), c_(.01, .13)], M["ouro"], None, liso=50)
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion, o.location = Quaternion((1, 0, 0), math.pi / 2), ((i - .5) * L / 2 * .97, -P_ / 2 - .05, A * .46)
        os.append(o)
    return os


def travesseiro(M, pai):
    """Almofada: centro na origem."""
    n = 28
    u = np.linspace(-1, 1, n)
    X, Y = np.meshgrid(u, u, indexing="ij")
    f = np.clip((1 - X ** 4) * (1 - Y ** 4), 0, 1) ** .55
    e = 1 - .10 * (np.abs(X * Y)) ** 2 * 0 + .06 * (np.abs(X) ** 3 * np.abs(Y) ** 3)
    V = np.concatenate([np.stack([.46 * X * e, .30 * Y * e, s * .15 * f], -1).reshape(-1, 3) for s in (1, -1)])
    F = LV.quad(n, n, False, False)
    return malha("trav", V, np.concatenate([F, F[:, ::-1] + n * n]), M["lencol"], pai)


def cama(M):
    """Cama de casal, base em z=0, cabeceira em +y."""
    R = vazio("cama")
    L, C = 1.9, 2.5
    bisel(H.caixas("estrado", [(0, 0, .30, L, C, .20)], M["nogueira"], R), .03)
    bisel(H.caixas("cabeceira", [(0, C / 2 + .04, .68, L + .12, .12, 1.20)], M["nogueira"], R), .05, 4)
    H.caixas("pes", [(x * (L / 2 - .10), y * (C / 2 - .10), .11, .13, .13, .22) for x in (-1, 1) for y in (-1, 1)], M["nogueira"], R)
    H.loft("colchao", [(L - .10, C - .10, .12, .40), (L - .04, C - .04, .15, .45), (L - .04, C - .04, .15, .60), (L - .12, C - .12, .12, .66)], M["lencol"], R, liso=60)
    # coberta que cai dos lados
    nx, ny = 60, 50
    u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(0, 1, ny), indexing="ij")
    s = u * (L / 2 + .36)
    q = np.clip(np.abs(s) - (L / 2 - .02), 0, None)
    x = np.sign(s) * np.minimum(np.abs(s), L / 2 + .015 + .05 * np.minimum(q * 3, 1))
    y = -C / 2 - .01 + v * (C * .66)
    z = .705 - np.clip(q - .03, 0, None) + .014 * np.sin(s * 7 + y * 3) * np.cos(y * 5)
    x = x + np.sign(s) * .018 * np.sin(y * 14) * np.minimum(q * 4, 1)
    o = malha("coberta", np.stack([x, y, z], -1).reshape(-1, 3), LV.quad(nx, ny, False, False), M["coberta"], R)
    o.modifiers.new("s", "SOLIDIFY").thickness = .05
    tr = [travesseiro(M, None) for _ in range(2)]
    return R, [o for o in R.children_recursive if o.type == "MESH"], tr
