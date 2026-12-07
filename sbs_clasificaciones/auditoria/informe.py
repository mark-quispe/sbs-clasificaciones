"""Orquesta la auditoría y escribe sus resultados en outputs/auditoria/.

Archivos generados:
  AUDITORIA_DATOS.md             informe legible
  auditoria_datos.json           todos los resultados en formato máquina
  *.csv                          tablas de detalle (inventario, hojas, nomenclatura, ...)
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pandas as pd

from .. import consolidacion
from ..config import Configuracion, cargar_config
from ..entidades import SISTEMA_BANCA_MULTIPLE
from . import boletin as aud_boletin
from . import inventario as aud_inventario
from . import relaciones as aud_relaciones
from . import semestral as aud_semestral


# ---------------------------------------------------------------------------
# Utilidades de salida
# ---------------------------------------------------------------------------

def tabla_md(df: pd.DataFrame, max_filas: int | None = None) -> str:
    if df is None or len(df) == 0:
        return "_(sin filas)_\n"
    recorte = df if max_filas is None else df.head(max_filas)
    cols = [str(c).replace("|", "\\|") for c in recorte.columns]
    def celda(v):
        if isinstance(v, float):
            return f"{v:,.2f}".rstrip("0").rstrip(".") if pd.notna(v) else ""
        return str(v).replace("|", "\\|").replace("\n", " ")
    lineas = ["", "| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    lineas += ["| " + " | ".join(celda(v) for v in fila) + " |" for fila in recorte.itertuples(index=False)]
    if max_filas is not None and len(df) > max_filas:
        lineas.append(f"\n_… {len(df) - max_filas} filas más en el CSV correspondiente._")
    return "\n".join(lineas) + "\n"


def _serializable(obj):
    if isinstance(obj, pd.DataFrame):
        return json.loads(obj.astype(object).where(obj.notna(), None).to_json(orient="records",
                                                                              force_ascii=False, default_handler=str))
    if isinstance(obj, dict):
        return {str(k): _serializable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_serializable(v) for v in obj]
    if isinstance(obj, (pd.Period, pd.Timestamp)):
        return str(obj)
    if hasattr(obj, "item"):
        return obj.item()
    return obj


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


# ---------------------------------------------------------------------------
# Informe
# ---------------------------------------------------------------------------

def _seccion_inventario(inv: pd.DataFrame) -> str:
    resumen = inv.groupby(["categoria", "formato_real"]).agg(
        archivos=("archivo", "size"), extension=("extension", lambda s: ", ".join(sorted(s.unique()))),
        extension_coincide=("extension_coincide", "sum"), desde=("periodo", "min"), hasta=("periodo", "max"),
        mb=("bytes", lambda b: round(b.sum() / 1e6, 1))).reset_index()
    aux = inv[inv["categoria"] == "auxiliar"]
    txt = ["## 2. Inventario de archivos\n",
           f"Se encontraron **{len(inv)} archivos** en `Data/`. La extensión declarada no coincide con el "
           f"formato real en **{int((~inv['extension_coincide']).sum())}** de ellos (la detección se hace por "
           "firma de bytes, ver `fuentes/formato.py`).\n",
           tabla_md(resumen),
           "\n**Clasificación de las fuentes**\n",
           "1. **Reportes semestrales** — `Data/reportes_semestrales/<año>/<marzo|septiembre><año>.xls`.",
           "2. **Boletines mensuales** — `Data/BM-00101_Boletin_Informativo_Mensual/<año>/BM-00101-<mm><año>.XLS` "
           "(Boletín Informativo Mensual de la **Banca Múltiple**).",
           f"3. **Archivos auxiliares** — {len(aux)} archivos independientes. "
           + ("No hay otros archivos en `Data/`; el material auxiliar está *dentro* de los boletines "
              "(hojas Carátula, Índice, Nota metodológica / Agregación EEFF)." if aux.empty
              else ", ".join(aux["ruta"])),
           "\nDetalle por archivo: `inventario_archivos.csv`; detalle por hoja: `inventario_hojas_boletin.csv`.\n"]
    return "\n".join(txt)


def _seccion_semestral(s: dict) -> str:
    pp = s["por_periodo"].astype({"periodo": str})
    vida = s["ciclo_de_vida"]
    pocas = vida[vida["reportes"] <= 2]
    tr = s["transiciones_por_periodo"].astype({"periodo": str})
    delta = s["distribucion_delta"]
    cambios = int(delta.loc[delta["delta_niveles"] != 0, "pares"].sum())
    txt = [
        "## 3. Reportes semestrales\n",
        "### 3.1 Formato y estructura\n",
        f"- Los {s['archivos']} archivos `.xls` son **HTML** exportado por la web de la SBS (una tabla "
        "`gridStyle`). Se leen con BeautifulSoup (`fuentes/semestral.py`).",
        f"- Cabeceras distintas entre archivos: **{s['cabeceras_distintas']}** — el formato no cambió entre 2012 y 2026.",
        f"- Columnas: `{' | '.join(s['cabecera'])}`.",
        "- Cada celda de clasificadora contiene la **categoría** y una **flecha** de cambio (↑/↓) respecto del reporte anterior.",
        f"- Registros: {s['filas_entidad']:,} filas entidad-reporte → **{s['calificaciones']:,} calificaciones** "
        "(una por entidad × clasificadora × periodo).",
        "\n### 3.2 Rango temporal\n",
        f"- Periodos: **{s['periodos'][0]} → {s['periodos'][-1]}** ({len(s['periodos'])} reportes semestrales, "
        f"marzo y septiembre). Faltantes en el rango: **{', '.join(s['periodos_faltantes']) or 'ninguno'}**.",
        f"- Las instrucciones mencionan 2015-2026; `Data/` incluye además 2012-2014 en los reportes semestrales.",
        "\n### 3.3 Volumen por periodo\n",
        tabla_md(pp),
        "`pct_celdas_vacias`: proporción de la matriz entidad × 6 clasificadoras sin calificación. Es estructural: "
        "cada entidad es calificada por 1-3 clasificadoras, no por todas.\n",
        "### 3.4 Empresas clasificadoras\n",
        "Calificaciones publicadas por clasificadora y periodo:\n",
        tabla_md(s["por_clasificadora"].astype({"periodo": str})),
        "\nActividad de cada clasificadora:\n",
        tabla_md(s["actividad_clasificadoras"]),
        "\n" + "".join(
            f"- **{f['clasificadora']}** no publica calificaciones después de **{f['hasta']}**.\n"
            for _, f in s["actividad_clasificadoras"].iterrows() if not f["activa_en_ultimo_reporte"]),
        "\nTraspasos de cartera (entidades que en un mismo reporte pierden una clasificadora y ganan otra; "
        "flujos de 3 o más entidades):\n",
        tabla_md(s["migraciones_clasificadora"]),
        "\nUn traspaso corta la historia del par (entidad, clasificadora): la calificación previa *de la misma "
        "clasificadora* no existe, pero sí la de la clasificadora anterior. Los nombres de columna son los vigentes "
        "(p.ej. *Moodys Local PE* figura desde 2012).\n",
        "### 3.5 Tipos de entidad\n",
        tabla_md(s["tipos_entidad"].astype({"ultimo_periodo": str})),
        f"Último reporte ({s['periodos'][-1]}):\n",
        tabla_md(s["tipos_ultimo_periodo"]),
        "### 3.6 Categorías de clasificación\n",
        f"Escala ordinal de {len(s['categorias']) - len(s['categorias_fuera_de_escala'])} niveles "
        f"(A+ mejor … E peor). Categorías fuera de la escala: **{', '.join(s['categorias_fuera_de_escala']) or 'ninguna'}** "
        "(`RET` = calificación retirada).\n",
        tabla_md(s["categorias"]),
        "\nPor clasificadora:\n",
        tabla_md(s["categorias_por_clasificadora"]),
        "### 3.7 Identificadores y duplicados\n",
        "- No existe código SBS, RUC ni otro identificador: la llave natural es **(periodo, entidad, clasificadora)**.",
        f"- Duplicados de esa llave: **{s['duplicados_clave']}**. Entidades repetidas dentro de un mismo reporte: "
        f"**{s['entidades_repetidas_en_reporte']}**.",
        f"- Filas de entidad sin ninguna calificación: **{len(s['entidades_sin_calificacion'])}**.",
        tabla_md(s["entidades_sin_calificacion"]),
        "### 3.8 Nomenclatura de instituciones\n",
        f"- Ninguna entidad cambia de `tipo_entidad` a lo largo de la historia "
        f"(entidades con más de un tipo: **{s['entidades_con_varios_tipos']}**), y los nombres son los vigentes: "
        "por ejemplo *ALFIN BANCO* aparece desde 2012 aunque hasta 2021 se llamaba Banco Azteca, y *COMPARTAMOS BANCO* "
        "figura como `Banco` desde 2012 aunque era financiera hasta 2025 (ver §4.4). **La SBS exporta la historia "
        "con la denominación y el tipo actuales.** Esto unifica los nombres entre años (no hay que conciliar "
        "renombres dentro de esta fuente), pero `tipo_entidad` refleja información posterior a cada periodo (§6).",
        "- Nombres parecidos que corresponden a entidades distintas o absorbidas (revisión manual; no se fusionan):\n",
        tabla_md(s["nombres_similares"]),
        f"- Entidades con 1-2 reportes de historia: **{len(pocas)}** de {len(vida)} "
        f"(p.ej. las cooperativas que debutan en {s['periodos'][-1]}). Detalle: `semestral_ciclo_vida_entidades.csv`.\n",
        "### 3.9 Dinámica de las calificaciones (riesgo de persistencia)\n",
        f"- Pares consecutivos (misma entidad y clasificadora, reporte anterior): **{s['transiciones_pares']:,}**.",
        f"- **Persistencia: {_pct(s['persistencia'])}**. Solo **{cambios}** pares cambian de categoría. Un modelo "
        "que repite la calificación anterior obtiene esa exactitud sin aprender nada; las métricas del proyecto "
        "deben medirse **contra ese baseline** y sobre los cambios.",
        "\nMagnitud del cambio (niveles; positivo = baja de calificación):\n",
        tabla_md(delta),
        "\nCambios por periodo destino:\n",
        tabla_md(tr),
        "\nCoherencia de la flecha publicada con el cambio observado:\n",
        tabla_md(s["coherencia_flechas"]),
        "La flecha del periodo **t** se deriva de comparar t con t-1: usarla para predecir t es **fuga**. "
        "La flecha de t-1 sí es información disponible.\n",
        "Calificaciones retiradas (`RET`):\n",
        tabla_md(s["transiciones_a_retirada"].astype(str)),
        "### 3.10 Discrepancia entre clasificadoras\n",
        f"- Entidad-periodo con 2 o más calificaciones: {_pct(s['entidades_con_varias_clasificadoras'])}. "
        f"De ellas, {_pct(s['discrepancia_entre_clasificadoras'])} tienen al menos una diferencia de nivel.\n",
        tabla_md(s["distribucion_discrepancia"]),
    ]
    return "\n".join(txt)


def _seccion_boletin(b: dict) -> str:
    tit = b["titulos_de_hoja"]
    cambian = tit[tit["numeracion_cambia"] & (tit["libros"] >= 100)]
    nomen = b["nomenclatura_entidades"]
    renombradas = nomen.groupby("entidad").filter(lambda g: len(g) > 1)
    ind_var = b["variables"]["indicadores"]
    txt = [
        "## 4. Boletines mensuales (BM-00101, Banca Múltiple)\n",
        "### 4.1 Formato\n",
        f"- {b['libros']} libros con extensión `.XLS`: formato real por año:\n",
        tabla_md(b["formatos_por_anio"]),
        "Se leen con `openpyxl` (xlsx) o `xlrd` (BIFF) según la firma del archivo.\n",
        "### 4.2 Cobertura temporal\n",
        f"- Meses: **{b['periodos'][0]} → {b['periodos'][1]}**. Meses faltantes en el rango: "
        f"**{', '.join(b['meses_faltantes']) or 'ninguno'}**.",
        f"- Fecha de corte impresa en la hoja de indicadores distinta del mes del nombre de archivo: "
        f"**{len(b['fecha_interna_discordante'])}** libros.",
        tabla_md(b["fecha_interna_discordante"]) if len(b["fecha_interna_discordante"]) else "",
        "### 4.3 Estructura de hojas\n",
        f"- Hojas por libro: mín {b['hojas_por_libro']['min']:.0f}, mediana {b['hojas_por_libro']['50%']:.0f}, "
        f"máx {b['hojas_por_libro']['max']:.0f} (moda {b['hojas_moda']}). Libros con un número de hojas distinto de la moda:\n",
        tabla_md(b["libros_con_hojas_atipicas"]),
        f"- **{len(cambian)} hojas** que aparecen en ≥100 libros **cambian de número** a lo largo del tiempo "
        "(se insertan hojas como *Agregación EEFF* o *Estructura de Inversiones* y el orden varía). "
        "Por eso las hojas se identifican **por título**, nunca por número.\n",
        tabla_md(cambian[["titulo", "libros", "desde", "hasta", "nombres_de_hoja"]], max_filas=15),
        "- Las tablas *por empresa bancaria* tienen bancos en columnas en **bloques horizontales** que repiten la "
        "columna de etiquetas; Balance y Resultados añaden sub-columnas MN / ME / TOTAL y bloques verticales "
        "(Activo / Pasivo). Catálogo completo de títulos: `boletin_titulos_hoja.csv`.\n",
        "### 4.4 Nomenclatura de bancos entre años\n",
        "Grafías originales por entidad canónica (solo entidades con más de una grafía). Incluye notas al pie pegadas "
        "al nombre (`*`, `**`, `1/`), renombres y la coletilla *con sucursales en el exterior*:\n",
        tabla_md(renombradas),
        "Cuando una hoja publica la entidad **con y sin** sucursales en el exterior (BCP, Interbank, Scotiabank y el "
        "total del sistema en Balance/Resultados), se conserva la versión **con sucursales**, que es la entidad legal "
        "completa y la única publicada en Indicadores. Filas descartadas por esa regla:\n",
    ]
    for tabla, filas in b["descartes_version_sin_sucursales"].items():
        txt.append(f"- `{tabla}`: " + ("ninguna" if not filas else
                   "; ".join(f"{f['entidad_original']} ({f['filas']:,} filas, {f['desde']}→{f['hasta']})" for f in filas)))
    txt += [
        f"\n- Entidades sin mapear al catálogo semestral: "
        + ", ".join(f"`{t}`: {len(v)}" for t, v in b["entidades_sin_mapear"].items())
        + f". Duplicados tras el mapeo: " + ", ".join(f"`{t}`: {v}" for t, v in b["duplicados_tras_mapeo"].items()) + ".",
        f"- Bancos por mes: entre {b['bancos_por_mes'][0]} y {b['bancos_por_mes'][1]} (sin contar el total del sistema).\n",
        tabla_md(b["vida_bancos"]),
        "### 4.5 Variables extraídas\n",
        "**Indicadores Financieros** (CAMEL: solvencia, calidad de activos, eficiencia, rentabilidad, liquidez):\n",
        tabla_md(ind_var),
    ]
    for tabla in ("balance", "resultados"):
        v = b["variables"][tabla]
        txt.append(f"- **{tabla.capitalize()}**: {len(v)} variables (cuentas jerárquicas × MN/ME/TOTAL); "
                   f"{int(v['completa'].sum())} presentes en los {b['libros']} libros. Detalle: "
                   f"`boletin_variables_{tabla}.csv`.")
    txt += [
        "\n### 4.6 Calidad de los datos\n",
        f"- Celdas faltantes en la grilla mensual entidad × indicador: máximo "
        f"{b['nulos_indicadores']['pct_faltante'].max():.2f}% (detalle en el JSON).",
        "- **Rezago del Ratio de Capital Global**: el dato publicado en el boletín del mes *m* corresponde a un mes "
        "anterior, indicado en la propia etiqueta (`(al dd/mm/aaaa)`). Se conserva como `periodo_dato`.\n",
        tabla_md(b["rezago_rcg"]),
        "- **Cortes transversales idénticos a un mes previo** (posibles datos copiados en la fuente). "
        "`etiqueta_lo_declara` indica que ambos boletines declaran la misma fecha de dato, es decir, el valor "
        "simplemente no se actualizó ese mes:\n",
        tabla_md(b["datos_repetidos"]),
        "Con `periodo_dato` las variables pueden tomar el dato más reciente realmente disponible y no contar dos "
        "veces el mismo valor al calcular variaciones.\n",
        "\nEstadísticos de los indicadores (todas las entidades y meses):\n",
        tabla_md(b["estadisticos_indicadores"]),
        "Los ceros (p.ej. morosidad de Citibank) son valores reportados, no faltantes.\n",
    ]
    return "\n".join(txt)


def _seccion_relaciones(r: dict) -> str:
    cob = r["cobertura_por_periodo"]
    txt = [
        "## 5. Relación entre fuentes\n",
        "- **Llaves comunes**: nombre canónico de la entidad (el del reporte semestral; los boletines se traducen con "
        "`config/alias_entidades.csv`) y el tiempo (mes). No hay identificador numérico compartido.",
        f"- Bancos del boletín presentes en los reportes semestrales: **{len(r['entidades_en_ambas_fuentes'])}**. "
        f"Solo en el boletín: {', '.join(r['entidades_solo_boletin']) or 'ninguno'}.",
        f"- Entidades de tipo *Banco* del reporte semestral **sin** boletín BM-00101: "
        f"{', '.join(r['bancos_semestral_sin_boletin'])} (banca estatal / de desarrollo y entidades que no "
        "pertenecieron a la banca múltiple en el periodo).",
        "- El boletín BM-00101 **solo cubre bancos múltiples**: seguros, cajas municipales y rurales, financieras, "
        "empresas de créditos, cooperativas, fondos y afianzadoras **no tienen variables financieras en `Data/`**.\n",
        "Cobertura de las calificaciones con variables del boletín de corte (P − rezago):\n",
        tabla_md(cob),
        "### 5.1 Ventana de información para el pronóstico\n",
        f"- Objetivo: **Reporte Semestral {r['objetivo']}**.",
        f"- Último reporte semestral admisible: **{r['semestral_previo']}** (último en `Data/`: {r['ultimo_semestral_en_data']}).",
        f"- Último boletín admisible: **{r['boletin_de_corte']}** (último en `Data/`: {r['ultimo_boletin_en_data']}); "
        f"no hay boletines posteriores, por lo que el corte queda {r['meses_entre_ultimo_boletin_y_objetivo']} "
        "meses antes del objetivo. La misma distancia se aplica a cada periodo histórico simulado para que el "
        "backtesting reproduzca las condiciones reales del pronóstico.",
        f"- Ventana cubierta por los datos: **{'sí' if r['ventana_cubierta'] else 'NO'}**.",
        f"- Pares (entidad, clasificadora) a pronosticar (los del reporte {r['semestral_previo']}): "
        f"**{r['pares_a_pronosticar']}**, de los cuales **{r['pares_a_pronosticar_con_boletin']}** tienen variables del boletín.\n",
        tabla_md(r["pares_a_pronosticar_por_tipo"]),
    ]
    return "\n".join(txt)


def _seccion_riesgos_y_variables(s: dict, b: dict, r: dict) -> str:
    completas = b["variables"]["indicadores"]
    completas = completas[completas["completa"]]["variable"].tolist()
    txt = [
        "## 6. Riesgos de fuga temporal identificados\n",
        "| Riesgo | Evidencia | Tratamiento previsto |",
        "|---|---|---|",
        "| Flecha de cambio del periodo objetivo | La flecha coincide 100% con el signo del cambio vs. el reporte anterior (§3.9) | Solo se usa la flecha de reportes **anteriores** |",
        "| `tipo_entidad` y nombre vigentes | La SBS reetiqueta toda la historia con el tipo actual (§3.8) | Documentado; evaluar su efecto con y sin la variable |",
        "| Rezago y datos copiados del RCG | Etiquetas `(al dd/mm/aaaa)` y cortes idénticos (§4.6) | Se indexa por mes de **publicación** y se guarda `periodo_dato` |",
        f"| Boletines posteriores al corte | Hay boletines hasta {r['ultimo_boletin_en_data']} | Corte P − {r['meses_entre_ultimo_boletin_y_objetivo']} meses para todo periodo P (`periodos.ventana_informacion`) |",
        "| Estadísticas con todo el dataset | — | Imputadores, escaladores y encoders se ajustan dentro de cada partición temporal de entrenamiento |",
        "| Entidades que salen del sistema | Ciclo de vida con salidas (§3.3) | Solo se pronostica a partir de pares activos en el reporte previo |",
        "| Traspasos de cartera entre clasificadoras | Flujos de §3.4 | La historia se toma por entidad (cualquier clasificadora) además de por par |",
        "",
        "## 7. Variables candidatas para el modelado\n",
        "**Del historial semestral** (disponibles para todas las entidades): nivel de la calificación previa, cambios en "
        "los últimos 1-2 semestres (momentum), flecha previa, número de semestres desde el último cambio, antigüedad de "
        "la entidad en el reporte, número de clasificadoras que la califican, discrepancia entre clasificadoras "
        "(máx − mín, diferencia con la mediana), identidad de la clasificadora y tipo de entidad.\n",
        f"**Del boletín** (solo bancos; {len(completas)} indicadores con cobertura completa): "
        + ", ".join(f"`{v}`" for v in completas)
        + ". Además, tamaño y estructura desde Balance/Resultados (activo total, créditos, depósitos, patrimonio, "
        "utilidad), sus variaciones a 6 y 12 meses y su diferencia contra el total del sistema "
        f"(`{SISTEMA_BANCA_MULTIPLE}`).\n",
        "## 8. Implicaciones para el modelado (preliminares)\n",
        f"- **Objetivo**: la categoría de cada par (entidad, clasificadora) en el reporte P. Con persistencia de "
        f"{_pct(s['persistencia'])}, la evaluación debe reportar el baseline *repetir anterior* y métricas sobre los "
        "cambios: exactitud en pares que cambian, recall/precisión de subidas y bajadas, F1 macro sobre la dirección del "
        "movimiento y error ordinal medio. Una alternativa es modelar directamente la **dirección del movimiento** "
        "(baja / mantiene / sube) y reconstruir la categoría.",
        f"- **Tamaño**: ~{s['transiciones_pares']:,} transiciones históricas con muy pocos cambios "
        "(clases muy desbalanceadas): se necesitan modelos regularizados y ponderación de clases.",
        "- **Escala ordinal**: los errores no valen lo mismo (A → A- no es como A → C); conviene comparar al menos un "
        "modelo que respete el orden.",
        "- **Cobertura heterogénea**: solo los bancos tienen variables financieras; los modelos deben tolerar faltantes "
        "estructurales o separarse por segmento.",
        "- **Validación**: *walk-forward* por periodo semestral (entrenar con periodos < P y evaluar en P), con el mismo "
        "corte de información que el pronóstico real.",
    ]
    return "\n".join(txt)


def _resumen_ejecutivo(inv: pd.DataFrame, s: dict, b: dict, r: dict) -> str:
    n_sem = int((inv["categoria"] == "reporte_semestral").sum())
    n_bol = int((inv["categoria"] == "boletin_mensual").sum())
    rez = b["rezago_rcg"].set_index("meses_rezago")["boletines"]
    rezago_tipico = (f"{rez.idxmax()} mes(es) de rezago en {rez.max()} de {rez.sum()} boletines "
                     f"(máximo {rez.index.max()})")
    hechos = [f"**{f['clasificadora']}** deja de calificar tras {f['hasta']}"
              for _, f in s["actividad_clasificadoras"].iterrows() if not f["activa_en_ultimo_reporte"]]
    mig = s["migraciones_clasificadora"]
    if len(mig):
        m = mig.sort_values("entidades").iloc[-1]
        hechos.append(f"mayor traspaso de cartera: {m['entidades']} entidades de {m['de']} a {m['a']} en {m['periodo']}")
    linea_clasificadoras = ("- Clasificadoras: " + "; ".join(hechos) + ".") if hechos else "- Clasificadoras: sin cambios de cartera."
    return "\n".join([
        "## 1. Resumen\n",
        f"- `Data/` contiene **{n_sem} reportes semestrales** ({s['periodos'][0]} → {s['periodos'][-1]}) y "
        f"**{n_bol} boletines mensuales** de la banca múltiple ({b['periodos'][0]} → {b['periodos'][1]}); no hay otros archivos.",
        "- Ninguna extensión es confiable: los reportes semestrales son HTML y los boletines son xlsx o BIFF.",
        linea_clasificadoras,
        f"- Reportes semestrales: {s['calificaciones']:,} calificaciones de {s['entidades_unicas']} entidades por "
        f"6 clasificadoras, escala de 13 niveles más `RET`; formato idéntico en todos los años y sin duplicados.",
        f"- **Persistencia del {_pct(s['persistencia'])}** entre reportes consecutivos: el riesgo de un modelo que "
        "solo repite la calificación anterior es real y se medirá explícitamente.",
        f"- Boletines: la numeración de hojas cambia entre años; los bancos tienen hasta "
        f"{int(b['nomenclatura_entidades'].groupby('entidad').size().max())} grafías distintas; el Ratio de Capital "
        f"Global llega con {rezago_tipico}; {len(b['datos_repetidos'])} boletines repiten un corte previo "
        f"({int(b['datos_repetidos']['etiqueta_lo_declara'].sum())} declarados en la etiqueta).",
        f"- Solo los **bancos** tienen variables financieras: {r['pares_a_pronosticar_con_boletin']} de "
        f"{r['pares_a_pronosticar']} pares a pronosticar para {r['objetivo']}.",
        f"- Corte de información para {r['objetivo']}: reporte {r['semestral_previo']} + boletín {r['boletin_de_corte']}.",
        "",
    ])


def ejecutar(cfg: Configuracion | None = None, reconsolidar: bool = False) -> Path:
    cfg = cfg or cargar_config()
    if reconsolidar or not (cfg.rutas.intermedios / consolidacion.RESUMEN_ETL).exists():
        consolidacion.ejecutar(cfg)
    salida = cfg.rutas.auditoria
    salida.mkdir(parents=True, exist_ok=True)

    print("Cargando tablas consolidadas...")
    resumen = consolidacion.cargar_resumen(cfg)
    calificaciones = consolidacion.cargar("calificaciones", cfg)
    catalogo = consolidacion.cargar("boletin_catalogo_hojas", cfg)
    tablas = {t: consolidacion.cargar(f"boletin_{t}", cfg) for t in cfg.hojas_boletin}

    print("Auditando...")
    inv = aud_inventario.inventario_archivos(cfg, calificaciones, catalogo)
    s = aud_semestral.perfil(calificaciones, resumen["cabeceras_semestrales"], cfg)
    b = aud_boletin.perfil(catalogo, tablas, resumen, inv, cfg)
    r = aud_relaciones.perfil(calificaciones, tablas["indicadores"], cfg)
    esquemas = pd.concat(
        [aud_inventario.esquema(df).assign(tabla=n) for n, df in
         {"calificaciones": calificaciones, "boletin_catalogo_hojas": catalogo,
          **{f"boletin_{t}": d for t, d in tablas.items()}}.items()],
        ignore_index=True)[["tabla", "columna", "tipo", "nulos", "pct_nulos", "valores_distintos"]]

    # Tablas de detalle
    inv.to_csv(salida / "inventario_archivos.csv", index=False, encoding="utf-8-sig")
    catalogo.to_csv(salida / "inventario_hojas_boletin.csv", index=False, encoding="utf-8-sig")
    esquemas.to_csv(salida / "esquema_tablas_consolidadas.csv", index=False, encoding="utf-8-sig")
    s["ciclo_de_vida"].to_csv(salida / "semestral_ciclo_vida_entidades.csv", index=False, encoding="utf-8-sig")
    b["titulos_de_hoja"].to_csv(salida / "boletin_titulos_hoja.csv", index=False, encoding="utf-8-sig")
    b["nomenclatura_entidades"].to_csv(salida / "boletin_nomenclatura_entidades.csv", index=False, encoding="utf-8-sig")
    for t, v in b["variables"].items():
        v.to_csv(salida / f"boletin_variables_{t}.csv", index=False, encoding="utf-8-sig")
    r["cobertura_por_periodo"].to_csv(salida / "relaciones_cobertura_por_periodo.csv", index=False, encoding="utf-8-sig")

    with open(salida / "auditoria_datos.json", "w", encoding="utf-8") as fh:
        json.dump(_serializable({"inventario": inv, "esquemas": esquemas, "semestral": s,
                                 "boletin": b, "relaciones": r}), fh, ensure_ascii=False, indent=1)

    md = "\n".join([
        "# Auditoría de datos — `Data/`\n",
        f"_Generado el {datetime.now():%Y-%m-%d %H:%M} con `python -m sbs_clasificaciones auditoria`. "
        "Los archivos originales no se modifican._\n",
        _resumen_ejecutivo(inv, s, b, r),
        _seccion_inventario(inv),
        _seccion_semestral(s),
        _seccion_boletin(b),
        _seccion_relaciones(r),
        _seccion_riesgos_y_variables(s, b, r),
        "\n## Anexo — Esquema de las tablas consolidadas\n",
        tabla_md(esquemas),
    ])
    (salida / "AUDITORIA_DATOS.md").write_text(md, encoding="utf-8")
    print(f"Auditoría escrita en {salida}")
    return salida / "AUDITORIA_DATOS.md"
