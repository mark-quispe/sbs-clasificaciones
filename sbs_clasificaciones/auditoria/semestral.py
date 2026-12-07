"""Perfil de los Reportes Semestrales consolidados (tabla ``calificaciones``)."""

from __future__ import annotations

import pandas as pd

from ..config import Configuracion
from ..entidades import nombres_similares

CLAVE = ["periodo", "entidad", "clasificadora"]


def periodos_esperados(inicio: pd.Period, fin: pd.Period) -> list[pd.Period]:
    return [p for p in pd.period_range(inicio, fin, freq="M") if p.month in (3, 9)]


def transiciones(cal: pd.DataFrame) -> pd.DataFrame:
    """Une cada calificación con la del mismo par (entidad, clasificadora) 6 meses antes."""
    base = cal[CLAVE + ["categoria", "nivel", "cambio"]]
    previa = base.assign(periodo=base["periodo"] + 6)[CLAVE + ["categoria", "nivel"]]
    t = base.merge(previa, on=CLAVE, suffixes=("", "_previa"))
    t["delta"] = t["nivel"] - t["nivel_previa"]          # >0 = baja de calificación
    return t


def migraciones_entre_clasificadoras(cal: pd.DataFrame, minimo: int = 3) -> pd.DataFrame:
    """Entidades que en un mismo reporte pierden una clasificadora y ganan otra.

    Agrupa por (periodo, de, a) y conserva los flujos con al menos ``minimo``
    entidades, que indican traspasos de cartera (p.ej. absorciones).
    """
    actual = cal.groupby(["periodo", "entidad"])["clasificadora"].agg(set)
    previo = actual.copy()
    previo.index = previo.index.set_levels(previo.index.levels[0] + 6, level=0)
    ambos = actual.to_frame("actual").join(previo.rename("previo"), how="inner")
    flujos = []
    for (periodo, entidad), fila in ambos.iterrows():
        for de in fila["previo"] - fila["actual"]:
            for a in fila["actual"] - fila["previo"]:
                flujos.append((periodo, de, a, entidad))
    f = pd.DataFrame(flujos, columns=["periodo", "de", "a", "entidad"])
    resumen = f.groupby(["periodo", "de", "a"]).agg(
        entidades=("entidad", "size"), ejemplos=("entidad", lambda s: ", ".join(sorted(s)[:4]))).reset_index()
    return resumen[resumen["entidades"] >= minimo].astype({"periodo": str}).reset_index(drop=True)


def ciclo_de_vida(cal: pd.DataFrame) -> pd.DataFrame:
    g = cal.groupby("entidad")
    vida = pd.DataFrame({
        "tipo_entidad": g["tipo_entidad"].agg(lambda s: " | ".join(sorted(s.unique()))),
        "desde": g["periodo"].min(),
        "hasta": g["periodo"].max(),
        "reportes": g["periodo"].nunique(),
        "clasificadoras": g["clasificadora"].nunique(),
    })
    esperado = vida.apply(lambda r: len(periodos_esperados(r["desde"], r["hasta"])), axis=1)
    vida["huecos"] = esperado - vida["reportes"]
    return vida.reset_index().sort_values(["desde", "entidad"], ignore_index=True)


