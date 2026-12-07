"""Interpretabilidad de XGBoost mediante valores SHAP exactos (TreeSHAP).

XGBoost calcula las contribuciones con ``pred_contribs=True``: para cada fila
y clase, el margen (logit) se descompone en una suma de aportes por variable
más un sesgo. Se reportan como log-odds frente a "mantiene":

    baja vs mantiene = contrib[baja] - contrib[mantiene]
    sube vs mantiene = contrib[sube] - contrib[mantiene]

Un aporte positivo en "baja vs mantiene" empuja hacia una rebaja de la
calificación. Las columnas one-hot se agregan a su variable original.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.pipeline import Pipeline

from .variables.historial import BAJA, MANTIENE, SUBE

CONTRASTES = {"baja_vs_mantiene": BAJA, "sube_vs_mantiene": SUBE}


def nombres_transformados(modelo: Pipeline) -> list[str]:
    return list(modelo.named_steps["prep"].get_feature_names_out())


def variable_original(nombre: str, categoricas: list[str]) -> str:
    for c in categoricas:
        if nombre.startswith(f"{c}_"):
            return c
    return nombre


def contribuciones(modelo: Pipeline, X: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
    """Array (n, clases, variables + sesgo) con los aportes al margen de cada clase."""
    Xt = modelo.named_steps["prep"].transform(X)
    booster = modelo.named_steps["modelo"].get_booster()
    c = booster.predict(xgb.DMatrix(np.asarray(Xt, dtype=float)), pred_contribs=True)
    nombres = nombres_transformados(modelo)
    if c.ndim == 2:                                   # versiones antiguas: (n, clases * (f+1))
        c = c.reshape(len(X), -1, len(nombres) + 1)
    return c, nombres


def contrastes(contrib: np.ndarray, nombres: list[str], categoricas: list[str]) -> dict[str, pd.DataFrame]:
    """Aportes agregados por variable original para cada contraste (filas = observaciones)."""
    grupos = [variable_original(n, categoricas) for n in nombres] + ["(sesgo)"]
    out = {}
    for clave, clase in CONTRASTES.items():
        m = pd.DataFrame(contrib[:, clase, :] - contrib[:, MANTIENE, :], columns=grupos)
        out[clave] = m.T.groupby(level=0, sort=False).sum().T
    return out


def importancia_global(aportes: dict[str, pd.DataFrame]) -> pd.DataFrame:
    filas = []
    for clave, m in aportes.items():
        media = m.drop(columns="(sesgo)").abs().mean()
        for var, v in media.items():
            filas.append({"variable": var, "contraste": clave, "media_abs_shap": float(v)})
    t = pd.DataFrame(filas)
    total = t.groupby("variable")["media_abs_shap"].sum().rename("total")
    return t.merge(total, on="variable").sort_values(["total", "contraste"], ascending=[False, True],
                                                     ignore_index=True)


def dependencias(aportes: dict[str, pd.DataFrame], X: pd.DataFrame, variables: list[str],
                 max_filas: int = 1500, semilla: int = 3) -> dict:
    """Pares (valor, aporte) por variable para graficar dependencias SHAP."""
    rng = np.random.default_rng(semilla)
    idx = np.sort(rng.choice(len(X), size=min(max_filas, len(X)), replace=False))
    out = {}
    for v in variables:
        valores = X[v].iloc[idx]
        out[v] = {
            "valor": [None if pd.isna(x) else (x if isinstance(x, str) else float(x)) for x in valores],
            **{k: m[v].iloc[idx].round(4).tolist() for k, m in aportes.items()},
        }
    return out


def explicaciones_locales(aportes: dict[str, pd.DataFrame], X: pd.DataFrame, top: int = 6) -> list[dict]:
    """Por fila: principales factores de cada contraste con su valor observado."""
    resultado = []
    for i in range(len(X)):
        fila = {}
        for clave, m in aportes.items():
            s = m.iloc[i].drop("(sesgo)")
            orden = s.abs().sort_values(ascending=False).index[:top]
            fila[clave] = {
                "sesgo": float(m.iloc[i]["(sesgo)"]),
                "total": float(m.iloc[i].sum()),
                "factores": [{"variable": v, "aporte": round(float(s[v]), 4),
                              "valor": (None if pd.isna(X.iloc[i][v]) else
                                        (X.iloc[i][v] if isinstance(X.iloc[i][v], str) else round(float(X.iloc[i][v]), 4)))}
                             for v in orden],
            }
        resultado.append(fila)
    return resultado
