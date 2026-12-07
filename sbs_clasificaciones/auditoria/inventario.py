"""Inventario físico de Data/: qué archivos hay, de qué tipo y de qué tamaño."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..config import Configuracion
from ..fuentes.formato import detectar_formato
from ..periodos import periodo_boletin_desde_archivo, periodo_semestral_desde_archivo

SEMESTRAL = "reporte_semestral"
BOLETIN = "boletin_mensual"
AUXILIAR = "auxiliar"

# Formato real esperado según la extensión declarada.
_EXTENSION_ESPERADA = {".xls": {"xls_biff"}, ".xlsx": {"xlsx"}, ".html": {"html"}, ".htm": {"html"}}


def _categoria(ruta: Path, cfg: Configuracion) -> str:
    if cfg.rutas.semestrales in ruta.parents:
        return SEMESTRAL
    if cfg.rutas.boletines in ruta.parents:
        return BOLETIN
    return AUXILIAR


def _periodo(ruta: Path, categoria: str) -> str | None:
    try:
        if categoria == SEMESTRAL:
            return str(periodo_semestral_desde_archivo(ruta))
        if categoria == BOLETIN:
            return str(periodo_boletin_desde_archivo(ruta))
    except ValueError:
        return None
    return None


def inventario_archivos(cfg: Configuracion, calificaciones: pd.DataFrame,
                        catalogo: pd.DataFrame) -> pd.DataFrame:
    """Una fila por archivo de Data/ con formato real, periodo y volumen."""
    filas_sem = calificaciones.groupby("archivo").agg(
        registros=("fila", "nunique"), registros_calificacion=("clasificadora", "count"))
    hojas_bol = catalogo.groupby("archivo").agg(
        hojas=("hoja", "size"), registros=("filas", "sum"), celdas_no_nulas=("celdas_no_nulas", "sum"))

    filas = []
    for ruta in sorted(p for p in cfg.rutas.datos_crudos.rglob("*") if p.is_file()):
        categoria = _categoria(ruta, cfg)
        formato = detectar_formato(ruta)
        fila = {
            "ruta": ruta.relative_to(cfg.rutas.datos_crudos.parent).as_posix(),
            "archivo": ruta.name,
            "categoria": categoria,
            "extension": ruta.suffix,
            "formato_real": formato,
            "extension_coincide": formato in _EXTENSION_ESPERADA.get(ruta.suffix.lower(), set()),
            "bytes": ruta.stat().st_size,
            "periodo": _periodo(ruta, categoria),
        }
        if ruta.name in filas_sem.index:
            fila.update(hojas=1, **filas_sem.loc[ruta.name].to_dict())
        elif ruta.name in hojas_bol.index:
            fila.update(hojas_bol.loc[ruta.name].to_dict())
        filas.append(fila)
    return pd.DataFrame(filas)


def esquema(df: pd.DataFrame) -> pd.DataFrame:
    """Tipo de dato, nulos y cardinalidad de cada columna de una tabla consolidada."""
    return pd.DataFrame({
        "columna": df.columns,
        "tipo": [str(t) for t in df.dtypes],
        "nulos": df.isna().sum().to_numpy(),
        "pct_nulos": (100 * df.isna().mean()).round(2).to_numpy(),
        "valores_distintos": [df[c].nunique(dropna=True) for c in df.columns],
    })
