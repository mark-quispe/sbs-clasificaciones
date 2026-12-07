"""Variantes sobre la cuota por dirección: propagación a la entidad y ensamble de los 4 modelos."""
import numpy as np, pandas as pd
import regla_direccion as R
from regla_direccion import BAJA, MANT, SUBE, wf, sep, cuotas, f1c

MODELOS = ["xgboost", "logit_ordinal", "random_forest", "hist_gradient_boosting"]
# Ensamble: promedio de probabilidades por fila.
def _ens(d):
    clave = ["periodo", "entidad", "clasificadora"]
    e = d[d.modelo.isin(MODELOS)].groupby(clave, as_index=False).agg(
        p_baja=("p_baja", "mean"), p_mantiene=("p_mantiene", "mean"), p_sube=("p_sube", "mean"),
        movimiento=("movimiento", "first"), nivel_previo=("nivel_previo", "first"), **({"estado": ("estado", "first")} if "estado" in d else {}))
    return e.assign(modelo="ensamble")
R.wf = wf2 = pd.concat([wf, _ens(wf)], ignore_index=True)
R.sep = sep2 = pd.concat([sep, _ens(sep)], ignore_index=True)


def marcar(g, P, W, regla, escala=1.0):
    n = len(g)
    tasa_s, tasa_b = cuotas(P, W)
    k_s, k_b = int(round(escala * tasa_s * n)), int(round(escala * tasa_b * n))
    ps, pb = g["p_sube"].to_numpy(), g["p_baja"].to_numpy()
    ent, niv = g["entidad"].to_numpy(), g["nivel_previo"].to_numpy()
    pred = np.full(n, MANT)
    if regla == "rel":
        pred[np.argsort(-(pb - ps))[:k_b]] = BAJA
        pred[np.argsort(-(ps - pb))[:k_s]] = SUBE
        return pred
    # "entidad": recorre el ranking y marca el par y sus hermanos de la misma entidad con calificación igual
    # o peor (subida) / igual o mejor (bajada), hasta completar la cuota contando todos los pares marcados.
    for direc, puntaje, k in ((BAJA, pb - ps, k_b), (SUBE, ps - pb, k_s)):
        marcados = 0
        for i in np.argsort(-puntaje):
            if marcados >= k:
                break
            if pred[i] != MANT:
                continue
            herm = np.where((ent == ent[i]) & (pred == MANT) & ((niv >= niv[i]) if direc == SUBE else (niv <= niv[i])))[0]
            if regla == "entidad_extra":      # el hermano se marca además de la cuota
                pred[herm] = direc; marcados += 1
            else:                             # "entidad": los hermanos cuentan dentro de la cuota
                pred[herm] = direc; marcados += len(herm)
    return pred


R.marcar = marcar
filas = []
for modelo in MODELOS + ["ensamble"]:
    for regla in ("rel", "entidad", "entidad_extra"):
        for W in (2, 4, 6):
            f_all, ac, m = R.evaluar(modelo, regla, W)
            f_a, _, _ = R.evaluar(modelo, regla, W, hasta="2021-09")
            f_b, _, _ = R.evaluar(modelo, regla, W, desde="2022-03")
            f_s, ac_s, m_s = R.septiembre(modelo, regla, W)
            filas.append(dict(modelo=modelo, regla=regla, W=W, f1_hist=round(f_all, 3), acierta=ac, marca=m,
                              f1_2018_21=round(f_a, 3), f1_2022_26=round(f_b, 3), sep_f1=round(f_s, 3), sep_acierta=ac_s, sep_marca=m_s))
print(pd.DataFrame(filas).to_string(index=False))
