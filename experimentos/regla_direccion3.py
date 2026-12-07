import pandas as pd
import regla_direccion as R
filas = []
for modelo in ["xgboost", "hist_gradient_boosting", "random_forest", "logit_ordinal"]:
    for W in (4, 6, 8, 10, 12, 16, 99):
        f, ac, m = R.evaluar(modelo, "cuota_dir_rel", W)
        fa, _, _ = R.evaluar(modelo, "cuota_dir_rel", W, hasta="2021-09")
        fb, _, _ = R.evaluar(modelo, "cuota_dir_rel", W, desde="2022-03")
        fs, acs, ms = R.septiembre(modelo, "cuota_dir_rel", W)
        filas.append(dict(modelo=modelo, W=W, f1_hist=round(f, 3), acierta=ac, marca=m, f1_2018_21=round(fa, 3), f1_2022_26=round(fb, 3),
                          sep_acierta=acs, sep_marca=ms, sep_f1=round(fs, 3)))
print(pd.DataFrame(filas).to_string(index=False))
