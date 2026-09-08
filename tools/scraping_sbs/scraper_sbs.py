"""
Motor principal de extracción y descarga para la SBS.
Descarga archivos .XLS organizados automáticamente por carpetas.
"""
import os
import re
import csv
import json
import time
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Optional, Tuple

import requests
from bs4 import BeautifulSoup
from tqdm import tqdm

from config import (
    DEFAULT_OUTPUT_DIR,
    SBS_BASE_URL,
    SBS_RESULTADOS_URL,
    DEFAULT_HEADERS,
    DEFAULT_WORKERS,
    REQUEST_TIMEOUT,
    MAX_RETRIES,
    RETRY_DELAY,
)
from catalogo_sbs import obtener_nombre_carpeta, CATALOGO_REPORTES


class SBSScraper:
    def __init__(
        self,
        output_dir: Optional[Path] = None,
        max_workers: int = DEFAULT_WORKERS,
        timeout: int = REQUEST_TIMEOUT,
    ):
        self.output_dir = Path(output_dir) if output_dir else DEFAULT_OUTPUT_DIR
        self.max_workers = max_workers
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)
        self.cookies_file = self.output_dir / "sbs_cookies.json"
        self.log_file = self.output_dir / "descargas_log.csv"

        # Asegurar directorio base
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._inicializar_log()
        self._cargar_o_adquirir_cookies()

    def _inicializar_log(self):
        """Inicializa el archivo CSV de registro si no existe."""
        if not self.log_file.exists():
            with open(self.log_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "fecha_registro",
                    "codigo_reporte",
                    "año",
                    "mes",
                    "archivo",
                    "tamaño_bytes",
                    "estado",
                    "url",
                    "ruta_local",
                ])

    def _cargar_o_adquirir_cookies(self, force_refresh: bool = False):
        """Carga cookies en caché o adquiere nuevas sesiones con Playwright si están vencidas."""
        if not force_refresh and self.cookies_file.exists():
            try:
                # Comprobar edad del archivo de cookies (válido hasta 2 horas)
                mtime = self.cookies_file.stat().st_mtime
                if (time.time() - mtime) < 7200:
                    with open(self.cookies_file, "r", encoding="utf-8") as f:
                        cookies = json.load(f)
                    self.session.cookies.update(cookies)
                    return
            except Exception:
                pass

        self._adquirir_cookies_playwright()

    def _adquirir_cookies_playwright(self):
        """Usa una instancia rápida y sigilosa de Edge para superar Incapsula y capturar cookies."""
        print("[*] Autenticando sesión con la SBS para autorizar descargas...")
        try:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as p:
                browser = p.chromium.launch(
                    channel="msedge",
                    headless=True,
                    args=["--disable-blink-features=AutomationControlled"],
                )
                context = browser.new_context(
                    user_agent=DEFAULT_HEADERS["User-Agent"]
                )
                page = context.new_page()
                page.add_init_script(
                    "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
                )
                page.goto(
                    f"{SBS_BASE_URL}EstadisticaBoletinEstadistico.aspx?p=1#",
                    wait_until="domcontentloaded",
                    timeout=20000,
                )
                page.wait_for_timeout(2500)

                cookies_list = context.cookies()
                cookies_dict = {c["name"]: c["value"] for c in cookies_list}
                browser.close()

                if cookies_dict:
                    with open(self.cookies_file, "w", encoding="utf-8") as f:
                        json.dump(cookies_dict, f, indent=2)
                    self.session.cookies.update(cookies_dict)
                    print(f"[OK] Sesión autorizada exitosamente ({len(cookies_dict)} credenciales).")
        except Exception as e:
            print(f"[!] Advertencia al renovar cookies: {e}")

    def registrar_descarga(
        self, info: dict, estado: str, tamaño: int = 0, ruta_local: str = ""
    ):
        """Registra el resultado de la descarga en el CSV de bitácora."""
        try:
            with open(self.log_file, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    info.get("codigo", ""),
                    info.get("año", ""),
                    info.get("mes", ""),
                    info.get("filename", ""),
                    tamaño,
                    estado,
                    info.get("url", ""),
                    ruta_local,
                ])
        except Exception:
            pass

    def obtener_enlaces_reporte(
        self, codigo_reporte: str, years: Optional[List[str]] = None
    ) -> List[Dict]:
        """
        Consulta la página de resultados del reporte en la SBS y extrae
        todos los enlaces a archivos .XLS disponibles.
        """
        codigo = codigo_reporte.strip().upper()
        url = SBS_RESULTADOS_URL.format(code=codigo)
        print(f"\n[+] Consultando catalogo disponible para {codigo}...")
        print(f"    URL: {url}")

        html_text = ""
        for reintento in range(2):
            try:
                res = self.session.get(url, timeout=self.timeout)
                # Si nos devolvió la pantalla de Incapsula, refrescar cookies y reintentar
                if "_Incapsula_Resource" in res.text or res.status_code != 200:
                    if reintento == 0:
                        self._adquirir_cookies_playwright()
                        continue
                html_text = res.text
                break
            except requests.RequestException as e:
                print(f"[-] Error consultando {url}: {e}")
                if reintento == 0:
                    time.sleep(2)
                    continue
                return []

        soup = BeautifulSoup(html_text, "html.parser")
        enlaces_encontrados = []

        for a in soup.find_all("a"):
            href = a.get("href", "")
            if not href or not any(ext in href.lower() for ext in [".xls", ".xlsx"]):
                continue

            href = href.strip()
            if href.startswith("/"):
                href = f"https://www.sbs.gob.pe{href}"

            mes_texto = a.get_text(strip=True)
            filename = href.split("/")[-1]

            # Extraer año de la ruta (ej: /2026/Enero/...)
            m_year = re.search(r"/(\d{4})/", href)
            año = m_year.group(1) if m_year else "Desconocido"

            # Extraer mes de la ruta si el texto no lo indica
            m_month = re.search(r"/\d{4}/([^/]+)/", href)
            mes = m_month.group(1) if m_month else mes_texto

            # Filtrar por año si fue especificado
            if years and año not in years:
                continue

            enlaces_encontrados.append({
                "codigo": codigo,
                "año": año,
                "mes": mes,
                "filename": filename,
                "url": href,
            })

        print(f"[OK] Se encontraron {len(enlaces_encontrados)} archivos para {codigo}")
        return enlaces_encontrados

    def descargar_un_archivo(
        self, item: Dict, skip_existing: bool = True
    ) -> Tuple[str, Dict]:
        """
        Descarga un archivo individual con soporte para omitir existentes
        y escritura atómica vía archivo temporal.
        """
        codigo = item["codigo"]
        año = item["año"]
        filename = item["filename"]
        url = item["url"]

        # Carpeta: descargas_sbs / {Codigo_Nombre} / {Año} / {archivo}
        carpeta_reporte = obtener_nombre_carpeta(codigo)
        destino_dir = self.output_dir / carpeta_reporte / año
        destino_dir.mkdir(parents=True, exist_ok=True)

        destino_file = destino_dir / filename
        temp_file = destino_dir / f"{filename}.part"

        # Verificar si ya existe con contenido válido
        if skip_existing and destino_file.exists():
            size = destino_file.stat().st_size
            if size > 1024:  # Mayor a 1KB
                self.registrar_descarga(item, "OMITIDO_EXISTE", size, str(destino_file))
                return "EXISTE", item

        # Descargar con reintentos
        for intento in range(1, MAX_RETRIES + 1):
            try:
                with self.session.get(url, stream=True, timeout=self.timeout) as resp:
                    if resp.status_code == 200:
                        with open(temp_file, "wb") as f:
                            for chunk in resp.iter_content(chunk_size=32768):
                                if chunk:
                                    f.write(chunk)

                        # Renombrar atómicamente
                        if temp_file.exists():
                            if destino_file.exists():
                                destino_file.unlink()
                            temp_file.rename(destino_file)

                        size = destino_file.stat().st_size
                        self.registrar_descarga(
                            item, "DESCARGADO", size, str(destino_file)
                        )
                        return "DESCARGADO", item

                    elif resp.status_code == 404:
                        self.registrar_descarga(item, "NO_ENCONTRADO_404", 0, "")
                        return "404", item
                    else:
                        time.sleep(RETRY_DELAY * intento)

            except Exception as ex:
                if temp_file.exists():
                    try:
                        temp_file.unlink()
                    except Exception:
                        pass
                if intento == MAX_RETRIES:
                    self.registrar_descarga(item, f"ERROR: {str(ex)[:100]}", 0, "")
                    return "ERROR", item
                time.sleep(RETRY_DELAY * intento)

        return "FALLIDO", item

    def descargar_reporte(
        self,
        codigo_reporte: str,
        years: Optional[List[str]] = None,
        skip_existing: bool = True,
    ) -> Dict[str, int]:
        """Descarga todos los archivos correspondientes a un reporte en paralelo."""
        items = self.obtener_enlaces_reporte(codigo_reporte, years=years)
        if not items:
            print(f"[!] No hay archivos para descargar para {codigo_reporte}")
            return {"total": 0, "descargados": 0, "existentes": 0, "errores": 0}

        nombre = CATALOGO_REPORTES.get(codigo_reporte.upper(), codigo_reporte)
        print(f"\n[*] Descargando '{nombre}' ({len(items)} archivos)...")
        print(
            f"    Guardando en: {self.output_dir / obtener_nombre_carpeta(codigo_reporte)}"
        )

        estadisticas = {
            "total": len(items),
            "descargados": 0,
            "existentes": 0,
            "errores": 0,
        }

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futuros = {
                executor.submit(self.descargar_un_archivo, item, skip_existing): item
                for item in items
            }

            with tqdm(total=len(items), desc=f"{codigo_reporte}", unit="arch") as barra:
                for futuro in as_completed(futuros):
                    estado, item = futuro.result()
                    if estado == "DESCARGADO":
                        estadisticas["descargados"] += 1
                    elif estado == "EXISTE":
                        estadisticas["existentes"] += 1
                    else:
                        estadisticas["errores"] += 1
                    barra.update(1)

        print(f"\n[OK] Resumen {codigo_reporte}:")
        print(f"    - Total identificados : {estadisticas['total']}")
        print(f"    - Nuevos descargados  : {estadisticas['descargados']}")
        print(f"    - Ya existian (omit.) : {estadisticas['existentes']}")
        print(f"    - Errores             : {estadisticas['errores']}")
        return estadisticas
