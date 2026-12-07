"""Utilidades comunes del prototipo: datos, verdad de septiembre 2026, métrica y regla de decisión."""
import pathlib
import sys, itertools
import numpy as np, pandas as pd
from bs4 import BeautifulSoup
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from sbs_clasificaciones.variables import dataset
from sbs_clasificaciones.config import cargar_config
from sbs_clasificaciones.fuentes.semestral import _texto

df, meta = dataset.cargar(); cfg = cargar_config(); cats = list(cfg.categorias)
tr = df[df.uso == "entrenamiento"].reset_index(drop=True)
fut = df[df.uso == "pronostico"].reset_index(drop=True)

def _verdad():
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
    nv = np.array([real.get((norm(e), c), np.nan) for e, c in zip(fut.entidad, fut.clasificadora)])
    return np.where(np.isnan(nv), -1, np.where(nv < fut.nivel_previo, 2, np.where(nv > fut.nivel_previo, 0, 1)))
fut["movimiento"] = _verdad()          # -1 = retirada / sale (no cuenta)

P_INI = pd.Period("2014-09", "M")
PERIODOS = sorted(p for p in tr.periodo.unique() if p >= P_INI)
EXAMEN = fut.periodo.iloc[0]
EVAL = [p for p in PERIODOS if p >= pd.Period("2018-03", "M")]
todo = pd.concat([tr, fut], ignore_index=True)    # filas en orden; fut al final

def f1c(y, pred):
    ok = y >= 0; y, pred = y[ok], pred[ok]
    tp = ((pred != 1) & (pred == y)).sum()
    return 0.0 if tp == 0 else 2 * tp / ((pred != 1).sum() + (y != 1).sum())

def decidir(pb, ps, tb, ts):
    sb, ss = pb >= tb, ps >= ts
    return np.where(ss & (~sb | (ps >= pb)), 2, np.where(sb, 0, 1))

GRID_Q = np.array([.80, .85, .88, .90, .92, .94, .95, .96, .97, .975, .98, .985, .99, .995])
def mejor_umbral(pb, ps, y):
    gb = np.append(np.unique(np.quantile(pb, GRID_Q)), 2); gs = np.append(np.unique(np.quantile(ps, GRID_Q)), 2)
    best = (-1, 2, 2)
    for tb, ts in itertools.product(gb, gs):
        f = f1c(y, decidir(pb, ps, tb, ts))
        if f > best[0]: best = (f, tb, ts)
    return best

def evaluar(oos, nombre, W=99):
    """oos: DataFrame con periodo, movimiento, nivel_previo, p_baja, p_sube (fuera de muestra).
    Umbrales elegidos solo con periodos anteriores (ventana W)."""
    pb, ps = oos.p_baja.to_numpy().copy(), oos.p_sube.to_numpy().copy()
    ps[oos.nivel_previo.to_numpy() == 0] = 0; pb[oos.nivel_previo.to_numpy() == 12] = 0
    y, per = oos.movimiento.to_numpy(), oos.periodo.to_numpy()
    preds = np.full(len(oos), 1)
    for P in EVAL + [EXAMEN]:
        v = np.isin(per, [q for q in PERIODOS if q < P][-W:]); m = per == P
        _, tb, ts = mejor_umbral(pb[v], ps[v], y[v]); preds[m] = decidir(pb[m], ps[m], tb, ts)
    h = np.isin(per, EVAL); e = per == EXAMEN; ok = e & (y >= 0)
    tp = lambda mask: int(((preds != 1) & (preds == y) & mask).sum())
    print(f"{nombre:44s} hist F1 {f1c(y[h], preds[h]):.3f} (marca {int((preds[h]!=1).sum()):3d}, acierta {tp(h):3d} de {int((y[h]!=1).sum())})"
          f" | SEP-26 F1 {f1c(y[e], preds[e]):.3f} (marca {int((preds[ok]!=1).sum())}, acierta {tp(ok)} de {int((y[ok]!=1).sum())})", flush=True)
    return preds
