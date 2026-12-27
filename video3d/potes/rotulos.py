"""Onde cada peça cai na tela no trecho em que o pote abre em camadas (pros rótulos)."""
import json
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import cena
F = cena.Filme()
cena.prepara(100, 1, ".")
sc, R = bpy.context.scene, {}
for f in range(100, 164):
    F.pose(f)
    bpy.context.view_layer.update()
    g = F.G
    pts = {"tampa": g["tampa"].matrix_world.translation + Vector((0, 0, .07)),
           "cesto": g["cesto"].matrix_world @ Vector((0, -.8, .96)), "pote": g["caixa"].matrix_world @ Vector((0, -.8, .45))}
    R[f] = {k: [round(c.x * 1080), round((1 - c.y) * 1920)] for k, p in pts.items() for c in [world_to_camera_view(sc, F.cam, p)]}
json.dump(R, open("rotulos.json", "w"))
print(R[150])
