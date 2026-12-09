"""Reúne en un único diccionario JSON todo lo que muestran las pestañas."""

from __future__ import annotations

import json
import warnings
from datetime import datetime

import numpy as np
import pandas as pd

from .. import consolidacion, pronostico
from ..config import RAIZ, Configuracion, cargar_config
from ..entidades import SISTEMA_BANCA_MULTIPLE
from ..evaluacion import examen, experimento, metricas
from ..variables import dataset, financieras

SISTEMA_ETIQUETA = "Total banca múltiple"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
SECCIONES = {
    "ratio_de_capital_global": "Solvencia", "pasivo_total_capital_social_y_reservas_n_de_veces": "Solvencia",
    "creditos_atrasados_criterio_sbs_creditos_directos": "Calidad de activos",
    "creditos_atrasados_con_mas_de_90_dias_de_atraso_creditos_directos": "Calidad de activos",
    "creditos_refinanciados_y_reestructurados_creditos_directos": "Calidad de activos",
    "creditos_atrasados_mn_criterio_sbs_creditos_directos_mn": "Calidad de activos",
    "creditos_atrasados_me_criterio_sbs_creditos_directos_me": "Calidad de activos",
    "provisiones_creditos_atrasados": "Calidad de activos",
    "cartera_atrasada_ajustada": "Calidad de activos", "cartera_de_alto_riesgo_ajustada": "Calidad de activos",
    "gastos_de_administracion_anualizados_activo_productivo_promedio": "Eficiencia y gestión",
    "gastos_de_operacion_margen_financiero_total": "Eficiencia y gestión",
    "ingresos_financieros_ingresos_totales": "Eficiencia y gestión",
    "ingresos_financieros_anualizados_activo_productivo_promedio": "Eficiencia y gestión",
    "creditos_directos_personal_s_miles": "Eficiencia y gestión",
    "depositos_numero_de_oficinas_s_miles": "Eficiencia y gestión",
    "utilidad_neta_anualizada_patrimonio_promedio": "Rentabilidad",
    "utilidad_neta_anualizada_activo_promedio": "Rentabilidad",
    "ratio_de_liquidez_mn_promedio_de_saldos_del_mes": "Liquidez",
    "ratio_de_liquidez_me_promedio_de_saldos_del_mes": "Liquidez",
    "caja_y_bancos_mn_obligaciones_a_la_vista_mn_n_de_veces": "Liquidez",
    "caja_y_bancos_en_me_obligaciones_a_la_vista_me_n_de_veces": "Liquidez",
    "posicion_global_promedio_patrimonio_efectivo": "Posición en moneda extranjera",
}


CORTAS = {
    "ratio_de_capital_global": "RCG",
    "pasivo_total_capital_social_y_reservas_n_de_veces": "Pasivo / capital (veces)",
    "creditos_atrasados_criterio_sbs_creditos_directos": "Morosidad",
    "creditos_atrasados_con_mas_de_90_dias_de_atraso_creditos_directos": "Mora > 90 días",
    "creditos_refinanciados_y_reestructurados_creditos_directos": "Refinanciados",
    "creditos_atrasados_mn_criterio_sbs_creditos_directos_mn": "Morosidad MN",
    "creditos_atrasados_me_criterio_sbs_creditos_directos_me": "Morosidad ME",
    "provisiones_creditos_atrasados": "Cobertura de provisiones",
    "gastos_de_administracion_anualizados_activo_productivo_promedio": "Gastos adm. / activo prod.",
    "gastos_de_operacion_margen_financiero_total": "Gastos op. / margen fin.",
    "ingresos_financieros_ingresos_totales": "Ingresos fin. / ingresos tot.",
    "ingresos_financieros_anualizados_activo_productivo_promedio": "Ingresos fin. / activo prod.",
    "creditos_directos_personal_s_miles": "Créditos / personal",
    "depositos_numero_de_oficinas_s_miles": "Depósitos / oficinas",
    "utilidad_neta_anualizada_patrimonio_promedio": "ROE",
    "utilidad_neta_anualizada_activo_promedio": "ROA",
    "ratio_de_liquidez_mn_promedio_de_saldos_del_mes": "Liquidez MN",
    "ratio_de_liquidez_me_promedio_de_saldos_del_mes": "Liquidez ME",
    "caja_y_bancos_mn_obligaciones_a_la_vista_mn_n_de_veces": "Caja MN / oblig. vista",
    "caja_y_bancos_en_me_obligaciones_a_la_vista_me_n_de_veces": "Caja ME / oblig. vista",
    "posicion_global_promedio_patrimonio_efectivo": "Posición global / PE",
    "cartera_atrasada_ajustada": "Cartera atrasada ajustada",
    "cartera_de_alto_riesgo_ajustada": "Cartera alto riesgo ajustada",
}

