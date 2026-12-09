"""Métricas de evaluación.

El 94% de los pares mantiene su calificación, así que la exactitud global
premia repetir la anterior (la persistencia acierta ~94% sin predecir nada).
Por eso el criterio principal es el **F1 de cambios**: considera solo los
cambios (sube/baja), con precisión = cambios predichos que ocurren en la
dirección predicha / cambios predichos, y exhaustividad = cambios reales
acertados / cambios reales. Repetir la calificación anterior obtiene 0. El
F1 macro del movimiento se conserva como métrica complementaria.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import (average_precision_score, balanced_accuracy_score, f1_score, log_loss,
                             precision_recall_fscore_support, roc_auc_score)

from ..variables.historial import BAJA, MANTIENE, SUBE

CLASES = [BAJA, MANTIENE, SUBE]
CRITERIO = "f1_cambios"
NIVEL_MAX = 12


def nivel_predicho(nivel_previo: np.ndarray, movimiento: np.ndarray) -> np.ndarray:
    """Categoría reconstruida: un escalón en la dirección predicha (sube = nivel menor)."""
    paso = np.where(movimiento == SUBE, -1, np.where(movimiento == BAJA, 1, 0))
    return np.clip(np.asarray(nivel_previo) + paso, 0, NIVEL_MAX)


def f1_cambios(y: np.ndarray, pred: np.ndarray) -> float:
    """F1 sobre los cambios: un acierto es un cambio predicho que ocurre en la misma dirección."""
    y, pred = np.asarray(y), np.asarray(pred)
    aciertos = int(((pred != MANTIENE) & (pred == y)).sum())
    if aciertos == 0:
        return 0.0
    return 2 * aciertos / (int((pred != MANTIENE).sum()) + int((y != MANTIENE).sum()))


def calcular(y: np.ndarray, pred: np.ndarray, proba: np.ndarray | None,
             nivel_previo: np.ndarray, nivel_real: np.ndarray) -> dict:
    y, pred = np.asarray(y), np.asarray(pred)
    p, r, f, _ = precision_recall_fscore_support(y, pred, labels=CLASES, zero_division=0)
    cambia = y != MANTIENE
    pred_cambia = pred != MANTIENE
    niv = nivel_predicho(nivel_previo, pred)
    err = np.abs(niv - np.asarray(nivel_real))
    m = {
        "n": int(len(y)),
        "cambios_reales": int(cambia.sum()),
        "cambios_predichos": int(pred_cambia.sum()),
        "f1_cambios": f1_cambios(y, pred),
        "f1_macro": float(f1_score(y, pred, labels=CLASES, average="macro", zero_division=0)),
        "exactitud_balanceada": float(balanced_accuracy_score(y, pred)),
        "exactitud_movimiento": float((y == pred).mean()),
        "f1_baja": float(f[0]), "f1_mantiene": float(f[1]), "f1_sube": float(f[2]),
        "precision_baja": float(p[0]), "recall_baja": float(r[0]),
        "precision_sube": float(p[2]), "recall_sube": float(r[2]),
        "deteccion_cambios": float((pred[cambia] == y[cambia]).mean()) if cambia.any() else np.nan,
        "precision_cambios": float((pred[pred_cambia] == y[pred_cambia]).mean()) if pred_cambia.any() else np.nan,
        "falsas_alarmas": float(pred_cambia[~cambia].mean()) if (~cambia).any() else np.nan,
        "exactitud_categoria": float((err == 0).mean()),
        "exactitud_categoria_en_cambios": float((err[cambia] == 0).mean()) if cambia.any() else np.nan,
        "mae_escalones": float(err.mean()),
    }
    if proba is not None:
        proba = np.clip(np.asarray(proba, dtype=float), 1e-9, 1)
        proba = proba / proba.sum(axis=1, keepdims=True)
        onehot = np.eye(len(CLASES))[y]
        m["log_loss"] = float(log_loss(y, proba, labels=CLASES))
        m["brier"] = float(np.mean(np.sum((proba - onehot) ** 2, axis=1)))
        # Capacidad de ordenar, independiente de la regla de decisión: uno contra el resto, promedio macro de las
        # clases presentes, y la de detectar que habrá un cambio (P(cambio) = 1 - P(mantiene)).
        presentes = [c for c in CLASES if 0 < (y == c).sum() < len(y)]
        if presentes:
            m["roc_auc_macro"] = float(np.mean([roc_auc_score(y == c, proba[:, c]) for c in presentes]))
            m["pr_auc_macro"] = float(np.mean([average_precision_score(y == c, proba[:, c]) for c in presentes]))
        if 0 < cambia.sum() < len(y):
            m["roc_auc_cambio"] = float(roc_auc_score(cambia, 1 - proba[:, MANTIENE]))
            m["pr_auc_cambio"] = float(average_precision_score(cambia, 1 - proba[:, MANTIENE]))
    return m


def calcular_df(pred: pd.DataFrame) -> dict:
    cols = ["p_baja", "p_mantiene", "p_sube"]
    proba = pred[cols].to_numpy() if set(cols) <= set(pred.columns) and pred[cols].notna().all().all() else None
    return calcular(pred["movimiento"].to_numpy(), pred["pred"].to_numpy(), proba,
                    pred["nivel_previo"].to_numpy(), pred["nivel_objetivo"].to_numpy())


def por_periodo(pred: pd.DataFrame) -> pd.DataFrame:
    filas = [{"periodo": str(p), **calcular_df(g)} for p, g in pred.groupby("periodo")]
    return pd.DataFrame(filas)


def bootstrap_periodos(pred: pd.DataFrame, metricas: list[str], n: int = 1000,
                       semilla: int = 7) -> pd.DataFrame:
    """IC 95% re-muestreando periodos completos (las filas de un mismo reporte no son independientes)."""
    rng = np.random.default_rng(semilla)
    grupos = [g for _, g in pred.groupby("periodo")]
    valores = {m: [] for m in metricas}
    for _ in range(n):
        muestra = pd.concat([grupos[i] for i in rng.integers(0, len(grupos), len(grupos))])
        res = calcular_df(muestra)
        for m in metricas:
            valores[m].append(res[m])
    return pd.DataFrame({m: {"ic_inf": np.nanpercentile(v, 2.5), "ic_sup": np.nanpercentile(v, 97.5)}
                         for m, v in valores.items()}).T


def diferencia_pareada(pred_a: pd.DataFrame, pred_b: pd.DataFrame, metrica: str = CRITERIO,
                       n: int = 1000, semilla: int = 11) -> dict:
    """Bootstrap por periodos de (métrica A - métrica B) sobre las mismas filas."""
    rng = np.random.default_rng(semilla)
    periodos = sorted(pred_a["periodo"].unique())
    ga = {p: g for p, g in pred_a.groupby("periodo")}
    gb = {p: g for p, g in pred_b.groupby("periodo")}
    difs = []
    for _ in range(n):
        idx = [periodos[i] for i in rng.integers(0, len(periodos), len(periodos))]
        a = calcular_df(pd.concat([ga[p] for p in idx]))[metrica]
        b = calcular_df(pd.concat([gb[p] for p in idx]))[metrica]
        difs.append(a - b)
    difs = np.array(difs)
    return {"diferencia": float(calcular_df(pred_a)[metrica] - calcular_df(pred_b)[metrica]),
            "ic_inf": float(np.percentile(difs, 2.5)), "ic_sup": float(np.percentile(difs, 97.5)),
            "prob_a_mejor": float((difs > 0).mean())}
