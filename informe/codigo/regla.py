def tasas(cuenta: pd.DataFrame, objetivo: pd.Period, ventana: int) -> tuple[float, float]:
    """Tasa media de subidas y de bajadas en los ``ventana`` reportes publicados antes de proyectar ``objetivo``."""
    previos = cuenta[cuenta.index <= objetivo - 6].tail(ventana)
    if previos.empty:
        return 0.0, 0.0
    return float((previos["sube"] / previos["n"]).mean()), float((previos["baja"] / previos["n"]).mean())


def marcar(p_baja, p_sube, nivel_previo, tasa_sube: float, tasa_baja: float, nivel_max: int) -> np.ndarray:
    """Movimiento (0 baja, 1 mantiene, 2 sube) para los pares de un mismo reporte objetivo."""
    pb, ps, nv = np.asarray(p_baja, float), np.asarray(p_sube, float), np.asarray(nivel_previo, float)
    n = len(pb)
    pred = np.full(n, MANTIENE)
    k_s, k_b = int(round(tasa_sube * n)), int(round(tasa_baja * n))
    puntaje_b = np.where(nv >= nivel_max, -np.inf, pb - ps)
    puntaje_s = np.where(nv <= 0, -np.inf, ps - pb)
    orden_b = [i for i in np.argsort(-puntaje_b, kind="stable") if np.isfinite(puntaje_b[i])][:k_b]
    orden_s = [i for i in np.argsort(-puntaje_s, kind="stable") if np.isfinite(puntaje_s[i])][:k_s]
    pred[orden_b] = BAJA
    pred[orden_s] = SUBE
    return pred


