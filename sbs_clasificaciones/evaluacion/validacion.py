"""Validación walk-forward por periodo semestral.

Para predecir el periodo P se entrena con todas las filas cuyo objetivo es
<= P - 6 (ya publicadas cuando se predice P) y se evalúa en las filas de P.
Las variables de cada fila ya respetan el corte de información de su periodo.

  * Periodos de ajuste (selección de hiperparámetros): PERIODOS_AJUSTE.
  * Periodos de evaluación (comparación de modelos): PERIODOS_EVALUACION.
Ambos conjuntos son disjuntos: la evaluación nunca participa en la selección.
"""

from __future__ import annotations

import time
import warnings

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.model_selection import ParameterSampler

from ..modelos.catalogo import SEMILLA, DefinicionModelo
from ..variables.historial import BAJA, MANTIENE, SUBE, periodos_semestrales
from . import metricas

PERIODOS_AJUSTE = periodos_semestrales(pd.Period("2015-03", "M"), pd.Period("2017-09", "M"))
PERIODOS_EVALUACION = periodos_semestrales(pd.Period("2018-03", "M"), pd.Period("2026-03", "M"))

N_TRABAJOS = 4   # candidatos evaluados en paralelo (cada modelo usa además hasta 4 hilos)

COLUMNAS_ID = ["periodo", "entidad", "clasificadora", "tipo_entidad", "segmento", "tiene_boletin",
               "nivel_previo", "nivel_objetivo", "movimiento"]


def particion(df: pd.DataFrame, p: pd.Period) -> tuple[pd.DataFrame, pd.DataFrame]:
    con_objetivo = df[df["uso"] == "entrenamiento"]
    return con_objetivo[con_objetivo["periodo"] <= p - 6], con_objetivo[con_objetivo["periodo"] == p]


def _x(df: pd.DataFrame, meta: dict) -> pd.DataFrame:
    return df[meta["categoricas"] + meta["numericas"]]


def predecir_walk_forward(defn: DefinicionModelo, params: dict, df: pd.DataFrame, meta: dict,
                          periodos: list[pd.Period]) -> pd.DataFrame:
    partes = []
    for p in periodos:
        train, test = particion(df, p)
        if test.empty:
            continue
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            modelo = defn.ajustar(params, _x(train, meta), train["movimiento"].to_numpy(),
                                  meta["categoricas"], meta["numericas"])
            proba = modelo.predict_proba(_x(test, meta))
        out = test[COLUMNAS_ID].copy()
        out[["p_baja", "p_mantiene", "p_sube"]] = proba
        out["pred"] = np.argmax(proba, axis=1)
        out["n_entrenamiento"] = len(train)
        partes.append(out)
    return pd.concat(partes, ignore_index=True)


def baselines(df: pd.DataFrame, periodos: list[pd.Period]) -> dict[str, pd.DataFrame]:
    """Persistencia (repite la calificación) y momentum (repite el último movimiento del par)."""
    pers, mom = [], []
    for p in periodos:
        train, test = particion(df, p)
        if test.empty:
            continue
        frec = train["movimiento"].value_counts(normalize=True).reindex([BAJA, MANTIENE, SUBE]).fillna(0)
        a = test[COLUMNAS_ID].copy()
        a[["p_baja", "p_mantiene", "p_sube"]] = frec.to_numpy()
        a["pred"] = MANTIENE
        pers.append(a)
        b = test[COLUMNAS_ID].copy()
        d = test["delta_1"].fillna(0).to_numpy()
        b["pred"] = np.where(d > 0, BAJA, np.where(d < 0, SUBE, MANTIENE))
        mom.append(b)
    return {"persistencia": pd.concat(pers, ignore_index=True), "momentum": pd.concat(mom, ignore_index=True)}


def buscar_hiperparametros(defn: DefinicionModelo, df: pd.DataFrame, meta: dict,
                           periodos: list[pd.Period] = PERIODOS_AJUSTE) -> tuple[dict, pd.DataFrame]:
    """Búsqueda aleatoria; criterio: F1 de cambios agregado en los periodos de ajuste (desempate: log-loss)."""
    candidatos = [{k: (v.item() if hasattr(v, "item") else v) for k, v in c.items()}
                  for c in ParameterSampler(defn.espacio, n_iter=defn.n_busqueda, random_state=SEMILLA)]

    def evaluar(i: int, params: dict) -> dict:
        t0 = time.time()
        m = metricas.calcular_df(predecir_walk_forward(defn, params, df, meta, periodos))
        return {"candidato": i, **params, "f1_cambios": m["f1_cambios"], "f1_macro": m["f1_macro"], "log_loss": m["log_loss"],
                "exactitud_balanceada": m["exactitud_balanceada"], "segundos": round(time.time() - t0, 1)}

    filas = Parallel(n_jobs=N_TRABAJOS)(delayed(evaluar)(i, c) for i, c in enumerate(candidatos))
    tabla = pd.DataFrame(filas).sort_values([metricas.CRITERIO, "log_loss"], ascending=[False, True], ignore_index=True)
    mejor = tabla.iloc[0]
    params = {k: mejor[k] for k in candidatos[0]}
    params = {k: (None if isinstance(v, float) and np.isnan(v) else v) for k, v in params.items()}
    return _tipos_nativos(params), tabla


def _tipos_nativos(params: dict) -> dict:
    out = {}
    for k, v in params.items():
        if isinstance(v, (np.integer,)):
            v = int(v)
        elif isinstance(v, (np.floating,)):
            v = int(v) if float(v).is_integer() and k in {"n_estimators", "max_depth", "max_iter",
                                                          "max_leaf_nodes", "min_samples_leaf"} else float(v)
        out[k] = v
    return out
