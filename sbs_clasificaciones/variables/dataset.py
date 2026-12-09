"""Tabla de modelado: una fila por (periodo objetivo, entidad, clasificadora).

Columnas de control:
  periodo, reporte_previo, corte_boletin   ventana de información de la fila
  movimiento                               objetivo (0 baja, 1 mantiene, 2 sube; -1 desconocido)
  uso                                      "entrenamiento" (objetivo observado), "pronostico"
                                           (periodo objetivo final) o "excluida"
"""

from __future__ import annotations

import json

import pandas as pd

from .. import consolidacion
from ..config import Configuracion, cargar_config
from ..periodos import ventana_informacion
from . import financieras, historial

ARCHIVO = "dataset_modelado"

CATEGORICAS = ["clasificadora", "segmento"]
VARIABLES_HISTORIAL = [
    "nivel_previo", "delta_1", "delta_2", "delta_3_semestres", "cambios_ultimos_3",
    "semestres_sin_cambio", "antiguedad_par", "n_clasificadoras", "nivel_otras", "dif_vs_otras",
    "rango_entidad", "delta_otras_1", "tasa_cambio_clasificadora", "pct_bajas_sistema",
    "pct_subidas_sistema", "pct_bajas_segmento", "pct_subidas_segmento", "es_septiembre",
    "volatilidad_nivel_6", "tendencia_nivel_6",
]

VARIABLES_VOLATILIDAD = ["volatilidad_nivel_6", "tendencia_nivel_6"] + [
    f"vol12m_{v}" for v in financieras.CON_VOLATILIDAD]

DESCRIPCION = {
    "nivel_previo": "Nivel de la calificación en el reporte previo (0 = A+ … 12 = E)",
    "delta_1": "Cambio de nivel del par en el último semestre (+ = bajó)",
    "delta_2": "Cambio de nivel del par en el semestre anterior al último",
    "delta_3_semestres": "Cambio acumulado del par en los últimos 3 semestres",
    "cambios_ultimos_3": "Número de cambios del par en los últimos 3 semestres",
    "semestres_sin_cambio": "Reportes consecutivos con la misma calificación",
    "antiguedad_par": "Reportes en que la clasificadora ha calificado a la entidad",
    "n_clasificadoras": "Clasificadoras que califican a la entidad",
    "nivel_otras": "Nivel promedio asignado por las otras clasificadoras",
    "dif_vs_otras": "Nivel propio menos el promedio de las otras (+ = más severa)",
    "rango_entidad": "Diferencia máxima de nivel entre clasificadoras de la entidad",
    "delta_otras_1": "Cambio promedio de las otras clasificadoras en el último semestre",
    "tasa_cambio_clasificadora": "Frecuencia histórica de cambios de la clasificadora",
    "pct_bajas_sistema": "Proporción de bajas en todo el sistema en el último reporte",
    "pct_subidas_sistema": "Proporción de subidas en todo el sistema en el último reporte",
    "pct_bajas_segmento": "Proporción de bajas en el segmento en el último reporte",
    "pct_subidas_segmento": "Proporción de subidas en el segmento en el último reporte",
    "es_septiembre": "1 si el reporte objetivo es de septiembre",
    "clasificadora": "Empresa clasificadora",
    "segmento": "Segmento de la entidad (Banco, Seguros, CMAC, CRAC, Financiera, Otros)",
    "tiene_boletin": "1 si la entidad tiene datos del boletín de banca múltiple en el corte",
    "rcg": "Ratio de capital global (%)",
    "morosidad": "Créditos atrasados / créditos directos (%)",
    "mora_90d": "Créditos con más de 90 días de atraso / créditos directos (%)",
    "refinanciados": "Créditos refinanciados y reestructurados / créditos directos (%)",
    "cobertura_provisiones": "Provisiones / créditos atrasados (%)",
    "gastos_adm_activo": "Gastos administrativos anualizados / activo productivo (%)",
    "eficiencia_operativa": "Gastos de operación / margen financiero total (%)",
    "roe": "Utilidad neta anualizada / patrimonio promedio (%)",
    "roa": "Utilidad neta anualizada / activo promedio (%)",
    "liquidez_mn": "Ratio de liquidez en moneda nacional (%)",
    "liquidez_me": "Ratio de liquidez en moneda extranjera (%)",
    "apalancamiento": "Pasivo total / capital social y reservas (veces)",
    "rendimiento_activo": "Ingresos financieros anualizados / activo productivo (%)",
    "log_activo": "Logaritmo del activo total",
    "cuota_mercado_activo": "Activo / activo total de la banca múltiple (%)",
    "patrimonio_activo": "Patrimonio / activo (%)",
    "depositos_activo": "Depósitos del público / activo (%)",
    "dolarizacion_creditos": "Créditos en moneda extranjera / créditos totales (%)",
    "crecimiento_activo_12m": "Crecimiento del activo en 12 meses (%)",
}
for _v in financieras.CON_VARIACION:
    DESCRIPCION[f"var6m_{_v}"] = f"Variación en 6 meses de: {DESCRIPCION[_v]}"
