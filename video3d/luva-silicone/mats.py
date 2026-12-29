"""Materiais da luva e da cozinha."""
import importlib.util
from pathlib import Path

import bpy

_e = importlib.util.spec_from_file_location("alho3d", Path(__file__).resolve().parents[1] / "alho" / "cena.py")
H = importlib.util.module_from_spec(_e)
_e.loader.exec_module(H)
B = H.B
mat = B.mat


class No:
    """Atalho pra montar conta de nós."""

    def __init__(s, m):
        s.nt = m.node_tree

    def n(s, t):
        return s.nt.nodes.new("ShaderNode" + t)

    def liga(s, a, b):
        s.nt.links.new(a, b)

    def c(s, op, *v):
        n = s.n("Math")
        n.operation = op
        for i, x in enumerate(v):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                s.liga(x, n.inputs[i])
        return n.outputs[0]

    def mistura(s, f, a, b):
        n = s.n("Mix")
        n.data_type = "RGBA"
        for i, x in ((0, f), (6, a), (7, b)):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            elif isinstance(x, tuple):
                n.inputs[i].default_value = (*x, 1)
            else:
                s.liga(x, n.inputs[i])
        return n.outputs[2]

    @property
    def bsdf(s):
        return s.nt.nodes["Principled BSDF"].inputs


def relevo(m, escala, forca, dist):
    k = No(m)
    co, tx, bu = k.n("TexCoord"), k.n("TexNoise"), k.n("Bump")
    tx.inputs["Scale"].default_value = escala
    k.liga(co.outputs["Object"], tx.inputs["Vector"])
    k.liga(tx.outputs[0], bu.inputs["Height"])
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = forca, dist
    k.liga(bu.outputs[0], k.bsdf["Normal"])
    return m


def listras(k, nome, larg=.5, borda=.03):
    """Faixa 0/1 pelas duas coordenadas do atributo."""
    at, sp = k.n("Attribute"), k.n("SeparateXYZ")
    at.attribute_name = nome
    k.liga(at.outputs["Vector"], sp.inputs[0])
    r = []
    for i in (0, 1):
        t = k.c("ABSOLUTE", k.c("SUBTRACT", k.c("FRACT", sp.outputs[i]), .5))
        r.append(k.c("MULTIPLY_ADD", t, 1 / borda, .5 - larg / 2 / borda))
    return [k.c("MINIMUM", k.c("MAXIMUM", x, 0.0), 1.0) for x in r], sp.outputs


def materiais():
    M = {}
    M["silic"] = relevo(mat("silic", (.066, .067, .075), .46, Coat_Weight=.18, Coat_Roughness=.35), 60, .05, .01)
    M["silic2"] = mat("silic2", (.078, .079, .088), .40, Coat_Weight=.25, Coat_Roughness=.3)
    m = mat("xadrez", (1, 1, 1), .9, Sheen_Weight=.3)
    k = No(m)
    (a, b), uv = listras(k, "uvx")
    cor = k.mistura(k.c("POWER", k.c("MULTIPLY", k.c("ADD", a, b), .5), .55), (.66, .66, .65), (.012, .012, .014))
    k.liga(cor, k.bsdf["Base Color"])
    # trama do tecido
    tr = k.c("ADD", k.c("SINE", k.c("MULTIPLY", uv[0], 90.0)), k.c("SINE", k.c("MULTIPLY", uv[1], 90.0)))
    bu = k.n("Bump")
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .25, .004
    k.liga(tr, bu.inputs["Height"])
    k.liga(bu.outputs[0], k.bsdf["Normal"])
    M["xadrez"] = m
    M["forro"] = relevo(mat("forro", (.50, .50, .49), .95), 50, .3, .01)
    M["vies"] = relevo(mat("vies", (.42, .42, .41), .85, Sheen_Weight=.2), 70, .3, .008)
    M["manga"] = relevo(mat("manga", (.42, .41, .39), .9, Sheen_Weight=.3), 3.2, .35, .06)
    return M


