"""Pinta os sachês e as camisetas (só na tua máquina, precisa de pillow). Saída: arte/*.jpg"""
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

A = Path(__file__).resolve().parent
OUT = A / "arte"
OUT.mkdir(exist_ok=True)
FS = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
W, H = 1000, 1480
CORES = dict(ocean=(126, 178, 208), rose=(226, 150, 170), jasmine=(222, 168, 58), lily=(228, 208, 140), lavender=(178, 146, 214), lemon=(150, 200, 70))
FAIXA = dict(ocean=(18, 104, 170), rose=(128, 26, 40), jasmine=(240, 232, 205), lily=(196, 140, 40), lavender=(238, 232, 242), lemon=(246, 240, 205))


def petala(d, x, y, a, c, l, cor):
    """Elipse girada."""
    p = []
    for k in range(24):
        t = math.tau * k / 24
        u, v = c / 2 + c / 2 * math.cos(t), l / 2 * math.sin(t)
        p.append((x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)))
    d.polygon(p, fill=cor)


def rosa(d, x, y, r, g):
    for k in range(3):
        petala(d, x, y, g.uniform(0, 6.3), r * 1.6, r * .6, (40, 92, 44))
    for k, (q, c) in enumerate(((1, (176, 40, 60)), (.82, (206, 70, 90)), (.62, (226, 112, 128)), (.42, (196, 52, 74)), (.22, (240, 160, 168)))):
        n = 6 - k // 2
        f = g.uniform(0, 6)
        for i in range(n):
            a = f + math.tau * i / n
            d.ellipse((x + r * q * .42 * math.cos(a) - r * q * .62, y + r * q * .42 * math.sin(a) - r * q * .62, x + r * q * .42 * math.cos(a) + r * q * .62, y + r * q * .42 * math.sin(a) + r * q * .62), fill=c)


def lavanda(d, x, y, h, a, g):
    x1, y1 = x + h * math.sin(a), y - h * math.cos(a)
    d.line((x, y, x1, y1), fill=(92, 128, 84), width=7)
    for k in range(15):
        u = .38 + .62 * k / 14
        for s in (-1, 1):
            px, py = x + (x1 - x) * u, y + (y1 - y) * u
            petala(d, px, py, a - math.pi / 2 + s * .8, 34 * (1.15 - .55 * (u - .38)), 20, g.choice(((112, 78, 168), (140, 104, 194), (88, 60, 142))))


def flor(d, x, y, r, n, cor, miolo, g, larg=.5):
    f = g.uniform(0, 6)
    for k in range(2):
        petala(d, x, y, f + 1.3 + 2.6 * k, r * 1.7, r * .5, (86, 128, 60))
    for i in range(n):
        petala(d, x, y, f + math.tau * i / n, r * 1.07, r * larg * 1.1, tuple(int(c * .80) for c in cor))
        petala(d, x, y, f + math.tau * i / n, r, r * larg, cor)
    d.ellipse((x - r * .2, y - r * .2, x + r * .2, y + r * .2), fill=miolo)


def peixe(d, x, y, r, s, c1, c2):
    d.polygon([(x - s * r * .8, y), (x - s * r * 1.5, y - r * .55), (x - s * r * 1.3, y), (x - s * r * 1.5, y + r * .55)], fill=c1)
    d.polygon([(x - r * .5, y - r * .4), (x + r * .1, y - r * .95), (x + r * .4, y - r * .4)], fill=c2)
    d.ellipse((x - r, y - r * .62, x + r, y + r * .62), fill=c1)
    for k in (-.35, .15):
        d.rectangle((x + s * k * r - r * .12, y - r * .55, x + s * k * r + r * .12, y + r * .55), fill=c2)
    d.ellipse((x + s * r * .62 - 9, y - 20, x + s * r * .62 + 9, y - 2), fill=(15, 15, 20))


def limao(d, x, y, r, c):
    d.ellipse((x - r, y - r, x + r, y + r), fill=c)
    d.ellipse((x - r * .88, y - r * .88, x + r * .88, y + r * .88), fill=(252, 248, 222))
    for k in range(9):
        d.pieslice((x - r * .8, y - r * .8, x + r * .8, y + r * .8), k * 40 + 4, k * 40 + 36, fill=tuple(min(255, int(v * 1.08)) for v in c))