ETIQUETAS_MODELO = {
    "nivel_previo": "Nivel previo", "delta_1": "Cambio último semestre", "delta_2": "Cambio semestre anterior",
    "delta_3_semestres": "Cambio en 3 semestres", "cambios_ultimos_3": "Nº de cambios (3 sem.)",
    "semestres_sin_cambio": "Semestres sin cambio", "antiguedad_par": "Antigüedad del par",
    "n_clasificadoras": "Nº de clasificadoras", "nivel_otras": "Nivel de las otras clasificadoras",
    "dif_vs_otras": "Diferencia vs. otras clasificadoras", "rango_entidad": "Rango entre clasificadoras",
    "delta_otras_1": "Cambio reciente de las otras", "tasa_cambio_clasificadora": "Tasa de cambio de la clasificadora",
    "pct_bajas_sistema": "% de bajas en el sistema", "pct_subidas_sistema": "% de subidas en el sistema",
    "pct_bajas_segmento": "% de bajas en el segmento", "pct_subidas_segmento": "% de subidas en el segmento",
    "es_septiembre": "Reporte de septiembre", "clasificadora": "Clasificadora", "segmento": "Segmento",
    "tiene_boletin": "Tiene boletín", "rcg": "RCG", "morosidad": "Morosidad", "mora_90d": "Mora > 90 días",
    "refinanciados": "Refinanciados", "cobertura_provisiones": "Cobertura de provisiones",
    "gastos_adm_activo": "Gastos adm. / activo", "eficiencia_operativa": "Eficiencia operativa",
    "roe": "ROE", "roa": "ROA", "liquidez_mn": "Liquidez MN", "liquidez_me": "Liquidez ME",
    "apalancamiento": "Apalancamiento", "rendimiento_activo": "Rendimiento del activo",
    "log_activo": "Tamaño (log activo)", "cuota_mercado_activo": "Cuota de mercado",
    "patrimonio_activo": "Patrimonio / activo", "depositos_activo": "Depósitos / activo",
    "dolarizacion_creditos": "Dolarización de créditos", "crecimiento_activo_12m": "Crecimiento del activo 12m",
}
for _v in financieras.CON_VARIACION:
    ETIQUETAS_MODELO[f"var6m_{_v}"] = f"Δ 6m {ETIQUETAS_MODELO[_v]}"
for _v in financieras.CON_VOLATILIDAD:
    ETIQUETAS_MODELO[f"vol12m_{_v}"] = f"Volatilidad 12m {ETIQUETAS_MODELO[_v]}"
ETIQUETAS_MODELO.setdefault("volatilidad_nivel_6", "Volatilidad del nivel (3 años)")
ETIQUETAS_MODELO.setdefault("tendencia_nivel_6", "Tendencia del nivel (3 años)")
for _v in financieras.RELATIVAS_AL_SISTEMA:
    ETIQUETAS_MODELO[f"rel_{_v}"] = f"{ETIQUETAS_MODELO[_v]} vs. sistema"


