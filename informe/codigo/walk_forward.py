def particion(df: pd.DataFrame, p: pd.Period) -> tuple[pd.DataFrame, pd.DataFrame]:
    con_objetivo = df[df["uso"] == "entrenamiento"]
    return con_objetivo[con_objetivo["periodo"] <= p - 6], con_objetivo[con_objetivo["periodo"] == p]


def _x(df: pd.DataFrame, meta: dict) -> pd.DataFrame:
    return df[meta["categoricas"] + meta["numericas"]]


def predecir_walk_forward(defn: DefinicionModelo, params: dict, df: pd.DataFrame, meta: dict,
                          periodos: list[pd.Period]) -> pd.DataFrame:
    partes = []
    for p in periodos:
        train, test = particion(df, p)
        if test.empty:
            continue
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            modelo = defn.ajustar(params, _x(train, meta), train["movimiento"].to_numpy(),
                                  meta["categoricas"], meta["numericas"])
            proba = modelo.predict_proba(_x(test, meta))
        out = test[COLUMNAS_ID].copy()
        out[["p_baja", "p_mantiene", "p_sube"]] = proba
        out["pred"] = np.argmax(proba, axis=1)
        out["n_entrenamiento"] = len(train)
        partes.append(out)
    return pd.concat(partes, ignore_index=True)

