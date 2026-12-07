"""Periodos de las fuentes y regla de disponibilidad de información.

Todos los periodos se representan como ``pandas.Period`` mensual: un reporte
semestral es ``2026-03`` o ``2026-09`` y un boletín es el mes de su fecha de
corte (``2026-05`` = boletín al 31-05-2026).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

MESES_SEMESTRAL = {"marzo": 3, "septiembre": 9}

# Códigos de mes usados en los nombres BM-00101-<mm><aaaa>.XLS
MESES_BOLETIN = {
    "en": 1, "fe": 2, "ma": 3, "ab": 4, "my": 5, "jn": 6,
    "jl": 7, "ag": 8, "se": 9, "oc": 10, "no": 11, "di": 12,
}

_RE_SEMESTRAL = re.compile(r"^(marzo|septiembre)(\d{4})$", re.IGNORECASE)
_RE_BOLETIN = re.compile(r"^BM-00101-([a-z]{2})(\d{4})$", re.IGNORECASE)


def periodo_semestral_desde_archivo(ruta: str | Path) -> pd.Period:
    m = _RE_SEMESTRAL.match(Path(ruta).stem)
    if not m:
        raise ValueError(f"Nombre de reporte semestral no reconocido: {ruta}")
    return pd.Period(year=int(m.group(2)), month=MESES_SEMESTRAL[m.group(1).lower()], freq="M")


def periodo_boletin_desde_archivo(ruta: str | Path) -> pd.Period:
    m = _RE_BOLETIN.match(Path(ruta).stem)
    if not m:
        raise ValueError(f"Nombre de boletín no reconocido: {ruta}")
    return pd.Period(year=int(m.group(2)), month=MESES_BOLETIN[m.group(1).lower()], freq="M")


def es_periodo_semestral(p: pd.Period) -> bool:
    return p.month in MESES_SEMESTRAL.values()


@dataclass(frozen=True)
class VentanaInformacion:
    """Información admisible para predecir el reporte semestral ``objetivo``."""

    objetivo: pd.Period
    semestral_previo: pd.Period
    ultimo_boletin: pd.Period

    def boletin_admisible(self, p: pd.Period) -> bool:
        return p <= self.ultimo_boletin

    def semestral_admisible(self, p: pd.Period) -> bool:
        return p <= self.semestral_previo


def ventana_informacion(objetivo: pd.Period, rezago_boletin_meses: int) -> VentanaInformacion:
    if not es_periodo_semestral(objetivo):
        raise ValueError(f"{objetivo} no es un periodo de reporte semestral (marzo/septiembre)")
    return VentanaInformacion(
        objetivo=objetivo,
        semestral_previo=objetivo - 6,
        ultimo_boletin=objetivo - rezago_boletin_meses,
    )
