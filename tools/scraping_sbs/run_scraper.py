"""
Script de ejecución para el Scraper de la SBS.
Permite descargar el Boletín Mensual o cualquiera de los 62 reportes organizados por carpetas.

Uso básico:
    python run_scraper.py
    python run_scraper.py --years 2024-2026
    python run_scraper.py --report BM-00101,B-2401
    python run_scraper.py --all
    python run_scraper.py --list
"""
import argparse
import sys
from pathlib import Path

# Configurar salida UTF-8 para consola Windows
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from config import DEFAULT_OUTPUT_DIR, DEFAULT_WORKERS
from catalogo_sbs import CATALOGO_REPORTES, listar_reportes
from scraper_sbs import SBSScraper


def parse_years_arg(years_str: str):
    """Parsea una cadena de años como '2024', '2020-2026', o '2022,2023,2024'."""
    if not years_str or years_str.lower() == "all":
        return None
    years = []
    partes = [p.strip() for p in years_str.split(",")]
    for p in partes:
        if "-" in p:
            start, end = p.split("-")
            years.extend([str(y) for y in range(int(start), int(end) + 1)])
        elif p.isdigit():
            years.append(p)
    return sorted(list(set(years)))


def main():
    parser = argparse.ArgumentParser(
        description="Scraper automatizado de reportes estadísticos de la SBS (Banca Múltiple)."
    )
    parser.add_argument(
        "--report",
        "-r",
        default="BM-00101",
        help="Código(s) del reporte a descargar (ej: 'BM-00101' para Boletín Mensual, o varios 'BM-00101,B-2401'). Por defecto: BM-00101",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Descargar los 62 reportes estadísticos disponibles de la SBS.",
    )
    parser.add_argument(
        "--years",
        "-y",
        default=None,
        help="Filtrar por año(s). Ejemplos: '2024', '2020-2026', '2023,2024'. Por defecto: todos los disponibles.",
    )
    parser.add_argument(
        "--output",
        "-o",
        default=str(DEFAULT_OUTPUT_DIR),
        help=f"Carpeta de destino para las descargas. Por defecto: '{DEFAULT_OUTPUT_DIR}'",
    )
    parser.add_argument(
        "--workers",
        "-w",
        type=int,
        default=DEFAULT_WORKERS,
        help=f"Hilos de descarga simultánea. Por defecto: {DEFAULT_WORKERS}",
    )
    parser.add_argument(
        "--list",
        "-l",
        action="store_true",
        help="Listar todos los 62 reportes disponibles en la SBS con sus códigos y nombres.",
    )

    args = parser.parse_args()

    if args.list:
        listar_reportes()
        sys.exit(0)

    # Determinar qué reportes se descargarán
    if args.all:
        reportes = list(CATALOGO_REPORTES.keys())
    else:
        reportes = [c.strip().upper() for c in args.report.split(",") if c.strip()]

    # Parsear años si fueron especificados
    years_filter = parse_years_arg(args.years) if args.years else None

    print(f"\n{'='*75}")
    print(" INICIANDO SCRAPER DE ESTADÍSTICAS SBS - BANCA MÚLTIPLE")
    print(f"{'='*75}")
    print(f"[*] Destino      : {Path(args.output).resolve()}")
    print(f"[*] Hilos        : {args.workers}")
    print(f"[*] Reportes     : {', '.join(reportes)}")
    print(f"[*] Filtro años  : {', '.join(years_filter) if years_filter else 'Todos los históricos disponibles'}")
    print(f"{'='*75}\n")

    scraper = SBSScraper(
        output_dir=Path(args.output),
        max_workers=args.workers,
    )

    totales_globales = {"total": 0, "descargados": 0, "existentes": 0, "errores": 0}

    for codigo in reportes:
        stats = scraper.descargar_reporte(codigo, years=years_filter)
        for k in totales_globales:
            totales_globales[k] += stats.get(k, 0)

    print(f"\n{'='*75}")
    print(" RESUMEN FINAL DE DESCARGAS")
    print(f"{'='*75}")
    print(f"Archivos procesados   : {totales_globales['total']}")
    print(f"Nuevos descargados    : {totales_globales['descargados']}")
    print(f"Ya existían (omitidos): {totales_globales['existentes']}")
    print(f"Errores               : {totales_globales['errores']}")
    print(f"Bitácora guardada en  : {scraper.log_file}")
    print(f"{'='*75}\n")


if __name__ == "__main__":
    main()
