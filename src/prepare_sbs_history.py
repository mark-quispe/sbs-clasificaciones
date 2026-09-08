from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORTS_DIR = PROJECT_ROOT / "Data" / "reportes_semestrales"

AGENCIES = [
    "Apoyo y Asociados Internacionales",
    "Class y Asociados S.A.",
    "JCR Latino America",
    "Microrate",
    "Moodys Local PE Clasificadora de Riesgo",
    "PCR (Pacific Credit Rating)",
]

# Categorias observadas en los reportes. En esta etapa no se les asigna un
# valor numerico: esa decision pertenece al futuro modelo predictivo.
VALID_RATINGS = frozenset(
    {
        "A+",
        "A",
        "A-",
        "B+",
        "B",
        "B-",
        "C+",
        "C",
        "C-",
        "D+",
        "D",
        "D-",
        "E",
        "RET",
    }
)

MONTHS = {"marzo": 3, "septiembre": 9}
REPORT_FILENAME = re.compile(r"^(marzo|septiembre)(\d{4})\.xls$", re.IGNORECASE)


@dataclass(frozen=True)
class SemesterReport:
    path: Path
    period: pd.Timestamp
    semester_index: int


@dataclass
class SBSHistory:
    reports: list[SemesterReport]
    wide: pd.DataFrame
    long: pd.DataFrame
    quality: pd.DataFrame


def normalize_text(value: str) -> str:
    """Normaliza Unicode y espacios sin cambiar el contenido del nombre."""
    normalized = unicodedata.normalize("NFKC", value or "")
    return " ".join(normalized.split()).strip()


def entity_identifier(value: str) -> str:
    """Crea una clave inmune a mayusculas, tildes y puntuacion."""
    decomposed = unicodedata.normalize("NFKD", normalize_text(value).upper())
    return "".join(
        character
        for character in decomposed
        if not unicodedata.combining(character) and character.isalnum()
    )


def semester_index(period: pd.Timestamp) -> int:
    """Asigna indices consecutivos a marzo y septiembre de cada año."""
    half = 0 if period.month == 3 else 1
    return int(period.year * 2 + half)


def period_label(period: pd.Timestamp) -> str:
    month = "Marzo" if period.month == 3 else "Septiembre"
    return f"{month} {period.year}"


def discover_semester_reports(reports_dir: Path = DEFAULT_REPORTS_DIR) -> list[SemesterReport]:
    """Encuentra recursivamente todos los reportes y los ordena por periodo."""
    if not reports_dir.is_dir():
        raise FileNotFoundError(f"No existe el directorio de reportes: {reports_dir}")

    reports: list[SemesterReport] = []
    periods_seen: dict[int, Path] = {}

    for path in reports_dir.rglob("*.xls"):
        if not path.is_file():
            continue

        match = REPORT_FILENAME.fullmatch(path.name)
        if match is None:
            raise ValueError(
                f"Nombre de reporte no reconocido: {path}. "
                "Use marzoAAAA.xls o septiembreAAAA.xls."
            )

        month_name, year_text = match.groups()
        period = pd.Timestamp(year=int(year_text), month=MONTHS[month_name.lower()], day=1)
        index = semester_index(period)

        if index in periods_seen:
            raise ValueError(
                f"Hay dos archivos para {period_label(period)}: "
                f"{periods_seen[index]} y {path}."
            )

        periods_seen[index] = path
        reports.append(SemesterReport(path=path, period=period, semester_index=index))

    reports.sort(key=lambda report: report.semester_index)
    if not reports:
        raise ValueError(f"No se encontraron reportes semestrales en {reports_dir}")

    available = {report.semester_index for report in reports}
    missing = [
        index
        for index in range(reports[0].semester_index, reports[-1].semester_index + 1)
        if index not in available
    ]
    if missing:
        missing_labels = []
        for index in missing:
            year, half = divmod(index, 2)
            month = 3 if half == 0 else 9
            missing_labels.append(period_label(pd.Timestamp(year=year, month=month, day=1)))
        raise ValueError(f"La serie tiene cortes semestrales faltantes: {', '.join(missing_labels)}")

    return reports


def parse_sbs_file(report: SemesterReport) -> pd.DataFrame:
    """Lee un reporte HTML exportado por la SBS."""
    html = report.path.read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", class_="gridStyle")
    if table is None:
        raise ValueError(f"No se encontro la tabla gridStyle en {report.path}")

    headers = [normalize_text(th.get_text(" ", strip=True)) for th in table.find_all("th")]
    required_headers = ["Tipo de Entidad", "Entidad", *AGENCIES]
    missing_headers = [header for header in required_headers if header not in headers]
    if missing_headers:
        raise ValueError(
            f"{report.path.name} no contiene estas columnas: {', '.join(missing_headers)}"
        )
    positions = {header: headers.index(header) for header in required_headers}

    rows: list[dict[str, object]] = []
    for table_row in table.find_all("tr", class_="data"):
        cells = table_row.find_all("td", recursive=False)
        if len(cells) < len(required_headers):
            continue

        entity_name = normalize_text(cells[positions["Entidad"]].get_text(" ", strip=True))
        row: dict[str, object] = {
            "Periodo": report.period,
            "Periodo_Etiqueta": period_label(report.period),
            "Orden_Semestral": report.semester_index,
            "Fuente": report.path.name,
            "Tipo": normalize_text(cells[positions["Tipo de Entidad"]].get_text(" ", strip=True)),
            "Entidad": entity_name,
            "Entidad_ID": entity_identifier(entity_name),
        }

        for agency in AGENCIES:
            cell = cells[positions[agency]]
            inner_table = cell.find("table", class_="tblInnerResumen")
            if inner_table is None:
                rating = ""
                change = ""
            else:
                rating_element = inner_table.find("td", class_="categoria")
                change_element = inner_table.find("td", class_="cambio")
                rating = normalize_text(
                    rating_element.get_text(" ", strip=True) if rating_element else ""
                )
                change = normalize_text(
                    change_element.get_text(" ", strip=True) if change_element else ""
                )

            row[agency] = rating
            row[f"{agency}_cambio"] = change

        rows.append(row)

    frame = pd.DataFrame(rows)
    if frame.empty:
        raise ValueError(f"{report.path.name} no contiene filas de datos.")
    return frame


