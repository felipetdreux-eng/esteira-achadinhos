"""Só na tua máquina: transforma letras (fonte serifada) em malha dourada com chanfro e salva em letras.npz. Altura da maiúscula = 1, centro na origem."""
import bpy
import numpy as np

bpy.ops.wm.read_factory_settings(use_empty=True)
fonte = bpy.data.fonts.load("/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf")
S = {}
for c in "ABCFGIJLMRUX":
    t = bpy.data.curves.new(c, "FONT")
    t.body, t.font, t.extrude, t.bevel_depth, t.bevel_resolution, t.offset, t.resolution_u = c, fonte, .008, .010, 1, .010, 10
    o = bpy.data.objects.new(c, t)
    bpy.context.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.calc_loop_triangles()
    V = np.array([v.co[:] for v in me.vertices])
    V[:, :2] -= (V[:, :2].max(0) + V[:, :2].min(0)) / 2
    V /= np.ptp(V[:, 1])
    V[:, 2] -= V[:, 2].min()
    S[c + "v"], S[c + "f"] = V.astype("f4"), np.array([x.vertices[:] for x in me.loop_triangles], "i4")
np.savez_compressed("letras.npz", **S)
