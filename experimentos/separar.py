import pathlib
import sys, json, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, pandas as pd
from joblib import Parallel, delayed
import comun as C
from sbs_clasificaciones.modelos.catalogo import MODELOS
warnings.simplefilter("ignore")
cat, num, fin = C.meta["categoricas"], C.meta["numericas"], C.meta["variables_boletin"]
H = json.load(open(r"M:\sbs-clasificaciones\outputs\modelado\hiperparametros.json"))
T = C.todo

def ajustar(clave, train, test, numericas):
    p = {**H[clave]}
    if clave in ("xgboost", "random_forest"): p["n_jobs"] = 1
    m = MODELOS[clave].ajustar(p, train[cat + numericas], train.movimiento.to_numpy(), cat, numericas)
    pr = m.predict_proba(test[cat + numericas])
    if pr.shape[1] < 3:
        full = np.zeros((len(test), 3)); full[:, m.named_steps["modelo"].classes_] = pr; pr = full
    return pr

def tarea(clave, P):
    train = T[(T.periodo <= P - 6) & (T.uso == "entrenamiento")]; test = T[T.periodo == P]
    junto = ajustar(clave, train, test, num)
    sep = np.zeros_like(junto)
    for banco in (True, False):
        mt = (test.segmento == "Banco").to_numpy() == banco
        nn = num if banco else [c for c in num if c not in fin]
        sep[mt] = ajustar(clave, train[(train.segmento == "Banco") == banco], test[mt], nn)
    o = test[["periodo", "segmento", "movimiento", "nivel_previo"]].copy()
    o["junto"], o["separado"] = junto.argmax(1), sep.argmax(1)
    o.loc[(o.nivel_previo == 0) & (o.junto == 2), "junto"] = 1; o.loc[(o.nivel_previo == 0) & (o.separado == 2), "separado"] = 1
    o["modelo"] = clave; return o

res = pd.concat(Parallel(n_jobs=13)(delayed(tarea)(k, P) for k in MODELOS for P in C.EVAL + [C.EXAMEN]))
def f(g, col):
    y, p = g.movimiento.values, g[col].values; ok = y >= 0; y, p = y[ok], p[ok]; tp = ((p != 1) & (p == y)).sum()
    return f"{0 if tp == 0 else 2*tp/((p!=1).sum()+(y!=1).sum()):.3f} ({tp}/{(p!=1).sum()})"
for k, g in res.groupby("modelo"):
    h = g[g.periodo != C.EXAMEN]; s = g[g.periodo == C.EXAMEN]
    hb, hn = h[h.segmento == "Banco"], h[h.segmento != "Banco"]
    print(f"{k:24s} HIST todo: junto {f(h,'junto')} sep {f(h,'separado')} | bancos: junto {f(hb,'junto')} sep {f(hb,'separado')} | resto: junto {f(hn,'junto')} sep {f(hn,'separado')} | SEP-26: junto {f(s,'junto')} sep {f(s,'separado')}")