def faixa(n, w):
    im = Image.new("RGB", (w, H), FAIXA[n])
    d, g = ImageDraw.Draw(im), random.Random(5)
    if n == "ocean":
        for y in range(H):
            u = y / H
            d.line((0, y, w, y), fill=(int(30 - 20 * u), int(150 - 84 * u), int(206 - 70 * u)))
        for k in range(16):
            x = g.uniform(0, w)
            for j in range(6):
                petala(d, x + g.uniform(-20, 20), H - 20 * j, -math.pi / 2 + g.uniform(-.7, .7), 110, 26, g.choice(((206, 70, 84), (236, 130, 64), (120, 70, 150), (40, 140, 120))))
        for x, y, r, s, a, b in ((90, 110, 74, 1, (250, 200, 40), (24, 28, 44)), (240, 250, 82, -1, (246, 120, 40), (250, 244, 236)), (110, 380, 60, 1, (240, 240, 240), (30, 34, 60)), (210, 1020, 84, -1, (250, 206, 60), (20, 40, 100)), (100, 1180, 70, 1, (236, 96, 60), (250, 240, 230)), (230, 1310, 52, -1, (250, 220, 120), (40, 40, 60))):
            peixe(d, x, y, r, s, a, b)
        for _ in range(30):
            x, y, r = g.uniform(0, w), g.uniform(0, H), g.uniform(4, 12)
            d.ellipse((x - r, y - r, x + r, y + r), outline=(190, 230, 246), width=3)
    elif n == "rose":
        for k in range(11):
            rosa(d, (k % 2) * w * .62 + w * .18 + g.uniform(-16, 16), 70 + k * 138, g.uniform(62, 80), g)
    elif n == "lavender":
        for k in range(20):
            lavanda(d, g.uniform(20, w - 20), 200 + k * 76, g.uniform(210, 300), g.uniform(-.4, .4), g)
    elif n == "jasmine":
        for k in range(15):
            flor(d, (k % 2) * w * .55 + w * .22 + g.uniform(-22, 22), 50 + k * 104, g.uniform(62, 82), 5, (255, 253, 244), (238, 190, 50), g, .52)
    elif n == "lily":
        for k in range(11):
            x, y = (k % 2) * w * .5 + w * .25, 70 + k * 138
            f = g.uniform(0, 6)
            for i in range(6):
                petala(d, x, y, f + math.tau * i / 6, 104, 40, (238, 206, 118))
                petala(d, x + 6 * math.cos(f + math.tau * i / 6), y + 6 * math.sin(f + math.tau * i / 6), f + math.tau * i / 6, 84, 24, (212, 160, 62))
            d.ellipse((x - 12, y - 12, x + 12, y + 12), fill=(250, 232, 170))
    else:
        for k in range(12):
            limao(d, (k % 2) * w * .66 + w * .16 + g.uniform(-14, 14), 60 + k * 124, g.uniform(74, 96), g.choice(((246, 206, 30), (136, 190, 40), (240, 130, 40), (214, 60, 50))))
        for k in range(10):
            petala(d, g.uniform(0, w), g.uniform(0, H), g.uniform(0, 6), 84, 36, (60, 130, 50))
    return im