def perfil(calificaciones: pd.DataFrame, cabeceras: dict[str, list[str]], cfg: Configuracion) -> dict:
    sin_calificacion = calificaciones[calificaciones["clasificadora"].isna()]
    cal = calificaciones.dropna(subset=["clasificadora"]).copy()
    periodos = sorted(calificaciones["periodo"].unique())
    esperados = periodos_esperados(periodos[0], periodos[-1])

    filas_entidad = calificaciones.drop_duplicates(["archivo", "fila"])
    por_periodo = cal.groupby("periodo").agg(
        entidades=("entidad", "nunique"), calificaciones=("categoria", "size"))
    por_periodo["pares_posibles"] = por_periodo["entidades"] * len(cabeceras[next(iter(cabeceras))][2:])
    por_periodo["pct_celdas_vacias"] = (100 * (1 - por_periodo["calificaciones"] / por_periodo["pares_posibles"])).round(1)

    vida = ciclo_de_vida(cal)
    entradas = vida.groupby("desde").size().rename("entidades_nuevas")
    salidas = vida[vida["hasta"] < periodos[-1]].groupby("hasta").size().rename("entidades_que_salen")
    por_periodo = por_periodo.join(entradas).join(salidas).fillna(0).astype(
        {"entidades_nuevas": int, "entidades_que_salen": int})

    t = transiciones(cal)
    t_validas = t.dropna(subset=["delta"])
    por_destino = t_validas.groupby("periodo").agg(
        pares=("delta", "size"), suben=("delta", lambda d: int((d < 0).sum())),
        bajan=("delta", lambda d: int((d > 0).sum())))
    por_destino["pct_cambio"] = (100 * (por_destino["suben"] + por_destino["bajan"]) / por_destino["pares"]).round(1)

    signo = t_validas["delta"].apply(lambda d: "baja" if d > 0 else ("sube" if d < 0 else "mantiene"))
    coherencia_flechas = pd.crosstab(t_validas["cambio"], signo)

    num_clasif = cal.groupby(["periodo", "entidad"]).agg(
        n=("nivel", "count"), rango=("nivel", lambda s: s.max() - s.min()))
    multiples = num_clasif[num_clasif["n"] >= 2]

    tipos_por_entidad = cal.groupby("entidad")["tipo_entidad"].nunique()
    actividad = cal.groupby("clasificadora")["periodo"].agg(["min", "max", "nunique"])
    actividad.columns = ["desde", "hasta", "reportes"]
    actividad["activa_en_ultimo_reporte"] = actividad["hasta"] == periodos[-1]

    return {
        "archivos": len(cabeceras),
        "periodos": [str(p) for p in periodos],
        "periodos_faltantes": [str(p) for p in esperados if p not in periodos],
        "cabeceras_distintas": len({tuple(c) for c in cabeceras.values()}),
        "cabecera": cabeceras[next(iter(cabeceras))],
        "filas_entidad": len(filas_entidad),
        "calificaciones": len(cal),
        "entidades_unicas": cal["entidad"].nunique(),
        "entidades_sin_calificacion": sin_calificacion[["periodo", "tipo_entidad", "entidad"]].astype(str),
        "duplicados_clave": int(cal.duplicated(CLAVE).sum()),
        "entidades_repetidas_en_reporte": int(filas_entidad.duplicated(["periodo", "entidad"]).sum()),
        "por_periodo": por_periodo.reset_index(),
        "por_clasificadora": cal.pivot_table(index="periodo", columns="clasificadora",
                                             values="categoria", aggfunc="size", fill_value=0).reset_index(),
        "actividad_clasificadoras": actividad.astype({"desde": str, "hasta": str}).reset_index(),
        "migraciones_clasificadora": migraciones_entre_clasificadoras(cal),
        "tipos_entidad": cal.groupby("tipo_entidad").agg(
            entidades=("entidad", "nunique"), calificaciones=("categoria", "size"),
            ultimo_periodo=("periodo", "max")).sort_values("calificaciones", ascending=False).reset_index(),
        "tipos_ultimo_periodo": cal[cal["periodo"] == periodos[-1]].groupby("tipo_entidad")["entidad"]
            .nunique().rename("entidades").reset_index(),
        "categorias": cal["categoria"].value_counts().reindex(
            list(cfg.categorias) + sorted(set(cal["categoria"]) - set(cfg.categorias))).fillna(0).astype(int)
            .rename_axis("categoria").reset_index(name="calificaciones"),
        "categorias_fuera_de_escala": sorted(set(cal["categoria"]) - set(cfg.categorias)),
        "categorias_por_clasificadora": pd.crosstab(cal["clasificadora"], cal["categoria"])
            .reindex(columns=[c for c in list(cfg.categorias) + list(cfg.especiales) if c in set(cal["categoria"])])
            .reset_index(),
        "ciclo_de_vida": vida.astype({"desde": str, "hasta": str}),
        "transiciones_pares": len(t_validas),
        "persistencia": round(float((t_validas["delta"] == 0).mean()), 4),
        "distribucion_delta": t_validas["delta"].value_counts().sort_index().rename_axis("delta_niveles")
            .reset_index(name="pares"),
        "transiciones_por_periodo": por_destino.reset_index(),
        "coherencia_flechas": coherencia_flechas.reset_index(),
        "transiciones_a_retirada": t[t["categoria"].isin(cfg.especiales)][CLAVE + ["categoria_previa", "categoria"]],
        "entidades_con_varias_clasificadoras": round(float(len(multiples) / len(num_clasif)), 4),
        "discrepancia_entre_clasificadoras": round(float((multiples["rango"] > 0).mean()), 4),
        "distribucion_discrepancia": multiples["rango"].value_counts().sort_index()
            .rename_axis("rango_niveles").reset_index(name="entidad_periodo"),
        "entidades_con_varios_tipos": int((tipos_por_entidad > 1).sum()),
        "nombres_similares": nombres_similares(sorted(cal["entidad"].unique()), umbral=0.75),
    }