def history_to_long(history: pd.DataFrame) -> pd.DataFrame:
    """Convierte la matriz SBS en una fila por periodo, entidad y agencia."""
    identifiers = [
        "Periodo",
        "Periodo_Etiqueta",
        "Orden_Semestral",
        "Fuente",
        "Tipo",
        "Entidad",
        "Entidad_ID",
    ]
    agency_frames: list[pd.DataFrame] = []

    for agency in AGENCIES:
        agency_frame = history[identifiers + [agency, f"{agency}_cambio"]].copy()
        agency_frame = agency_frame.rename(
            columns={agency: "Rating", f"{agency}_cambio": "Indicador_Cambio"}
        )
        agency_frame["Agencia"] = agency
        agency_frames.append(agency_frame)

    long_history = pd.concat(agency_frames, ignore_index=True)
    long_history["Rating"] = long_history["Rating"].replace("", pd.NA)
    long_history["Indicador_Cambio"] = long_history["Indicador_Cambio"].replace("", pd.NA)
    long_history["Tiene_Clasificacion"] = long_history["Rating"].notna()

    columns = [
        *identifiers,
        "Agencia",
        "Rating",
        "Indicador_Cambio",
        "Tiene_Clasificacion",
    ]
    return long_history[columns].sort_values(
        ["Orden_Semestral", "Tipo", "Entidad_ID", "Agencia"]
    ).reset_index(drop=True)


def load_all_semester_reports(reports_dir: Path = DEFAULT_REPORTS_DIR) -> SBSHistory:
    """Carga y valida el historial completo sin aplicar ningun modelo."""
    reports = discover_semester_reports(reports_dir)
    frames: list[pd.DataFrame] = []
    quality_rows: list[dict[str, object]] = []

    for report in reports:
        frame = parse_sbs_file(report)
        duplicate_count = int(frame.duplicated(["Entidad_ID"]).sum())
        unknown_ratings: set[str] = set()
        available_ratings = 0
        change_indicators = 0

        for agency in AGENCIES:
            ratings = frame[agency].fillna("").astype(str)
            changes = frame[f"{agency}_cambio"].fillna("").astype(str)
            available_ratings += int(ratings.ne("").sum())
            change_indicators += int(changes.ne("").sum())
            unknown_ratings.update(
                rating for rating in ratings.unique() if rating and rating not in VALID_RATINGS
            )

        quality_rows.append(
            {
                "Periodo": report.period,
                "Periodo_Etiqueta": period_label(report.period),
                "Fuente": report.path.name,
                "Entidades": len(frame),
                "Ratings_Disponibles": available_ratings,
                "Indicadores_Cambio": change_indicators,
                "Duplicados_Entidad_ID": duplicate_count,
                "Ratings_Desconocidos": ", ".join(sorted(unknown_ratings)),
            }
        )

        if duplicate_count:
            raise ValueError(f"{report.path.name} contiene entidades duplicadas.")
        if unknown_ratings:
            raise ValueError(
                f"{report.path.name} contiene ratings no reconocidos: "
                f"{', '.join(sorted(unknown_ratings))}"
            )
        frames.append(frame)

    wide_history = pd.concat(frames, ignore_index=True)
    wide_history = wide_history.sort_values(
        ["Orden_Semestral", "Tipo", "Entidad_ID"]
    ).reset_index(drop=True)
    long_history = history_to_long(wide_history)
    quality = pd.DataFrame(quality_rows).sort_values("Periodo").reset_index(drop=True)

    return SBSHistory(
        reports=reports,
        wide=wide_history,
        long=long_history,
        quality=quality,
    )


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Carga y valida todos los reportes semestrales SBS disponibles."
    )
    parser.add_argument(
        "--reports-dir",
        type=Path,
        default=DEFAULT_REPORTS_DIR,
        help="Carpeta que contiene los reportes organizados por año.",
    )
    return parser


def main() -> None:
    args = build_argument_parser().parse_args()
    history = load_all_semester_reports(args.reports_dir)
    rated_observations = int(history.long["Tiene_Clasificacion"].sum())

    print(
        f"OK: {len(history.reports)} reportes cargados "
        f"({period_label(history.reports[0].period)} a "
        f"{period_label(history.reports[-1].period)})."
    )
    print(f"OK: {len(history.wide):,} registros de entidades validados.")
    print(f"OK: {rated_observations:,} clasificaciones historicas disponibles.")
    print("No se ejecuto ninguna prediccion.")


if __name__ == "__main__":
    main()
