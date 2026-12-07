"""Perfil de los Boletines Mensuales BM-00101 consolidados."""

from __future__ import annotations

import pandas as pd

from ..config import Configuracion
from ..entidades import SISTEMA_BANCA_MULTIPLE


def _rango(s: pd.Series) -> tuple[str, str]:
    return str(s.min()), str(s.max())


def hojas_por_titulo(catalogo: pd.DataFrame) -> pd.DataFrame:
    """Cada título de hoja con cuántos libros lo traen y qué números de hoja usó."""
    cat = catalogo[catalogo["titulo_norm"] != ""].copy()
    cat["titulo_clave"] = cat["titulo_norm"].str[:70]
    g = cat.groupby("titulo_clave")
    t = pd.DataFrame({
        "titulo": g["titulo"].first(),
        "libros": g["archivo"].nunique(),
        "desde": g["periodo"].min().astype(str),
        "hasta": g["periodo"].max().astype(str),
        "nombres_de_hoja": g["hoja"].agg(lambda s: ", ".join(sorted(s.astype(str).unique(), key=lambda x: (len(x), x)))),
    })
    t["numeracion_cambia"] = g["hoja"].nunique() > 1
    return t.reset_index(drop=True).sort_values(["libros", "desde"], ascending=[False, True], ignore_index=True)


