"""Propuestas 3 (etapas) y 4 (entidad) con validación walk-forward fuera de muestra."""
import pathlib
import sys, json, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from xgboost import XGBClassifier
import comun as C
from sbs_clasificaciones.modelos.catalogo import MODELOS, pesos_clase
warnings.simplefilter("ignore")

cat, num, fin = C.meta["categoricas"], C.meta["numericas"], C.meta["variables_boletin"]
T = C.todo.copy()
SEGS = sorted(T.segmento.unique()); CLAS = sorted(T.clasificadora.unique())

def X_par(d):
    x = d[num].astype(float).copy()
    for s in SEGS: x[f"seg_{s}"] = (d.segmento == s).astype(float)
    for c in CLAS: x[f"cla_{c}"] = (d.clasificadora == c).astype(float)
    return x

# ---------- Panel por entidad (propuesta 4) ----------
def entidad_panel(d):
    g = d.groupby(["periodo", "entidad"], sort=False)
    e = pd.DataFrame({
        "n_clas": g.size(),
        "nivel_min": g.nivel_previo.min(), "nivel_max": g.nivel_previo.max(), "nivel_med": g.nivel_previo.mean(),
        "subio_1": g.delta_1.apply(lambda s: (s < 0).sum()), "bajo_1": g.delta_1.apply(lambda s: (s > 0).sum()),
        "subio_2": g.delta_2.apply(lambda s: (s < 0).sum()), "bajo_2": g.delta_2.apply(lambda s: (s > 0).sum()),
        "delta3_med": g.delta_3_semestres.mean(), "cambios3_max": g.cambios_ultimos_3.max(), "cambios3_sum": g.cambios_ultimos_3.sum(),
        "sin_cambio_min": g.semestres_sin_cambio.min(), "sin_cambio_med": g.semestres_sin_cambio.mean(),
        "antig_max": g.antiguedad_par.max(), "tasa_clas_max": g.tasa_cambio_clasificadora.max(), "tasa_clas_med": g.tasa_cambio_clasificadora.mean(),
    })
    for v in ["pct_bajas_sistema", "pct_subidas_sistema", "pct_bajas_segmento", "pct_subidas_segmento", "es_septiembre", "tiene_boletin"] + fin:
        e[v] = g[v].first()
    seg = g.segmento.first()
    for s in SEGS: e[f"seg_{s}"] = (seg == s).astype(float)
    mov = d.movimiento
    e["evento"] = g.movimiento.apply(lambda s: int((s.isin([0, 2])).any()))
    e["sube_share"] = g.movimiento.apply(lambda s: ((s == 2).sum() / max(1, s.isin([0, 2]).sum())))
    e["valido"] = g.movimiento.apply(lambda s: int((s >= 0).any()))
    return e.reset_index()

E = entidad_panel(T)
EX = [c for c in E.columns if c not in ("periodo", "entidad", "evento", "sube_share", "valido")]

def xgb(seed, depth=3, n=300):
    return XGBClassifier(n_estimators=n, learning_rate=0.05, max_depth=depth, min_child_weight=5, subsample=0.8,
                         colsample_bytree=0.7, reg_lambda=5, objective="binary:logistic", eval_metric="logloss",
                         tree_method="hist", random_state=seed, n_jobs=1, verbosity=0)

def binario(Xtr, ytr, Xte, alfa=0.5, seeds=(1, 2, 3), depth=3, n=300, w_extra=None):
    w = pesos_clase(ytr, alfa) * (1 if w_extra is None else w_extra)
    return np.mean([xgb(s, depth, n).fit(Xtr, ytr, sample_weight=w).predict_proba(Xte)[:, 1] for s in seeds], axis=0)

def periodo_pred(P):
    test_m = (T.periodo == P).to_numpy()
    train = T[(T.periodo <= P - 6) & (T.uso == "entrenamiento")]
    test = T[test_m]
    out = pd.DataFrame({"periodo": P, "movimiento": test.movimiento.to_numpy(), "nivel_previo": test.nivel_previo.to_numpy(),
                        "entidad": test.entidad.to_numpy()}, index=test.index)
    # Línea base: XGBoost 3 clases con los hiperparámetros actuales
    h = json.load(open(r"M:\sbs-clasificaciones\outputs\modelado\hiperparametros.json"))["xgboost"]
    p3 = MODELOS["xgboost"].ajustar({**h, "n_jobs": 1}, train[cat + num], train.movimiento.to_numpy(), cat, num).predict_proba(test[cat + num])
    out["b_baja"], out["b_sube"] = p3[:, 0], p3[:, 2]
    # Propuesta 3: etapas (¿cambia? y ¿hacia dónde?)
    Xtr, Xte = X_par(train), X_par(test)
    yc = (train.movimiento != 1).astype(int).to_numpy()
    pc = binario(Xtr, yc, Xte)
    ch = train.movimiento != 1
    pdir = binario(Xtr[ch.to_numpy()], (train.movimiento[ch] == 2).astype(int).to_numpy(), Xte, alfa=0, depth=2, n=200)
    out["e_baja"], out["e_sube"] = pc * (1 - pdir), pc * pdir
    # Propuesta 4: entidad + reparto
    Etr = E[(E.periodo <= P - 6) & (E.valido == 1)]; Ete = E[E.periodo == P]
    pe = binario(Etr[EX], Etr.evento.to_numpy(), Ete[EX])
    ev = Etr.evento == 1
    pde = binario(Etr[EX][ev.to_numpy()], (Etr.sube_share[ev] > 0.5).astype(int).to_numpy(), Ete[EX], alfa=0, depth=2, n=200)
    mapa_e = dict(zip(Ete.entidad, pe)); mapa_d = dict(zip(Ete.entidad, pde))
    # reparto: dentro de entidades con evento, ¿qué par cambia?
    ent_ev = set(Etr[ev].apply(lambda r: (r.periodo, r.entidad), axis=1))
    en_ev = np.array([(p, e) in ent_ev for p, e in zip(train.periodo, train.entidad)])
    pa = binario(Xtr[en_ev], yc[en_ev], Xte, alfa=0)
    PE = test.entidad.map(mapa_e).to_numpy(); PD = test.entidad.map(mapa_d).to_numpy()
    out["n_baja"], out["n_sube"] = PE * pa * (1 - PD), PE * pa * PD
    # Mezcla de las tres
    out["m_baja"] = (out.b_baja + out.e_baja + out.n_baja) / 3; out["m_sube"] = (out.b_sube + out.e_sube + out.n_sube) / 3
    out["m34_baja"] = (out.e_baja + out.n_baja) / 2; out["m34_sube"] = (out.e_sube + out.n_sube) / 2
    return out

if __name__ == "__main__":
    partes = Parallel(n_jobs=13)(delayed(periodo_pred)(P) for P in C.PERIODOS + [C.EXAMEN])
    oos = pd.concat(partes); oos.to_pickle("oos_etapas.pkl")
    for pref, nombre in [("b", "Línea base: XGBoost 3 clases + umbral"), ("e", "P3: etapas (cambia × dirección)"),
                         ("n", "P4: entidad × reparto"), ("m34", "P3 + P4 promediadas"), ("m", "P3 + P4 + línea base")]:
        o = oos.rename(columns={f"{pref}_baja": "p_baja", f"{pref}_sube": "p_sube"})
        for W in (99, 8):
            C.evaluar(o, f"{nombre} [ventana {'todo' if W == 99 else W}]", W)
