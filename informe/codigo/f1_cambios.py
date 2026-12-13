def nivel_predicho(nivel_previo: np.ndarray, movimiento: np.ndarray) -> np.ndarray:
    """Categoría reconstruida: un escalón en la dirección predicha (sube = nivel menor)."""
    paso = np.where(movimiento == SUBE, -1, np.where(movimiento == BAJA, 1, 0))
    return np.clip(np.asarray(nivel_previo) + paso, 0, NIVEL_MAX)


def f1_cambios(y: np.ndarray, pred: np.ndarray) -> float:
    """F1 sobre los cambios: un acierto es un cambio predicho que ocurre en la misma dirección."""
    y, pred = np.asarray(y), np.asarray(pred)
    aciertos = int(((pred != MANTIENE) & (pred == y)).sum())
    if aciertos == 0:
        return 0.0
    return 2 * aciertos / (int((pred != MANTIENE).sum()) + int((y != MANTIENE).sum()))


