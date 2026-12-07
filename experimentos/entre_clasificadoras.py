"""Opción B: variables de relación entre clasificadoras de la misma entidad con XGBoost (mismos hiperparámetros), walk-forward.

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
    if b not in niv.columns or (b - 12) not in delta.columns:
        continue
    nb = niv[b]
    ent = pd.Series(niv.index.get_level_values("entidad"), index=niv.index)
    d2 = delta[[b - 6, b]].sum(axis=1, min_count=1)            # cambio en los últimos 2 semestres (+ = bajó)
    f = pd.DataFrame(index=niv.index)
    tmp = pd.DataFrame({"ent": ent, "nb": nb, "d2": d2, "sub": (d2 < 0).astype(float).where(d2.notna()),
                        "baj": (d2 > 0).astype(float).where(d2.notna())})
    g = tmp.groupby("ent")
    for col, nombre in (("sub", "otra_subio_2"), ("baj", "otra_bajo_2")):
        s, c = g[col].transform("sum"), g[col].transform("count")
        f[nombre] = (s - tmp[col].fillna(0)).where((c - tmp[col].notna()) > 0)
    s, c = g["d2"].transform("sum"), g["d2"].transform("count")
    f["delta_otras_2"] = ((s - tmp["d2"].fillna(0)) / (c - tmp["d2"].notna())).where((c - tmp["d2"].notna()) > 0)
    # brecha con la mejor y la peor de las otras clasificadoras
    mejor, peor = [], []
    for e, gg in tmp.groupby("ent"):
        v = gg["nb"]
        for i in gg.index:
            o = v.drop(i).dropna()
            mejor.append((i, v[i] - o.min() if len(o) else np.nan)); peor.append((i, o.max() - v[i] if len(o) else np.nan))
    f["brecha_mejor_otra"] = pd.Series(dict(mejor)); f["brecha_peor_otra"] = pd.Series(dict(peor))
    f = f[nb.notna()].reset_index()
    f["periodo"] = P
    filas.append(f)
nuevas = pd.concat(filas, ignore_index=True)
ENTRE = ["otra_subio_2", "otra_bajo_2", "delta_otras_2", "brecha_mejor_otra", "brecha_peor_otra"]
df2 = df.merge(nuevas, on=["periodo", "entidad", "clasificadora"], how="left")
assert len(df2) == len(df)
print("cobertura:", df2[ENTRE].notna().mean().round(3).to_dict())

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


variantes = {"base": [], "+entre_clasificadoras": ENTRE, "+brechas": ["brecha_mejor_otra", "brecha_peor_otra"]}
guardar = {}
for nombre, extra in variantes.items():
    metax = dict(meta, numericas=meta["numericas"] + extra)
    wf = predecir_walk_forward(MODELOS["xgboost"], params, df2, metax, PERIODOS_EVALUACION)
    sep = pronostico_sep(df2, metax)
    guardar[nombre] = (wf, sep)
    r = evaluar(wf, sep)
    for regla, v in r.items():
        print(f"{nombre:24s} {regla:14s} {v}")
pd.to_pickle(guardar, "entre_clasificadoras_wf.pkl")