def sache(n):
    im = Image.new("RGB", (W, H), CORES[n])
    d = ImageDraw.Draw(im)
    for x in range(0, W, 12):                       # papel canelado
        c = tuple(int(v * .955) for v in CORES[n])
        d.line((x, 0, x, H), fill=c, width=4)
    fw = 340
    im.paste(faixa(n, fw), ((W - fw) // 2, 0))
    bord = (112, 52, 66)
    for x in ((W - fw) // 2, (W + fw) // 2):
        d.line((x, 0, x, H), fill=bord, width=5)
    bx = (175, 650, 825, 960)
    d.rectangle(bx, fill=(250, 246, 242), outline=bord, width=6)
    el = (335, 380, 665, 830)
    d.ellipse(el, fill=(250, 246, 242), outline=bord, width=6)
    d.ellipse((368, 424, 632, 786), outline=bord, width=3)
    # ramo no oval
    d.line((500, 760, 500, 560), fill=bord, width=6)
    for k in range(4):
        for s in (-1, 1):
            petala(d, 500, 735 - 42 * k, -math.pi / 2 + s * .95, 74 - 8 * k, 24, bord)
    for k in range(6):
        petala(d, 500, 530, math.tau * k / 6 - math.pi / 2, 62, 34, bord)
    d.ellipse((485, 515, 515, 545), fill=(250, 246, 242))
    d.rectangle((325, 782, 675, 954), fill=(250, 246, 242))
    f = ImageFont.truetype(FS, 96 if len(n) < 7 else 84)
    t = n.upper()
    d.text((500, 858), t, font=f, fill=(70, 36, 48), anchor="mm")
    d.line((500 - d.textlength(t, f) / 2, 912, 500 + d.textlength(t, f) / 2, 912), fill=bord, width=4)
    d.text((500, 934), "scented sachet", font=ImageFont.truetype(FS, 28), fill=(90, 60, 70), anchor="mm")
    for y in (26, H - 26):                          # solda da borda
        for k in range(0, 40, 8):
            d.line((0, y - 20 + k, W, y - 20 + k), fill=tuple(int(v * .9) for v in CORES[n]), width=2)
    im.resize((750, 1110), Image.LANCZOS).save(OUT / f"s_{n}.jpg", quality=90)


# camisetas: UV do molde, x -1.35..1.35, z -2.35..0.15
CW, CH = 1080, 1000
px = lambda x, z: ((x + 1.35) / 2.7 * CW, (.15 - z) / 2.5 * CH)
EP = 1.24


def camisa(nome, cor, listra=None, desenho=None, suja=False):
    im = Image.new("RGB", (CW, CH), cor)
    d, g = ImageDraw.Draw(im), random.Random(2)
    if listra:
        for k in range(12):
            z = -.30 - .165 * k
            a, b = px(-1.35, z), px(1.35, z - .07)
            d.rectangle((a[0], a[1], b[0], b[1]), fill=listra)
    if desenho == "sol":
        x, y = px(0, -.88)
        for k in range(12):
            petala(d, x + 74 * math.cos(math.tau * k / 12), y + 74 * math.sin(math.tau * k / 12), math.tau * k / 12, 42, 18, (244, 240, 226))
        d.ellipse((x - 58, y - 58, x + 58, y + 58), fill=(244, 240, 226))
    if desenho == "onda":
        for k in range(3):
            pts = [px(-.36 + .72 * i / 40, -.78 - .13 * k + .035 * math.sin(i * .6)) for i in range(41)]
            d.line(pts, fill=(246, 246, 240), width=15, joint="curve")
    if suja:
        m = Image.new("L", (CW, CH), 0)
        q = ImageDraw.Draw(m)
        for x, z, r, v in ((-.60, -.66, .24, 150), (.60, -.66, .24, 150), (0, -.34, .18, 110), (.10, -1.25, .22, 120), (-.25, -1.62, .16, 100), (.38, -1.72, .12, 120)):
            a = px(x, z)
            q.polygon([(a[0] + r * 400 * (1 + .22 * math.sin(3 * t + x * 9) + .1 * math.sin(7 * t)) * math.cos(t), a[1] + r * 400 * (1 + .22 * math.sin(3 * t + x * 9) + .1 * math.sin(7 * t)) * math.sin(t)) for t in [math.tau * k / 60 for k in range(60)]], fill=v)
        soft = m.filter(ImageFilter.GaussianBlur(9))
        im.paste((118, 112, 30), (0, 0), soft)
        an = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(9)), m.filter(ImageFilter.MinFilter(9))).filter(ImageFilter.GaussianBlur(3))
        im.paste((92, 74, 20), (0, 0), an.point(lambda v: int(v * .7)))
        d = ImageDraw.Draw(im)
        for x, z, r in ((.16, -.92, .055), (.27, -1.02, .035), (.10, -1.05, .028), (-.34, -1.1, .04)):        # molho
            a = px(x, z)
            d.ellipse((a[0] - r * 400, a[1] - r * 440, a[0] + r * 400, a[1] + r * 440), fill=(150, 44, 14))
    esc = tuple(int(c * .80) for c in cor)
    for s in (-1, 1):                               # costura de punho e barra
        T, C = (.97, -.50), (.77, -.73)
        for k, w in ((.07, 3), (.095, 3)):
            n = (-k * .76, k * -.66 * -1)
            d.line([px(s * (T[0] * EP - k * .75), T[1] * EP + k * .05), px(s * (C[0] * EP - k * .75), C[1] * EP + k * .05)], fill=esc, width=w)
    for z in (-1.74 * EP + .07, -1.74 * EP + .095):
        d.line([px(-1, z), px(1, z)], fill=esc, width=3)
    for gola in (.20, .06):                         # gola canelada
        pts = [px(.20 * EP * math.cos(a) * 1.16, -gola * EP * math.sin(a) * 1.16 - .012) for a in [math.pi * k / 30 for k in range(31)]]
        if gola == .20:
            d.line(pts, fill=esc, width=20, joint="curve")
    im.save(OUT / f"c_{nome}.jpg", quality=90)


if __name__ == "__main__":
    for n in CORES:
        sache(n)
    camisa("sol", (222, 158, 34), desenho="sol")
    camisa("listra", (232, 228, 218), (30, 52, 96))
    camisa("onda", (52, 134, 190), desenho="onda")
    camisa("suja", (186, 176, 120), suja=True)
    camisa("coral", (206, 78, 60))
    camisa("verde", (40, 118, 88), (222, 214, 190))
    fs = [Image.open(OUT / f"s_{n}.jpg").resize((300, 444)) for n in CORES] + [Image.open(OUT / f"c_{n}.jpg").resize((300, 278)) for n in ("sol", "listra", "onda", "suja", "coral", "verde")]
    g = Image.new("RGB", (1800, 730))
    for i, f in enumerate(fs):
        g.paste(f, (i % 6 * 300, i // 6 * 448))
    g.save("/tmp/fab/arte.jpg")
