"""Pinta o desenho do tapete (cor + relevo) e salva em arte.npz. Roda uma vez aqui (precisa de pillow); as máquinas só leem o .npz."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, S = 1500, 900, 2
VERDE, CREME, ROSA, ROSAE = (128, 166, 124), (240, 229, 214), (238, 150, 172), (196, 92, 122)
BRANCO, CINZA, LARANJA, LARE, PRETO = (250, 249, 245), (206, 208, 208), (250, 156, 22), (186, 92, 6), (20, 20, 22)
cor, alt = Image.new("RGB", (W * S, H * S), CREME), Image.new("L", (W * S, H * S), 60)
dc, da = ImageDraw.Draw(cor), ImageDraw.Draw(alt)


def cat(P, fecha=True, n=14):
    """Curva suave pelos pontos."""
    P = np.array(P, float)
    k, out = len(P), []
    for i in range(k if fecha else k - 1):
        p = [P[(i + j) % k] if fecha else P[min(max(i + j, 0), k - 1)] for j in (-1, 0, 1, 2)]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(.5 * (2 * p[1] + (p[2] - p[0]) * t + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t * t + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * t ** 3))
    if not fecha:
        out.append(P[-1])
    return [tuple(q * S) for q in out]


def mancha(P, c, a, borda=None, lb=0):
    q = cat(P)
    dc.polygon(q, c)
    da.polygon(q, a)
    if borda:
        dc.line(q + q[:2], borda, lb * S, joint="curve")
        da.line(q + q[:2], a - 70, lb * S, joint="curve")


def risco(P, c, l, a):
    q = cat(P, False)
    dc.line(q, c, l * S, joint="curve")
    da.line(q, a, l * S, joint="curve")


for i in range(12):
    x = 750 + (i - 5.5) * 119
    dc.rectangle([(x - 36) * S, 0, (x + 36) * S, H * S], VERDE)
    da.rectangle([(x - 36) * S, 0, (x + 36) * S, H * S], 72)
    for l in (-36, 36):
        da.line([(x + l) * S, 0, (x + l) * S, H * S], 30, 5 * S)
# pescoço e cabeça
corpo = [(700, 300), (640, 400), (612, 500), (622, 575), (650, 660), (655, 740), (632, 815), (580, 905), (600, 960), (960, 960), (990, 905), (940, 825), (880, 745), (852, 690), (858, 640), (880, 560), (905, 480), (900, 390), (860, 315), (780, 285)]
mancha(corpo, BRANCO, 130, (168, 164, 158), 8)
mancha([(625, 545), (700, 600), (790, 640), (858, 655), (853, 690), (862, 722), (800, 700), (735, 655), (680, 600)], CINZA, 118)
mancha([(905, 800), (950, 850), (985, 905), (960, 930), (930, 880)], CINZA, 118)
risco([(622, 540), (660, 568), (725, 566)], (168, 168, 172), 10, 70)
# turbante
turb = [(612, 555), (575, 520), (548, 455), (524, 395), (522, 335), (540, 290), (536, 225), (560, 160), (610, 124), (675, 122), (735, 110), (800, 118), (850, 150), (888, 195), (910, 250), (922, 310), (931, 370), (926, 440), (912, 505), (893, 500), (902, 430), (895, 385), (862, 335), (815, 303), (770, 298), (715, 320), (665, 365), (632, 420), (612, 480)]
mancha(turb, ROSA, 190, ROSAE, 9)
for p in ([(545, 285), (590, 225), (650, 165), (690, 128)], [(545, 262), (570, 200), (625, 160)], [(590, 268), (660, 222), (745, 200), (790, 215), (770, 245), (700, 270), (620, 330), (575, 420), (580, 500)],
          [(690, 158), (770, 150), (825, 170), (832, 220), (800, 262), (730, 285), (650, 345), (603, 430), (596, 520)], [(560, 440), (575, 360), (625, 300), (690, 255)], [(612, 245), (680, 200), (750, 180)],
          [(805, 150), (838, 185), (830, 238), (870, 268), (905, 320), (922, 380)], [(818, 262), (870, 305), (905, 370), (915, 440)], [(800, 285), (860, 322), (893, 372)]):
    risco(p, ROSAE, 9, 20)
# bico
mancha([(778, 462), (812, 466), (836, 448), (852, 490), (880, 545), (925, 590), (930, 625), (900, 648), (850, 645), (800, 622), (765, 580), (728, 550), (728, 525), (752, 505)], LARANJA, 200, LARE, 11)
risco([(736, 548), (785, 590), (830, 618), (880, 634)], LARE, 9, 110)
mancha([(858, 612), (872, 594), (898, 598), (904, 620), (884, 634), (864, 628)], (255, 208, 128), 222)
for x in (797, 849):
    mancha([(x - 8, 500), (x, 492), (x + 8, 506), (x + 4, 520), (x - 5, 516)], (110, 40, 10), 150)
# óculos
risco([(608, 412), (650, 410)], PRETO, 18, 235)
risco([(930, 405), (966, 408)], PRETO, 16, 235)
risco([(776, 412), (805, 400), (834, 410)], PRETO, 13, 235)
for x, y, a, b in ((708, 431, 73, 56), (891, 428, 61, 54)):
    c = [(x + a * np.cos(w), y + b * np.sin(w)) for w in np.linspace(0, 2 * np.pi, 14, endpoint=False)]
    mancha(c, (78, 78, 84), 200, PRETO, 15)
# barra de fora
y, x = np.mgrid[0:H, 0:W]
q = np.maximum(np.abs(np.c_[(x - W / 2 + .5).ravel(), (y - H / 2 + .5).ravel()]) - [W / 2 - 430, H / 2 - 430], 0)
d = 430 - np.hypot(q[:, 0], q[:, 1]).reshape(H, W)               # distância até a beira, em px
c = np.array(cor.resize((W, H), Image.LANCZOS)).astype(float)
h = np.array(alt.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2.2))).astype(float)
b = np.clip((52 - d) / 3, 0, 1)
c = c * (1 - b[..., None]) + np.array(CREME) * b[..., None]
h = h * (1 - b) + 120 * b - 100 * np.exp(-((d - 53) / 4) ** 2)
c *= (1 - .22 * np.exp(-((d - 53) / 4) ** 2))[..., None]
c, h = np.clip(c, 0, 255).astype(np.uint8), np.clip(h, 0, 255).astype(np.uint8)
np.savez_compressed("arte.npz", cor=c[::2, ::2], alt=h[::2, ::2])
Image.fromarray(c).save("/tmp/fab/tapete-patinho/arte.jpg")
