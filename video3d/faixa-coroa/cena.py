"""Tiara ondulada forrada (faixa estilo coroa) em 3D. Reusa ../kit-franja/cena.py (busto, fios), tiara.py (a peça) e cabelo.py (cabelo que sai da cara)."""
import importlib.util
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import cabelo as C  # noqa: E402
import tiara as T  # noqa: E402

_e = importlib.util.spec_from_file_location("franja3d", AQUI.parent / "kit-franja" / "cena.py")
F3 = importlib.util.module_from_spec(_e)
_e.loader.exec_module(F3)
S, P, H, B, K = F3.S, F3.P, F3.H, F3.B, F3.K
clamp, suave, sai, mat, obj, vazio = B.clamp, B.suave, B.sai, B.mat, B.obj, K.vazio
CAB, EIX = F3.CAB, F3.EIX

FPS = 30
TOTAL = 318
CORTES = [("A", 0.0), ("B", 3.2), ("C", 5.2), ("D", 7.3), ("E", 8.7)]
FUNDO = (.060, .190, .330)
PHI = 20.0                                   # onde a tiara para
CORES = dict(bege=(.40, .285, .140), preto=(.014, .014, .017), marrom=(.17, .062, .020), verde=(.003, .120, .066))


def materiais():
    M = {}
    M["cabelo"] = S.mat_cabelo("cabelo", .50, .22)
    M["pele"] = mat("pele", (.74, .46, .33), .40, Subsurface_Weight=.3, Subsurface_Scale=.12)
    M["blusa"] = P.bump(mat("blusa", (.72, .68, .60), .85, Sheen_Weight=.4), 90, .15, .01)
    M["gola"] = mat("gola", (.84, .80, .72), .7, Sheen_Weight=.4)
    M["couro"] = mat("couro", (.045, .020, .010), .9, Specular_IOR_Level=.05)
    for n, c in CORES.items():
        M["t_" + n] = P.bump(mat("t_" + n, c, .55, Sheen_Weight=.08), 70, .35, .006)
    M["dente"] = mat("dente", (.008, .008, .009), .48, Coat_Weight=.15, Coat_Roughness=.3)
    M["aro"] = mat("aro", (.72, .030, .022), .18, Coat_Weight=.8, Coat_Roughness=.05)
    M["lente"] = mat("lente", (.012, .012, .018), .06, Coat_Weight=1.0, Coat_Roughness=.02)
    M["ouro"] = mat("ouro", (.90, .58, .20), .2, Metallic=.9)
    return M


def rosto(x, z, off):
    y = math.sqrt(max(.03, 1 - (x / EIX[0]) ** 2 - ((z - CAB[2]) / EIX[2]) ** 2))
    b = max(0, -(z - CAB[2]) / EIX[2])
    return (x, -y * EIX[1] * .985 * (1 - .22 * b * b) - .26 * b ** 1.4 * .8 - off, z)


def oculos(M):
    """Óculos escuros gatinho, curvados no rosto (sem marca)."""
    r, zc, ps = vazio("oculos"), 3.50, []
    na, nr = 72, 10

    def borda(a, l, k=1.0):
        ca, sa = math.cos(a), math.sin(a)
        x = .335 * math.copysign(abs(ca) ** .82, ca) * k
        z = (.235 if sa > 0 else .275) * math.copysign(abs(sa) ** .9, sa) * k
        z += .10 * max(0, x / .335) ** 2 * (1 if sa > -.2 else .4) * k
        return l * (.415 + x), zc + z
    for l in (-1, 1):
        V = []
        for i in range(nr):
            k = i / (nr - 1)
            V += [rosto(*borda(math.tau * q / na, l, k), .115 + .03 * (1 - k * k)) for q in range(na)]
        F = [(i * na + q, i * na + (q + 1) % na, (i + 1) * na + (q + 1) % na, (i + 1) * na + q) for i in range(nr - 1) for q in range(na)]
        ps.append(obj("lente", V, F if l > 0 else [f[::-1] for f in F], M["lente"], 180))
        ps.append(K.tubo("aro", [rosto(*borda(math.tau * q / na, l), .115) for q in range(na + 1)], .042, M["aro"], None))
        h = [(l * 1.0 * math.sin(a), -1.1 * math.cos(a)) for a in np.linspace(math.radians(43), math.radians(100), 14)]
        ps.append(K.tubo("haste", [(x * 1.075, y * 1.10, zc + .19 - .05 * i / 13) for i, (x, y) in enumerate(h)], .034, M["aro"], None))
    ps.append(K.tubo("ponte", [rosto(x, zc + .07 + .05 * math.cos(x / .1 * 1.5), .125) for x in np.linspace(-.10, .10, 9)], .036, M["aro"], None))
    for o in ps:
        o.parent = r
    return ps


