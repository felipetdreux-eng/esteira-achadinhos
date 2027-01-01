"""Pinta o tecido bordado de margaridas (cor + relevo dos pontos). Roda uma vez aqui (precisa de pillow); as máquinas só leem os .png."""
import math
import random

from PIL import Image, ImageDraw, ImageFilter

W, H, S = 1110, 1560, 2
rnd = random.Random(11)
cor = Image.new("RGB", (W * S, H * S), (10, 13, 30))
alt = Image.new("L", (W * S, H * S), 40)
dc, da = ImageDraw.Draw(cor), ImageDraw.Draw(alt)
# trama do pano
for i in range(0, H * S, 6):
    dc.line((0, i, W * S, i), (14, 18, 40), 2)
    da.line((0, i, W * S, i), 52, 2)
for i in range(0, W * S, 6):
    dc.line((i, 0, i, H * S), (8, 10, 25), 1)


def fio(x0, y0, x1, y1, c, l=7, h=170):
    """Um ponto de linha: mais claro no meio, sombra na beira."""
    k = lambda q: tuple(max(0, min(255, int(v * q))) for v in c)
    for lg, q, a in ((l + 3, .55, h - 70), (l, .93, h - 15), (l * .45, 1.08, h + 45)):
        p = (x0 * S, y0 * S, x1 * S, y1 * S)
        dc.line(p, k(q), max(1, round(lg * S / 2)))
        da.line(p, max(0, min(255, int(a))), max(1, round(lg * S / 2)))


def no(x, y, r, c):
    for q, f, a in ((1.25, .55, 120), (1, .95, 200), (.55, 1.15, 250)):
        b = [(x - r * q) * S, (y - r * q) * S, (x + r * q) * S, (y + r * q) * S]
        dc.ellipse(b, tuple(min(255, int(v * f)) for v in c))
        da.ellipse(b, a)


def caule(p, q, curva):
    mx, my = (p[0] + q[0]) / 2 - (q[1] - p[1]) * curva, (p[1] + q[1]) / 2 + (q[0] - p[0]) * curva
    pts = [((1 - t) ** 2 * p[0] + 2 * t * (1 - t) * mx + t * t * q[0], (1 - t) ** 2 * p[1] + 2 * t * (1 - t) * my + t * t * q[1]) for t in [i / 16 for i in range(17)]]
    for a, b in zip(pts, pts[1:]):
        fio(*a, *b, (18, rnd.randint(74, 92), 62), 6, 130)
    return pts


def folha(x, y, a, c):
    n = 15
    for i in range(n):
        u = (i + .5) / n
        w = c * .30 * math.sin(math.pi * u ** .8)
        bx, by = x + c * u * math.cos(a), y + c * u * math.sin(a)
        for l in (-1, 1):
            d = a + l * .75
            fio(bx, by, bx + w * 1.5 * math.cos(d), by + w * 1.5 * math.sin(d), (20, rnd.randint(78, 104), rnd.randint(62, 74)), 6, 140)


def margarida(x, y, r, de=0, ate=math.tau, giro=0):
    n = max(5, round(13 * (ate - de) / math.tau))
    for i in range(n):
        a = giro + de + (ate - de) * (i + .5) / n + rnd.uniform(-.06, .06)
        L = r * rnd.uniform(.86, 1.06)
        for j in range(7):
            s = (j - 3) / 3
            b = a + s * .17
            k = rnd.randint(214, 244)
            e = L * (1 - .13 * abs(s) ** 2) * rnd.uniform(.93, 1.02)
            fio(x + r * .2 * math.cos(a + s * .35), y + r * .2 * math.sin(a + s * .35), x + e * math.cos(b), y + e * math.sin(b), (k - 10, k - 4, min(255, k + 12)), 6)
    for _ in range(17):
        q, a = r * .24 * math.sqrt(rnd.random()), rnd.uniform(0, 6.3)
        no(x + q * math.cos(a), y + q * math.sin(a), r * .085, (255, rnd.randint(168, 196), 22))


def broto(x, y, r, a):
    for i in range(5):
        b = a + (i - 2) * .3
        fio(x, y, x + r * math.cos(b), y + r * math.sin(b), (236, 240, 248), 6)
    for _ in range(6):
        no(x + rnd.uniform(-7, 7) - 4 * math.cos(a), y + rnd.uniform(-7, 7) - 4 * math.sin(a), 6, (250, 176, 26))


# posições espalhadas
P, t = [], 0
while len(P) < 46 and t < 90000:
    t += 1
    p = (rnd.uniform(10, W - 10), rnd.uniform(10, H - 10), rnd.uniform(70, 90))
    if all(math.hypot(p[0] - q[0], p[1] - q[1]) > (p[2] + q[2]) * 1.10 for q in P):
        P.append(p)
for x, y, r in P:
    a = math.pi / 2 + rnd.uniform(-.5, .5)
    pts = caule((x, y), (x + 210 * math.cos(a), y + 210 * math.sin(a)), rnd.uniform(-.25, .25))
    for k in (8, 11, 14):
        folha(*pts[k], a + rnd.choice((-1, 1)) * rnd.uniform(.6, 1.0) + (math.pi if rnd.random() < .3 else 0), rnd.uniform(50, 72))
for _ in range(600):
    x, y = rnd.uniform(0, W), rnd.uniform(0, H)
    if all(math.hypot(x - q[0], y - q[1]) > q[2] + 34 for q in P) and sum(1 for b in P if len(b) == 3 and b[2] == 20) < 34:
        P.append((x, y, 20))
        broto(x, y, 30, rnd.uniform(0, 6.3))
for x, y, r in P:
    if r > 30:
        if rnd.random() < .38:
            g = rnd.uniform(.6, 1.6)
            margarida(x, y, r * 1.12, 0, 2.7, g - .6)
        else:
            margarida(x, y, r, 0, math.tau, rnd.uniform(0, 1))
cor.resize((W, H), Image.LANCZOS).save("bordado_cor.png")
alt.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.6)).save("bordado_alt.png")
