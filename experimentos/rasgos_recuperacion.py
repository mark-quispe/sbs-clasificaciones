"""Prueba de variables de recuperación y ciclo con XGBoost (mismos hiperparámetros), walk-forward.

Todas las variables se calculan con reportes hasta B = P - 6 (el reporte previo), igual que las existentes.
"""
import json
import pathlib
import sys
import warnings

import numpy as np
import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
warnings.filterwarnings("ignore")
from sbs_clasificaciones import consolidacion  # noqa: E402
from sbs_clasificaciones.evaluacion import examen  # noqa: E402
from sbs_clasificaciones.evaluacion.validacion import PERIODOS_EVALUACION, _x, predecir_walk_forward  # noqa: E402
from sbs_clasificaciones.modelos.catalogo import MODELOS  # noqa: E402
from sbs_clasificaciones.variables import dataset  # noqa: E402
from sbs_clasificaciones.variables.historial import _panel_niveles, periodos_semestrales, segmento  # noqa: E402

import regla_direccion as R  # noqa: E402

BAJA, MANT, SUBE = 0, 1, 2
df, meta = dataset.cargar()
cal = consolidacion.cargar("calificaciones").dropna(subset=["clasificadora"])
cal["periodo"] = pd.PeriodIndex(cal["periodo"].astype(str), freq="M")
periodos = periodos_semestrales(cal["periodo"].min(), df["periodo"].max())
niv = _panel_niveles(cal, periodos)
delta = niv.diff(axis=1)                                   # columna c = nivel(c) - nivel(c - 6); + = bajó
seg_ent = segmento(cal.drop_duplicates("entidad").set_index("entidad")["tipo_entidad"])
seg_par = pd.Series(niv.index.get_level_values("entidad").map(seg_ent), index=niv.index)

filas = []
for P in sorted(df["periodo"].unique()):
    b = P - 6
    if b not in niv.columns:
        continue
    ventana6 = [c for c in niv.columns if b - 30 <= c <= b]
    ventana4 = [c for c in delta.columns if b - 18 <= c <= b]
    hasta_b = [c for c in delta.columns if c <= b]
    nb = niv[b]
    f = pd.DataFrame(index=niv.index)
    f["bajo_pico_6"] = nb - niv[ventana6].min(axis=1)          # escalones por debajo de su mejor nivel en 3 años
    f["sobre_piso_6"] = niv[ventana6].max(axis=1) - nb         # escalones por encima de su peor nivel en 3 años
    d = delta[hasta_b]
    for nombre, cond in (("sem_desde_baja", d > 0), ("sem_desde_subida", d < 0)):
        ult = cond.apply(lambda fila: fila[fila].index.max() if fila.any() else pd.NaT, axis=1)
        sem = ult.map(lambda c: np.nan if pd.isna(c) else (b - c).n / 6)
        f[nombre] = sem.fillna(12).clip(upper=12)
    d4 = delta[ventana4]
    sub_e = (d4 < 0).sum(axis=1).groupby(level="entidad").transform("sum")
    baj_e = (d4 > 0).sum(axis=1).groupby(level="entidad").transform("sum")
    f["subidas_entidad_4"], f["bajas_entidad_4"] = sub_e, baj_e
    valido = d4.notna()
    por_seg = pd.DataFrame({"s": (d4 < 0).sum(axis=1), "b": (d4 > 0).sum(axis=1), "n": valido.sum(axis=1), "seg": seg_par})
    tasas = por_seg.groupby("seg")[["s", "b", "n"]].sum()
    f["tasa_subidas_seg_4"] = seg_par.map(tasas["s"] / tasas["n"])
    f["tasa_bajas_seg_4"] = seg_par.map(tasas["b"] / tasas["n"])
    f["tasa_subidas_sis_4"] = por_seg["s"].sum() / por_seg["n"].sum()
    f["tasa_bajas_sis_4"] = por_seg["b"].sum() / por_seg["n"].sum()
    f = f[nb.notna()].reset_index()
    f["periodo"] = P
    filas.append(f)
