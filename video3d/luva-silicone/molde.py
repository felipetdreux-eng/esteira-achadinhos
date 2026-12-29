"""Faz luva.npz a partir do contorno da foto (roda uma vez aqui; as máquinas só leem o .npz).
Eixos: x largura, z do punho (0) pra ponta dos dedos, y espessura. Precisa de scikit-image e scipy."""
import math
import numpy as np
from scipy import ndimage as N
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from scipy.interpolate import PchipInterpolator
from skimage.measure import marching_cubes, find_contours
from skimage.draw import polygon

E = 373.0
PX = [(803, 1100), (803, 830), (812, 760), (822, 680), (838, 580), (855, 470), (872, 360), (881, 270), (872, 190), (840, 125), (790, 80), (720, 57), (660, 50), (600, 57), (550, 80), (512, 115), (488, 165), (475, 225), (466, 290), (458, 340), (448, 375),
      (432, 386), (416, 372), (400, 345), (375, 300), (345, 262), (310, 240), (275, 234), (240, 243), (215, 265), (205, 295), (206, 335), (215, 400), (230, 480), (245, 560), (258, 650), (266, 730), (271, 800), (271, 830), (271, 1100)]
P = np.array([((x - 537) / E, (830 - y) / E) for x, y in PX])
q = .016
X, Z = np.arange(-1.25, 1.25, q), np.arange(-.7, 2.35, q)


def liso(p, n=12):
    r = []
    L = len(p)
    for i in range(L):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % L], p[(i + 2) % L]
        for k in range(n):
            u = k / n
            r.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(r)


C = liso(P)
S = 4
big = np.zeros((len(X) * S, len(Z) * S), bool)
rr, cc = polygon((C[:, 0] - X[0]) / q * S, (C[:, 1] - Z[0]) / q * S, big.shape)
big[rr, cc] = True
sd = (N.distance_transform_edt(big) - N.distance_transform_edt(~big)) * q / S
sd = N.gaussian_filter(sd, 3)[::S, ::S]
dentro = sd > 0
# inflar: Poisson dá almofada lisa, sem quina no meio
idx = -np.ones(sd.shape, int)
idx[dentro] = np.arange(dentro.sum())
I, J = np.nonzero(dentro)
r, c, v = [idx[I, J]], [idx[I, J]], [np.full(len(I), 4.0)]
for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    k = idx[I + a, np.clip(J + b, 0, sd.shape[1] - 1)]
    m = k >= 0
    r.append(idx[I, J][m]); c.append(k[m]); v.append(np.full(m.sum(), -1.0))
u = spsolve(coo_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c)))).tocsc(), np.full(len(I), q * q * 4.0))
U = np.zeros(sd.shape)
U[dentro] = u
T = .31
H2 = T * T * (1 - np.exp(-U / .34))
# perto da borda continua reto pra fora (marching cubes liso)
g = N.gaussian_filter(np.where(dentro, H2, 0), 1)
H2 = np.where(sd > .05, H2, np.where(sd > 0, H2, sd * .75))
H2 = N.gaussian_filter(H2, .8)
Y = np.arange(-.40, .401, q)
F = H2[:, None, :] - (Y ** 2)[None, :, None]
kz = int(round((0 - Z[0]) / q))
V, Fa, _, _ = marching_cubes(F[:, :, kz:], 0)
V = V * q + np.array([X[0], Y[0], Z[kz]])
Fa = Fa[:, ::-1]


def alt(x, z):
    return float(np.sqrt(max(N.map_coordinates(H2, [[(x - X[0]) / q], [(z - Z[0]) / q]], order=1)[0], 1e-5)))


def normal(x, z, l):
    e = .02
    hx, hz = (alt(x + e, z) - alt(x - e, z)) / (2 * e), (alt(x, z + e) - alt(x, z - e)) / (2 * e)
    n = np.array([-hx, l * 1.0, -hz])
    return n / np.linalg.norm(n)