class Filme:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.M = M = materiais()
        B.estudio()
        nt = bpy.data.materials["fundo"].node_tree.nodes["Principled BSDF"].inputs
        nt["Base Color"].default_value, nt["Roughness"].default_value = (*FUNDO, 1), .45
        s.cam = B.camera()
        for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
            o.location.z += 2.3
        w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
        w[0].default_value, w[1].default_value = (.90, .95, 1, 1), .55
        l = bpy.data.lights
        l["halo"].color, l["halo"].energy = (.62, .86, 1), 330
        l["topo"].energy = 110
        l["contra"].color, l["lado"].color = (1, .92, .80), (1, .96, .92)
        l["chave"].energy, l["contra"].energy, l["lado"].energy = 620, 170, 380
        s.corpo = F3.Filme.busto(s, M)
        m = s.corpo[2].modifiers.new('s', 'SMOOTH')
        m.factor, m.iterations = .5, 30
        s.corpo += [s.touca(M)]
        s.corpo += oculos(M)
        omb = (S.OMBRO_C, S.OMBRO_E * (.95, .90, 1))
        s.fr = C.Fios(7200, 3, CAB, EIX, "frente", S.fora, omb)
        s.tr = C.Fios(7800, 4, CAB, EIX, "tras", S.fora, omb)
        s.of = S.fios("agua_frente", s.fr.cortina(), s.fr.r, M["cabelo"])
        s.ot = S.fios("agua_tras", s.tr.preso(PHI), s.tr.r, M["cabelo"])
        s.ti = {n: T.Tiara(obj, M["t_" + n], M["dente"], n) for n in CORES}
        s.tudo = [*s.corpo, s.of, s.ot, *[t.o for t in s.ti.values()]]
        s.hero = s.ti["bege"]

    def touca(s, M):
        """Couro escuro por baixo dos fios, até a linha do cabelo."""
        V, n, m = [], 60, 50
        for p in np.linspace(61, -95, m):
            for q in np.linspace(-89, 89, n):
                a, f = math.radians(q), math.radians(p)
                d = np.array((math.sin(a), -math.cos(a) * math.sin(f), math.cos(a) * math.cos(f)))
                V.append(tuple(CAB + d * (EIX + .006)))
        return obj("couro", V, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)], M["couro"], 180)

    # ------------------------------------------------ apoio
    def pose(s, f):
        t = f / FPS
        nome = [n for n, t0 in CORTES if t >= t0 - 1e-6][-1]
        for o in s.tudo:
            o.hide_render = True
        getattr(s, "tomada" + nome)(t - dict(CORTES)[nome])

    def liga(s, *l):
        for o in l:
            o.hide_render = False

    def mira(s, az, el, dist, alvo, lente=62, rolo=0, foco=None, f=2.8):
        B.mira(s.cam, az, el, dist, alvo, lente, rolo)
        s.cam.data.dof.focus_distance = foco or dist - 1.1
        s.cam.data.dof.aperture_fstop = f

    def cabelos(s, frente, tras):
        S.poe_fios(s.of, frente)
        S.poe_fios(s.ot, tras)
        s.liga(s.of, s.ot, *s.corpo)

    def tira(s, nome, phi, **k):
        s.ti[nome].na_cabeca(CAB, EIX, phi, **k)

    # ------------------------------------------------ cenas
    FORA, CAI = -1.50, -1.38                     # a tiara sai, o cabelo desaba (tempo da cena A)
    PEGA, FIM = 1.50, 1.98                       # encosta na testa, termina de puxar

    def sopro(s, t):
        """Ângulo do sopro: sobe num puff e cai com peso."""
        r = 0
        for t0, a in ((-.34, 2.45), (.60, 2.3)):
            d = t - t0
            if 0 < d < .34:
                r = max(r, a * sai(d / .34, 2.4))
            elif .34 <= d < .80:
                u = (d - .34) / .30
                r = max(r, a * max(0, 1 - u * u) if u < 1 else .16 * a * math.sin(math.pi * clamp((d - .64) / .16)))
        return r

    def acao(s, t):
        """Ciclo todo; t negativo = fim do vídeo (emenda no quadro 0)."""
        bal = .05 * math.sin(t * 5)
        A = s.fr.cortina(s.sopro(t), -.02, t, .74)
        if t < s.FORA:
            f, tr = s.fr.preso(PHI), s.tr.preso(PHI)
            s.tira("bege", PHI)
        elif t < s.PEGA:
            u = clamp((t - s.CAI) / .62)
            tr = s.tr.preso(PHI, gomo=1 - suave(u * 2))
            f = A if u >= 1 else s.fr.vira(A, s.fr.preso(PHI, gomo=1 - .6 * suave(u * 2)), 1 - u ** 1.35)
            # sai pulando e fica pairando até mergulhar
            a = clamp((t - s.FORA) / .40)
            m = clamp((t - 1.14) / (s.PEGA - 1.14))
            m = m * m * (3 - 2 * m)
            z = .80 * B.mola(a * .9, 5, 1.0) if a < 1 else .80
            z += .05 * math.sin(t * 4.2) * (1 - m) * clamp((t - s.FORA - .2) / .4)
            s.tira("bege", PHI + (82 - PHI) * m + 9 * math.sin(t * 3.1) * (1 - m) * a, sobe=(0, -.42 * math.sin(math.pi * m) - .10 * m, z * (1 - m)), abre=.16 * math.sin(math.pi * clamp(m * .5 + a * .5)) + .10 * m)
        else:
            u = clamp((t - s.PEGA) / (s.FIM - s.PEGA))
            w = .35 * u + .65 * suave(u)
            ph = 82 + (PHI - 82) * w
            d = max(0, t - s.FIM)
            ph -= 3.0 * math.exp(-d * 9) * math.sin(d * 24)
            pu = .55 * math.exp(-d * 6) * math.cos(d * 22) * clamp(d * 20)
            g = suave((u - .45) / .55)
            tr = s.tr.preso(min(ph, 62) if u < 1 else ph, gomo=g, pulso=pu, balanca=.10 * math.exp(-d * 2.5) * math.sin(d * 9))
            v = clamp((t - s.PEGA) / .66)
            Bq = s.fr.preso(ph if u > .5 else max(ph, 40), gomo=g, pulso=pu)
            f = Bq if v >= 1 else s.fr.vira(A, Bq, v)
            k = 1 - w
            s.tira("bege", ph, off=.135 + .09 * math.sin(math.pi * u), sobe=(0, -.10 * k, 0), abre=.10 * k)
        s.cabelos(f, tr)
        return bal

    def camA(s, t):
        k = suave((t + .3) / 2.8)
        d = t - s.FIM
        tr = .04 * math.exp(-d * 9) * math.sin(d * 80) if d > 0 else 0
        s.mira(-2 + 9 * k, 5 + 14 * k, 12.9 - 2.3 * k, (0, -.1, 3.84 - .24 * k + tr), 62, 0, None, 3.2)

    def tomadaA(s, t):
        """Sopra, sopra, não adianta; a tiara puxa tudo e aparece o rosto."""
        s.acao(t)
        s.camA(t)

    def tomadaB(s, t):
        """De perto: os dentes correm pelo cabelo e deixam gomos."""
        u = clamp((t - .12) / 1.25)
        w = .5 * u + .5 * suave(u)
        ph = 54 + (PHI - 54) * w
        d = max(0, t - 1.37)
        ph -= 1.6 * math.exp(-d * 8) * math.sin(d * 24)
        pu = .30 * math.exp(-d * 6) * math.sin(d * 22)
        ms = 1 - .25 * w
        s.cabelos(s.fr.preso(ph, ms, 1, 0, pu), s.tr.preso(ph, ms, 1, 0, pu))
        s.tira("bege", ph, off=.13)
        k = suave(t / 2.0)
        s.mira(30 - 34 * k, 33 - 3 * k, 7.0 - .5 * k, (.06, -.52, 4.34 + .10 * k), 62, 0, 6.35 - .5 * k, 3.0)

    def tomadaC(s, t):
        """A peça sozinha: coroa fechada girando, abre feito mola e balança."""
        ta = .98
        d = t - ta
        ab = 1.78 if d < 0 else 1.12 + .66 * math.exp(-d * 3.6) * math.cos(d * 15)
        if -.16 < d < 0:
            ab = 1.78 + .07 * math.sin(math.pi * (d + .16) / .16)
        z = 1.30 + (1.9 * (1 - clamp(t / .2)) ** 2 if t < .2 else -.10 * math.exp(-(t - .2) * 6) * math.sin((t - .2) * 18)) + .03 * math.sin(t * 4)
        M = (Quaternion((1, 0, 0), math.radians(20)) @ Quaternion((0, 0, 1), -.9 + .75 * t + (0 if d < 0 else .5 * (1 - math.exp(-d * 4))))).to_matrix()
        s.hero.solta(ab, (0, 0, z), M, 1.0, passo=.10 * (ab - 1) / .78 if ab > 1 else 0)
        k = suave(t / 2.1)
        D = 6.3 - .5 * clamp(t / ta) + 3.9 * (B.mola(d * 1.1, 6, .9) if d > 0 else 0)
        s.mira(-8 + 14 * k, 17 - 4 * k, D, (0, 0, 1.22), 62, 0, D - .75, 2.6)

    TROCA = ((.0, "preto"), (.38, "marrom"), (.72, "verde"), (1.06, "bege"))

    def tomadaD(s, t):
        """Cada batida, uma cor nova entra e empurra a outra."""
        ant, pu = "bege", 0
        for i, (t0, n) in enumerate(s.TROCA):
            d = t - t0
            if d < 0:
                break
            if d < .30:                              # a anterior sai por cima
                s.tira(ant, PHI - 260 * d * d, sobe=(0, 2.2 * d, 7 * d + 9 * d * d), abre=.3 * d)
            pu = .55 * math.exp(-max(0, d - .13) * 9) * math.sin(max(0, d - .13) * 26)
            m = clamp(d / .15)
            if i + 1 < len(s.TROCA) and t >= s.TROCA[i + 1][0]:
                ant = n                              # a próxima já chegou: quem mostra esta é a saída dela
                continue
            s.tira(n, PHI + 34 * (1 - m) ** 1.5, off=.135 + .34 * (1 - m), sobe=(0, -.5 * (1 - m), .1 * (1 - m)))
            ant = n
        s.cabelos(s.fr.preso(PHI, pulso=pu), s.tr.preso(PHI, pulso=pu))
        k = suave(t / 1.4)
        s.mira(-30 + 22 * k, 21 - 3 * k, 9.4 - .5 * k, (0, -.25, 3.75), 62, 0, 8.3 - .5 * k, 3.0)

    def tomadaE(s, t):
        """A tiara sai, o cabelo desaba na cara, sopra: quadro 0."""
        ta = t - (TOTAL / FPS - dict(CORTES)["E"])
        s.acao(ta)
        s.camA(ta)


if __name__ == "__main__":
    B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme
    B.main()
