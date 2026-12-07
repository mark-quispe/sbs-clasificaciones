"""Identidad de las entidades entre fuentes.

El nombre canónico de una entidad es el que usa el Reporte Semestral (la SBS
lo exporta con la denominación vigente para toda la historia). Los nombres de
los boletines se traducen mediante ``config/alias_entidades.csv``.
"""

from __future__ import annotations

from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path

import pandas as pd

from .texto import normalizar, normalizar_entidad, tiene_sucursales_exterior

SISTEMA_BANCA_MULTIPLE = "__SISTEMA_BANCA_MULTIPLE__"


class ResolutorEntidades:
    def __init__(self, alias: dict[str, str]):
        self.alias = alias

    @classmethod
    def desde_csv(cls, ruta: str | Path) -> "ResolutorEntidades":
        tabla = pd.read_csv(ruta, dtype=str).fillna("")
        claves = tabla["alias"].map(normalizar_entidad)
        repetidas = claves[claves.duplicated()].tolist()
        if repetidas:
            raise ValueError(f"Alias duplicados en {ruta}: {repetidas}")
        return cls(dict(zip(claves, tabla["entidad"].str.strip())))

    def resolver(self, nombre: object) -> str | None:
        return self.alias.get(normalizar_entidad(nombre))

    def aplicar(self, df: pd.DataFrame, columna: str = "entidad_original") -> pd.DataFrame:
        """Añade ``entidad_clave``, ``entidad`` (canónica o nula) y ``con_sucursales``."""
        nombres = df[columna].drop_duplicates()
        clave = {n: normalizar_entidad(n) for n in nombres}
        suc = {n: tiene_sucursales_exterior(n) for n in nombres}
        out = df.copy()
        out["entidad_clave"] = out[columna].map(clave)
        out["entidad"] = out["entidad_clave"].map(self.alias)
        out["con_sucursales"] = out[columna].map(suc)
        return out


def preferir_con_sucursales(df: pd.DataFrame, claves: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Cuando una entidad aparece con y sin sucursales en el exterior, conserva la
    versión con sucursales (entidad legal completa; es la única que publica la
    hoja de Indicadores). Devuelve (conservadas, descartadas).

    Solo se descarta una fila sin sucursales cuando existe su gemela con
    sucursales; cualquier otra repetición se conserva para que la auditoría
    la reporte como duplicado.
    """
    gemela_con_sucursales = df.groupby(claves, dropna=False)["con_sucursales"].transform("any")
    descartar = gemela_con_sucursales & ~df["con_sucursales"]
    return df[~descartar], df[descartar]


def nombres_similares(nombres: list[str], umbral: float = 0.8) -> pd.DataFrame:
    """Pares de nombres distintos pero parecidos (posibles duplicados por grafía)."""
    norm = {n: normalizar(n) for n in nombres}
    pares = []
    for a, b in combinations(sorted(set(nombres)), 2):
        r = SequenceMatcher(None, norm[a], norm[b]).ratio()
        if r >= umbral:
            pares.append({"nombre_a": a, "nombre_b": b, "similitud": round(r, 3)})
    return pd.DataFrame(pares, columns=["nombre_a", "nombre_b", "similitud"]).sort_values(
        "similitud", ascending=False, ignore_index=True)
