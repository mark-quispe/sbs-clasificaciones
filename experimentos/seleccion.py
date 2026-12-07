"""Fase 2: para cada periodo P, elegir candidato + regla + umbrales SOLO con las predicciones
fuera de muestra de los W periodos anteriores, y aplicarlo a P. Métrica: F1 de cambios."""
import pathlib
import sys, pickle, itertools
import numpy as np, pandas as pd
from bs4 import BeautifulSoup
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from sbs_clasificaciones.variables import dataset
from sbs_clasificaciones.config import cargar_config
from sbs_clasificaciones.fuentes.semestral import _texto

W = int(sys.argv[2]) if len(sys.argv) > 2 else 8
d = pickle.load(open(sys.argv[1], "rb")); res, periodos = d["res"], d["periodos"]
df, meta = dataset.cargar(); cfg = cargar_config(); cats = list(cfg.categorias)
tr = df[df.uso == "entrenamiento"].reset_index(drop=True)
fut = df[df.uso == "pronostico"].reset_index(drop=True)

# Verdad de septiembre 2026 (solo para el examen final; los retiros/salidas no cuentan)
sopa = BeautifulSoup(open(str(pathlib.Path(__file__).resolve().parents[1] / "septiembre2026.xls"), encoding="utf-8").read(), "html.parser")
t = sopa.find("table", class_="gridStyle")
cab = [_texto(th) for th in t.find("tr", class_="gridHeader").find_all("th")]
norm = lambda s: "".join(ch for ch in s.upper() if ch.isalnum())
real = {}
for fila in t.find_all("tr", class_="data", recursive=False):
    c = fila.find_all("td", recursive=False)
    for cl, cel in zip(cab[2:], c[2:]):
        cat = _texto(cel.find("td", class_="categoria"))
        if cat in cats: real[(norm(_texto(c[1])), cl)] = cats.index(cat)
niv_real = np.array([real.get((norm(e), c), np.nan) for e, c in zip(fut.entidad, fut.clasificadora)])
y_fut = np.where(np.isnan(niv_real), -1, np.where(niv_real < fut.nivel_previo, 2, np.where(niv_real > fut.nivel_previo, 0, 1)))

def base(o):
    fu = o.es_futuro.to_numpy(); fila = o.fila.to_numpy()
    y = np.where(fu, y_fut[np.where(fu, fila, 0)], tr.movimiento.to_numpy()[np.where(fu, 0, fila)])
    nv = np.where(fu, fut.nivel_previo.to_numpy()[np.where(fu, fila, 0)], tr.nivel_previo.to_numpy()[np.where(fu, 0, fila)])
    return y, nv

def f1c(y, pred):
    ok = y >= 0; y, pred = y[ok], pred[ok]
    pc, rc = pred != 1, y != 1
    tp = (pc & (pred == y)).sum()
    if tp == 0: return 0.0
    p, r = tp / pc.sum(), tp / rc.sum(); return 2 * p * r / (p + r)

def decidir(pb, ps, tb, ts):
    sb, ss = pb >= tb, ps >= ts
    return np.where(ss & (~sb | (ps >= pb)), 2, np.where(sb, 0, 1))

def puntajes(o, regla):
    pb, ps = o.p_baja.to_numpy().copy(), o.p_sube.to_numpy().copy()
    _, nv = base(o); ps[nv == 0] = 0; pb[nv == 12] = 0
    if regla == "cuota":   # percentil dentro del periodo (1 = el más probable)
        g = o.periodo.to_numpy()
        pb = pd.Series(pb).groupby(g).rank(pct=True).to_numpy(); ps = pd.Series(ps).groupby(g).rank(pct=True).to_numpy()
    return pb, ps

GRID_Q = np.array([.80, .85, .88, .90, .92, .94, .95, .96, .97, .975, .98, .985, .99, .995, 1.01])
def mejor_umbral(pb, ps, y):
    gb, gs = np.unique(np.quantile(pb, GRID_Q.clip(0, 1))), np.unique(np.quantile(ps, GRID_Q.clip(0, 1)))
    gb, gs = np.append(gb, 2), np.append(gs, 2)
    best = (-1, 2, 2)
    for tb, ts in itertools.product(gb, gs):
        f = f1c(y, decidir(pb, ps, tb, ts))
        if f > best[0]: best = (f, tb, ts)
    return best

# Pre-cálculo por candidato
cands = []
for (clave, cid, esq, params), o in res:
    o = o.reset_index(drop=True); y, _ = base(o)
    for regla in ("umbral", "cuota"):
        pb, ps = puntajes(o, regla)
        cands.append(dict(modelo=clave, cid=cid, esquema=esq, regla=regla, params=params, per=o.periodo.to_numpy(), y=y, pb=pb, ps=ps,
                          raw=o[["p_baja", "p_mantiene", "p_sube"]].to_numpy()))
EVAL = [p for p in periodos if pd.Period("2018-03", "M") <= p <= pd.Period("2026-03", "M")]
EXAMEN = periodos[-1]

def evaluar(filtro, nombre):
    """Selección rodante entre los candidatos que pasan el filtro."""
    sub = [c for c in cands if filtro(c)]
    salida = {}
    for P in EVAL + [EXAMEN]:
        ventana = [q for q in periodos if q < P][-W:]
        best = None
        for c in sub:
            m = np.isin(c["per"], ventana)
            f, tb, ts = mejor_umbral(c["pb"][m], c["ps"][m], c["y"][m])
            if best is None or f > best[0]: best = (f, tb, ts, c)
        f, tb, ts, c = best; m = c["per"] == P
        salida[P] = (c["y"][m], decidir(c["pb"][m], c["ps"][m], tb, ts), c)
    yv = np.concatenate([salida[P][0] for P in EVAL]); pv = np.concatenate([salida[P][1] for P in EVAL])
    ye, pe, ce = salida[EXAMEN]
    ok = ye >= 0
    tp = ((pv != 1) & (pv == yv)).sum()
    tpe = ((pe != 1) & (pe == ye) & ok).sum()
    print(f"{nombre:38s} hist F1 {f1c(yv, pv):.3f} (marca {int((pv!=1).sum()):3d}, acierta {tp:3d} de {int((yv!=1).sum())})"
          f" | SEP-26 F1 {f1c(ye, pe):.3f} (marca {int((pe[ok]!=1).sum())}, acierta {tpe} de {int((ye[ok]!=1).sum())})  "
          f"exact.cat {((pe==ye)[ok]).mean():.3f}  elegido {ce['modelo']}/{ce['esquema']}/{ce['regla']}/vida={ce['params'].get('vida_media')}", flush=True)
    return salida

if __name__ == "__main__":
    for m in ["xgboost", "logit_ordinal", "random_forest", "hist_gradient_boosting"]:
        for esq in ["conjunto", "separado"]:
            evaluar(lambda c, m=m, esq=esq: c["modelo"] == m and c["esquema"] == esq, f"{m} [{esq}]")
        evaluar(lambda c, m=m: c["modelo"] == m, f"{m} [elige esquema]")
    evaluar(lambda c: True, "TODOS (elige modelo)")
    pickle.dump({"cands_meta": [(c['modelo'], c['cid'], c['esquema'], c['regla']) for c in cands]}, open("meta.pkl", "wb"))
