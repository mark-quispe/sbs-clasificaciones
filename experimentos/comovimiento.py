"""¿Qué tan seguido una clasificadora acompaña a otra en el mismo semestre? y propagación tras la cuota."""
import numpy as np, pandas as pd
import regla_direccion as R
from regla_direccion import BAJA, MANT, SUBE, wf, cuotas, f1c
import entidad_cuota as E  # noqa (redefine R.marcar); se restaura abajo

x = wf[wf.modelo == "xgboost"].copy()
for direc, nom in ((SUBE, "sube"), (BAJA, "baja")):
    tot = ac = 0
    for (P, e), g in x.groupby(["periodo", "entidad"]):
        if len(g) < 2:
            continue
        m = g["movimiento"].to_numpy()
        for i in range(len(g)):
            if m[i] == direc:
                otros = np.delete(m, i); tot += len(otros); ac += int((otros == direc).sum())
    print(f"{nom}: hermanos que se mueven igual el mismo semestre {ac}/{tot} = {ac/tot:.2f}")
base_s = (x.movimiento == SUBE).mean(); base_b = (x.movimiento == BAJA).mean()
print(f"tasa base sube {base_s:.3f} baja {base_b:.3f}")

def marcar(g, P, W_, regla, escala=1.0):
    pred = E.marcar(g, P, W_, "base")
    if regla == "base":
        return pred
    ent = g["entidad"].to_numpy(); nv = g["nivel_previo"].to_numpy()
    dirs = (SUBE,) if regla == "prop_sube" else (SUBE, BAJA)
    nuevo = pred.copy()
    for i in np.where(np.isin(pred, dirs))[0]:
        cond = (ent == ent[i]) & (pred == MANT)
        if regla.endswith("igual"):
            cond &= nv == nv[i]
        if pred[i] == SUBE:
            cond &= nv > 0
        nuevo[cond] = pred[i]
    return nuevo

R.marcar = marcar
for regla in ("base", "prop_sube", "prop_ambas", "prop_sube_igual", "prop_ambas_igual"):
    for m in ("xgboost", "logit_ordinal", "random_forest", "hist_gradient_boosting"):
        f, ac, mk = R.evaluar(m, regla, 8)
        fa, _, _ = R.evaluar(m, regla, 8, hasta="2021-09"); fb, _, _ = R.evaluar(m, regla, 8, desde="2022-03")
        fs, acs, ms = R.septiembre(m, regla, 8)
        print(f"{regla:17s} {m:24s} f1 {f:.3f} ({ac}/{mk})  18-21 {fa:.3f} 22-26 {fb:.3f}  sep {acs}/{ms} f1 {fs:.3f}")
