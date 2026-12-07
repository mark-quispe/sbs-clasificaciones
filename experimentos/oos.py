"""Fase 1: predicciones fuera de muestra (walk-forward) de cada candidato, en cada periodo.
Candidato = modelo + hiperparámetros + vida media de los pesos temporales + esquema (conjunto/separado)."""
import pathlib
import sys, time, warnings, pickle
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from sklearn.model_selection import ParameterSampler
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from sbs_clasificaciones.variables import dataset
from sbs_clasificaciones.modelos.catalogo import MODELOS, pesos_clase, SEMILLA

OUT = sys.argv[1]
df, meta = dataset.cargar()
cat, num = meta["categoricas"], meta["numericas"]
fin = meta["variables_boletin"]
tr = df[df.uso == "entrenamiento"].reset_index(drop=True)
fut = df[df.uso == "pronostico"].reset_index(drop=True)
P_INI = pd.Period("2014-09", "M")
periodos = sorted(p for p in tr.periodo.unique() if p >= P_INI) + [fut.periodo.iloc[0]]
VIDAS = [None, 4, 8, 16]

def fit_pred(defn, params, vida, train, test, numericas):
    params = dict(params)
    if defn.clave in ("xgboost", "random_forest"):
        params["n_jobs"] = 1
    y = train.movimiento.to_numpy()
    w = pesos_clase(y, params.get("alfa_peso", 1.0))
    if vida:
        edad = (test.periodo.iloc[0] - train.periodo).apply(lambda d: d.n) / 6.0
        w = w * 0.5 ** (edad.to_numpy() / vida)
    m = defn.construir(params, cat, numericas)
    m.fit(train[cat + numericas], y, modelo__sample_weight=w)
    pr = m.predict_proba(test[cat + numericas])
    if pr.shape[1] < 3:   # clase ausente en el subconjunto
        full = np.zeros((len(test), 3)); full[:, m.named_steps["modelo"].classes_] = pr; pr = full
    return pr

def correr(clave, cid, params, esquema):
    defn = MODELOS[clave]; vida = params.pop("vida_media")
    partes = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for p in periodos:
            test = fut if p == fut.periodo.iloc[0] else tr[tr.periodo == p]
            train = tr[tr.periodo <= p - 6]
            if esquema == "conjunto":
                pr = fit_pred(defn, params, vida, train, test, num)
                o = pd.DataFrame(pr, columns=["p_baja", "p_mantiene", "p_sube"], index=test.index)
            else:
                o = []
                for es_banco in (True, False):
                    tt = test[(test.segmento == "Banco") == es_banco]
                    if tt.empty: continue
                    nn = num if es_banco else [c for c in num if c not in fin]
                    pr = fit_pred(defn, params, vida, train[(train.segmento == "Banco") == es_banco], tt, nn)
                    o.append(pd.DataFrame(pr, columns=["p_baja", "p_mantiene", "p_sube"], index=tt.index))
                o = pd.concat(o).loc[test.index]
            o["periodo"] = p; o["fila"] = test.index; o["es_futuro"] = p == fut.periodo.iloc[0]
            partes.append(o.reset_index(drop=True))
    return (clave, cid, esquema, {**params, "vida_media": vida}), pd.concat(partes, ignore_index=True)

tareas = []
for clave, defn in MODELOS.items():
    espacio = {**defn.espacio, "vida_media": VIDAS}
    for cid, c in enumerate(ParameterSampler(espacio, n_iter=defn.n_busqueda, random_state=SEMILLA)):
        c = {k: (v.item() if hasattr(v, "item") else v) for k, v in c.items()}
        for k in ("n_estimators", "max_depth", "max_iter", "max_leaf_nodes", "min_samples_leaf"):
            if k in c and isinstance(c[k], float) and c[k].is_integer(): c[k] = int(c[k])
        for esq in ("conjunto", "separado"):
            tareas.append((clave, cid, dict(c), esq))
print(len(tareas), "candidatos x", len(periodos), "periodos", flush=True)
t0 = time.time()
res = Parallel(n_jobs=12, verbose=2)(delayed(correr)(*t) for t in tareas)
pickle.dump({"res": res, "periodos": periodos}, open(OUT, "wb"))
print("listo en", round((time.time() - t0) / 60, 1), "min")