# almofada do relevo: contorno recuado, fechado embaixo por uma elipse
XX, ZZ = np.meshgrid(X, Z, indexing="ij")
BX = PchipInterpolator([-1.3, -.80, -.73, -.635, -.50, -.287, -.019, .276, .544, .705, .80, 1.3], [2.2, 1.35, 1.05, .78, .576, .43, .372, .41, .59, .85, 1.15, 2.2])
pol = (ZZ - BX(XX)) / np.sqrt(1 + BX(XX, 1) ** 2)
campo = N.gaussian_filter(np.minimum(sd - .125, pol), 1.6)
lc = max(find_contours(campo, 0), key=len)
con = np.c_[lc[:, 0] * q + X[0], lc[:, 1] * q + Z[0]]
R_ = []                 # peças do relevo: base (ponto), normal, deslocamento
RV, RF, RN, RU = [], [], [], []


def cordao(pts, l, raio, fecha, mom):
    """Cordão meio enterrado na superfície."""
    n = len(pts)
    b0 = sum(len(a) for a in RV)
    A = []
    for i in range(n):
        x, z = pts[i]
        a, b = pts[(i - 1) % n] if fecha or i else pts[i], pts[(i + 1) % n] if fecha or i < n - 1 else pts[i]
        no = normal(x, z, l)
        d = np.array([b[0] - a[0], 0, b[1] - a[1]])
        d -= no * d.dot(no)
        d /= np.linalg.norm(d)
        s = np.cross(d, no)
        base = np.array([x, l * alt(x, z), z])
        k = raio if fecha or 0 < i < n - 1 else raio * .55
        A.append((base, no))
        for j in range(7):
            an = math.pi * (j / 6)
            RV_.append(base + s * k * math.cos(an)); RNv.append(no * (k * .80 * math.sin(an) + .001) + (0 if j not in (0, 6) else -no * .012)); RU_.append(mom)
    m = 7
    for i in range(n if fecha else n - 1):
        for j in range(m - 1):
            a, b = i * m + j, ((i + 1) % n) * m + j
            RF.append((b0_[0] + a, b0_[0] + a + 1, b0_[0] + b + 1, b0_[0] + b))
    if not fecha:
        RF.append(tuple(b0_[0] + j for j in range(m))); RF.append(tuple(b0_[0] + (n - 1) * m + j for j in reversed(range(m))))
    b0_[0] += n * m


RV_, RNv, RU_, b0_ = [], [], [], [0]
fil = np.r_[0, np.cumsum(np.hypot(*np.diff(con, axis=0).T))]
nc = int(fil[-1] / .03)
s = np.linspace(0, fil[-1], nc, endpoint=False)
con = np.c_[np.interp(s, fil, con[:, 0]), np.interp(s, fil, con[:, 1])]
for _ in range(3):
    con = (np.roll(con, 1, 0) + 2 * con + np.roll(con, -1, 0)) / 4
cp = lambda x, z: float(N.map_coordinates(campo, [[(x - X[0]) / q], [(z - Z[0]) / q]], order=1)[0])
PX_, PZ_ = .238, .150      # losangos
for l in (-1, 1):
    cordao([tuple(p) for p in con], l, .026, True, -1)
    for i in range(-14, 15):
        for j in range(-4, 30):
            xc, zc = i * PX_ / 2, j * PZ_ / 2
            if (i + j) % 2 == 0:
                pts = [(xc + d * .011, zc) for d in (-1, 1)]
                if cp(xc, zc) > .05:
                    cordao(pts, l, .016, False, xc * .5 + zc)
                for sg in (-1, 1):       # traço entre nós
                    x2, z2 = xc + sg * PX_ / 2, zc + PZ_ / 2
                    ps = [(xc + (x2 - xc) * k, zc + (z2 - zc) * k) for k in (.20, .4, .6, .80)]
                    if all(cp(*p) > .035 for p in ps):
                        cordao(ps, l, .0165, False, (xc + x2) * .25 + (zc + z2) / 2)
np.savez_compressed("luva.npz", V=V.astype("f4"), F=Fa.astype("i4"), RV=np.array(RV_, "f4"), RN=np.array(RNv, "f4"), RM=np.array(RU_, "f4"),
                    RF4=np.array([f for f in RF if len(f) == 4], "i4"), RF7=np.array([f for f in RF if len(f) == 7], "i4"),
                    punho=np.array([(x, alt(x, .0)) for x in np.linspace(-.71, .71, 41)], "f4"))
print(len(V), len(Fa), len(RV_), V.min(0), V.max(0))
