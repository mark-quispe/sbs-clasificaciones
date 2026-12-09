"""Variables derivadas del historial de reportes semestrales.

Para un periodo objetivo P, el último reporte admisible es B = P - 6 meses.
Todas las variables se calculan con reportes <= B; el reporte P solo aporta
el objetivo (dirección del movimiento entre B y P).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Movimiento de la calificación entre B y P (orden creciente de calidad).
BAJA, MANTIENE, SUBE = 0, 1, 2
CLASES = {BAJA: "baja", MANTIENE: "mantiene", SUBE: "sube"}

SEGMENTOS = {
    "Banco": "Banco",
    "Seguros": "Seguros",
    "Caja Municipal de Ahorro y Crédito": "CMAC",
    "Caja Rural de Ahorro y Crédito": "CRAC",
    "Financiera": "Financiera",
}
SEGMENTO_OTROS = "Otros"   # empresas de créditos, fondos, afianzadoras, cooperativas

PAR = ["entidad", "clasificadora"]


def segmento(tipo_entidad: pd.Series) -> pd.Series:
    return tipo_entidad.map(SEGMENTOS).fillna(SEGMENTO_OTROS)


def periodos_semestrales(inicio: pd.Period, fin: pd.Period) -> list[pd.Period]:
    return [p for p in pd.period_range(inicio, fin, freq="M") if p.month in (3, 9)]


def _panel_niveles(cal: pd.DataFrame, periodos: list[pd.Period]) -> pd.DataFrame:
    """Matriz (entidad, clasificadora) x periodo con el nivel ordinal (NaN = sin
    calificación o retirada)."""
    niveles = cal.pivot_table(index=PAR, columns="periodo", values="nivel", aggfunc="first")
    return niveles.reindex(columns=periodos).astype(float)


def _transiciones(niveles: pd.DataFrame) -> pd.DataFrame:
    """Delta de nivel de cada par entre cada reporte y el anterior (formato largo)."""
    cols = list(niveles.columns)
    partes = []
    for previo, actual in zip(cols, cols[1:]):
        d = (niveles[actual] - niveles[previo]).dropna()
        partes.append(pd.DataFrame({"periodo": actual, "delta": d}).reset_index())
    return pd.concat(partes, ignore_index=True)


def _semestres_sin_cambio(niveles: pd.DataFrame, cols: list[pd.Period]) -> pd.Series:
    """Reportes consecutivos (hacia atrás desde el último) con el mismo nivel."""
    actual = niveles[cols[-1]]
    cuenta = pd.Series(0, index=niveles.index, dtype=float)
    vigente = actual.notna()
    for c in reversed(cols[:-1]):
        igual = vigente & (niveles[c] == actual)
        cuenta += igual
        vigente = igual
    return cuenta.where(actual.notna())


def construir(cal: pd.DataFrame, objetivos: list[pd.Period]) -> pd.DataFrame:
    """Una fila por (P, entidad, clasificadora) con calificación vigente en B = P - 6."""
    cal = cal.dropna(subset=["clasificadora"])
    periodos = periodos_semestrales(cal["periodo"].min(), max(objetivos))
    niveles = _panel_niveles(cal, periodos)
    trans = _transiciones(niveles)
    trans["segmento"] = trans["entidad"].map(
        cal.drop_duplicates("entidad").set_index("entidad")["tipo_entidad"]).pipe(segmento)
    calificada = cal.pivot_table(index=PAR, columns="periodo", values="categoria",
                                 aggfunc="size").reindex(columns=periodos).notna()
    retirada = cal.assign(ret=cal["nivel"].isna()).pivot_table(
        index=PAR, columns="periodo", values="ret", aggfunc="any").reindex(columns=periodos)
    tipo = cal.drop_duplicates("entidad").set_index("entidad")["tipo_entidad"]

    filas = []
    for p in objetivos:
        b = p - 6
        if b not in niveles.columns:
            continue
        hasta_b = [c for c in periodos if c <= b]
        lv = {k: niveles[b - 6 * k] if (b - 6 * k) in niveles.columns else pd.Series(np.nan, index=niveles.index)
              for k in range(4)}
        base = lv[0].dropna()
        if base.empty:
            continue
        idx = base.index
        f = pd.DataFrame(index=idx)
        f["nivel_previo"] = base
        f["delta_1"] = (lv[0] - lv[1]).reindex(idx)
        f["delta_2"] = (lv[1] - lv[2]).reindex(idx)
        f["delta_3_semestres"] = (lv[0] - lv[3]).reindex(idx)
        cambios = sum(((lv[k] != lv[k + 1]) & lv[k].notna() & lv[k + 1].notna()).astype(float)
                      for k in range(3))
        f["cambios_ultimos_3"] = cambios.reindex(idx)
        f["semestres_sin_cambio"] = _semestres_sin_cambio(niveles[hasta_b], hasta_b).reindex(idx)
        f["antiguedad_par"] = niveles[hasta_b].notna().sum(axis=1).reindex(idx)
        # Volatilidad y tendencia del nivel en los últimos 6 semestres (3 años) hasta B.
        ult6 = niveles[[c for c in hasta_b if c >= b - 30]].reindex(idx).to_numpy(dtype=float)
        n_obs = np.isfinite(ult6).sum(axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            f["volatilidad_nivel_6"] = np.where(n_obs >= 2, np.nanstd(ult6, axis=1), np.nan)
            t_idx = np.broadcast_to(np.arange(ult6.shape[1], dtype=float), ult6.shape)
            t_c = np.where(np.isfinite(ult6), t_idx - np.nanmean(np.where(np.isfinite(ult6), t_idx, np.nan), axis=1, keepdims=True), np.nan)
            y_c = ult6 - np.nanmean(ult6, axis=1, keepdims=True)
            pend = np.nansum(t_c * y_c, axis=1) / np.nansum(t_c ** 2, axis=1)
        f["tendencia_nivel_6"] = np.where(n_obs >= 3, pend, np.nan)   # escalones por semestre (+ = empeora)

        # Contexto de la entidad en B (otras clasificadoras).
        en_b = base.rename("nivel").reset_index()
        g = en_b.groupby("entidad")["nivel"]
        suma, n = g.transform("sum"), g.transform("count")
        en_b["n_clasificadoras"] = n
        en_b["nivel_otras"] = ((suma - en_b["nivel"]) / (n - 1)).where(n > 1)
        en_b["rango_entidad"] = g.transform("max") - g.transform("min")
        d1 = f["delta_1"].rename("d1").reset_index()
        gd = d1.groupby("entidad")["d1"]
        suma_d, n_d = gd.transform("sum"), gd.transform("count")
        d1["delta_otras_1"] = ((suma_d - d1["d1"].fillna(0)) / (n_d - d1["d1"].notna())).where(
            (n_d - d1["d1"].notna()) > 0)
        en_b = en_b.merge(d1[PAR + ["delta_otras_1"]], on=PAR)
        f = f.join(en_b.set_index(PAR)[["n_clasificadoras", "nivel_otras", "rango_entidad", "delta_otras_1"]])
        f["dif_vs_otras"] = f["nivel_previo"] - f["nivel_otras"]

        # Comportamiento histórico de cada clasificadora y ciclo del sistema (hasta B).
        t_hist = trans[trans["periodo"] <= b]
        tasa = t_hist.groupby("clasificadora")["delta"].apply(lambda d: (d != 0).mean())
        t_b = trans[trans["periodo"] == b]
        f = f.reset_index()
        f["tasa_cambio_clasificadora"] = f["clasificadora"].map(tasa)
        f["pct_bajas_sistema"] = float((t_b["delta"] > 0).mean()) if len(t_b) else np.nan
        f["pct_subidas_sistema"] = float((t_b["delta"] < 0).mean()) if len(t_b) else np.nan
        f["tipo_entidad"] = f["entidad"].map(tipo)
        f["segmento"] = segmento(f["tipo_entidad"])
        seg_b = t_b.groupby("segmento")["delta"]
        f["pct_bajas_segmento"] = f["segmento"].map(seg_b.apply(lambda d: (d > 0).mean()))
        f["pct_subidas_segmento"] = f["segmento"].map(seg_b.apply(lambda d: (d < 0).mean()))

        # Objetivo: nivel en P y dirección del movimiento.
        objetivo = niveles[p].reindex(pd.MultiIndex.from_frame(f[PAR])) if p in niveles.columns \
            else pd.Series(np.nan, index=pd.MultiIndex.from_frame(f[PAR]))
        f["nivel_objetivo"] = objetivo.to_numpy()
        indice_par = pd.MultiIndex.from_frame(f[PAR])
        f["calificada_en_objetivo"] = (calificada[p].reindex(indice_par).astype(float).fillna(0).astype(bool)
                                       .to_numpy() if p in calificada.columns else False)
        f["retirada_en_objetivo"] = (retirada[p].reindex(indice_par).astype(float).fillna(0).astype(bool)
                                     .to_numpy() if p in retirada.columns else False)
        f.insert(0, "periodo", p)
        f.insert(1, "reporte_previo", b)
        f["es_septiembre"] = int(p.month == 9)
        filas.append(f)

    df = pd.concat(filas, ignore_index=True)
    salto = df["nivel_objetivo"] - df["nivel_previo"]
    df["salto_escalones"] = salto
    df["movimiento"] = np.select([salto > 0, salto < 0, salto == 0], [BAJA, SUBE, MANTIENE], default=-1)
    df.loc[df["nivel_objetivo"].isna(), "movimiento"] = -1
    df["movimiento"] = df["movimiento"].astype(int)
    return df