# Integrantes del equipo (nombre y un apellido), en el orden indicado por el equipo.
INTEGRANTES = ["Mark Quispe", "Yunior Yanac", "Yoshiro Vilchez"]

# Indicadores del boletín que se muestran como apoyo en el detalle de una clasificación (pestaña 1).
VARIABLES_APOYO = ["rcg", "morosidad", "mora_90d", "refinanciados", "cobertura_provisiones", "roe", "roa",
                   "eficiencia_operativa", "liquidez_mn", "liquidez_me", "cuota_mercado_activo",
                   "var6m_rcg", "var6m_morosidad", "var6m_roe"]


def nombre_periodo(p: pd.Period) -> str:
    return f"{MESES[p.month - 1].capitalize()} {p.year}"


def etiqueta_reporte(p: pd.Period) -> str:
    """Formato del selector de periodo del reporte SBS: '2026 - SEPTIEMBRE'."""
    return f"{p.year} - {MESES[p.month - 1].upper()}"


def _limpio(v):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return None
    if isinstance(v, (np.floating, float)):
        return round(float(v), 4)
    if isinstance(v, np.integer):
        return int(v)
    return v


def _registros(df: pd.DataFrame) -> list[dict]:
    return [{k: _limpio(v) for k, v in fila.items()} for fila in df.to_dict(orient="records")]


def _semestral(cal: pd.DataFrame, cfg: Configuracion) -> dict:
    cal = cal.dropna(subset=["clasificadora"])
    tipos = sorted(cal["tipo_entidad"].unique())
    entidades = sorted(cal["entidad"].unique())
    clasificadoras = list(dict.fromkeys(cal.sort_values("clasificadora")["clasificadora"]))
    cambios = {"mantiene": 0, "sube": 1, "baja": 2}
    filas = [[str(r.periodo), tipos.index(r.tipo_entidad), entidades.index(r.entidad),
              clasificadoras.index(r.clasificadora), r.categoria, None if pd.isna(r.nivel) else int(r.nivel),
              cambios.get(r.cambio, 0)] for r in cal.itertuples()]
    return {"tipos": tipos, "entidades": entidades, "clasificadoras": clasificadoras,
            "periodos": sorted(map(str, cal["periodo"].unique())), "filas": filas,
            "columnas": ["periodo", "tipo", "entidad", "clasificadora", "categoria", "nivel", "cambio"]}