def cozinha(M):
    M["ferro"] = relevo(mat("ferro", (.018, .018, .020), .48, Metallic=.35, Coat_Weight=.35, Coat_Roughness=.3), 34, .18, .01)
    m = relevo(mat("ferroq", (.018, .018, .020), .48, Metallic=.35, Coat_Weight=.35, Coat_Roughness=.3), 34, .18, .01)
    k = No(m)                                        # cabo em brasa: mais perto da panela, mais forte
    co, sp = k.n("TexCoord"), k.n("SeparateXYZ")
    k.liga(co.outputs["Object"], sp.inputs[0])
    v = k.n("Value")
    v.name = "brasa"
    x = k.c("MAXIMUM", k.c("SUBTRACT", 1.0, k.c("ABSOLUTE", k.c("MULTIPLY", k.c("SUBTRACT", sp.outputs[0], 1.25), .72))), 0.0)
    k.bsdf["Emission Color"].default_value = (1, .065, .004, 1)
    k.liga(k.c("MULTIPLY", k.c("POWER", x, 1.3), v.outputs[0]), k.bsdf["Emission Strength"])
    M["ferroq"] = m
    M["vidro"] = mat("vidrop", (.010, .010, .012), .10, Coat_Weight=1.0, Coat_Roughness=.03)
    M["grelha"] = mat("grelha", (.02, .02, .022), .5, Metallic=.3)
    M["inox"] = mat("inox", (.55, .56, .58), .25, Metallic=.85)
    M["chama"] = mat("chama", (.02, .10, .9), .5, Emission_Color=(.03, .16, 1, 1), Emission_Strength=5.0, Alpha=.75)
    M["creme"] = mat("cremef", (.50, .42, .30), .32, Coat_Weight=.5, Coat_Roughness=.12)
    M["cavid"] = mat("cavid", (.10, .085, .07), .45, Metallic=.5)
    M["resist"] = mat("resist", (.9, .2, .03), .5, Emission_Color=(1, .20, .03, 1), Emission_Strength=9.0)
    M["forma"] = mat("forma", (.030, .030, .034), .38, Metallic=.4, Coat_Weight=.4, Coat_Roughness=.2)
    M["traves"] = mat("traves", (.02, .19, .23), .14, Coat_Weight=.9, Coat_Roughness=.05)
    M["travesd"] = mat("travesd", (.72, .69, .62), .16, Coat_Weight=.8, Coat_Roughness=.05)
    M["preto"] = mat("pretoh", (.015, .015, .016), .35, Metallic=.4, Coat_Weight=.4)
    M["pau"] = mat("pau", (.36, .17, .06), .55)
    M["mant"] = mat("mant", (.95, .66, .16), .25, Coat_Weight=.6, Subsurface_Weight=.3, Subsurface_Scale=.05)
    for n, r in (("panq", .55), ("pao", .5)):
        m = relevo(mat(n, (.8, .5, .2), r, Subsurface_Weight=.12, Subsurface_Scale=.05), 9, .35, .02)
        k = No(m)
        at = k.n("Attribute")
        at.attribute_name = "cor"
        k.liga(at.outputs["Color"], k.bsdf["Base Color"])
        M[n] = m
    # pano de prato: listras vermelhas e queimado que cresce
    m = relevo(mat("pano", (1, 1, 1), .92, Sheen_Weight=.3), 45, .25, .008)
    k = No(m)
    (a, b), uv = listras(k, "uvx", .42, .02)
    base = k.mistura(k.c("MULTIPLY", a, .92), (.70, .67, .61), (.62, .02, .03))
    q = k.n("Value")
    q.name = "queima"
    no, cb = k.n("TexNoise"), k.n("CombineXYZ")
    k.liga(uv[0], cb.inputs[0]); k.liga(uv[1], cb.inputs[1])
    k.liga(cb.outputs[0], no.inputs["Vector"])
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 1.6, 5
    cx, cy = k.c("MULTIPLY", k.c("ADD", uv[0], .55), .42), k.c("MULTIPLY", k.c("ADD", uv[1], .15), .50)
    d = k.c("ADD", k.c("SQRT", k.c("ADD", k.c("MULTIPLY", cx, cx), k.c("MULTIPLY", cy, cy))), k.c("MULTIPLY", no.outputs[0], .75))
    f = k.c("SUBTRACT", q.outputs[0], d)             # >0 queimado
    carv = k.c("MINIMUM", k.c("MAXIMUM", k.c("MULTIPLY_ADD", f, 9.0, .9), 0.0), 1.0)
    k.liga(k.mistura(carv, base, (.012, .008, .006)), k.bsdf["Base Color"])
    br = k.c("MAXIMUM", k.c("SUBTRACT", 1.0, k.c("ABSOLUTE", k.c("MULTIPLY", f, 26.0))), 0.0)
    k.bsdf["Emission Color"].default_value = (1, .16, .01, 1)
    k.liga(k.c("MULTIPLY", br, 9.0), k.bsdf["Emission Strength"])
    M["pano"] = m
    # fumaça em plaquinhas viradas pra câmera (igual à do borrifador)
    m = bpy.data.materials.new("fumo")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    k = No(m)
    at, sp, out, tr, em, mx = (k.n(x) for x in ("Attribute", "SeparateColor", "OutputMaterial", "BsdfTransparent", "Emission", "MixShader"))
    at.attribute_name = "fu"
    k.liga(at.outputs["Color"], sp.inputs[0])
    u, v = k.c("SUBTRACT", sp.outputs[0], .5), k.c("SUBTRACT", sp.outputs[1], .5)
    d = k.c("SQRT", k.c("ADD", k.c("MULTIPLY", u, u), k.c("MULTIPLY", v, v)))
    q = k.c("MAXIMUM", k.c("SUBTRACT", 1.0, k.c("MULTIPLY", d, 2.0)), 0.0)
    no, cb = k.n("TexNoise"), k.n("CombineXYZ")
    for i, x in enumerate((sp.outputs[0], sp.outputs[1], k.c("MULTIPLY", at.outputs["Alpha"], 40.0))):
        k.liga(x, cb.inputs[i])
    k.liga(cb.outputs[0], no.inputs["Vector"])
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 2.6, 4
    ru = k.c("MAXIMUM", k.c("SUBTRACT", k.c("MULTIPLY", no.outputs[0], 2.6), .55), 0.0)
    a = k.c("MINIMUM", k.c("MULTIPLY", k.c("MULTIPLY", k.c("POWER", q, 1.5), sp.outputs[2]), ru), .9)
    em.inputs[0].default_value, em.inputs[1].default_value = (1, .96, .92, 1), .85
    k.liga(a, mx.inputs[0]); k.liga(tr.outputs[0], mx.inputs[1]); k.liga(em.outputs[0], mx.inputs[2]); k.liga(mx.outputs[0], out.inputs[0])
    M["fumo"] = m
    return M
