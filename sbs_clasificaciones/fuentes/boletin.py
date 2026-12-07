"""Lectura de los Boletines Informativos Mensuales de la Banca Múltiple (BM-00101).

Características observadas (sep-2015 a may-2026, 129 libros):
  * 116 libros xlsx y 13 BIFF antiguos, todos con extensión ``.XLS``.
  * 60-63 hojas. El número de hoja NO identifica el contenido: se insertan
    hojas nuevas y el orden cambia, por eso se identifican por su título
    interno (primera celda de texto significativa de la hoja).
  * Las tablas "por empresa bancaria" tienen bancos en columnas y conceptos
    en filas, repartidas en bloques horizontales: cada bloque repite la
    columna de etiquetas (y el título) a su izquierda. Algunas hojas añaden
    bloques verticales (Activo / Pasivo) y una sub-cabecera MN / ME / TOTAL.
  * La cabecera de un banco puede ocupar dos filas ("B. GNB" / "HSBC Bank Perú").
"""

from __future__ import annotations

import datetime as dt
import re
import warnings
from pathlib import Path

import pandas as pd

from ..periodos import periodo_boletin_desde_archivo
from ..texto import normalizar
from .formato import motor_excel

MONEDAS = {"MN", "ME", "TOTAL"}
_IGNORAR_TITULO = ("volver al indice", "actualizado al")
_TIENE_LETRAS = re.compile(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]{2,}")


def abrir_libro(ruta: str | Path) -> pd.ExcelFile:
    return pd.ExcelFile(ruta, engine=motor_excel(ruta))


def leer_hoja(libro: pd.ExcelFile, hoja: str) -> pd.DataFrame:
    """Hoja como grilla cruda (sin cabecera, índices posicionales)."""
    grilla = pd.read_excel(libro, sheet_name=hoja, header=None)
    grilla.columns = range(grilla.shape[1])
    return grilla


def titulo_hoja(grilla: pd.DataFrame, filas: int = 6) -> str:
    """Primera celda de texto significativa en las primeras filas."""
    for i in range(min(filas, grilla.shape[0])):
        for v in grilla.iloc[i].tolist():
            if isinstance(v, str) and len(v.strip()) > 3 and not normalizar(v).startswith(_IGNORAR_TITULO):
                return " ".join(v.split())
    return ""


def fecha_corte_hoja(grilla: pd.DataFrame, filas: int = 6) -> pd.Timestamp | None:
    """Fecha de corte impresa bajo el título (celda fecha en las primeras filas)."""
    for i in range(min(filas, grilla.shape[0])):
        for v in grilla.iloc[i].tolist():
            if isinstance(v, (dt.datetime, pd.Timestamp)):
                return pd.Timestamp(v)
    return None


def leer_libro(ruta: str | Path) -> dict[str, pd.DataFrame]:
    """Todas las hojas del libro como grillas crudas, en su orden original."""
    with warnings.catch_warnings():
        # Algunos libros traen encabezados de impresión que openpyxl no interpreta.
        warnings.filterwarnings("ignore", message="Cannot parse header or footer")
        with abrir_libro(ruta) as libro:
            return {hoja: leer_hoja(libro, hoja) for hoja in libro.sheet_names}


def catalogar_libro(ruta: str | Path, grillas: dict[str, pd.DataFrame] | None = None) -> pd.DataFrame:
    """Una fila por hoja: posición, nombre, título, dimensiones y nulos."""
    ruta = Path(ruta)
    grillas = grillas if grillas is not None else leer_libro(ruta)
    filas = []
    for posicion, (hoja, grilla) in enumerate(grillas.items()):
        no_nulas = int(grilla.notna().sum().sum())
        celdas = int(grilla.size)
        fecha = fecha_corte_hoja(grilla)
        titulo = titulo_hoja(grilla)
        filas.append({
            "archivo": ruta.name,
            "periodo": periodo_boletin_desde_archivo(ruta),
            "posicion": posicion,
            "hoja": hoja,
            "titulo": titulo,
            "titulo_norm": normalizar(titulo),
            "filas": grilla.shape[0],
            "columnas": grilla.shape[1],
            "celdas_no_nulas": no_nulas,
            "pct_nulos": round(100 * (1 - no_nulas / celdas), 2) if celdas else 100.0,
            "fecha_corte": fecha,
        })
    return pd.DataFrame(filas)


def buscar_hoja(catalogo: pd.DataFrame, prefijo_titulo: str) -> str | None:
    """Nombre de la hoja cuyo título normalizado empieza con ``prefijo_titulo``."""
    coincide = catalogo[catalogo["titulo_norm"].str.startswith(normalizar(prefijo_titulo))]
    return None if coincide.empty else str(coincide.iloc[0]["hoja"])


# ---------------------------------------------------------------------------
# Tablas "por empresa bancaria" (bancos en columnas)
# ---------------------------------------------------------------------------

