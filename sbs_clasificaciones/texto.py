"""Normalización de texto para comparar etiquetas entre años y fuentes."""

from __future__ import annotations

import re
import unicodedata

_ESPACIOS = re.compile(r"\s+")
_NOTAS_AL_PIE = re.compile(r"\*+|\+|\b\d+/")          # *, **, ***, +, 1/
_SUCURSALES = re.compile(r"\(?\s*(?:con|incluye) sucursales en el exterior\s*\)?")
_FECHA_ENTRE_PARENTESIS = re.compile(r"\(al (\d{1,2})/(\d{1,2})/(\d{4})\)")
_NO_ALFANUM = re.compile(r"[^a-z0-9]+")


def normalizar(texto: object) -> str:
    """Minúsculas, sin tildes y con espacios colapsados."""
    s = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return _ESPACIOS.sub(" ", s).strip().lower()


def normalizar_entidad(nombre: object) -> str:
    """Clave de comparación para nombres de bancos en los boletines.

    Elimina notas al pie, la coletilla "con/incluye sucursales en el exterior"
    (ver ``tiene_sucursales_exterior``) y unifica el prefijo "Banco" -> "b."
    que la SBS alterna entre hojas.
    """
    s = _SUCURSALES.sub(" ", normalizar(nombre))
    s = _NOTAS_AL_PIE.sub(" ", s)
    s = re.sub(r"^banco\s+", "b. ", s.strip())
    return _ESPACIOS.sub(" ", s).strip(" .")


def tiene_sucursales_exterior(nombre: object) -> bool:
    """True si la columna corresponde a la entidad con sus sucursales en el exterior."""
    return bool(_SUCURSALES.search(normalizar(nombre)))


def normalizar_etiqueta(etiqueta: object) -> str:
    """Etiqueta de fila sin notas al pie ni fecha "(al dd/mm/aaaa)"."""
    s = _FECHA_ENTRE_PARENTESIS.sub(" ", normalizar(etiqueta))
    s = _NOTAS_AL_PIE.sub(" ", s)
    return _ESPACIOS.sub(" ", s).strip(" .:")


def fecha_en_etiqueta(etiqueta: object) -> tuple[int, int] | None:
    """(año, mes) de una etiqueta tipo "Ratio de Capital Global (al 31/07/2025)"."""
    m = _FECHA_ENTRE_PARENTESIS.search(normalizar(etiqueta))
    return (int(m.group(3)), int(m.group(2))) if m else None


def codigo(texto: object, max_len: int = 60) -> str:
    """Identificador estable en snake_case a partir de una etiqueta."""
    return _NO_ALFANUM.sub("_", normalizar_etiqueta(texto)).strip("_")[:max_len].rstrip("_")
