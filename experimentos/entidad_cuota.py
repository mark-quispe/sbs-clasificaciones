"""Opción A (cuota contando entidades / señal compartida por entidad) y C (mezcla de dirección adaptativa).

Reutiliza las probabilidades walk-forward guardadas; no reentrena. Septiembre 2026 solo se califica.
"""
import numpy as np, pandas as pd
import regla_direccion as R
from regla_direccion import BAJA, MANT, SUBE, wf, sep, cuotas, f1c

W = 8


def _top(puntaje, k):
    return [i for i in np.argsort(-puntaje, kind="stable") if np.isfinite(puntaje[i])][:k]


def marcar(g, P, W_, regla, escala=1.0):
    n = len(g)
    ts, tb = cuotas(P, W_)
    if regla.startswith("mezcla"):           # C: total con W, reparto con la mezcla de los últimos m reportes
        m = int(regla.split("_")[1])
        s_m, b_m = cuotas(P, m)
        tot = ts + tb
        ts, tb = (tot * s_m / (s_m + b_m), tot * b_m / (s_m + b_m)) if (s_m + b_m) > 0 else (ts, tb)
    k_s, k_b = int(round(ts * n)), int(round(tb * n))
    ps, pb = g["p_sube"].to_numpy(), g["p_baja"].to_numpy()
    nv = g["nivel_previo"].to_numpy().astype(float)
    ent = g["entidad"].to_numpy()
    s_dir, b_dir = ps - pb, pb - ps
    if regla.startswith("mezcla_ent"):     # combinado C + mezcla de entidad lam=0.5
        pass
    if regla.startswith("lam"):            # señal propia mezclada con la máxima de la entidad
        lam = float(regla.split("_")[1])
        mx_s = pd.Series(s_dir).groupby(ent).transform("max").to_numpy()
        mx_b = pd.Series(b_dir).groupby(ent).transform("max").to_numpy()
        s_dir, b_dir = (1 - lam) * s_dir + lam * mx_s, (1 - lam) * b_dir + lam * mx_b
    if regla.startswith("lammed"):
        pass
    s_dir = np.where(nv <= 0, -np.inf, s_dir)
    b_dir = np.where(nv >= 12, -np.inf, b_dir)
    pred = np.full(n, MANT)
    if regla in ("ent_pares", "ent_top"):  # A: elegir entidades por su mejor par y marcar todos sus pares
        for direc, sc, k in ((BAJA, b_dir, k_b), (SUBE, s_dir, k_s)):
            e_sc = pd.Series(sc).groupby(ent).max().sort_values(ascending=False)
            marcados, n_ent = 0, 0
            for e, v in e_sc.items():
                if not np.isfinite(v):
                    break
                if (regla == "ent_pares" and marcados >= k) or (regla == "ent_top" and n_ent >= k):
                    break
                idx = np.where((ent == e) & np.isfinite(sc) & (pred == MANT))[0]
                pred[idx] = direc; marcados += len(idx); n_ent += 1
        return pred
    pred[_top(b_dir, k_b)] = BAJA
    pred[_top(s_dir, k_s)] = SUBE
    return pred


R.marcar = marcar
MODELOS = ["xgboost", "logit_ordinal", "random_forest", "hist_gradient_boosting"]
REGLAS = ["base", "ent_pares", "ent_top", "lam_0.25", "lam_0.5", "lam_0.75", "lam_1.0",
          "mezcla_1", "mezcla_2", "mezcla_4"]
filas = []
for modelo in MODELOS:
    for regla in REGLAS:
        f, ac, m = R.evaluar(modelo, regla, W)
        fa, _, _ = R.evaluar(modelo, regla, W, hasta="2021-09")
        fb, _, _ = R.evaluar(modelo, regla, W, desde="2022-03")
        fs, acs, ms = R.septiembre(modelo, regla, W)
        filas.append(dict(modelo=modelo, regla=regla, f1_hist=round(f, 3), acierta=ac, marca=m,
                          f1_18_21=round(fa, 3), f1_22_26=round(fb, 3), sep_f1=round(fs, 3), sep_ac=acs, sep_marca=ms))
print(pd.DataFrame(filas).to_string(index=False))