def _es_texto_cabecera(v: object) -> bool:
    return isinstance(v, str) and v.strip() not in MONEDAS and bool(_TIENE_LETRAS.search(v))


def _columnas_etiqueta(grilla: pd.DataFrame, titulo: str) -> list[int]:
    """Columnas donde se repite el título: marcan el inicio de cada bloque horizontal."""
    clave = normalizar(titulo)[:25]
    columnas = set()
    for i in range(min(6, grilla.shape[0])):
        for c, v in grilla.iloc[i].items():
            if isinstance(v, str) and clave and normalizar(v).startswith(clave):
                columnas.add(int(c))
    return sorted(columnas) or [0]


def leer_tabla_por_entidad(grilla: pd.DataFrame, titulo: str | None = None) -> pd.DataFrame:
    """Convierte una hoja "por empresa bancaria" a formato largo.

    Columnas: bloque, seccion, ruta_etiqueta, etiqueta, sangria, entidad_original,
    moneda, valor, fila, columna.
    """
    titulo = titulo if titulo is not None else titulo_hoja(grilla)
    etiquetas = _columnas_etiqueta(grilla, titulo)
    limites = etiquetas[1:] + [grilla.shape[1]]
    bloques = [(l, list(range(l + 1, fin))) for l, fin in zip(etiquetas, limites)]
    columnas_valor = [c for _, cols in bloques for c in cols]

    entidad: dict[int, str] = {}
    moneda: dict[int, str] = {}
    bloque_actual: str | None = None
    seccion: str | None = None
    cuenta_superior: str | None = None        # última cuenta de primer nivel vista
    registros = []
    valores = grilla.to_numpy(dtype=object)
    n_filas = valores.shape[0]

    i = 0
    while i < n_filas:
        fila = valores[i]
        textos_valor = [c for c in columnas_valor if _es_texto_cabecera(fila[c])]
        if len(textos_valor) >= 2:
            # Nueva cabecera de bancos (y posible segunda línea / sub-cabecera de moneda).
            entidad = {c: " ".join(str(fila[c]).split()) for c in textos_valor}
            moneda = {}
            if i + 1 < n_filas:
                siguiente = valores[i + 1]
                extra = [c for c in columnas_valor if isinstance(siguiente[c], str) and siguiente[c].strip()]
                for c in extra:
                    token = siguiente[c].strip()
                    if token in MONEDAS:
                        moneda[c] = token
                    else:
                        entidad[c] = f"{entidad.get(c, '')} {' '.join(token.split())}".strip()
                if extra:
                    i += 1
            # Celdas combinadas: el nombre del banco cubre sus columnas MN/ME/TOTAL.
            for _, cols in bloques:
                ultimo = None
                for c in cols:
                    if c in entidad:
                        ultimo = entidad[c]
                    elif c in moneda and ultimo is not None:
                        entidad[c] = ultimo
            rotulo = fila[etiquetas[0]]
            bloque_actual = " ".join(rotulo.split()) if isinstance(rotulo, str) else None
            seccion, cuenta_superior = None, None
            i += 1
            continue

        if entidad:
            etiqueta0 = fila[etiquetas[0]]
            sangria = len(etiqueta0) - len(etiqueta0.lstrip()) if isinstance(etiqueta0, str) else 0
            for col_etq, cols in bloques:
                etiqueta = fila[col_etq]
                if not isinstance(etiqueta, str) or not etiqueta.strip():
                    continue
                nums = pd.to_numeric(pd.Series([fila[c] for c in cols if c in entidad], dtype=object),
                                     errors="coerce")
                limpia = " ".join(etiqueta.split())
                if nums.notna().sum() == 0:
                    if col_etq == etiquetas[0]:
                        seccion = limpia
                    continue
                # Ruta = cuenta de primer nivel (en MAYÚSCULAS) + subcuenta. No se usa
                # la sangría: la fuente la aplica de forma inconsistente (p.ej. la
                # subcuenta "Disponible" de RENDIMIENTOS POR COBRAR viene sin sangría
                # y colisionaría con la cuenta DISPONIBLE).
                if limpia.isupper():
                    if col_etq == etiquetas[0]:
                        cuenta_superior = limpia
                    ruta = limpia
                else:
                    ruta = f"{cuenta_superior} > {limpia}" if cuenta_superior else limpia
                for c in cols:
                    if c not in entidad:
                        continue
                    valor = pd.to_numeric(fila[c], errors="coerce")
                    if pd.isna(valor):
                        continue
                    registros.append({
                        "bloque": bloque_actual, "seccion": seccion, "ruta_etiqueta": ruta,
                        "etiqueta": limpia, "sangria": sangria, "entidad_original": entidad[c],
                        "moneda": moneda.get(c), "valor": float(valor), "fila": i, "columna": c,
                    })
        i += 1
    return pd.DataFrame(registros, columns=[
        "bloque", "seccion", "ruta_etiqueta", "etiqueta", "sangria", "entidad_original",
        "moneda", "valor", "fila", "columna",
    ])