def nomenclatura_entidades(tablas: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Grafías originales de cada entidad canónica y su periodo de uso."""
    partes = [t.assign(tabla=n)[["tabla", "periodo", "entidad", "entidad_original", "con_sucursales"]]
              for n, t in tablas.items()]
    todo = pd.concat(partes, ignore_index=True)
    g = todo.groupby(["entidad", "entidad_original"])
    return pd.DataFrame({
        "desde": g["periodo"].min().astype(str),
        "hasta": g["periodo"].max().astype(str),
        "meses": g["periodo"].nunique(),
        "hojas": g["tabla"].agg(lambda s: ", ".join(sorted(s.unique()))),
    }).reset_index().sort_values(["entidad", "desde"], ignore_index=True)


def datos_repetidos(indicadores: pd.DataFrame, minimo_entidades: int = 5, ventana: int = 12) -> pd.DataFrame:
    """Meses cuyo corte transversal de una variable es idéntico al de un mes previo.

    Señala datos que la fuente copió de otro boletín (no hay variación real).
    """
    panel = indicadores[indicadores["entidad"] != SISTEMA_BANCA_MULTIPLE]
    hallazgos = []
    for variable, sub in panel.groupby("variable"):
        piv = sub.pivot_table(index="periodo", columns="entidad", values="valor")
        fecha_dato = sub.groupby("periodo")["periodo_dato"].first()
        for p in piv.index:
            for k in range(1, ventana + 1):
                q = p - k
                if q not in piv.index:
                    continue
                comun = piv.loc[[p, q]].dropna(axis=1)
                if comun.shape[1] >= minimo_entidades and comun.iloc[0].equals(comun.iloc[1]) \
                        and comun.iloc[0].abs().sum() > 0:
                    hallazgos.append({"variable": variable, "periodo": str(p), "identico_a": str(q),
                                      "entidades_comparadas": comun.shape[1],
                                      "fecha_dato": str(fecha_dato[p]),
                                      "etiqueta_lo_declara": fecha_dato[p] == fecha_dato[q]})
                    break
    return pd.DataFrame(hallazgos, columns=["variable", "periodo", "identico_a", "entidades_comparadas",
                                            "fecha_dato", "etiqueta_lo_declara"])


def cobertura_variables(df: pd.DataFrame, total_libros: int) -> pd.DataFrame:
    g = df.groupby("variable")
    cob = pd.DataFrame({
        "etiqueta": g["etiqueta"].agg(lambda s: s.value_counts().index[0]),
        "libros": g["archivo"].nunique(),
        "desde": g["periodo"].min().astype(str),
        "hasta": g["periodo"].max().astype(str),
        "observaciones": g["valor"].size(),
    })
    cob["completa"] = cob["libros"] == total_libros
    return cob.reset_index().sort_values(["completa", "libros", "variable"], ascending=[False, False, True],
                                         ignore_index=True)


def nulos_panel(df: pd.DataFrame) -> pd.DataFrame:
    """% de celdas faltantes en la grilla (entidad presente x variable presente) de cada mes."""
    filas = []
    for p, sub in df.groupby("periodo"):
        esperado = sub["entidad"].nunique() * sub["variable"].nunique()
        observado = len(sub.drop_duplicates(["entidad", "variable"]))
        filas.append({"periodo": str(p), "entidades": sub["entidad"].nunique(),
                      "variables": sub["variable"].nunique(),
                      "pct_faltante": round(100 * (1 - observado / esperado), 2)})
    return pd.DataFrame(filas)


def estadisticos_indicadores(ind: pd.DataFrame) -> pd.DataFrame:
    sub = ind[ind["entidad"] != SISTEMA_BANCA_MULTIPLE]
    g = sub.groupby("variable")["valor"]
    est = g.describe(percentiles=[0.05, 0.5, 0.95])[["count", "min", "5%", "50%", "95%", "max"]]
    est["ceros"] = g.apply(lambda v: int((v == 0).sum()))
    est["negativos"] = g.apply(lambda v: int((v < 0).sum()))
    return est.round(3).reset_index()


def perfil(catalogo: pd.DataFrame, tablas: dict[str, pd.DataFrame], resumen: dict,
           inventario: pd.DataFrame, cfg: Configuracion) -> dict:
    inv = inventario[inventario["categoria"] == "boletin_mensual"].copy()
    inv["anio"] = inv["periodo"].str[:4]
    formatos = pd.crosstab(inv["anio"], inv["formato_real"]).reset_index()

    periodos = sorted(catalogo["periodo"].unique())
    esperados = pd.period_range(periodos[0], periodos[-1], freq="M")

    hoja_ind = catalogo[catalogo["titulo_norm"].str.startswith(cfg.hojas_boletin["indicadores"])]
    fechas = hoja_ind[["archivo", "periodo", "fecha_corte"]].copy()
    fechas["periodo_fecha"] = fechas["fecha_corte"].dt.to_period("M")
    discordantes = fechas[fechas["periodo_fecha"] != fechas["periodo"]].astype(str)

    hojas_libro = catalogo.groupby(["archivo", "periodo"]).size().rename("hojas").reset_index()
    moda = int(hojas_libro["hojas"].mode().iloc[0])
    atipicos = hojas_libro[hojas_libro["hojas"] != moda].astype({"periodo": str})

    ind = tablas["indicadores"]
    bancos_mes = ind[ind["entidad"] != SISTEMA_BANCA_MULTIPLE].groupby("periodo")["entidad"].nunique()
    vida = ind[ind["entidad"] != SISTEMA_BANCA_MULTIPLE].groupby("entidad")["periodo"].agg(["min", "max", "nunique"])
    vida.columns = ["desde", "hasta", "meses"]

    rcg = ind[ind["variable"] == "ratio_de_capital_global"].drop_duplicates("periodo")
    rezago = (rcg["periodo"] - rcg["periodo_dato"]).map(lambda d: d.n)

    return {
        "libros": len(inv),
        "formatos_por_anio": formatos,
        "extension_no_coincide": int((~inv["extension_coincide"]).sum()),
        "periodos": _rango(pd.Series(periodos)),
        "meses_faltantes": [str(p) for p in esperados if p not in periodos],
        "fecha_interna_discordante": discordantes,
        "hojas_por_libro": hojas_libro["hojas"].describe()[["min", "50%", "max"]].to_dict(),
        "hojas_moda": moda,
        "libros_con_hojas_atipicas": atipicos,
        "titulos_de_hoja": hojas_por_titulo(catalogo),
        "nomenclatura_entidades": nomenclatura_entidades(tablas),
        "bancos_por_mes": (int(bancos_mes.min()), int(bancos_mes.max())),
        "vida_bancos": vida.astype({"desde": str, "hasta": str}).reset_index(),
        "variables": {n: cobertura_variables(t, len(inv)) for n, t in tablas.items()},
        "nulos_indicadores": nulos_panel(ind[ind["entidad"] != SISTEMA_BANCA_MULTIPLE]),
        "rezago_rcg": rezago.value_counts().sort_index().rename_axis("meses_rezago").reset_index(name="boletines"),
        "rcg_por_boletin": rcg.assign(rezago=rezago)[["periodo", "periodo_dato", "rezago", "etiqueta"]].astype(str),
        "datos_repetidos": datos_repetidos(ind),
        "estadisticos_indicadores": estadisticos_indicadores(ind),
        "duplicados_tras_mapeo": {n: int(t.duplicated(["periodo", "id_entidad", "variable", "moneda"]).sum())
                                  for n, t in tablas.items()},
        "descartes_version_sin_sucursales": resumen["descartes_version_sin_sucursales"],
        "entidades_sin_mapear": {n: sorted(t.loc[t["entidad"].isna(), "entidad_original"].unique())
                                 for n, t in tablas.items()},
    }
