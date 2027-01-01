"""Conta de um colar dentro da conta de outro (ou dentro da porta), por quadro. python3 bate.py [de] [ate]"""
import sys
de, ate = (int(x) for x in (sys.argv[1:3] if len(sys.argv) > 2 else (180, 360)))
sys.argv = ["x"]
import numpy as np
from scipy.spatial import cKDTree
import cena as c
F = c.Filme()
U = {}
for k, x in enumerate(F.colar):
    def nova(X, mostra=None, k=k, x=x, f=x.linha):
        U[k] = (X if mostra is None else X[mostra], x.r)
        f(X, mostra)
    x.linha = nova
soma = {}
for f in range(de, ate):
    U.clear()
    F.pose(f)
    for i in U:
        n = int((U[i][0][:, 1] > -U[i][1] - .02).sum())
        if n:
            soma.setdefault((i, "porta"), []).append(f"{f}:{n}")
        for j in U:
            if i < j and len(U[i][0]) and len(U[j][0]):
                d = cKDTree(U[i][0]).query(U[j][0])[0]
                n = int((d < .75 * (U[i][1] + U[j][1])).sum())
                if n:
                    soma.setdefault((i, j), []).append(f"{f}:{n}")
for k, v in sorted(soma.items(), key=str):
    print(k, " ".join(v))
