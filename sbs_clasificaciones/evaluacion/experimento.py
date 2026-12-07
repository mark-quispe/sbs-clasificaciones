"""Experimento completo: ajuste de hiperparámetros, evaluación walk-forward,
comparación entre modelos y selección del modelo para el pronóstico.

Salidas en outputs/modelado/:
  hiperparametros.json            parámetros elegidos por modelo
  busqueda_<modelo>.csv           todos los candidatos evaluados en el periodo de ajuste
  predicciones_walkforward.parquet predicciones fuera de muestra (modelos y baselines)
  metricas_por_periodo.csv        métricas de cada modelo en cada reporte evaluado
  resultados.json                 métricas globales, IC, comparaciones pareadas, selección
"""

from __future__ import annotations

import json
import time
import warnings

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix

from ..config import Configuracion, cargar_config
from ..modelos.catalogo import MODELOS
from ..variables import dataset
from . import metricas
from .validacion import PERIODOS_AJUSTE, PERIODOS_EVALUACION, baselines, buscar_hiperparametros, predecir_walk_forward

PRINCIPAL = "xgboost"
BASELINES = ["persistencia", "momentum"]
METRICAS_IC = ["f1_macro", "exactitud_balanceada", "deteccion_cambios", "exactitud_categoria", "mae_escalones"]


def directorio(cfg: Configuracion):
    d = cfg.rutas.salidas / "modelado"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _resumen(preds: dict[str, pd.DataFrame]) -> pd.DataFrame:
    filas = []
    for modelo, p in preds.items():
        m = metricas.calcular_df(p)
        ic = metricas.bootstrap_periodos(p, METRICAS_IC, n=500)
        fila = {"modelo": modelo, **m}
        for met in METRICAS_IC:
            fila[f"{met}_ic_inf"], fila[f"{met}_ic_sup"] = ic.loc[met, "ic_inf"], ic.loc[met, "ic_sup"]
        filas.append(fila)
    return pd.DataFrame(filas)


def _por_segmento(preds: dict[str, pd.DataFrame]) -> pd.DataFrame:
    filas = []
    for modelo, p in preds.items():
        for nombre, sub in [("Bancos con boletín", p[p["tiene_boletin"] == 1]),
                            ("Entidades sin boletín", p[p["tiene_boletin"] == 0])]:
            filas.append({"modelo": modelo, "grupo": nombre, **metricas.calcular_df(sub)})
    return pd.DataFrame(filas)


def ejecutar(cfg: Configuracion | None = None) -> dict:
    cfg = cfg or cargar_config()
    salida = directorio(cfg)
    df, meta = dataset.cargar(cfg)

    hiper, tiempos = {}, {}
    for clave, defn in MODELOS.items():
        t0 = time.time()
        print(f"[ajuste] {defn.nombre}: {defn.n_busqueda} candidatos x {len(PERIODOS_AJUSTE)} periodos")
        params, tabla = buscar_hiperparametros(defn, df, meta)
        tabla.to_csv(salida / f"busqueda_{clave}.csv", index=False)
        hiper[clave] = params
        tiempos[clave] = round(time.time() - t0, 1)
        print(f"         mejor F1 macro (ajuste) = {tabla.iloc[0]['f1_macro']:.3f}  params = {params}")
    with open(salida / "hiperparametros.json", "w", encoding="utf-8") as fh:
        json.dump(hiper, fh, ensure_ascii=False, indent=2)

    preds = {}
    for clave, defn in MODELOS.items():
        print(f"[evaluación] {defn.nombre}: walk-forward en {len(PERIODOS_EVALUACION)} periodos")
        preds[clave] = predecir_walk_forward(defn, hiper[clave], df, meta, PERIODOS_EVALUACION)
    preds.update(baselines(df, PERIODOS_EVALUACION))

    todas = pd.concat([p.assign(modelo=k) for k, p in preds.items()], ignore_index=True)
    todas.assign(periodo=todas["periodo"].astype(str)).to_parquet(
        salida / "predicciones_walkforward.parquet", index=False)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        resumen = _resumen(preds)
        por_periodo = pd.concat([metricas.por_periodo(p).assign(modelo=k) for k, p in preds.items()],
                                ignore_index=True)
        segmentos = _por_segmento(preds)
    por_periodo.to_csv(salida / "metricas_por_periodo.csv", index=False)

    comparaciones = {k: metricas.diferencia_pareada(preds[PRINCIPAL], preds[k], n=500)
                     for k in preds if k != PRINCIPAL}
    confusion = {k: confusion_matrix(p["movimiento"], p["pred"], labels=metricas.CLASES).tolist()
                 for k, p in preds.items()}

    candidatos = resumen[resumen["modelo"].isin(MODELOS)].sort_values(
        [metricas.CRITERIO, "log_loss"], ascending=[False, True])
    mejor = candidatos.iloc[0]["modelo"]
    persist = resumen.set_index("modelo").loc["persistencia"]
    seleccion = {
        "criterio": metricas.CRITERIO,
        "modelo_seleccionado": mejor,
        "ranking": candidatos["modelo"].tolist(),
        "f1_macro_seleccionado": float(candidatos.iloc[0]["f1_macro"]),
        "f1_macro_persistencia": float(persist["f1_macro"]),
        "mejora_vs_persistencia": float(candidatos.iloc[0]["f1_macro"] - persist["f1_macro"]),
        "diferencias_vs_xgboost": comparaciones,
    }
    resultados = {
        "periodos_ajuste": [str(p) for p in PERIODOS_AJUSTE],
        "periodos_evaluacion": [str(p) for p in PERIODOS_EVALUACION],
        "modelos": {k: {"nombre": d.nombre, "justificacion": d.justificacion, "hiperparametros": hiper[k],
                        "segundos_ajuste": tiempos[k], "candidatos": d.n_busqueda} for k, d in MODELOS.items()},
        "resumen": resumen.replace({np.nan: None}).to_dict(orient="records"),
        "por_segmento": segmentos.replace({np.nan: None}).to_dict(orient="records"),
        "matrices_confusion": confusion,
        "seleccion": seleccion,
        "filas_evaluadas": int(len(preds[PRINCIPAL])),
    }
    with open(salida / "resultados.json", "w", encoding="utf-8") as fh:
        json.dump(resultados, fh, ensure_ascii=False, indent=2, default=float)

    cols = ["modelo", "f1_macro", "exactitud_balanceada", "deteccion_cambios", "falsas_alarmas",
            "exactitud_categoria", "mae_escalones", "log_loss"]
    print(resumen[cols].round(3).to_string(index=False))
    print(f"Modelo seleccionado: {mejor}")
    return resultados


def cargar_resultados(cfg: Configuracion | None = None) -> dict:
    cfg = cfg or cargar_config()
    with open(directorio(cfg) / "resultados.json", encoding="utf-8") as fh:
        return json.load(fh)


def cargar_predicciones(cfg: Configuracion | None = None) -> pd.DataFrame:
    cfg = cfg or cargar_config()
    df = pd.read_parquet(directorio(cfg) / "predicciones_walkforward.parquet")
    df["periodo"] = pd.PeriodIndex(df["periodo"], freq="M")
    return df
