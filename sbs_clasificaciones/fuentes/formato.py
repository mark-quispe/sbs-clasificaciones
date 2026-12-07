"""Detección del formato real de un archivo por su firma de bytes.

La extensión no es confiable en Data/: los reportes semestrales ``.xls`` son
HTML exportado por la web de la SBS, y los boletines ``.XLS`` son en su
mayoría libros xlsx (zip) y algunos BIFF/OLE2 antiguos.
"""

from __future__ import annotations

from pathlib import Path

HTML = "html"
XLSX = "xlsx"
XLS_BIFF = "xls_biff"
DESCONOCIDO = "desconocido"

_FIRMA_ZIP = b"PK\x03\x04"
_FIRMA_OLE2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"

# Motor de pandas.read_excel para cada formato de libro.
MOTOR_EXCEL = {XLSX: "openpyxl", XLS_BIFF: "xlrd"}


def detectar_formato(ruta: str | Path) -> str:
    with open(ruta, "rb") as fh:
        cabecera = fh.read(512)
    if cabecera.startswith(_FIRMA_ZIP):
        return XLSX
    if cabecera.startswith(_FIRMA_OLE2):
        return XLS_BIFF
    inicio = cabecera.lstrip().lower()
    if inicio.startswith((b"<table", b"<html", b"<!doctype html", b"\xef\xbb\xbf<")):
        return HTML
    return DESCONOCIDO


def motor_excel(ruta: str | Path) -> str:
    formato = detectar_formato(ruta)
    if formato not in MOTOR_EXCEL:
        raise ValueError(f"{ruta} no es un libro Excel (formato detectado: {formato})")
    return MOTOR_EXCEL[formato]
