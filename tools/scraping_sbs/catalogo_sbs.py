"""
Catálogo de reportes estadísticos de la SBS (Superintendencia de Banca, Seguros y AFP).
Contiene los 62 reportes oficiales de la sección Banca Múltiple con sus códigos y nombres limpios.
"""
import re

CATALOGO_REPORTES = {
    "BM-00101": "Boletin Informativo Mensual",
    "B-2311": "Creditos Directos por Sector Economico",
    "B-2314": "Creditos Directos y Depositos por Zona Geografica",
    "B-2321": "Depositos segun Escala de Montos",
    "B-2323": "Contratos de Arrendamiento Financiero por Sector Economico y Tipo de Bien",
    "B-2305": "Numero de Personal",
    "B-2201": "Balance General y Estado de Ganancias y Perdidas",
    "B-2401": "Indicadores Financieros",
    "B-2402": "Requerimiento de Patrimonio Efectivo y Ratio de Capital Global",
    "B-2306": "Activos y Contingentes Ponderados por Riesgo de Credito",
    "B-2315": "Creditos Directos segun Situacion",
    "B-2334": "Creditos Directos segun Tipo de Credito y Situacion",
    "B-2309": "Estructura de Creditos Directos e Indirectos segun Categoria de Riesgo del Deudor",
    "B-230802": "Estructura de Creditos Directos e Indirectos por Tipo de Credito y Categoria de Riesgo",
    "B-2359": "Creditos Directos por Tipo, Modalidad y Moneda",
    "B-2362": "Morosidad por tipo de credito y modalidad",
    "B-220512": "Ratios de Morosidad segun dias de incumplimiento",
    "B-2366": "Creditos por Tipo de Garantia",
    "B-2336": "Creditos a Actividades Empresariales por Sector Economico",
    "B-2369": "Flujo de Creditos Castigados por Tipo de Credito",
    "B-2340": "Ratios de Liquidez",
    "B-2318": "Movimiento de los Depositos",
    "B-220513": "Depositos del Publico por Tipo de Deposito y Plazo",
    "B-230809": "Ratio de Cobertura de Liquidez",
    "B-234021": "Ratio de Financiacion Neta Estable",
    "B-2337": "Requerimiento de Patrimonio Efectivo por Riesgo de Mercado",
    "B-2368": "Posicion Global en Moneda Extranjera",
    "B-2339": "Operaciones Forward en Moneda Extranjera",
    "B-2371": "Operaciones Swaps",
    "B-2379": "Ganancias en Riesgo y Valor Patrimonial en Riesgo",
    "B-2405": "Requerimiento de Patrimonio Efectivo por Riesgo Operacional",
    "B-2341": "Estructura del Activo",
    "B-2343": "Estructura de los Creditos Directos por Modalidad",
    "B-2389": "Estructura de los Creditos Directos por Tipo y Modalidad",
    "B-2322": "Estructura de los Creditos Indirectos",
    "B-2342": "Estructura del Pasivo",
    "B-2344": "Estructura de los Depositos por Tipo",
    "B-2310": "Estructura de los Adeudos y Obligaciones Financieras",
    "B-2370": "Estructura del Patrimonio Efectivo",
    "B-2347": "Estructura de los Ingresos Financieros",
    "B-2390": "Estructura de los Gastos Financieros",
    "B-2348": "Estructura de los Gastos de Administracion",
    "B-2365": "Estructura de Fideicomisos y Comisiones de Confianza",
    "B-2381": "Estructura de Inversiones",
    "B-2332": "Ranking de Creditos, Depositos y Patrimonio",
    "B-2333": "Ranking de Creditos Directos por Tipo",
    "B-2313": "Ranking de Creditos Directos por Modalidad de Operacion",
    "B-2320": "Ranking de Depositos por Tipo",
    "B-2303": "Distribucion de Oficinas por Zona Geografica",
    "B-2364": "Cajeros corresponsales y automaticos",
    "B-2358": "Creditos Directos y Depositos por Oficinas",
    "B-2349": "Estructura de los Creditos Directos por Departamento",
    "B-2350": "Estructura de los Depositos por Departamento",
    "B-2372": "Depositos por Tipo y Persona",
    "B-2373": "Numero de Depositantes por Tipo de Deposito",
    "B-2391": "Numero de Tarjetas de Debito",
    "B-230803": "Numero de Deudores segun Tipo de Credito",
    "B-2363": "Numero de Tarjetas de Credito por Tipo",
    "B-2367": "Nuevos Creditos Hipotecarios para Vivienda",
    "B-2392": "Nuevos Creditos a Principales Sectores Economicos",
    "B-230804": "Operaciones con dinero electronico",
    "B-230805": "Numero de cuentas y monto de dinero electronico",
}


def sanitizar_nombre(texto: str) -> str:
    """Convierte texto en un nombre seguro para directorios en Windows/Linux."""
    # Reemplazar caracteres especiales y acentos
    limpio = re.sub(r'[\\/*?:"<>|]', "", texto)
    limpio = limpio.replace(" ", "_").strip("_")
    return limpio


def obtener_nombre_carpeta(codigo: str) -> str:
    """Devuelve el nombre formateado para la carpeta del reporte (ej: BM-00101_Boletin_Informativo_Mensual)."""
    codigo_upper = codigo.upper()
    nombre = CATALOGO_REPORTES.get(codigo_upper, "Reporte")
    return f"{codigo_upper}_{sanitizar_nombre(nombre)}"


def listar_reportes():
    """Muestra la lista de reportes disponibles en consola."""
    print(f"\n{'='*75}")
    print(f"{'CÓDIGO':<12} | {'NOMBRE DEL REPORTE'}")
    print(f"{'-'*75}")
    for cod, nom in CATALOGO_REPORTES.items():
        print(f"{cod:<12} | {nom}")
    print(f"{'='*75}\n")
