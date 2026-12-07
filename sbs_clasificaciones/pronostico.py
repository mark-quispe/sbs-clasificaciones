"""Pronóstico del Reporte Semestral objetivo (septiembre 2026).

Cada modelo se reentrena con todas las filas con objetivo observado (hasta el
reporte previo al objetivo) usando los hiperparámetros elegidos en el periodo
de ajuste, y predice los pares vigentes en el reporte previo. Las predicciones
no se corrigen ni se fuerzan hacia la calificación anterior.

Salidas en outputs/pronostico/:
  predicciones.csv               una fila por (modelo, entidad, clasificadora)
  pronostico_oficial.csv         modelo seleccionado, formato del reporte SBS (entidades x clasificadoras)
  interpretabilidad.json         SHAP de XGBoost (global, dependencias, explicaciones locales) y
                                 coeficientes del modelo ordinal
  modelos/<modelo>.joblib        modelos entrenados
"""

from __future__ import annotations

import json
import warnings

import joblib
import numpy as np
import pandas as pd

from . import interpretabilidad
from .config import Configuracion, cargar_config
from .evaluacion.experimento import cargar_resultados
from .evaluacion.metricas import nivel_predicho
from .modelos.catalogo import MODELOS
from .variables import dataset
from .variables.historial import BAJA, CLASES, MANTIENE, SUBE

NIVEL_TOPE = 0      # A+: no puede subir


def directorio(cfg: Configuracion):
    d = cfg.rutas.salidas / "pronostico"
    (d / "modelos").mkdir(parents=True, exist_ok=True)
    return d


def _x(df: pd.DataFrame, meta: dict) -> pd.DataFrame:
    return df[meta["categoricas"] + meta["numericas"]]


def _coeficientes_ordinal(modelo, meta: dict) -> list[dict]:
    nombres = interpretabilidad.nombres_transformados(modelo)
    coef = modelo.named_steps["modelo"].coef_
    t = pd.DataFrame({"columna": nombres, "coeficiente": coef})
    t["variable"] = t["columna"].map(lambda n: interpretabilidad.variable_original(n, meta["categoricas"]))
    t = t[t["coeficiente"].abs() > 1e-6].reindex(t["coeficiente"].abs().sort_values(ascending=False).index)
    return t.round(5).to_dict(orient="records")


def ejecutar(cfg: Configuracion | None = None) -> pd.DataFrame:
    cfg = cfg or cargar_config()
    salida = directorio(cfg)
    df, meta = dataset.cargar(cfg)
    resultados = cargar_resultados(cfg)
    seleccionado = resultados["seleccion"]["modelo_seleccionado"]
    train = df[df["uso"] == "entrenamiento"]
    futuro = df[df["uso"] == "pronostico"].reset_index(drop=True)
    categorias = list(cfg.categorias)
    print(f"Pronóstico {meta['objetivo_final']}: entrenamiento {len(train)} filas "
          f"({train['periodo'].min()} → {train['periodo'].max()}), a pronosticar {len(futuro)} pares")

    modelos, filas = {}, []
    for clave, defn in MODELOS.items():
        params = resultados["modelos"][clave]["hiperparametros"]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            modelo = defn.ajustar(params, _x(train, meta), train["movimiento"].to_numpy(),
                                  meta["categoricas"], meta["numericas"])
            proba = modelo.predict_proba(_x(futuro, meta))
        joblib.dump(modelo, salida / "modelos" / f"{clave}.joblib")
        modelos[clave] = modelo
        pred = np.argmax(proba, axis=1)
        nivel = nivel_predicho(futuro["nivel_previo"].to_numpy(), pred)
        bloque = futuro[["entidad", "clasificadora", "tipo_entidad", "segmento", "tiene_boletin",
                         "nivel_previo"]].copy()
        bloque.insert(0, "modelo", clave)
        bloque["categoria_previa"] = [categorias[int(n)] for n in bloque["nivel_previo"]]
        bloque[["p_baja", "p_mantiene", "p_sube"]] = proba
        bloque["movimiento_predicho"] = [CLASES[int(c)] for c in pred]
        bloque["nivel_pronosticado"] = nivel
        bloque["categoria_pronosticada"] = [categorias[int(n)] for n in nivel]
        filas.append(bloque)
    pred = acotar_escala(pd.concat(filas, ignore_index=True), categorias)
    pred.to_csv(salida / "predicciones.csv", index=False, encoding="utf-8-sig")

    oficial = pred[pred["modelo"] == seleccionado]
    tabla = oficial.pivot_table(index=["tipo_entidad", "entidad"], columns="clasificadora",
                                values="categoria_pronosticada", aggfunc="first").reset_index()
    tabla.to_csv(salida / "pronostico_oficial.csv", index=False, encoding="utf-8-sig")

    # Interpretabilidad de XGBoost: global sobre la historia de entrenamiento, local sobre el pronóstico.
    xgb_modelo = modelos["xgboost"]
    contrib_train, nombres = interpretabilidad.contribuciones(xgb_modelo, _x(train, meta))
    aportes_train = interpretabilidad.contrastes(contrib_train, nombres, meta["categoricas"])
    importancia = interpretabilidad.importancia_global(aportes_train)
    top_vars = importancia.drop_duplicates("variable")["variable"].head(10).tolist()
    contrib_fut, _ = interpretabilidad.contribuciones(xgb_modelo, _x(futuro, meta))
    aportes_fut = interpretabilidad.contrastes(contrib_fut, nombres, meta["categoricas"])
    locales = interpretabilidad.explicaciones_locales(aportes_fut, _x(futuro, meta))
    proba_xgb = pred[pred["modelo"] == "xgboost"].reset_index(drop=True)
    for i, loc in enumerate(locales):
        loc.update({"entidad": futuro.loc[i, "entidad"], "clasificadora": futuro.loc[i, "clasificadora"],
                    "p_baja": float(proba_xgb.loc[i, "p_baja"]), "p_mantiene": float(proba_xgb.loc[i, "p_mantiene"]),
                    "p_sube": float(proba_xgb.loc[i, "p_sube"])})
    gain = xgb_modelo.named_steps["modelo"].get_booster().get_score(importance_type="gain")
    gain_vars = pd.Series({nombres[int(k[1:])]: v for k, v in gain.items()}).groupby(
        lambda n: interpretabilidad.variable_original(n, meta["categoricas"])).sum().sort_values(ascending=False)

    interp = {
        "modelo": "xgboost",
        "filas_explicadas_global": int(len(train)),
        "importancia_shap": importancia.round(5).to_dict(orient="records"),
        "importancia_ganancia": [{"variable": k, "ganancia": round(float(v), 4)} for k, v in gain_vars.items()],
        "dependencias": interpretabilidad.dependencias(aportes_train, _x(train, meta), top_vars),
        "locales": locales,
        "coeficientes_ordinal": _coeficientes_ordinal(modelos["logit_ordinal"], meta),
        "descripcion": meta["descripcion"],
    }
    with open(salida / "interpretabilidad.json", "w", encoding="utf-8") as fh:
        json.dump(interp, fh, ensure_ascii=False, indent=1, default=float)

    resumen = pred.groupby(["modelo", "movimiento_predicho"]).size().unstack(fill_value=0)
    print(resumen.to_string())
    print(f"Modelo seleccionado para el pronóstico oficial: {seleccionado}")
    return pred


