"""Relaciones entre fuentes: llaves comunes, cobertura cruzada y ventana de información."""

from __future__ import annotations

import pandas as pd

from ..config import Configuracion
from ..entidades import SISTEMA_BANCA_MULTIPLE
from ..periodos import ventana_informacion


def perfil(calificaciones: pd.DataFrame, indicadores: pd.DataFrame, cfg: Configuracion) -> dict:
    cal = calificaciones.dropna(subset=["clasificadora"])
    objetivo = pd.Period(year=cfg.objetivo_anio, month=cfg.objetivo_mes, freq="M")
    ventana = ventana_informacion(objetivo, cfg.rezago_boletin_meses)
    ultimo_semestral = cal["periodo"].max()
    ultimo_boletin = indicadores["periodo"].max()
    primer_boletin = indicadores["periodo"].min()

    bancos_boletin = set(indicadores["entidad"]) - {SISTEMA_BANCA_MULTIPLE}
    entidades_sem = cal.groupby("entidad")["tipo_entidad"].first()
    en_ambas = sorted(bancos_boletin & set(entidades_sem.index))
    solo_boletin = sorted(bancos_boletin - set(entidades_sem.index))
    bancos_sin_boletin = sorted(set(entidades_sem[entidades_sem == "Banco"].index) - bancos_boletin)

    # Cobertura por periodo semestral usando exactamente el boletín de corte (P - rezago).
    disponibles = indicadores[["periodo", "entidad"]].drop_duplicates()
    filas = []
    for p, sub in cal.groupby("periodo"):
        corte = ventana_informacion(p, cfg.rezago_boletin_meses).ultimo_boletin
        con_datos = set(disponibles.loc[disponibles["periodo"] == corte, "entidad"])
        filas.append({
            "periodo": str(p), "boletin_de_corte": str(corte),
            "boletin_disponible": corte >= primer_boletin,
            "calificaciones": len(sub),
            "con_variables_boletin": int(sub["entidad"].isin(con_datos).sum()),
            "entidades": sub["entidad"].nunique(),
            "entidades_con_boletin": len(set(sub["entidad"]) & con_datos),
        })
    cobertura = pd.DataFrame(filas)
    cobertura["pct_calificaciones_con_boletin"] = (
        100 * cobertura["con_variables_boletin"] / cobertura["calificaciones"]).round(1)

    base_pronostico = cal[cal["periodo"] == ventana.semestral_previo]
    con_datos_obj = set(disponibles.loc[disponibles["periodo"] == ventana.ultimo_boletin, "entidad"])
    por_tipo = base_pronostico.groupby("tipo_entidad").agg(
        pares=("clasificadora", "size"), entidades=("entidad", "nunique"),
        con_boletin=("entidad", lambda s: int(s.isin(con_datos_obj).sum()))).reset_index()

    return {
        "objetivo": str(ventana.objetivo),
        "semestral_previo": str(ventana.semestral_previo),
        "boletin_de_corte": str(ventana.ultimo_boletin),
        "ultimo_semestral_en_data": str(ultimo_semestral),
        "ultimo_boletin_en_data": str(ultimo_boletin),
        "ventana_cubierta": bool(ventana.semestral_previo <= ultimo_semestral
                                 and ventana.ultimo_boletin <= ultimo_boletin),
        "meses_entre_ultimo_boletin_y_objetivo": (ventana.objetivo - ultimo_boletin).n,
        "entidades_en_ambas_fuentes": en_ambas,
        "entidades_solo_boletin": solo_boletin,
        "bancos_semestral_sin_boletin": bancos_sin_boletin,
        "cobertura_por_periodo": cobertura,
        "pares_a_pronosticar": int(len(base_pronostico)),
        "pares_a_pronosticar_con_boletin": int(base_pronostico["entidad"].isin(con_datos_obj).sum()),
        "pares_a_pronosticar_por_tipo": por_tipo,
    }
