"""Examen final: la proyección del periodo objetivo frente al reporte real ya publicado.

El reporte real (``examen.reporte_real`` en config/proyecto.yaml) vive fuera de Data/ y se publicó
después del pronóstico: aquí solo se usa para calificar, nunca para entrenar ni para elegir modelos.

Cada par proyectado queda en uno de tres estados:
  comparable   el par tiene calificación en el reporte real → entra en las métricas
  retirada     la clasificadora publicó RET → no cuenta (un retiro no implica un cambio de calidad:
               puede deberse, p. ej., al fin del contrato entre la entidad y la clasificadora)
  no_figura    el par ya no aparece en el reporte real → no cuenta, por la misma razón

Salida: outputs/examen/resultados.json
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .. import pronostico
from ..config import Configuracion, cargar_config
from ..fuentes.semestral import leer_reporte
from ..texto import normalizar_entidad
from ..variables.historial import BAJA, CLASES, MANTIENE, SUBE
from . import metricas

CODIGO = {v: k for k, v in CLASES.items()}


def directorio(cfg: Configuracion):
    d = cfg.rutas.salidas / "examen"
    d.mkdir(parents=True, exist_ok=True)
    return d


def comparar(cfg: Configuracion | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(pares proyectados con su resultado real, pares del reporte real que no se proyectaron)."""
    cfg = cfg or cargar_config()
    real, _ = leer_reporte(cfg.reporte_real)
    real = real.dropna(subset=["clasificadora"]).assign(clave=lambda d: d["entidad"].map(normalizar_entidad))
    real = real.drop_duplicates(["clave", "clasificadora"]).set_index(["clave", "clasificadora"])
    pred, _ = pronostico.cargar(cfg)
    pred = pred.assign(clave=pred["entidad"].map(normalizar_entidad))
    idx = pd.MultiIndex.from_frame(pred[["clave", "clasificadora"]])
    pred["categoria_real"] = real["categoria"].reindex(idx).to_numpy()
    pred["nivel_real"] = pred["categoria_real"].map(cfg.nivel_categoria)
    pred["estado"] = np.where(pred["categoria_real"].isna(), "no_figura",
                              np.where(pred["nivel_real"].isna(), "retirada", "comparable"))
    salto = pred["nivel_real"] - pred["nivel_previo"]
    pred["movimiento_real"] = np.select([salto < 0, salto > 0, salto == 0], ["sube", "baja", "mantiene"], default=None)
    proyectados = set(zip(pred["clave"], pred["clasificadora"]))
    nuevos = real.reset_index()
    nuevos = nuevos[[(c, k) not in proyectados for c, k in zip(nuevos["clave"], nuevos["clasificadora"])]]
    return pred, nuevos[["tipo_entidad", "entidad", "clasificadora", "categoria"]]


def ejecutar(cfg: Configuracion | None = None) -> dict:
    cfg = cfg or cargar_config()
    if cfg.reporte_real is None or not cfg.reporte_real.exists():
        print("Examen: no hay reporte real configurado (examen.reporte_real); se omite.")
        return {}
    pred, nuevos = comparar(cfg)
    comp = pred[pred["estado"] == "comparable"]
    filas = []
    modelos = list(dict.fromkeys(pred["modelo"]))
    for modelo in modelos + ["persistencia"]:
        g = comp[comp["modelo"] == (modelos[0] if modelo == "persistencia" else modelo)]
        y = g["movimiento_real"].map(CODIGO).to_numpy()
        p = np.full(len(g), MANTIENE) if modelo == "persistencia" else g["movimiento_predicho"].map(CODIGO).to_numpy()
        m = metricas.calcular(y, p, None, g["nivel_previo"].to_numpy(), g["nivel_real"].to_numpy())
        m["cambios_acertados"] = int(((p != MANTIENE) & (p == y)).sum())
        filas.append({"modelo": modelo, **{k: (None if isinstance(v, float) and np.isnan(v) else v) for k, v in m.items()}})
    base = pred[pred["modelo"] == modelos[0]]
    cambios = comp[comp["movimiento_real"] != "mantiene"]
    detalle = []
    for (ent, cla), g in cambios.groupby(["entidad", "clasificadora"], sort=False):
        f = g.iloc[0]
        detalle.append({"entidad": ent, "clasificadora": cla, "tipo_entidad": f["tipo_entidad"],
                        "categoria_previa": f["categoria_previa"], "categoria_real": f["categoria_real"],
                        "movimiento_real": f["movimiento_real"],
                        "prediccion": dict(zip(g["modelo"], g["categoria_pronosticada"])),
                        "p_cambio": {k: float(1 - v) for k, v in zip(g["modelo"], g["p_mantiene"])}})
    res = {
        "reporte": cfg.reporte_real.name,
        "pares_proyectados": int(len(base)),
        "comparables": int((base["estado"] == "comparable").sum()),
        "retiradas": int((base["estado"] == "retirada").sum()),
        "no_figuran": int((base["estado"] == "no_figura").sum()),
        "pares_nuevos": int(len(nuevos)),
        "cambios_reales": int((base[base["estado"] == "comparable"]["movimiento_real"] != "mantiene").sum()),
        "metricas": filas,
        "detalle_cambios": detalle,
        "retiradas_o_salidas": base[base["estado"] != "comparable"][["entidad", "clasificadora", "categoria_previa", "estado"]]
                                  .astype(object).to_dict(orient="records"),
        "nuevos": nuevos.astype(object).where(nuevos.notna(), None).to_dict(orient="records"),
    }
    with open(directorio(cfg) / "resultados.json", "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2, default=float)
    print(f"Examen {res['reporte']}: {res['comparables']} pares comparables, {res['cambios_reales']} cambios reales, "
          f"{res['retiradas']} retiradas y {res['no_figuran']} que ya no figuran (no cuentan)")
    for f in filas:
        print(f"  {f['modelo']:24s} F1 de cambios {f['f1_cambios']:.3f}  marca {f['cambios_predichos']:2d}, "
              f"acierta {f['cambios_acertados']}  exactitud de categoría {f['exactitud_categoria']:.3f}")
    return res


def cargar(cfg: Configuracion | None = None) -> dict | None:
    cfg = cfg or cargar_config()
    ruta = directorio(cfg) / "resultados.json"
    if not ruta.exists():
        return None
    with open(ruta, encoding="utf-8") as fh:
        return json.load(fh)
