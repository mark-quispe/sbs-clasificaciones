"""Carga de la configuración del proyecto (config/proyecto.yaml)."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO_CONFIG = RAIZ / "config" / "proyecto.yaml"


@dataclass(frozen=True)
class Rutas:
    datos_crudos: Path
    semestrales: Path
    boletines: Path
    salidas: Path
    auditoria: Path
    intermedios: Path
    alias_entidades: Path


@dataclass(frozen=True)
class Configuracion:
    rutas: Rutas
    objetivo_anio: int
    objetivo_mes: int
    rezago_boletin_meses: int
    categorias: tuple[str, ...]
    especiales: dict[str, str]
    hojas_boletin: dict[str, str]
    reporte_real: Path | None = None   # examen final: reporte publicado del periodo objetivo
    regla_decision: str = "cuota_direccion"   # ver evaluacion/regla.py
    ventana_cuota: int = 8
    usar_volatilidad: bool = False             # variables de volatilidad y tendencia (ver variables/dataset.py)

    @property
    def nivel_categoria(self) -> dict[str, int]:
        """Posición ordinal de cada categoría: 0 = A+ (mejor) ... 12 = E (peor)."""
        return {c: i for i, c in enumerate(self.categorias)}


@lru_cache(maxsize=1)
def cargar_config(archivo: Path = ARCHIVO_CONFIG) -> Configuracion:
    with open(archivo, encoding="utf-8") as fh:
        crudo = yaml.safe_load(fh)
    rutas = Rutas(**{k: RAIZ / v for k, v in crudo["rutas"].items()})
    return Configuracion(
        rutas=rutas,
        objetivo_anio=int(crudo["objetivo"]["anio"]),
        objetivo_mes=int(crudo["objetivo"]["mes"]),
        rezago_boletin_meses=int(crudo["corte_informacion"]["rezago_boletin_meses"]),
        categorias=tuple(crudo["escala"]["categorias"]),
        especiales=dict(crudo["escala"]["especiales"]),
        hojas_boletin=dict(crudo["boletin"]["hojas_extraer"]),
        reporte_real=(RAIZ / crudo["examen"]["reporte_real"]) if crudo.get("examen", {}).get("reporte_real") else None,
        regla_decision=crudo.get("decision", {}).get("regla", "cuota_direccion"),
        ventana_cuota=int(crudo.get("decision", {}).get("ventana", 8)),
        usar_volatilidad=bool(crudo.get("variables", {}).get("volatilidad", False)),
    )