def _boletin(ind: pd.DataFrame, bal: pd.DataFrame) -> dict:
    periodos = sorted(ind["periodo"].unique())
    p_idx = {p: i for i, p in enumerate(periodos)}
    entidades = sorted(set(ind["entidad"]) - {SISTEMA_BANCA_MULTIPLE}) + [SISTEMA_BANCA_MULTIPLE]
    usadas = {v: k for k, v in financieras.INDICADORES.items()}
    variables, valores = [], {}
    cobertura = ind.groupby("variable")["archivo"].nunique().sort_values(ascending=False)
    for var in cobertura.index:
        sub = ind[ind["variable"] == var]
        etiqueta = sub["etiqueta"].value_counts().index[0]
        if var == "ratio_de_capital_global":
            etiqueta = "Ratio de Capital Global"
        variables.append({"codigo": var, "etiqueta": etiqueta.replace("*", "").strip(),
                          "corta": CORTAS.get(var, etiqueta[:28]),
                          "seccion": SECCIONES.get(var, "Otros"), "libros": int(cobertura[var]),
                          "variable_modelo": usadas.get(var)})
        serie = {}
        for ent, g in sub.groupby("entidad"):
            arr = [None] * len(periodos)
            for p, v in zip(g["periodo"], g["valor"]):
                arr[p_idx[p]] = _limpio(v)
            serie[ent] = arr
        valores[var] = serie

    cuentas = {}
    for nombre, (var, moneda) in financieras.CUENTAS_BALANCE.items():
        if nombre == "creditos_me":
            continue
        sub = bal[(bal["variable"] == var) & (bal["moneda"] == moneda)]
        serie = {}
        for ent, g in sub.groupby("entidad"):
            arr = [None] * len(periodos)
            for p, v in zip(g["periodo"], g["valor"]):
                if p in p_idx:
                    arr[p_idx[p]] = _limpio(v / 1000.0)     # miles -> millones de soles
            serie[ent] = arr
        cuentas[nombre] = serie

    # Disposición original de la hoja "Indicadores Financieros" de cada boletín (para cotejar con el Excel):
    # orden y nombre de columnas tal como aparecen, filas con su sección y etiqueta, y la posición de cada celda.
    hojas = {}
    for p, sub in ind.groupby("periodo"):
        cols = sub.groupby("columna")[["entidad", "entidad_original"]].first().reset_index()
        filas = sub.groupby("fila")[["seccion", "etiqueta", "variable"]].first().reset_index()
        hojas[str(p)] = {
            "archivo": sub["archivo"].iloc[0], "hoja": str(sub["hoja"].iloc[0]),
            "columnas": [[r.entidad, r.entidad_original, int(r.columna)] for r in cols.itertuples()],
            "filas": [[r.seccion, r.etiqueta, r.variable, int(r.fila)] for r in filas.itertuples()],
        }

    return {
        "hojas_indicadores": hojas,
        "periodos": [str(p) for p in periodos],
        "entidades": entidades,
        "sistema": SISTEMA_BANCA_MULTIPLE,
        "sistema_etiqueta": SISTEMA_ETIQUETA,
        "variables": variables,
        "valores": valores,
        "cuentas": cuentas,
        "mapa_variables_modelo": financieras.INDICADORES,
    }


def _pruebas_mejora() -> dict | None:
    """Resumen curado de las pruebas de mejora (docs/pruebas_mejora.json; scripts en experimentos/)."""
    ruta = RAIZ / "docs" / "pruebas_mejora.json"
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


