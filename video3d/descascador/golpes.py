"""Forma do legume em pé e passadas do descascador. Usado pela simulação (fios.py) e pela cena."""
import math

ZP = .085                      # topo do prato (fundo)
CENOURA = [(0, .285), (.4, .31), (1.0, .345), (1.7, .39), (2.3, .425), (2.6, .43), (2.78, .405), (2.90, .34), (2.97, .24), (3.0, .12)]   # ponta aparada embaixo, rama em cima
PEPINO = [(0, .38), (.5, .40), (1.5, .41), (2.4, .405), (2.9, .40)]           # aparado dos dois lados
H0 = .32                       # onde a passada começa
SAI = .20                      # comprimento do caminho por dentro da cabeça


def raio(tab, h):
    if h <= 0:
        return tab[0][1]
    for (a, ra), (b, rb) in zip(tab, tab[1:]):
        if h <= b:
            return ra + (rb - ra) * (h - a) / (b - a)
    return tab[-1][1]


# (tipo, início, fim, ângulo em graus, profundidade acumulada, fitas): 0 = casca, 1 = tirinha
A1, A2, A3 = -14, 46, -72
CEN = [(0, .30, .66, A1, .04, 1), (1, .88, 1.26, A1, .12, 11),
       (0, 1.46, 1.76, A2, .04, 1), (0, 1.92, 2.22, A3, .04, 1),
       (1, 2.40, 2.72, A2, .12, 11), (1, 2.86, 3.16, A1, .185, 11), (1, 3.30, 3.60, A3, .12, 11), (1, 3.74, 4.04, A2, .185, 11)]
PEP = [(1, .10, .42, A3, .12, 11), (1, .56, .88, A1, .12, 11), (1, 1.02, 1.32, A2, .12, 11), (1, 1.46, 1.78, A1, .20, 11), (1, 1.94, 2.26, A2, .20, 11), (1, 2.42, 2.74, A2, .27, 11)]
SIMS = dict(cen=(CENOURA, CEN, 4.5, 2.80), pep=(PEPINO, PEP, 3.0, 2.95))     # forma, passadas, duração, fim da passada
PASSO = .050                   # distância entre dentinhos


def avanco(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u) * .55 + u * .45


def base(tab, ang, prof, h):
    """Ponto da lâmina no legume, tangente (pra cima) e normal (pra fora)."""
    a = math.radians(ang)
    f = (math.sin(a), -math.cos(a))
    r = raio(tab, h) - prof
    d = (raio(tab, h + .15) - raio(tab, h - .15)) / .30
    m = math.hypot(1, d)
    return (f[0] * r, f[1] * r, ZP + h), (f[0] * d / m, f[1] * d / m, 1 / m), (f[0] / m, f[1] / m, -d / m), (math.cos(a), math.sin(a), 0)
