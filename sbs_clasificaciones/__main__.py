"""Interfaz de línea de comandos.

    python -m sbs_clasificaciones consolidar   # Data/ -> outputs/intermedios
    python -m sbs_clasificaciones auditoria    # auditoría completa -> outputs/auditoria
    python -m sbs_clasificaciones variables    # dataset de modelado con corte temporal
    python -m sbs_clasificaciones evaluar      # ajuste + walk-forward de los 4 modelos -> outputs/modelado
    python -m sbs_clasificaciones pronosticar  # pronóstico septiembre 2026 + interpretabilidad -> outputs/pronostico
    python -m sbs_clasificaciones examen       # proyección vs reporte real (examen.reporte_real) -> outputs/examen
    python -m sbs_clasificaciones dashboard    # HTML con pestañas -> outputs/dashboard
    python -m sbs_clasificaciones todo         # todo lo anterior, en orden
"""

from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sbs_clasificaciones", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="comando", required=True)
    sub.add_parser("consolidar", help="lee Data/ y genera las tablas intermedias")
    p_aud = sub.add_parser("auditoria", help="inventario y auditoría de Data/")
    p_aud.add_argument("--reconsolidar", action="store_true",
                       help="vuelve a generar las tablas intermedias antes de auditar")
    sub.add_parser("variables", help="construye el dataset de modelado")
    sub.add_parser("evaluar", help="ajusta y evalúa los cuatro modelos (walk-forward)")
    sub.add_parser("pronosticar", help="entrena con toda la historia y pronostica el periodo objetivo")
    sub.add_parser("examen", help="compara la proyección con el reporte real ya publicado")
    sub.add_parser("informe", help="escribe outputs/RESULTADOS.md")
    sub.add_parser("dashboard", help="genera el dashboard HTML")
    sub.add_parser("todo", help="ejecuta el pipeline completo")
    args = parser.parse_args(argv)

    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")

    pasos = ["consolidar", "auditoria", "variables", "evaluar", "pronosticar", "examen", "informe", "dashboard"] \
        if args.comando == "todo" else [args.comando]
    for paso in pasos:
        if paso == "consolidar":
            from .consolidacion import ejecutar
            ejecutar()
        elif paso == "auditoria":
            from .auditoria.informe import ejecutar
            ejecutar(reconsolidar=getattr(args, "reconsolidar", False))
        elif paso == "variables":
            from .variables.dataset import ejecutar
            ejecutar()
        elif paso == "evaluar":
            from .evaluacion.experimento import ejecutar
            ejecutar()
        elif paso == "pronosticar":
            from .pronostico import ejecutar
            ejecutar()
        elif paso == "examen":
            from .evaluacion.examen import ejecutar
            ejecutar()
        elif paso == "informe":
            from .informe_resultados import ejecutar
            ejecutar()
        elif paso == "dashboard":
            from .dashboard.construir import ejecutar
            ejecutar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
