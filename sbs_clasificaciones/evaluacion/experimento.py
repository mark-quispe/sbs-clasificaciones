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
from . import metricas, regla
from .validacion import PERIODOS_AJUSTE, PERIODOS_EVALUACION, baselines, buscar_hiperparametros, predecir_walk_forward

PRINCIPAL = "xgboost"
BASELINES = ["persistencia", "momentum"]
METRICAS_IC = ["f1_cambios", "f1_macro", "exactitud_balanceada", "deteccion_cambios", "exactitud_categoria", "mae_escalones"]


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


TIPOS_CURSO = [("Banco", "Bancos"), ("Financiera", "Financieras"), ("CMAC", "Cajas municipales"),
               ("CRAC", "Cajas rurales")]


def _por_segmento(preds: dict[str, pd.DataFrame]) -> pd.DataFrame:
    filas = []
    for modelo, p in preds.items():
        grupos = [("Bancos con boletín", p[p["tiene_boletin"] == 1]),
                  ("Entidades sin boletín", p[p["tiene_boletin"] == 0])]
        # Los cuatro tipos que pide el curso, y el resto por separado.
        grupos += [(nombre, p[p["segmento"] == seg]) for seg, nombre in TIPOS_CURSO]
        grupos.append(("Otros (seguros y demás)", p[~p["segmento"].isin([s for s, _ in TIPOS_CURSO])]))
        for nombre, sub in grupos:
            if len(sub):
                filas.append({"modelo": modelo, "grupo": nombre, **metricas.calcular_df(sub)})
    return pd.DataFrame(filas)


def _comparar_reglas(preds: dict[str, pd.DataFrame], cuenta: pd.DataFrame, cfg: Configuracion,
                     nivel_max: int) -> dict:
    """Regla vigente frente a la anterior (argmax) y sensibilidad a la ventana de la cuota, por modelo."""
    def resumen(p: pd.DataFrame) -> dict:
        y, pr = p["movimiento"].to_numpy(), p["pred"].to_numpy()
        m = metricas.calcular_df(p)
        mitad = p["periodo"].astype(str) <= "2021-09"
        return {"f1_cambios": m["f1_cambios"], "exactitud_categoria": m["exactitud_categoria"],
                "cambios_predichos": m["cambios_predichos"], "aciertos": int(((pr != 1) & (pr == y)).sum()),
                "f1_cambios_2018_2021": metricas.f1_cambios(y[mitad], pr[mitad]),
                "f1_cambios_2022_2026": metricas.f1_cambios(y[~mitad], pr[~mitad])}

    por_modelo, sensibilidad = [], []
    for k in MODELOS:
        p = preds[k]
        por_modelo.append({"modelo": k, "vigente": resumen(p),
                           "argmax": resumen(p.assign(pred=p["pred_argmax"]))})
        for w in (2, 4, 6, 8, 10, 12, 16):
            q = regla.aplicar(p.drop(columns=["pred", "pred_argmax"]), cuenta, "cuota_direccion", w, nivel_max)
            sensibilidad.append({"modelo": k, "ventana": w, **resumen(q)})
    return {"regla": cfg.regla_decision, "ventana": cfg.ventana_cuota, "por_modelo": por_modelo,
            "sensibilidad": sensibilidad}


def elegir(resumen: pd.DataFrame, comparaciones: dict) -> dict:
    """Modelo del pronóstico oficial.

    XGBoost es el modelo principal. Otro modelo lo reemplaza solo si es claramente mejor en el criterio
    (F1 de cambios): el intervalo al 95 % de la diferencia pareada por periodos queda entero a su favor.
    Con unos 8 cambios por semestre, diferencias menores son ruido y no justifican cambiar de modelo.
    """
    candidatos = resumen[resumen["modelo"].isin(MODELOS)].sort_values(
        [metricas.CRITERIO, "log_loss"], ascending=[False, True]).set_index("modelo")
    claramente_mejores = [k for k in candidatos.index
                          if k != PRINCIPAL and comparaciones[k]["ic_sup"] < 0]   # dif = principal - k
    mejor = claramente_mejores[0] if claramente_mejores else PRINCIPAL
    persist = resumen.set_index("modelo").loc["persistencia"]
    return {
        "criterio": metricas.CRITERIO,
        "regla": "XGBoost salvo que otro modelo sea claramente mejor en F1 de cambios (IC 95 % de la diferencia sin el 0)",
        "modelo_seleccionado": mejor,
        "mejor_puntaje": candidatos.index[0],
        "ranking": candidatos.index.tolist(),
        "f1_cambios_seleccionado": float(candidatos.loc[mejor, "f1_cambios"]),
        "f1_cambios_persistencia": float(persist["f1_cambios"]),
        "f1_macro_seleccionado": float(candidatos.loc[mejor, "f1_macro"]),
        "f1_macro_persistencia": float(persist["f1_macro"]),
        "mejora_vs_persistencia": float(candidatos.loc[mejor, metricas.CRITERIO] - persist[metricas.CRITERIO]),
        "diferencias_vs_xgboost": comparaciones,
    }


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
        print(f"         mejor F1 de cambios (ajuste) = {tabla.iloc[0]['f1_cambios']:.3f}  params = {params}")
    with open(salida / "hiperparametros.json", "w", encoding="utf-8") as fh:
        json.dump(hiper, fh, ensure_ascii=False, indent=2)

    cuenta = regla.conteos(df)
    nivel_max = len(cfg.categorias) - 1
    preds = {}
    for clave, defn in MODELOS.items():
        print(f"[evaluación] {defn.nombre}: walk-forward en {len(PERIODOS_EVALUACION)} periodos "
              f"(regla {cfg.regla_decision}, ventana {cfg.ventana_cuota})")
        crudo = predecir_walk_forward(defn, hiper[clave], df, meta, PERIODOS_EVALUACION)
        preds[clave] = regla.aplicar(crudo, cuenta, cfg.regla_decision, cfg.ventana_cuota, nivel_max)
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

    seleccion = elegir(resumen, comparaciones)
    mejor = seleccion["modelo_seleccionado"]
    resultados = {
        "periodos_ajuste": [str(p) for p in PERIODOS_AJUSTE],
        "periodos_evaluacion": [str(p) for p in PERIODOS_EVALUACION],
        "modelos": {k: {"nombre": d.nombre, "justificacion": d.justificacion, "hiperparametros": hiper[k],
                        "segundos_ajuste": tiempos[k], "candidatos": d.n_busqueda} for k, d in MODELOS.items()},
        "resumen": resumen.replace({np.nan: None}).to_dict(orient="records"),
        "por_segmento": segmentos.replace({np.nan: None}).to_dict(orient="records"),
        "matrices_confusion": confusion,
        "seleccion": seleccion,
        "regla_decision": _comparar_reglas(preds, cuenta, cfg, nivel_max),
        "filas_evaluadas": int(len(preds[PRINCIPAL])),
    }
    with open(salida / "resultados.json", "w", encoding="utf-8") as fh:
        json.dump(resultados, fh, ensure_ascii=False, indent=2, default=float)

    cols = ["modelo", "f1_cambios", "f1_macro", "exactitud_balanceada", "deteccion_cambios", "falsas_alarmas",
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
