"""Confere por número se touca ou tampa entra na melancia, na polpa ou no chão. Uso: python bate.py"""
import numpy as np
import cena as C


def pts(o):
    co = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
    o.data.vertices.foreach_get("co", co)
    m = np.array(o.matrix_world)
    return co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


f = C.Filme()
for q in list(range(0, 105)) + list(range(309, C.TOTAL)):
    f.pose(q)
    C.bpy.context.view_layer.update()
    r = []
    for n, l in [("panela", f.tp[0]), ("pote", f.tp[1]), ("peq", f.tp[2])] + [(f"touca{i}", t) for i, t in enumerate(f.t)]:
        os = [o for o in (l.pecas() if hasattr(l, "pecas") else l.children_recursive) if o.type == "MESH" and not o.hide_render]
        if not os:
            continue
        P = np.concatenate([pts(o) for o in os])
        q_ = np.hypot(P[:, 0], P[:, 1])
        z = np.clip(P[:, 2], 0, C.ZM + .03)
        R = C.RM * np.sqrt(np.clip(1 - (1 - np.minimum(z / C.ZM, 1)) ** 2, 0, 1))
        d = np.where(P[:, 2] < C.ZM + .03, np.minimum(R - q_, C.ZM + .03 - P[:, 2]), -1).max()
        if d > .035 or P[:, 2].min() < -.02:
            r.append(f"{n}: melancia {d:.2f} chao {P[:, 2].min():.2f}")
    if r:
        print(q, " | ".join(r))
