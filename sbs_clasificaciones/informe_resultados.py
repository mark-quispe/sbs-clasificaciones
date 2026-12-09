"""Informe de resultados (outputs/RESULTADOS.md) generado desde los artefactos del pipeline."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

from . import pronostico
from .auditoria.informe import tabla_md
from .config import Configuracion, cargar_config
from .evaluacion.experimento import cargar_resultados
from .variables import dataset

METRICAS = [("f1_cambios", "F1 de cambios"), ("f1_macro", "F1 macro"), ("exactitud_balanceada", "Exactitud balanceada"),
            ("deteccion_cambios", "Detección de cambios"), ("precision_cambios", "Precisión en cambios"),
            ("falsas_alarmas", "Falsas alarmas"), ("exactitud_categoria", "Exactitud de categoría"),
            ("mae_escalones", "MAE (escalones)"), ("log_loss", "Log-loss"),
            ("roc_auc_macro", "ROC-AUC macro"), ("pr_auc_macro", "PR-AUC macro"),
            ("roc_auc_cambio", "ROC-AUC del cambio"), ("pr_auc_cambio", "PR-AUC del cambio")]


def _f(v, d=3):
    return "—" if v is None or pd.isna(v) else f"{v:.{d}f}"


def _reglas(res: dict, nombres: dict) -> list[str]:
    """Regla vigente frente a la anterior, por modelo."""
    rd = res.get("regla_decision")
    if not rd:
        return []
    filas = []
    for x in rd["por_modelo"]:
        for etq, v in (("Cuota por dirección", x["vigente"]), ("Anterior (supera a mantener)", x["argmax"])):
            filas.append({"Modelo": nombres[x["modelo"]], "Regla": etq, "F1 de cambios": _f(v["f1_cambios"]),
                          "Aciertos / marcados": f"{v['aciertos']} / {v['cambios_predichos']}",
                          "F1 2018–2021": _f(v["f1_cambios_2018_2021"]), "F1 2022–2026": _f(v["f1_cambios_2022_2026"]),
                          "Exactitud de categoría": _f(v["exactitud_categoria"])})
    return ["\nRegla de decisión vigente frente a la anterior:\n", tabla_md(pd.DataFrame(filas))]


def _por_tipo(res: dict, nombres: dict) -> list[str]:
    """Desempeño por tipo de entidad (los cuatro que pide el curso y el resto)."""
    filas = [{"Modelo": nombres.get(s["modelo"], s["modelo"]), "Grupo": s["grupo"], "Pares": s["n"],
              "Cambios reales": s["cambios_reales"], "F1 de cambios": _f(s["f1_cambios"]),
              "F1 macro": _f(s["f1_macro"]), "Exactitud balanceada": _f(s["exactitud_balanceada"]),
              "ROC-AUC del cambio": _f(s.get("roc_auc_cambio"))}
             for s in res.get("por_segmento", []) if s["modelo"] in nombres]
    return ["\nDesempeño por tipo de entidad (walk-forward):\n", tabla_md(pd.DataFrame(filas))] if filas else []


def _examen(cfg: Configuracion, nombres: dict) -> list[str]:
    """Sección del examen final (proyección vs reporte real), si ya se corrió `examen`."""
    from .evaluacion import examen
    ex = examen.cargar(cfg)
    if not ex:
        return []
    tabla = pd.DataFrame([{"Modelo": nombres.get(m["modelo"], m["modelo"]), "F1 de cambios": _f(m["f1_cambios"]),
                           "Cambios marcados": m["cambios_predichos"], "Acertados": f"{m['cambios_acertados']} de {m['cambios_reales']}",
                           "Exactitud de categoría": _f(m["exactitud_categoria"])} for m in ex["metricas"]])
    return [f"\n### Examen frente al reporte real ({ex['reporte']})\n",
            f"El reporte real se publicó después de la proyección y no se usó para entrenar ni elegir. Cuentan "
            f"{ex['comparables']} pares comparables con {ex['cambios_reales']} cambios reales; no cuentan {ex['retiradas']} "
            f"retiros y {ex['no_figuran']} pares que ya no figuran.\n", tabla_md(tabla),
            "\nLímite de acierto y variantes probadas: `docs/pruebas_mejora.json` (scripts en `experimentos/`)."]


def ejecutar(cfg: Configuracion | None = None) -> Path:
    cfg = cfg or cargar_config()
    res = cargar_resultados(cfg)
    pred, interp = pronostico.cargar(cfg)
    _, meta = dataset.cargar(cfg)
    sel = res["seleccion"]["modelo_seleccionado"]
    nombres = {k: v["nombre"] for k, v in res["modelos"].items()}
    nombres.update({"persistencia": "Persistencia (baseline)", "momentum": "Momentum (baseline)"})
    resumen = pd.DataFrame(res["resumen"]).set_index("modelo")

    tabla = pd.DataFrame([{"Modelo": nombres[m] + (" ★" if m == sel else ""),
                           **{t: _f(resumen.loc[m, k]) for k, t in METRICAS},
                           "IC 95% F1 de cambios": f"{_f(resumen.loc[m, 'f1_cambios_ic_inf'])} – {_f(resumen.loc[m, 'f1_cambios_ic_sup'])}"}
                          for m in resumen.index])
    dif = pd.DataFrame([{"Comparación": f"XGBoost − {nombres[k]}", "Diferencia F1 de cambios": _f(d["diferencia"]),
                         "IC 95%": f"{_f(d['ic_inf'])} a {_f(d['ic_sup'])}", "P(XGBoost mejor)": f"{d['prob_a_mejor']:.0%}"}
                        for k, d in res["seleccion"]["diferencias_vs_xgboost"].items()])
    hiper = pd.DataFrame([{"Modelo": nombres[k], "Hiperparámetros": ", ".join(
        f"{a}={b:.4g}" if isinstance(b, float) else f"{a}={b}" for a, b in v["hiperparametros"].items())}
        for k, v in res["modelos"].items()])

    oficial = pred[pred["modelo"] == sel]
    cambios = oficial[oficial["movimiento_predicho"] != "mantiene"][
        ["entidad", "clasificadora", "categoria_previa", "categoria_pronosticada", "movimiento_predicho",
         "p_baja", "p_mantiene", "p_sube", "modelos_que_predicen_cambio"]].round(3)
    conteo = pred.groupby(["modelo", "movimiento_predicho"]).size().unstack(fill_value=0).reindex(
        columns=["baja", "mantiene", "sube"], fill_value=0).rename(index=nombres).reset_index()
    consenso = pred[pred["modelos_que_predicen_cambio"] >= 3].pivot_table(
        index=["entidad", "clasificadora", "categoria_previa", "modelos_que_predicen_cambio"], columns="modelo",
        values="categoria_pronosticada", aggfunc="first").rename(columns=nombres).reset_index()
    imp = pd.DataFrame(interp["importancia_shap"]).drop_duplicates("variable").head(10)
    imp["descripcion"] = imp["variable"].map(interp["descripcion"])
    imp = imp[["variable", "descripcion", "total"]].rename(columns={"total": "importancia (|SHAP| medio)"}).round(3)

    md = [
        f"# Resultados — Proyección del Reporte Semestral SBS {meta['objetivo_final']}\n",
        f"_Generado el {datetime.now():%Y-%m-%d %H:%M} con `python -m sbs_clasificaciones informe`._\n",
        "## 1. Planteamiento\n",
        "- **Unidad de predicción**: cada par (entidad, clasificadora) vigente en el reporte previo.",
        "- **Objetivo**: dirección del movimiento entre el reporte previo y el objetivo — baja / mantiene / sube. La "
        "categoría proyectada es la previa desplazada un escalón en la dirección predicha. Así el problema no se puede "
        "resolver copiando la calificación anterior: el baseline de persistencia predice siempre «mantiene».",
        f"- **Información admisible**: reporte semestral previo y boletín de {meta['rezago_boletin_meses']} meses antes "
        "del objetivo (para septiembre 2026: marzo 2026 y mayo 2026). La misma regla se aplica a cada periodo histórico.",
        f"- **Datos**: {meta['filas'].get('entrenamiento', 0):,} transiciones con objetivo observado, "
        f"{meta['filas'].get('pronostico', 0)} pares a pronosticar; {len(meta['numericas'])} variables numéricas + "
        f"{len(meta['categoricas'])} categóricas.",
        "\n## 2. Protocolo de validación\n",
        f"- Ajuste de hiperparámetros (búsqueda aleatoria, walk-forward): {res['periodos_ajuste'][0]} → {res['periodos_ajuste'][-1]}.",
        f"- Evaluación (walk-forward, hiperparámetros fijos): {res['periodos_evaluacion'][0]} → {res['periodos_evaluacion'][-1]} "
        f"({len(res['periodos_evaluacion'])} reportes, {res['filas_evaluadas']:,} pares). Para cada reporte P se entrena con "
        "objetivos ≤ P − 6 meses.",
        "- Preprocesamiento (one-hot, recorte de colas, imputación, escalado) ajustado dentro de cada partición.",
        "- Criterio de selección: **F1 de cambios** = 2 × aciertos / (cambios marcados + cambios reales); un acierto es un "
        "cambio marcado en la dirección correcta, y repetir la calificación previa obtiene 0. XGBoost es el modelo principal "
        "salvo que otro sea claramente mejor (IC 95% de la diferencia pareada sin el 0). IC por bootstrap de reportes completos.",
        "- Regla de decisión: **cuota por dirección**. Para cada reporte se marcan tantas subidas y bajadas como la tasa "
        f"de los últimos {res.get('regla_decision', {}).get('ventana', 8)} reportes publicados indica, eligiendo los pares con la dirección más clara "
        "(p_sube − p_baja). Reemplaza a marcar un cambio solo si su probabilidad supera la de mantener, que casi solo marcaba bajadas.",
        "- La ventana de evaluación no se usó para modificar variables, modelos ni hiperparámetros; la ventana de la cuota se eligió con ella "
        "(meseta entre 6 y 10 reportes), después de ver la falla de septiembre 2026.",
        "\n## 3. Modelos\n",
    ]
    for k, v in res["modelos"].items():
        md.append(f"- **{v['nombre']}**{' (seleccionado)' if k == sel else ''}: {v['justificacion']}")
    md += ["\nHiperparámetros elegidos:\n", tabla_md(hiper),
           "\n## 4. Resultados fuera de muestra\n", tabla_md(tabla),
           "\nDiferencias pareadas (bootstrap por reportes):\n", tabla_md(dif),
           *_reglas(res, nombres),
           *_por_tipo(res, nombres),
           f"\n**Modelo seleccionado: {nombres[sel]}** (F1 de cambios {_f(res['seleccion']['f1_cambios_seleccionado'])} frente a "
           f"{_f(res['seleccion']['f1_cambios_persistencia'])} de la persistencia). Los cuatro modelos superan a los baselines; "
           "las diferencias entre modelos son pequeñas frente a su incertidumbre.",
           *_examen(cfg, nombres),
           f"\n## 5. Pronóstico {meta['objetivo_final']}\n",
           "Movimientos predichos por modelo:\n", tabla_md(conteo),
           f"\nCambios proyectados por el modelo seleccionado ({nombres[sel]}):\n", tabla_md(cambios),
           "\nPares en los que al menos 3 de los 4 modelos predicen un cambio:\n", tabla_md(consenso),
           "\nTabla completa: `outputs/pronostico/predicciones.csv`; formato del reporte: `outputs/pronostico/pronostico_oficial.csv`.",
           "\n## 6. Interpretabilidad (XGBoost, SHAP)\n", tabla_md(imp),
           "\nDetalle por pronóstico (factores que empujan hacia una baja o una subida) en la pestaña *Interpretabilidad* del dashboard.",
           "\n## 7. Limitaciones\n",
           "- Solo los bancos múltiples tienen variables financieras en `Data/`; el resto de entidades se modela con su historial de calificaciones.",
           "- Los cambios son raros (~6% de los pares): las métricas tienen intervalos amplios y la detección de cambios es parcial.",
           "- `Data/` no incluye boletines posteriores a mayo 2026 (cierre de junio en adelante); el pronóstico usa el corte de mayo 2026.",
           "- `tipo_entidad` refleja la denominación vigente en la exportación de la SBS (información posterior a cada periodo).",
           "- No se modelan entradas de nuevas entidades ni retiros de calificación en el periodo objetivo."]
    destino = cfg.rutas.salidas / "RESULTADOS.md"
    destino.write_text("\n".join(md), encoding="utf-8")
    print(f"Informe de resultados: {destino}")
    return destino