def construir(cfg: Configuracion | None = None) -> dict:
    cfg = cfg or cargar_config()
    cal = consolidacion.cargar("calificaciones", cfg)
    ind = consolidacion.cargar("boletin_indicadores", cfg)
    bal = consolidacion.cargar("boletin_balance", cfg)
    df_modelo, meta = dataset.cargar(cfg)
    resultados = experimento.cargar_resultados(cfg)
    por_periodo = pd.read_csv(experimento.directorio(cfg) / "metricas_por_periodo.csv")
    wf = experimento.cargar_predicciones(cfg)
    pred, interp = pronostico.cargar(cfg)

    objetivo = pd.Period(meta["objetivo_final"], freq="M")
    previo = objetivo - 6
    corte = objetivo - meta["rezago_boletin_meses"]

    # Cambios reales vs predichos por periodo (backtest) para cada modelo.
    backtest = wf.groupby(["modelo", "periodo"]).agg(
        cambios_reales=("movimiento", lambda s: int((s != 1).sum())),
        cambios_predichos=("pred", lambda s: int((s != 1).sum())),
        aciertos_cambio=("movimiento", lambda s: 0)).reset_index()
    aciertos = wf[(wf["movimiento"] != 1) & (wf["pred"] == wf["movimiento"])].groupby(
        ["modelo", "periodo"]).size().rename("ac")
    backtest = backtest.drop(columns="aciertos_cambio").join(aciertos, on=["modelo", "periodo"]).fillna({"ac": 0})
    backtest = backtest.rename(columns={"ac": "cambios_acertados"}).assign(periodo=lambda d: d["periodo"].astype(str))

    # Desempeño de cada modelo solo en entidades de tipo Banco (prioridad del proyecto).
    bancos_wf = wf[wf["segmento"] == "Banco"]
    metricas_bancos = []
    for modelo, sub in bancos_wf.groupby("modelo"):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")      # reportes sin alguna clase en el bootstrap
            m = metricas.calcular_df(sub)
            ic = metricas.bootstrap_periodos(sub, ["f1_cambios", "f1_macro"], n=300)
        metricas_bancos.append({"modelo": modelo, **m, "f1_cambios_ic_inf": ic.loc["f1_cambios", "ic_inf"],
                                "f1_cambios_ic_sup": ic.loc["f1_cambios", "ic_sup"], "f1_macro_ic_inf": ic.loc["f1_macro", "ic_inf"],
                                "f1_macro_ic_sup": ic.loc["f1_macro", "ic_sup"]})

    # Apoyo del boletín para la pestaña 1: indicadores en el mes de corte de cada periodo, solo para las
    # entidades del reporte semestral que figuran en el boletín (el boletín no agrega entidades).
    con_boletin = df_modelo[df_modelo["tiene_boletin"] == 1].drop_duplicates(["periodo", "entidad"])
    apoyo = {}
    for p, g in con_boletin.groupby("periodo"):
        apoyo[str(p)] = {"corte": str(g["corte_boletin"].iloc[0]),
                         "entidades": {r["entidad"]: {v: _limpio(r[v]) for v in VARIABLES_APOYO}
                                       for r in g.to_dict(orient="records")}}

    # Proyección fuera de muestra de XGBoost por celda (periodos evaluados).
    bt_xgb = wf[wf["modelo"] == "xgboost"]
    backtest_xgb = [[str(r.periodo), r.entidad, r.clasificadora, int(r.pred), round(float(r.p_baja), 4),
                     round(float(r.p_mantiene), 4), round(float(r.p_sube), 4)] for r in bt_xgb.itertuples()]

    return {
        "general": {
            "titulo": "Proyección de Clasificaciones de Riesgo",
            "objetivo": str(objetivo), "objetivo_nombre": nombre_periodo(objetivo),
            "objetivo_etiqueta": etiqueta_reporte(objetivo), "reporte_previo_etiqueta": etiqueta_reporte(previo),
            "pares": int((pred["modelo"] == resultados["seleccion"]["modelo_seleccionado"]).sum()),
            "entidades": int(pred["entidad"].nunique()),
            "reporte_previo": str(previo), "reporte_previo_nombre": nombre_periodo(previo),
            "corte_boletin": str(corte), "corte_boletin_nombre": nombre_periodo(corte),
            "generado": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "categorias": list(cfg.categorias),
            "autores": INTEGRANTES,
            "integrantes": [{"nombre": n, "iniciales": "".join(p[0] for p in n.split())} for n in INTEGRANTES],
            "modelo_seleccionado": resultados["seleccion"]["modelo_seleccionado"],
            "modelos": {k: v["nombre"] for k, v in resultados["modelos"].items()},
            "baselines": {"persistencia": "Persistencia (repite la calificación)",
                          "momentum": "Momentum (repite el último movimiento)"},
        },
        "semestral": _semestral(cal, cfg),
        "apoyo_boletin": {"variables": VARIABLES_APOYO, "periodos": apoyo},
        "boletin": _boletin(ind, bal),
        "pronostico": _registros(pred),
        "modelos": {
            **resultados,
            "por_periodo": _registros(por_periodo),
            "backtest": _registros(backtest),
            "metricas_bancos": _registros(pd.DataFrame(metricas_bancos)),
            "examen": examen.cargar(cfg),
            "pruebas_mejora": _pruebas_mejora(),
            "backtest_xgb": {"columnas": ["periodo", "entidad", "clasificadora", "pred", "p_baja", "p_mantiene", "p_sube"],
                             "filas": backtest_xgb},
        },
        "interpretabilidad": interp,
        "variables_modelo": {"descripcion": meta["descripcion"], "numericas": meta["numericas"],
                             "categoricas": meta["categoricas"], "filas": meta["filas"],
                             "etiquetas": {v: ETIQUETAS_MODELO.get(v, v) for v in meta["descripcion"]}},
    }
