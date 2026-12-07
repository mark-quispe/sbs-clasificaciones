"""Consolidación de las fuentes crudas en tablas analíticas (outputs/intermedios).

Tablas generadas (parquet, periodos como texto "AAAA-MM"):
  calificaciones          una fila por (periodo, entidad, clasificadora)
  boletin_catalogo_hojas  una fila por (boletín, hoja): título, tamaño, nulos
  boletin_<tabla>         formato largo por (periodo, entidad, variable, moneda)
                          para cada hoja configurada en proyecto.yaml
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .config import Configuracion, cargar_config
from .entidades import ResolutorEntidades, preferir_con_sucursales
from .fuentes import boletin, semestral
from .periodos import periodo_boletin_desde_archivo
from .texto import codigo, fecha_en_etiqueta

RESUMEN_ETL = "resumen_consolidacion.json"


def _ruta(cfg: Configuracion, nombre: str) -> Path:
    return cfg.rutas.intermedios / f"{nombre}.parquet"


def consolidar_semestrales(cfg: Configuracion) -> tuple[pd.DataFrame, dict[str, list[str]]]:
    df, cabeceras = semestral.leer_todos(cfg.rutas.semestrales)
    df["nivel"] = df["categoria"].map(cfg.nivel_categoria).astype("Int64")
    df["periodo"] = df["periodo"].astype(str)
    return df, cabeceras


def consolidar_boletines(cfg: Configuracion, resolutor: ResolutorEntidades,
                         progreso: bool = True) -> tuple[pd.DataFrame, dict[str, pd.DataFrame], dict]:
    archivos = sorted(cfg.rutas.boletines.rglob("*.XLS"), key=periodo_boletin_desde_archivo)
    catalogos, partes = [], {t: [] for t in cfg.hojas_boletin}
    hojas_no_encontradas = []
    for n, ruta in enumerate(archivos, 1):
        grillas = boletin.leer_libro(ruta)
        cat = boletin.catalogar_libro(ruta, grillas)
        catalogos.append(cat)
        for tabla, prefijo in cfg.hojas_boletin.items():
            hoja = boletin.buscar_hoja(cat, prefijo)
            if hoja is None:
                hojas_no_encontradas.append({"archivo": ruta.name, "tabla": tabla})
                continue
            grilla = grillas[hoja]
            t = boletin.leer_tabla_por_entidad(grilla, boletin.titulo_hoja(grilla))
            t.insert(0, "periodo", str(periodo_boletin_desde_archivo(ruta)))
            t.insert(1, "archivo", ruta.name)
            t.insert(2, "hoja", hoja)
            partes[tabla].append(t)
        if progreso and (n % 20 == 0 or n == len(archivos)):
            print(f"  boletines procesados: {n}/{len(archivos)}")

    catalogo = pd.concat(catalogos, ignore_index=True)
    catalogo["periodo"] = catalogo["periodo"].astype(str)

    tablas, descartes = {}, {}
    for tabla, trozos in partes.items():
        df = resolutor.aplicar(pd.concat(trozos, ignore_index=True))
        ruta_completa = df["bloque"].fillna("").str.cat(df["ruta_etiqueta"], sep=" > ").str.lstrip(" >")
        df["variable"] = ruta_completa.map(lambda r: codigo(r, max_len=120))
        # El Ratio de Capital Global se publica con rezago y su etiqueta indica la
        # fecha real del dato: "(al 31/07/2025)" en el boletín de agosto 2025.
        fechas = {e: fecha_en_etiqueta(e) for e in df["etiqueta"].unique()}
        fecha_por_etiqueta = {e: f"{f[0]:04d}-{f[1]:02d}" for e, f in fechas.items() if f}
        df["periodo_dato"] = df["etiqueta"].map(fecha_por_etiqueta).fillna(df["periodo"])
        df["id_entidad"] = df["entidad"].fillna("?" + df["entidad_clave"])
        claves = ["periodo", "id_entidad", "variable", "moneda"]
        df, descartadas = preferir_con_sucursales(df, claves)
        descartes[tabla] = (descartadas.groupby(["entidad_original", "con_sucursales"])
                            .agg(filas=("valor", "size"), desde=("periodo", "min"), hasta=("periodo", "max"))
                            .reset_index().to_dict(orient="records"))
        tablas[tabla] = df.reset_index(drop=True)
    resumen = {
        "archivos_boletin": len(archivos),
        "hojas_no_encontradas": hojas_no_encontradas,
        "descartes_version_sin_sucursales": descartes,
    }
    return catalogo, tablas, resumen


def ejecutar(cfg: Configuracion | None = None) -> dict:
    cfg = cfg or cargar_config()
    cfg.rutas.intermedios.mkdir(parents=True, exist_ok=True)
    resolutor = ResolutorEntidades.desde_csv(cfg.rutas.alias_entidades)

    print("Consolidando reportes semestrales...")
    calificaciones, cabeceras = consolidar_semestrales(cfg)
    calificaciones.to_parquet(_ruta(cfg, "calificaciones"), index=False)

    print("Consolidando boletines mensuales...")
    catalogo, tablas, resumen = consolidar_boletines(cfg, resolutor)
    catalogo.to_parquet(_ruta(cfg, "boletin_catalogo_hojas"), index=False)
    for tabla, df in tablas.items():
        df.to_parquet(_ruta(cfg, f"boletin_{tabla}"), index=False)

    resumen.update({
        "cabeceras_semestrales": cabeceras,
        "filas": {"calificaciones": len(calificaciones), "boletin_catalogo_hojas": len(catalogo),
                  **{f"boletin_{t}": len(d) for t, d in tablas.items()}},
    })
    with open(cfg.rutas.intermedios / RESUMEN_ETL, "w", encoding="utf-8") as fh:
        json.dump(resumen, fh, ensure_ascii=False, indent=2)
    print(f"Tablas escritas en {cfg.rutas.intermedios}")
    return resumen


def cargar(nombre: str, cfg: Configuracion | None = None) -> pd.DataFrame:
    """Lee una tabla intermedia; convierte las columnas de periodo a ``pd.Period``."""
    cfg = cfg or cargar_config()
    ruta = _ruta(cfg, nombre)
    if not ruta.exists():
        raise FileNotFoundError(f"{ruta} no existe: ejecute `python -m sbs_clasificaciones consolidar`")
    df = pd.read_parquet(ruta)
    for col in ("periodo", "periodo_dato"):
        if col in df:
            df[col] = pd.PeriodIndex(df[col], freq="M")
    return df


def cargar_resumen(cfg: Configuracion | None = None) -> dict:
    cfg = cfg or cargar_config()
    with open(cfg.rutas.intermedios / RESUMEN_ETL, encoding="utf-8") as fh:
        return json.load(fh)
