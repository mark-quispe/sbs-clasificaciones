import numpy as np, pandas as pd
import regla_direccion as R
from regla_direccion import BAJA, MANT, SUBE
wf = R.wf[R.wf.modelo == "xgboost"]
per = []
for P, g in wf.groupby("periodo"):
    y = g["movimiento"].to_numpy()
    a = g["pred"].to_numpy(); q = R.marcar(g, P, 8, "cuota_dir_rel")
    niv_p, niv_o = g["nivel_previo"].to_numpy(), g["nivel_objetivo"].to_numpy()
    nivel = lambda p: niv_p + np.where(p == SUBE, -1, np.where(p == BAJA, 1, 0))
    per.append(dict(P=str(P), real=int((y != MANT).sum()),
                    ac_a=int(((a != MANT) & (a == y)).sum()), mk_a=int((a != MANT).sum()),
                    ac_q=int(((q != MANT) & (q == y)).sum()), mk_q=int((q != MANT).sum()),
                    cat_a=int((nivel(a) == niv_o).sum()), cat_q=int((nivel(q) == niv_o).sum()), n=len(g)))
t = pd.DataFrame(per)
f1 = lambda d, s: 2 * d[f"ac_{s}"].sum() / (d[f"mk_{s}"].sum() + d["real"].sum())
print(t.to_string(index=False))
print(f"F1 actual {f1(t,'a'):.3f}  cuota {f1(t,'q'):.3f}  exact.cat actual {t.cat_a.sum()/t.n.sum():.3f}  cuota {t.cat_q.sum()/t.n.sum():.3f}")
rng = np.random.default_rng(11); dif = []
for _ in range(5000):
    s = t.iloc[rng.integers(0, len(t), len(t))]
    dif.append(f1(s, "q") - f1(s, "a"))
dif = np.array(dif)
print(f"diferencia {f1(t,'q')-f1(t,'a'):+.3f}  IC95 {np.percentile(dif,2.5):+.3f} a {np.percentile(dif,97.5):+.3f}  P(cuota mejor) {(dif>0).mean():.0%}")
print("reportes donde la cuota acierta más / igual / menos (en F1 del reporte):",
      int((t.ac_q*2/(t.mk_q+t.real).clip(lower=1) > t.ac_a*2/(t.mk_a+t.real).clip(lower=1)).sum()),
      int((t.ac_q*2/(t.mk_q+t.real).clip(lower=1) == t.ac_a*2/(t.mk_a+t.real).clip(lower=1)).sum()),
      int((t.ac_q*2/(t.mk_q+t.real).clip(lower=1) < t.ac_a*2/(t.mk_a+t.real).clip(lower=1)).sum()))
# Septiembre: qué marca la regla
g = R.sep[R.sep.modelo == "xgboost"].copy()
g["marca"] = R.marcar(g, pd.Period("2026-09", "M"), 8, "cuota_dir_rel")
s, b = R.cuotas(pd.Period("2026-09", "M"), 8)
print(f"\nSeptiembre 2026, W=8: cuota subidas {s*len(g):.1f}, bajas {b*len(g):.1f} de {len(g)} pares")
m = g[g.marca != MANT]
print(m[["entidad", "clasificadora", "categoria_previa", "marca", "categoria_real", "estado", "p_baja", "p_sube"]].round(3).to_string(index=False))
