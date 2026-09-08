"""
Configuración general para el Web Scraper de la SBS.
"""
from pathlib import Path

# Directorio base para almacenar las descargas
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUT_DIR = BASE_DIR / "descargas_sbs"

# URLs base de la SBS
SBS_BASE_URL = "https://www.sbs.gob.pe/app/stats_net/stats/"
SBS_RESULTADOS_URL = "https://www.sbs.gob.pe/app/stats_net/stats/EstadisticaSistemaFinancieroResultados.aspx?c={code}"

# Cabeceras HTTP estándar
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
}

# Parámetros de red
DEFAULT_WORKERS = 4
REQUEST_TIMEOUT = 35
MAX_RETRIES = 3
RETRY_DELAY = 2.0

# Mapeo de nombres de meses en español para normalización
MESES_MAP = {
    "enero": "01_Enero",
    "febrero": "02_Febrero",
    "marzo": "03_Marzo",
    "abril": "04_Abril",
    "mayo": "05_Mayo",
    "junio": "06_Junio",
    "julio": "07_Julio",
    "agosto": "08_Agosto",
    "setiembre": "09_Setiembre",
    "septiembre": "09_Setiembre",
    "octubre": "10_Octubre",
    "noviembre": "11_Noviembre",
    "diciembre": "12_Diciembre",
}
