import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.argv = ["x", "oos.pkl", sys.argv[1]]
import numpy as np
import seleccion as S

def promedio(filtro, regla):
    sub = [c for c in S.cands if filtro(c) and c["regla"] == "umbral"]
    raw = np.mean([c["raw"] for c in sub], axis=0)
    c0 = sub[0]
    pb, ps = raw[:, 0].copy(), raw[:, 2].copy()
    import pandas as pd
    o = pd.DataFrame({"p_baja": pb, "p_sube": ps, "periodo": c0["per"]})
    # nivel previo para topes
    nv_mask_top = (c0["ps"] == 0)  # ps ya fue anulado para A+ en el candidato original
    ps[nv_mask_top] = 0
    if regla == "cuota":
        pb = pd.Series(pb).groupby(c0["per"]).rank(pct=True).to_numpy(); ps = pd.Series(ps).groupby(c0["per"]).rank(pct=True).to_numpy()
        ps[nv_mask_top] = 0
    return dict(modelo="prom", cid=0, esquema="-", regla=regla, params={}, per=c0["per"], y=c0["y"], pb=pb, ps=ps, raw=raw)

nuevos = []
for m in ["xgboost", "logit_ordinal", "random_forest", "hist_gradient_boosting"]:
    for esq in ["conjunto", "separado"]:
        for regla in ["umbral", "cuota"]:
            c = promedio(lambda c, m=m, esq=esq: c["modelo"] == m and c["esquema"] == esq, regla)
            c["modelo"] = f"prom_{m}_{esq}"; nuevos.append(c)
for esq in ["conjunto", "separado"]:
    for regla in ["umbral", "cuota"]:
        c = promedio(lambda c, esq=esq: c["esquema"] == esq, regla); c["modelo"] = f"ENSAMBLE_{esq}"; nuevos.append(c)
S.cands += nuevos
print("Ventana W =", S.W)
for c in sorted({c["modelo"] for c in nuevos}):
    for regla in ["umbral", "cuota"]:
        S.evaluar(lambda x, c=c, regla=regla: x["modelo"] == c and x["regla"] == regla, f"{c} {regla}")