nuevas = pd.concat(filas, ignore_index=True)
RECUP = ["bajo_pico_6", "sobre_piso_6", "sem_desde_baja", "sem_desde_subida"]
ENTIDAD = ["subidas_entidad_4", "bajas_entidad_4"]
CICLO = ["tasa_subidas_seg_4", "tasa_bajas_seg_4", "tasa_subidas_sis_4", "tasa_bajas_sis_4"]
df2 = df.merge(nuevas, on=["periodo", "entidad", "clasificadora"], how="left")
assert len(df2) == len(df)
print("cobertura nuevas variables:", df2[RECUP + ENTIDAD + CICLO].notna().mean().round(3).to_dict())

hiper = json.load(open(str(RAIZ) + r"/outputs/modelado/hiperparametros.json", encoding="utf-8"))
params = hiper["xgboost"]
params = params.get("params", params) if isinstance(params, dict) else params

sep_real, _ = examen.comparar()
sep_real = sep_real[sep_real.modelo == "xgboost"][["entidad", "clasificadora", "estado", "movimiento_real"]]
sep_real["movimiento"] = sep_real["movimiento_real"].map({"baja": BAJA, "mantiene": MANT, "sube": SUBE})


def pronostico_sep(dfx, metax):
    train, fut = dfx[dfx.uso == "entrenamiento"], dfx[dfx.uso == "pronostico"].reset_index(drop=True)
    m = MODELOS["xgboost"].ajustar(params, _x(train, metax), train["movimiento"].to_numpy(), metax["categoricas"], metax["numericas"])
    out = fut[["periodo", "entidad", "clasificadora", "nivel_previo"]].copy()
    out[["p_baja", "p_mantiene", "p_sube"]] = m.predict_proba(_x(fut, metax))
    out["pred"] = out[["p_baja", "p_mantiene", "p_sube"]].to_numpy().argmax(axis=1)
    return out.merge(sep_real, on=["entidad", "clasificadora"], how="left")


def evaluar(wf, sep, W=8):
    res = {}
    for regla in ("actual", "cuota_dir_rel"):
        ys, ps, por = [], [], []
        for P, g in wf.groupby("periodo"):
            p = g["pred"].to_numpy() if regla == "actual" else R.marcar(g, P, W, regla)
            ys.append(g["movimiento"].to_numpy()); ps.append(p)
        y, p = np.concatenate(ys), np.concatenate(ps)
        f, ac, mk = R.f1c(y, p)
        mitad = np.array([str(x) for x in wf.sort_values("periodo")["periodo"]])
        ok = (sep["estado"] == "comparable").to_numpy()
        psep = sep["pred"].to_numpy() if regla == "actual" else R.marcar(sep, pd.Period("2026-09", "M"), W, regla)
        fs, acs, ms = R.f1c(sep["movimiento"].to_numpy()[ok].astype(int), psep[ok])
        res[regla] = dict(f1_hist=round(f, 3), acierta=ac, marca=mk, sep_acierta=acs, sep_marca=ms, sep_f1=round(fs, 3))
    return res


variantes = {"base": [], "+recuperación": RECUP, "+recuperación+entidad": RECUP + ENTIDAD,
             "+ciclo": CICLO, "+todas": RECUP + ENTIDAD + CICLO}
guardar = {}
for nombre, extra in variantes.items():
    metax = dict(meta, numericas=meta["numericas"] + extra)
    wf = predecir_walk_forward(MODELOS["xgboost"], params, df2, metax, PERIODOS_EVALUACION)
    sep = pronostico_sep(df2, metax)
    guardar[nombre] = (wf, sep)
    r = evaluar(wf, sep)
    for regla, v in r.items():
        print(f"{nombre:24s} {regla:14s} {v}")
pd.to_pickle(guardar, "rasgos_wf.pkl")