def acotar_escala(pred: pd.DataFrame, categorias: list[str]) -> pd.DataFrame:
    """Límites de la escala: una A+ no puede subir y una E no puede bajar.

    Los modelos no conocen el tope y a veces asignan probabilidad a ese movimiento imposible (p. ej. el logit
    ordinal daba «sube» a INTERBANK en A+). Como la categoría resultante sería la misma, esa probabilidad se suma a
    «mantiene» y el movimiento se recalcula; también el consenso entre modelos. No acerca ninguna predicción
    factible a la calificación anterior. Es idempotente (se aplica al generar y al cargar).
    """
    pred = pred.drop(columns=["modelos_que_predicen_cambio"], errors="ignore").copy()
    tope, piso = pred["nivel_previo"] == NIVEL_TOPE, pred["nivel_previo"] == len(categorias) - 1
    pred.loc[tope, "p_mantiene"] += pred.loc[tope, "p_sube"]
    pred.loc[tope, "p_sube"] = 0.0
    pred.loc[piso, "p_mantiene"] += pred.loc[piso, "p_baja"]
    pred.loc[piso, "p_baja"] = 0.0
    mov = pred[["p_baja", "p_mantiene", "p_sube"]].to_numpy().argmax(axis=1)   # mismo orden que CLASES
    pred["movimiento_predicho"] = [CLASES[int(c)] for c in mov]
    paso = np.where(mov == SUBE, -1, np.where(mov == BAJA, 1, 0))
    pred["nivel_pronosticado"] = np.clip(pred["nivel_previo"].to_numpy() + paso, 0, len(categorias) - 1)
    pred["categoria_pronosticada"] = [categorias[int(n)] for n in pred["nivel_pronosticado"]]
    consenso = pred.groupby(["entidad", "clasificadora"])["movimiento_predicho"].agg(
        lambda s: int((s != CLASES[MANTIENE]).sum())).rename("modelos_que_predicen_cambio")
    return pred.merge(consenso.reset_index(), on=["entidad", "clasificadora"])


def cargar(cfg: Configuracion | None = None) -> tuple[pd.DataFrame, dict]:
    cfg = cfg or cargar_config()
    d = directorio(cfg)
    pred = acotar_escala(pd.read_csv(d / "predicciones.csv", encoding="utf-8-sig"), list(cfg.categorias))
    with open(d / "interpretabilidad.json", encoding="utf-8") as fh:
        interp = json.load(fh)
    return pred, interp
