"""Variables financieras del Boletín BM-00101 (solo bancos múltiples).

Para el periodo objetivo P se usa el boletín de corte C = P - rezago (por
defecto 4 meses) y, para variaciones, el boletín C - 6. Las entidades sin
boletín quedan con NaN: los modelos lo tratan como faltante estructural.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ..entidades import SISTEMA_BANCA_MULTIPLE

# nombre de la variable del modelo -> código en boletin_indicadores
INDICADORES = {
    "rcg": "ratio_de_capital_global",
    "morosidad": "creditos_atrasados_criterio_sbs_creditos_directos",
    "mora_90d": "creditos_atrasados_con_mas_de_90_dias_de_atraso_creditos_directos",
    "refinanciados": "creditos_refinanciados_y_reestructurados_creditos_directos",
    "cobertura_provisiones": "provisiones_creditos_atrasados",
    "gastos_adm_activo": "gastos_de_administracion_anualizados_activo_productivo_promedio",
    "eficiencia_operativa": "gastos_de_operacion_margen_financiero_total",
    "roe": "utilidad_neta_anualizada_patrimonio_promedio",
    "roa": "utilidad_neta_anualizada_activo_promedio",
    "liquidez_mn": "ratio_de_liquidez_mn_promedio_de_saldos_del_mes",
    "liquidez_me": "ratio_de_liquidez_me_promedio_de_saldos_del_mes",
    "apalancamiento": "pasivo_total_capital_social_y_reservas_n_de_veces",
    "rendimiento_activo": "ingresos_financieros_anualizados_activo_productivo_promedio",
}
# Variación en 6 meses (C vs C-6)
CON_VARIACION = ["rcg", "morosidad", "refinanciados", "cobertura_provisiones", "roe", "eficiencia_operativa"]
# Volatilidad: desviación estándar de los 12 boletines hasta C (C-11 … C)
CON_VOLATILIDAD = ["rcg", "morosidad", "roe", "liquidez_mn"]
# Diferencia contra el total de la banca múltiple en C
RELATIVAS_AL_SISTEMA = ["rcg", "morosidad", "roe", "eficiencia_operativa"]

# nombre -> (código en boletin_balance, moneda)
CUENTAS_BALANCE = {
    "activo": ("activo_total_activo", "TOTAL"),
    "patrimonio": ("pasivo_patrimonio", "TOTAL"),
    "depositos": ("pasivo_obligaciones_con_el_publico", "TOTAL"),
    "creditos": ("activo_creditos_netos_de_provisiones_y_de_ingresos_no_devengados", "TOTAL"),
    "creditos_me": ("activo_creditos_netos_de_provisiones_y_de_ingresos_no_devengados", "ME"),
}
DERIVADAS_BALANCE = ["log_activo", "cuota_mercado_activo", "patrimonio_activo", "depositos_activo",
                     "dolarizacion_creditos", "crecimiento_activo_12m"]


def _panel_indicadores(indicadores: pd.DataFrame) -> pd.DataFrame:
    sub = indicadores[indicadores["variable"].isin(INDICADORES.values())]
    piv = sub.pivot_table(index=["periodo", "entidad"], columns="variable", values="valor", aggfunc="first")
    return piv.rename(columns={v: k for k, v in INDICADORES.items()}).reindex(columns=list(INDICADORES))


def _panel_balance(balance: pd.DataFrame) -> pd.DataFrame:
    partes = []
    for nombre, (variable, moneda) in CUENTAS_BALANCE.items():
        s = balance[(balance["variable"] == variable) & (balance["moneda"] == moneda)]
        partes.append(s.set_index(["periodo", "entidad"])["valor"].rename(nombre))
    return pd.concat(partes, axis=1)


def _corte(panel: pd.DataFrame, periodo: pd.Period) -> pd.DataFrame:
    try:
        return panel.xs(periodo, level="periodo")
    except KeyError:
        return pd.DataFrame(columns=panel.columns)


def construir(indicadores: pd.DataFrame, balance: pd.DataFrame, cortes: list[pd.Period]) -> pd.DataFrame:
    """Una fila por (corte_boletin, entidad) con las variables financieras."""
    ind = _panel_indicadores(indicadores)
    bal = _panel_balance(balance)
    filas = []
    for c in sorted(set(cortes)):
        actual = _corte(ind, c)
        if actual.empty:
            continue
        previo = _corte(ind, c - 6).reindex(actual.index)
        bal_c, bal_12 = _corte(bal, c), _corte(bal, c - 12)
        f = actual.copy()
        for col in DERIVADAS_BALANCE + [f"rel_{v}" for v in RELATIVAS_AL_SISTEMA]:
            f[col] = np.nan
        for v in CON_VARIACION:
            f[f"var6m_{v}"] = actual[v] - previo[v]
        meses = [ind.xs(m, level="periodo") for m in pd.period_range(c - 11, c, freq="M")
                 if m in ind.index.get_level_values("periodo")]
        for v in CON_VOLATILIDAD:
            serie = pd.concat([x[v] for x in meses], axis=1) if meses else pd.DataFrame(index=actual.index)
            f[f"vol12m_{v}"] = serie.reindex(actual.index).std(axis=1, ddof=0).where(serie.reindex(actual.index).notna().sum(axis=1) >= 6)
        if SISTEMA_BANCA_MULTIPLE in actual.index:
            sistema = actual.loc[SISTEMA_BANCA_MULTIPLE]
            for v in RELATIVAS_AL_SISTEMA:
                f[f"rel_{v}"] = actual[v] - sistema[v]
        if not bal_c.empty:
            b = bal_c.reindex(actual.index)
            total = bal_c["activo"].get(SISTEMA_BANCA_MULTIPLE, np.nan)
            f["log_activo"] = np.log(b["activo"].where(b["activo"] > 0))
            f["cuota_mercado_activo"] = 100 * b["activo"] / total
            f["patrimonio_activo"] = 100 * b["patrimonio"] / b["activo"]
            f["depositos_activo"] = 100 * b["depositos"] / b["activo"]
            f["dolarizacion_creditos"] = 100 * b["creditos_me"] / b["creditos"]
            if not bal_12.empty:
                a12 = bal_12["activo"].reindex(actual.index)
                f["crecimiento_activo_12m"] = 100 * (b["activo"] / a12 - 1)
        f = f.drop(index=SISTEMA_BANCA_MULTIPLE, errors="ignore").reset_index()
        f.insert(0, "corte_boletin", c)
        filas.append(f)
    df = pd.concat(filas, ignore_index=True)
    return df.replace([np.inf, -np.inf], np.nan)


def columnas(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c not in ("corte_boletin", "entidad")]
