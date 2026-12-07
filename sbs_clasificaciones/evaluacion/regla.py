"""Regla de decisión: de las probabilidades (baja, mantiene, sube) al movimiento proyectado.

Regla «cuota_direccion» (la vigente):
  1. Cuántos cambios esperar. Para el reporte objetivo P se toma la tasa de subidas y la de bajadas de los últimos
     ``ventana`` reportes ya publicados al proyectar (objetivos <= P - 6 meses) y se multiplica por el número de
     pares a proyectar. Así la cantidad de subidas y bajadas sigue el ciclo reciente del sistema.
  2. Cuáles marcar. Se marcan como subida los pares con mayor margen p_sube - p_baja (la dirección más clara),
     y como bajada los de mayor p_baja - p_sube, hasta llenar cada cuota. Un movimiento imposible (subir desde A+,
     bajar desde E) nunca se marca.

Por qué no «argmax» (marcar un cambio solo si su probabilidad supera la de mantener): los modelos asignan a las
subidas probabilidades bajas aunque las ordenen bien, así que con argmax casi solo se marcaban bajadas, también en
ciclos de mejora (marzo 2026: 0 subidas proyectadas frente a 8 reales). En la validación walk-forward de XGBoost la
cuota sube el F1 de cambios de 0,163 a 0,189 y la exactitud de categoría de 81,7 % a 90,2 %. La ventana de 8 reportes
se eligió con esa validación (meseta entre 6 y 10); los detalles están en docs/pruebas_mejora.json.

La regla no usa la calificación del reporte objetivo ni ajusta predicciones hacia la calificación previa.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ..variables.historial import BAJA, MANTIENE, SUBE

REGLAS = ("cuota_direccion", "argmax")


def conteos(df: pd.DataFrame) -> pd.DataFrame:
    """Subidas, bajadas y pares con objetivo observado por reporte (dataset de modelado)."""
    obs = df[df["uso"] == "entrenamiento"]
    return obs.groupby("periodo").agg(sube=("movimiento", lambda s: int((s == SUBE).sum())),
                                      baja=("movimiento", lambda s: int((s == BAJA).sum())),
                                      n=("movimiento", "size"))


def tasas(cuenta: pd.DataFrame, objetivo: pd.Period, ventana: int) -> tuple[float, float]:
    """Tasa media de subidas y de bajadas en los ``ventana`` reportes publicados antes de proyectar ``objetivo``."""
    previos = cuenta[cuenta.index <= objetivo - 6].tail(ventana)
    if previos.empty:
        return 0.0, 0.0
    return float((previos["sube"] / previos["n"]).mean()), float((previos["baja"] / previos["n"]).mean())


def marcar(p_baja, p_sube, nivel_previo, tasa_sube: float, tasa_baja: float, nivel_max: int) -> np.ndarray:
    """Movimiento (0 baja, 1 mantiene, 2 sube) para los pares de un mismo reporte objetivo."""
    pb, ps, nv = np.asarray(p_baja, float), np.asarray(p_sube, float), np.asarray(nivel_previo, float)
    n = len(pb)
    pred = np.full(n, MANTIENE)
    k_s, k_b = int(round(tasa_sube * n)), int(round(tasa_baja * n))
    puntaje_b = np.where(nv >= nivel_max, -np.inf, pb - ps)
    puntaje_s = np.where(nv <= 0, -np.inf, ps - pb)
    orden_b = [i for i in np.argsort(-puntaje_b, kind="stable") if np.isfinite(puntaje_b[i])][:k_b]
    orden_s = [i for i in np.argsort(-puntaje_s, kind="stable") if np.isfinite(puntaje_s[i])][:k_s]
    pred[orden_b] = BAJA
    pred[orden_s] = SUBE
    return pred


def aplicar(pred: pd.DataFrame, cuenta: pd.DataFrame, regla: str, ventana: int, nivel_max: int) -> pd.DataFrame:
    """Recalcula la columna ``pred`` de predicciones walk-forward (una fila por par y reporte objetivo).

    Conserva la decisión por argmax en ``pred_argmax`` como referencia.
    """
    if regla not in REGLAS:
        raise ValueError(f"Regla de decisión desconocida: {regla!r} (opciones: {REGLAS})")
    out = pred.copy()
    proba = out[["p_baja", "p_mantiene", "p_sube"]].to_numpy()
    out["pred_argmax"] = proba.argmax(axis=1)
    if regla == "argmax":
        out["pred"] = out["pred_argmax"]
        return out
    nueva = pd.Series(MANTIENE, index=out.index)
    for periodo, g in out.groupby("periodo"):
        ts, tb = tasas(cuenta, pd.Period(periodo, freq="M"), ventana)
        nueva.loc[g.index] = marcar(g["p_baja"], g["p_sube"], g["nivel_previo"], ts, tb, nivel_max)
    out["pred"] = nueva.astype(int)
    return out
