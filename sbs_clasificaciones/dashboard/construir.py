"""Genera outputs/dashboard/index.html: un único archivo autocontenido (sin internet)."""

from __future__ import annotations

import json
import math
import unicodedata
from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup
from plotly.offline import get_plotlyjs

from ..config import Configuracion, cargar_config
from . import datos as datos_dashboard

AQUI = Path(__file__).resolve().parent
# Orden de carga: núcleo y luego una pestaña por archivo (el orden define el de las pestañas).
SCRIPTS = ["nucleo.js", "interaccion.js", "importacion.js", "p1_pronostico.js", "p2_semestral.js", "p3_boletines.js",
           "p4_modelos.js", "p5_interpretabilidad.js", "mejoras.js"]


def _sanear(obj):
    """NaN/inf -> null para que el JSON sea válido en el navegador."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {str(k): _sanear(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanear(v) for v in obj]
    if hasattr(obj, "item"):
        return _sanear(obj.item())
    return obj


def _incrustable(texto: str) -> str:
    """Evita que una secuencia "</script" cierre la etiqueta que contiene el texto."""
    return texto.replace("</script", "<\\/script").replace("</SCRIPT", "<\\/SCRIPT")


def _fuentes() -> str:
    """@font-face con las fuentes incrustadas en base64 (el HTML funciona sin internet)."""
    import base64
    caras = [("Familjen Grotesk", "400 700", "FamiljenGrotesk-400_700.woff2"),
             ("IBM Plex Mono", "400", "IBMPlexMono-400.woff2"), ("IBM Plex Mono", "500", "IBMPlexMono-500.woff2")]
    reglas = []
    for familia, peso, archivo in caras:
        datos = base64.b64encode((AQUI / "fuentes" / archivo).read_bytes()).decode()
        reglas.append(f'@font-face{{font-family:"{familia}";font-style:normal;font-weight:{peso};font-display:swap;'
                      f'src:url(data:font/woff2;base64,{datos}) format("woff2")}}')
    return "\n".join(reglas) + "\n"


def _clave(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().casefold()


def _vista_estatica(datos: dict) -> dict:
    """Tabla de la proyección renderizada en el propio HTML (sin JavaScript).

    Visores que abren el archivo sin ejecutar scripts (vista previa de WhatsApp en iPhone, correo, Drive)
    muestran al menos las calificaciones proyectadas; al ejecutarse la aplicación esta vista se oculta.
    """
    g = datos["general"]
    clasificadoras = datos["semestral"]["clasificadoras"]
    filas = [f for f in datos["pronostico"] if f["modelo"] == g["modelo_seleccionado"]]
    entidades: dict[str, dict] = {}
    for f in filas:
        e = entidades.setdefault(f["entidad"], {"nombre": f["entidad"], "tipo": f["tipo_entidad"], "celdas": {}})
        e["celdas"][f["clasificadora"]] = {"cat": f["categoria_pronosticada"], "prev": f["categoria_previa"],
                                           "mov": f["movimiento_predicho"], "p_cambio": 1 - f["p_mantiene"]}
    orden = sorted(entidades.values(), key=lambda e: _clave(e["nombre"]))
    grupos = [("Bancos", [e for e in orden if e["tipo"] == "Banco"]),
              ("Otras entidades del sistema financiero y de seguros", [e for e in orden if e["tipo"] != "Banco"])]
    return {"clasificadoras": clasificadoras, "grupos": [g_ for g_ in grupos if g_[1]],
            "pares": len(filas), "sube": sum(f["movimiento_predicho"] == "sube" for f in filas),
            "baja": sum(f["movimiento_predicho"] == "baja" for f in filas)}


def _importados(cfg: Configuracion) -> list[dict]:
    """El reporte real del periodo proyectado (examen.reporte_real), incrustado como un periodo importado.

    Se incrusta con el mismo formato que produce el botón «Importar» del dashboard, así la pestaña 1 abre la
    comparación proyección vs real. No entra a los datos de modelado: solo se muestra.
    """
    if cfg.reporte_real is None or not cfg.reporte_real.exists():
        return []
    from ..fuentes.semestral import FLECHAS, leer_reporte
    real, cabecera = leer_reporte(cfg.reporte_real)
    flecha = {v: k for k, v in FLECHAS.items()}
    con_cat = real.dropna(subset=["clasificadora"])
    filas = [[r.tipo_entidad, r.entidad, r.clasificadora, r.categoria, flecha.get(r.cambio, "")]
             for r in con_cat.itertuples()]
    return [{"periodo": str(real["periodo"].iloc[0]), "archivo": cfg.reporte_real.name,
             "importado": datetime.fromtimestamp(cfg.reporte_real.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
             "columnas": cabecera, "entidades": int(real["entidad"].nunique()), "filas": filas}]


def ejecutar(cfg: Configuracion | None = None) -> Path:
    cfg = cfg or cargar_config()
    salida = cfg.rutas.salidas / "dashboard"
    salida.mkdir(parents=True, exist_ok=True)

    datos = _sanear(datos_dashboard.construir(cfg))
    datos_json = json.dumps(datos, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")
    # Si la aplicación falla al iniciar, vuelve a mostrarse la vista estática de la proyección.
    app = "\n".join((AQUI / s).read_text(encoding="utf-8") for s in SCRIPTS) + \
        '\ntry { iniciar(); } catch (e) { document.documentElement.classList.remove("js"); throw e; }\n'
    estilos = _fuentes() + (AQUI / "estilos.css").read_text(encoding="utf-8")

    entorno = Environment(loader=FileSystemLoader(AQUI), autoescape=select_autoescape(["html"]))
    html = entorno.get_template("plantilla.html").render(
        general=datos["general"],
        estatica=_vista_estatica(datos),
        estilos=Markup(estilos),
        plotly=Markup(_incrustable(get_plotlyjs())),
        datos=Markup(datos_json),
        importados=Markup(json.dumps(_importados(cfg), ensure_ascii=False, separators=(",", ":")).replace("</", "<\/")),
        app=Markup(_incrustable(app)),
    )
    destino = salida / "index.html"
    destino.write_text(html, encoding="utf-8")
    print(f"Dashboard: {destino} ({destino.stat().st_size / 1e6:.1f} MB)")
    return destino
