"""Simulador de Reels calibrado com a conta (dados.json). Atualize os dados e rode: python3 simulador/simula.py
Mecanismo oficial do Instagram: público pequeno -> quem vai bem passa pra um público um pouco maior -> repete.
O tamanho dos degraus e a chance de passar NÃO são públicos: aqui saem dos nossos números.
Views finais = PISO x cauda de Pareto(a): a chance de dobrar de público é 2^-a, igual em todo degrau."""
import json
from pathlib import Path
import numpy as np
R = np.random.default_rng(30122026)
D = json.loads((Path(__file__).parent / "dados.json").read_text())
V = np.array([x[1] for x in D["3d"]], float); P = np.array([x[2] for x in D["3d"]])
L, S, E = (sum(x[i] for x in D["3d"]) for i in (3, 4, 5)); T = P.sum()
PISO, N = 140.0, 200_000

def alfa(v, n): return R.gamma(len(v), 1 / np.log(np.maximum(v, PISO * 1.001) / PISO).sum(), n)
def sorteia(a): return PISO * R.random(np.shape(a)) ** (-1 / a)

print(f"BASE: {len(V)} videos, {T} pessoas, {V.sum():.0f} views, {L} curtidas, {S} salvos, {E} envios")
print("pessoas por video:", sorted(P))
# 1) prova: calibra com os 6 primeiros, preve os 5 seguintes
a = alfa(V[:6], N); prev = sorteia(np.repeat(a[:, None], 5, 1))
lo, hi = np.percentile(prev, [10, 90]); som = prev.sum(1)
print(f"PROVA: faixa 80% prevista {lo:.0f}-{hi:.0f}; real {V[6:].astype(int)}; dentro {((V[6:]>=lo)&(V[6:]<=hi)).sum()}/5; soma prevista {np.percentile(som,10):.0f}-{np.percentile(som,90):.0f}, real {V[6:].sum():.0f}")
# 2) chance de dobrar
a = alfa(V, N); q1, q2, q3 = D["fontes"]["contas_pequenas_views_quartis"]
t1, t2 = np.log(1.5) / np.log(q2 / q1), np.log(2) / np.log(q3 / q2)
print(f"DOBRAR: nos {np.mean(2**-a):.3f} ({np.percentile(2**-a,5):.3f}-{np.percentile(2**-a,95):.3f}); contas pequenas {2**-t1:.2f}/{2**-t2:.2f}")
# 3) tipos. m = quanto o formato rende contra Reels parecidos; associacao, nao causa: m^f, f sorteado de 0 a 1
v = D["fontes"]["virlo"]; leg = v["legenda_41a100"] / v["legenda_300+"]
tipos = {"Pessoa falando pra camera": v["talking_head"] / v["faceless"], "3D de 30 a 60 s": v["30a60s"] / v["ate15s"], "3D atual": 1.0,
 "3D com legenda curta": leg, "3D comparando lado a lado": v["split"] / v["faceless"], "Esquete (absurdo)": v["skit"] / v["faceless"], "Esquete + legenda curta": v["skit"] / v["faceless"] * leg}
med = PISO * 2 ** (1 / a)
def cen(m, modo):
    k = m ** R.random(N)
    if modo == "escala": return sorteia(a) * k
    novo = np.maximum(med * k, PISO * 1.02); return sorteia(np.log(2) / np.log(novo / PISO))
print("TIPO | modo | mediana | faixa 80% | >500 | >1000 | >10000 | mes(180): chance de 1 video >1000 / >10000")
for nome, m in tipos.items():
    for modo in ("escala", "cauda"):
        x = np.minimum(cen(m, modo), 5e7); p = [(x > c).mean() for c in (500, 1000, 10000)]
        # o mes usa o MESMO parametro incerto nos 180 videos
        aa = a[:4000]; k = m ** R.random(4000)
        al = aa if modo == "escala" else np.log(2) / np.log(np.maximum(PISO * 2 ** (1 / aa) * k, PISO * 1.02) / PISO)
        y = PISO * R.random((4000, 180)) ** (-1 / al[:, None]) * (k[:, None] if modo == "escala" else 1)
        print(f"{nome} x{m:.2f} | {modo} | {np.median(x):.0f} | {np.percentile(x,10):.0f}-{np.percentile(x,90):.0f} | {p[0]:.3f} | {p[1]:.4f} | {p[2]:.5f} | {(y.max(1)>1000).mean():.2f} / {(y.max(1)>10000).mean():.3f}")
d2 = np.array(D["2d_views"]); print("2D antigo (real):", "mediana", np.median(d2), "passou de 100:", (d2 > 100).sum(), "de", len(d2))
# 4) pessoas: cada uma decide sozinha; taxas incertas (Beta de Jeffreys)
def tx(k): return R.beta(k + .5, T - k + .5, 20000)
for nome, k in (("curtir", L), ("salvar", S), ("enviar", E)):
    t = tx(k); g = R.binomial(1000, t); print(f"a cada 1000 pessoas, {nome}: {np.median(g):.0f} ({np.percentile(g,5):.0f}-{np.percentile(g,95):.0f})")
b = 1100 / 188800; print(f"envio de marca grande (Dash 2026): {b*1000:.1f} por 1000; se fossemos iguais, chance de 0 em {T}: {(1-b)**T:.5f}")
for mult in (1.28, 1.46, 2.25): print(f"emocional x{mult}: enviar por 1000, teto 95%: {np.percentile(tx(E),95)*mult*1000:.1f}, central {np.median(tx(E))*mult*1000:.2f}")
# ficha de 1000 pessoas do nosso video
r = P.sum() / V.sum(); print(f"views por pessoa {1/r:.2f}; 2D {126/113:.2f}")
from math import comb
rr = V / P; o = lambda z: np.argsort(np.argsort(z)); print("correlacao (ordem) rever x alcance:", round(float(np.corrcoef(o(rr), o(P))[0, 1]), 2))
