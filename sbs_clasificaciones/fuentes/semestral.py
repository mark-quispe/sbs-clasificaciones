"""Lectura de los Reportes Semestrales de clasificación (HTML con extensión .xls).

Estructura observada (idéntica en los 29 archivos 2012-2026):
  tabla ``gridStyle`` con cabecera [Tipo de Entidad, Entidad, <6 clasificadoras>];
  cada fila ``data`` es una entidad y cada celda de clasificadora contiene una
  subtabla con ``categoria`` (p.ej. "A-") y ``cambio`` (flecha ↑/↓ respecto al
  reporte anterior, vacía si se mantiene).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

from ..periodos import periodo_semestral_desde_archivo

FLECHAS = {"↑": "sube", "↓": "baja"}

COLUMNAS = [
    "periodo", "archivo", "fila", "tipo_entidad", "entidad",
    "clasificadora", "categoria", "cambio",
]


def _texto(celda) -> str:
    return celda.get_text(" ", strip=True).replace("\xa0", " ").strip() if celda else ""


def leer_reporte(ruta: str | Path) -> tuple[pd.DataFrame, list[str]]:
    """Devuelve (calificaciones en formato largo, cabecera original).

    Una fila por (entidad, clasificadora) con calificación publicada. Las
    entidades sin ninguna calificación se conservan con ``clasificadora`` nula
    para que la auditoría las detecte.
    """
    ruta = Path(ruta)
    sopa = BeautifulSoup(ruta.read_text(encoding="utf-8"), "html.parser")
    tabla = sopa.find("table", class_="gridStyle")
    if tabla is None:
        raise ValueError(f"{ruta}: no se encontró la tabla gridStyle")
    cabecera = [_texto(th) for th in tabla.find("tr", class_="gridHeader").find_all("th")]
    clasificadoras = cabecera[2:]
    periodo = periodo_semestral_desde_archivo(ruta)

    registros = []
    for n_fila, tr in enumerate(tabla.find_all("tr", class_="data", recursive=False)):
        celdas = tr.find_all("td", recursive=False)
        tipo, entidad = _texto(celdas[0]), _texto(celdas[1])
        calificada = False
        for clasificadora, celda in zip(clasificadoras, celdas[2:]):
            categoria = _texto(celda.find("td", class_="categoria"))
            if not categoria:
                continue
            flecha = _texto(celda.find("td", class_="cambio"))
            registros.append((periodo, ruta.name, n_fila, tipo, entidad, clasificadora,
                              categoria, FLECHAS.get(flecha, "mantiene" if not flecha else flecha)))
            calificada = True
        if not calificada:
            registros.append((periodo, ruta.name, n_fila, tipo, entidad, None, None, None))
    return pd.DataFrame(registros, columns=COLUMNAS), cabecera


def leer_todos(directorio: str | Path) -> tuple[pd.DataFrame, dict[str, list[str]]]:
    archivos = sorted(Path(directorio).rglob("*.xls"), key=periodo_semestral_desde_archivo)
    tablas, cabeceras = [], {}
    for ruta in archivos:
        df, cab = leer_reporte(ruta)
        tablas.append(df)
        cabeceras[ruta.name] = cab
    return pd.concat(tablas, ignore_index=True), cabeceras
