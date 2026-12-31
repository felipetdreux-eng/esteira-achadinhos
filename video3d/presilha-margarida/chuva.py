"""Chuva de presilhas na bandeja: física rígida do Blender, só na minha máquina. Salva chuva.npz (posição e giro por quadro)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cena as C  # noqa: E402
import bpy  # noqa: E402
from mathutils import Quaternion  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 30
bpy.ops.rigidbody.world_add()
w = sc.rigidbody_world
w.substeps_per_frame, w.solver_iterations = 40, 40
w.point_cache.frame_start, w.point_cache.frame_end = 1, 130
sc.gravity = (0, 0, -22)
N, E = C.NCH, C.ECH
me = C.FL.metade(C.GA)
a = np.array([v.co for v in me.vertices])
pts = np.concatenate([a, a * (-1, -1, 1)])[::7] * E


def corpo(o, tipo, forma):
    bpy.context.view_layer.objects.active = o
    bpy.ops.rigidbody.object_add()
    b = o.rigid_body
    b.type, b.collision_shape, b.friction, b.restitution = tipo, forma, .5, .25
    b.use_margin, b.collision_margin = True, .004
    return b


ban = C.bandeja(None)
corpo(ban, "PASSIVE", "MESH")
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -1))
bpy.context.object.scale = (30, 30, 2)
bpy.context.view_layer.update()
corpo(bpy.context.object, "PASSIVE", "BOX")
g = np.random.default_rng(3)
os_ = []
for i in range(N):
    m = bpy.data.meshes.new("c")
    m.from_pydata(pts.tolist(), [], [])
    o = bpy.data.objects.new("c", m)
    sc.collection.objects.link(o)
    kx, ky = ((-1, -1), (1, 1), (1, -1), (-1, 1))[i % 4]
    gi = .5 * (i // 4)
    x, y = .48 * kx + g.uniform(-.06, .06), .48 * ky + g.uniform(-.06, .06)
    o.location = (x * np.cos(gi) - y * np.sin(gi), x * np.sin(gi) + y * np.cos(gi), 1.6 + .74 * (i // 4))
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Quaternion(tuple(g.normal(0, 1, 4))).normalized()
    b = corpo(o, "ACTIVE", "CONVEX_HULL")
    b.mass, b.angular_damping, b.linear_damping = .05, .25, .02
    os_.append(o)
P, Q = [], []
for f in range(1, 131):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    M = [o.evaluated_get(dg).matrix_world for o in os_]
    P.append([tuple(m.translation) for m in M])
    Q.append([tuple(m.to_quaternion()) for m in M])
P, Q = np.array(P, "f4"), np.array(Q, "f4")
print("fim z", P[-1, :, 2].round(2), "fora", (np.abs(P[-1, :, :2]).max(1) > 1.7).sum(), "anda", np.abs(P[-1] - P[-10]).max(), "z60", P[60, :, 2].max(), P[75, :, 2].max())
np.savez_compressed(Path(__file__).with_name("chuva.npz"), p=P, q=Q)
