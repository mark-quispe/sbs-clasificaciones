"""Prueba de reglas de decisión por dirección sobre las probabilidades walk-forward ya guardadas.

Sin reentrenar: para cada reporte P se usan las probabilidades fuera de muestra de P y, para fijar cuántas
subidas y bajadas marcar, solo los conteos de reportes con objetivo <= P - 6 meses (ya publicados al proyectar P).
Luego se aplica la misma regla a septiembre 2026 (pronóstico guardado) y se califica con el reporte real.
"""
import pathlib
import sys
import warnings

import numpy as np
import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
warnings.filterwarnings("ignore")
from sbs_clasificaciones.evaluacion import examen  # noqa: E402
from sbs_clasificaciones.variables import dataset  # noqa: E402

BAJA, MANT, SUBE = 0, 1, 2
wf = pd.read_parquet(str(RAIZ) + r"/outputs/modelado/predicciones_walkforward.parquet")
wf["periodo"] = pd.PeriodIndex(wf["periodo"].astype(str), freq="M")
df, meta = dataset.cargar()
tr = df[df.uso == "entrenamiento"]
conteo = tr.groupby("periodo").agg(sube=("movimiento", lambda s: int((s == SUBE).sum())),
                                    baja=("movimiento", lambda s: int((s == BAJA).sum())),
                                    n=("movimiento", "size"))

# Septiembre 2026: probabilidades del pronóstico y verdad del reporte real (solo pares comparables cuentan).
sep, _ = examen.comparar()
sep["movimiento"] = sep["movimiento_real"].map({"baja": BAJA, "mantiene": MANT, "sube": SUBE})
sep["periodo"] = pd.Period("2026-09", "M")


def cuotas(P, W):
    previos = conteo[conteo.index <= P - 6].tail(W)
    tasa_s = (previos["sube"] / previos["n"]).mean()
    tasa_b = (previos["baja"] / previos["n"]).mean()
    return tasa_s, tasa_b


def marcar(g, P, W, regla, escala=1.0):
    """Devuelve la predicción (0/1/2) para las filas de g (un periodo, un modelo)."""
    n = len(g)
    if regla == "actual":
        col = "pred_argmax" if "pred_argmax" in g else "pred"   # regla anterior
        return g[col].to_numpy() if col in g else np.full(n, MANT)
    tasa_s, tasa_b = cuotas(P, W)
    k_s, k_b = int(round(escala * tasa_s * n)), int(round(escala * tasa_b * n))
    pred = np.full(n, MANT)
    ps, pb = g["p_sube"].to_numpy(), g["p_baja"].to_numpy()
    if regla == "cuota_dir":            # top-k por p_sube y top-k por p_baja
        orden_s, orden_b = np.argsort(-ps), np.argsort(-pb)
    elif regla == "cuota_dir_rel":      # top-k por p_sube relativo a p_baja (dirección más clara)
        orden_s, orden_b = np.argsort(-(ps - pb)), np.argsort(-(pb - ps))
    pred[orden_b[:k_b]] = BAJA
    pred[orden_s[:k_s]] = SUBE          # si chocan, gana la subida (no ocurre en la práctica)
    return pred


def f1c(y, p):
    ac = int(((p != MANT) & (p == y)).sum())
    return 0.0 if ac == 0 else 2 * ac / (int((p != MANT).sum()) + int((y != MANT).sum())), ac, int((p != MANT).sum())


def evaluar(modelo, regla, W, escala=1.0, desde=None, hasta=None):
    g_all = wf[wf.modelo == modelo]
    ys, ps = [], []
    for P, g in g_all.groupby("periodo"):
        if (desde and P < pd.Period(desde, "M")) or (hasta and P > pd.Period(hasta, "M")):
            continue
        ys.append(g["movimiento"].to_numpy()); ps.append(marcar(g, P, W, regla, escala))
    y, p = np.concatenate(ys), np.concatenate(ps)
    return f1c(y, p)


def septiembre(modelo, regla, W, escala=1.0):
    g = sep[sep.modelo == modelo].copy()
    if regla == "actual":
        g["pred"] = g["movimiento_predicho"].map({"baja": BAJA, "mantiene": MANT, "sube": SUBE})
    p = marcar(g, pd.Period("2026-09", "M"), W, regla, escala)
    ok = (g["estado"] == "comparable").to_numpy()
    return f1c(g["movimiento"].to_numpy()[ok].astype(int), p[ok])


if __name__ == "__main__":
    print("Cuotas para septiembre 2026 (tasa de subidas, bajas en los W reportes previos):")
    for W in (1, 2, 4):
        s, b = cuotas(pd.Period("2026-09", "M"), W)
        print(f"  W={W}: subidas {s:.3f} (~{s*150:.1f} de 150)  bajas {b:.3f} (~{b*150:.1f})")
    filas = []
    for modelo in ["xgboost", "logit_ordinal", "random_forest", "hist_gradient_boosting"]:
        for regla, W in [("actual", 0)] + [(r, w) for r in ("cuota_dir", "cuota_dir_rel") for w in (1, 2, 4)]:
            f_all, ac_all, m_all = evaluar(modelo, regla, W)
            f_a, _, _ = evaluar(modelo, regla, W, hasta="2021-09")
            f_b, _, _ = evaluar(modelo, regla, W, desde="2022-03")
            f_s, ac_s, m_s = septiembre(modelo, regla, W)
            filas.append(dict(modelo=modelo, regla=regla, W=W, f1_hist=round(f_all, 3), acierta=ac_all, marca=m_all,
                              f1_2018_21=round(f_a, 3), f1_2022_26=round(f_b, 3),
                              sep_f1=round(f_s, 3), sep_acierta=ac_s, sep_marca=m_s))
    print(pd.DataFrame(filas).to_string(index=False))