for _v in financieras.CON_VOLATILIDAD:
    DESCRIPCION[f"vol12m_{_v}"] = f"Volatilidad en 12 meses (desviación estándar) de: {DESCRIPCION[_v]}"
DESCRIPCION["volatilidad_nivel_6"] = "Desviación estándar del nivel del par en los últimos 6 semestres"
DESCRIPCION["tendencia_nivel_6"] = "Tendencia del nivel en los últimos 6 semestres (escalones por semestre, + = empeora)"
for _v in financieras.RELATIVAS_AL_SISTEMA:
    DESCRIPCION[f"rel_{_v}"] = f"Diferencia contra la banca múltiple de: {DESCRIPCION[_v]}"


def construir(cfg: Configuracion | None = None) -> tuple[pd.DataFrame, dict]:
    cfg = cfg or cargar_config()
    cal = consolidacion.cargar("calificaciones", cfg)
    ind = consolidacion.cargar("boletin_indicadores", cfg)
    bal = consolidacion.cargar("boletin_balance", cfg)

    objetivo_final = pd.Period(year=cfg.objetivo_anio, month=cfg.objetivo_mes, freq="M")
    objetivos = historial.periodos_semestrales(cal["periodo"].min() + 6, objetivo_final)
    hist = historial.construir(cal, objetivos)
    hist["corte_boletin"] = hist["periodo"].map(
        lambda p: ventana_informacion(p, cfg.rezago_boletin_meses).ultimo_boletin)

    fin = financieras.construir(ind, bal, list(hist["corte_boletin"].unique()))
    cols_fin = financieras.columnas(fin)
    df = hist.merge(fin, on=["corte_boletin", "entidad"], how="left")
    df["tiene_boletin"] = df[cols_fin].notna().any(axis=1).astype(int)

    df["uso"] = "excluida"
    df.loc[df["periodo"] == objetivo_final, "uso"] = "pronostico"
    entrenable = (df["periodo"] < objetivo_final) & (df["movimiento"] >= 0)
    df.loc[entrenable, "uso"] = "entrenamiento"
    df["motivo_exclusion"] = None
    no_obj = (df["periodo"] < objetivo_final) & (df["movimiento"] < 0)
    df.loc[no_obj & df["retirada_en_objetivo"], "motivo_exclusion"] = "calificación retirada (RET) en el objetivo"
    df.loc[no_obj & ~df["calificada_en_objetivo"], "motivo_exclusion"] = "la clasificadora deja de calificar al par"

    numericas = VARIABLES_HISTORIAL + ["tiene_boletin"] + cols_fin
    if not cfg.usar_volatilidad:
        # Las columnas quedan en el dataset (para consultarlas), pero los modelos no las usan:
        # en la validación walk-forward empeoraron el F1 de cambios de XGBoost (0,189 -> 0,151).
        numericas = [c for c in numericas if c not in VARIABLES_VOLATILIDAD]
    meta = {
        "objetivo_final": str(objetivo_final),
        "rezago_boletin_meses": cfg.rezago_boletin_meses,
        "categoricas": CATEGORICAS,
        "numericas": numericas,
        "variables_boletin": cols_fin,
        "descripcion": {v: DESCRIPCION.get(v, v) for v in CATEGORICAS + numericas},
        "clases": historial.CLASES,
        "filas": df["uso"].value_counts().to_dict(),
    }
    return df, meta


def ejecutar(cfg: Configuracion | None = None) -> pd.DataFrame:
    cfg = cfg or cargar_config()
    df, meta = construir(cfg)
    salida = df.copy()
    for c in ("periodo", "reporte_previo", "corte_boletin"):
        salida[c] = salida[c].astype(str)
    salida.to_parquet(cfg.rutas.intermedios / f"{ARCHIVO}.parquet", index=False)
    with open(cfg.rutas.intermedios / f"{ARCHIVO}.json", "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
    print(f"Dataset de modelado: {meta['filas']} -> {cfg.rutas.intermedios / ARCHIVO}.parquet")
    return df


def cargar(cfg: Configuracion | None = None) -> tuple[pd.DataFrame, dict]:
    cfg = cfg or cargar_config()
    df = pd.read_parquet(cfg.rutas.intermedios / f"{ARCHIVO}.parquet")
    for c in ("periodo", "reporte_previo", "corte_boletin"):
        df[c] = pd.PeriodIndex(df[c], freq="M")
    with open(cfg.rutas.intermedios / f"{ARCHIVO}.json", encoding="utf-8") as fh:
        meta = json.load(fh)
    meta["clases"] = {int(k): v for k, v in meta["clases"].items()}
    return df, meta
