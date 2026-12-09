"""Definición de los cuatro modelos comparados.

Todos reciben exactamente las mismas columnas y el mismo objetivo (movimiento
baja / mantiene / sube). Cada uno se construye como un ``Pipeline`` cuyo
preprocesamiento (codificación, recorte de colas, imputación, escalado) se
ajusta solo con la partición de entrenamiento en la que se usa.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd
from scipy.stats import loguniform, randint, uniform
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

from .ordinal import RegresionLogisticaOrdinal

SEMILLA = 2026
N_CLASES = 3


class RecorteCuantiles(TransformerMixin, BaseEstimator):
    """Recorta cada columna a los cuantiles [q, 1-q] aprendidos en entrenamiento.

    Los ratios del boletín tienen colas extremas (liquidez > 90.000%); el
    recorte evita que dominen a un modelo lineal.
    """

    def __init__(self, q: float = 0.01):
        self.q = q

    def fit(self, X, y=None):
        X = np.asarray(X, dtype=float)
        self.inf_ = np.nanquantile(X, self.q, axis=0)
        self.sup_ = np.nanquantile(X, 1 - self.q, axis=0)
        return self

    def transform(self, X):
        return np.clip(np.asarray(X, dtype=float), self.inf_, self.sup_)

    def get_feature_names_out(self, input_features=None):
        return np.asarray(input_features, dtype=object)


def preprocesador(categoricas: list[str], numericas: list[str], lineal: bool) -> ColumnTransformer:
    onehot = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    if lineal:
        num = Pipeline([
            ("recorte", RecorteCuantiles(0.01)),
            ("imputar", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)),
            ("escalar", StandardScaler()),
        ])
    else:
        num = "passthrough"   # los árboles tratan los faltantes de forma nativa
    return ColumnTransformer([("cat", onehot, categoricas), ("num", num, numericas)],
                             verbose_feature_names_out=False)


def pesos_clase(y: np.ndarray, alfa: float) -> np.ndarray:
    """Peso por observación (n / (K * n_c)) ** alfa: alfa=0 sin ponderar, 1 balanceado."""
    clases, cuentas = np.unique(y, return_counts=True)
    w = {c: (len(y) / (len(clases) * n)) ** alfa for c, n in zip(clases, cuentas)}
    return np.array([w[v] for v in y])


@dataclass
class DefinicionModelo:
    clave: str
    nombre: str
    justificacion: str
    lineal: bool
    estimador: Callable[[dict], BaseEstimator]
    espacio: dict
    n_busqueda: int
    fijos: dict = field(default_factory=dict)

    def construir(self, params: dict, categoricas: list[str], numericas: list[str]) -> Pipeline:
        propios = {k: v for k, v in params.items() if k != "alfa_peso"}
        return Pipeline([("prep", preprocesador(categoricas, numericas, self.lineal)),
                         ("modelo", self.estimador({**self.fijos, **propios}))])

    def ajustar(self, params: dict, X: pd.DataFrame, y: np.ndarray,
                categoricas: list[str], numericas: list[str]) -> Pipeline:
        modelo = self.construir(params, categoricas, numericas)
        modelo.fit(X, y, modelo__sample_weight=pesos_clase(y, params.get("alfa_peso", 1.0)))
        return modelo


ALFA = [0.0, 0.5, 0.75, 1.0]

MODELOS: dict[str, DefinicionModelo] = {
    "xgboost": DefinicionModelo(
        clave="xgboost",
        nombre="XGBoost multiclase",
        justificacion=(
            "Modelo principal. Boosting de árboles con regularización L1/L2, submuestreo y manejo nativo de "
            "faltantes: captura interacciones no lineales (p.ej. nivel previo × discrepancia con otras "
            "clasificadoras) y tolera que solo los bancos tengan variables del boletín. Salida softmax de 3 clases."),
        lineal=False,
        estimador=lambda p: XGBClassifier(**p),
        fijos=dict(objective="multi:softprob", num_class=N_CLASES, tree_method="hist",
                   eval_metric="mlogloss", random_state=SEMILLA, n_jobs=4, verbosity=0),
        espacio=dict(n_estimators=randint(80, 600), learning_rate=loguniform(0.01, 0.2),
                     max_depth=randint(2, 7), min_child_weight=loguniform(1, 20),
                     subsample=uniform(0.6, 0.4), colsample_bytree=uniform(0.4, 0.6),
                     reg_lambda=loguniform(0.5, 20), reg_alpha=loguniform(1e-3, 2), gamma=uniform(0, 2),
                     alfa_peso=ALFA),
        n_busqueda=40,
    ),
    "logit_ordinal": DefinicionModelo(
        clave="logit_ordinal",
        nombre="Regresión logística ordinal",
        justificacion=(
            "El objetivo es ordinal (baja < mantiene < sube) y los cambios son escasos (~6%). Un modelo de "
            "odds proporcionales con penalización L2 usa ese orden, tiene pocos parámetros (resiste mejor el "
            "sobreajuste con ~230 cambios) y sus coeficientes son directamente interpretables. Es el contraste "
            "lineal frente a los modelos de árboles."),
        lineal=True,
        estimador=lambda p: RegresionLogisticaOrdinal(**p),
        espacio=dict(C=loguniform(1e-3, 10), alfa_peso=ALFA),
        n_busqueda=20,
    ),
    "random_forest": DefinicionModelo(
        clave="random_forest",
        nombre="Random Forest",
        justificacion=(
            "Ensamble por bagging: promedia árboles profundos e independientes, por lo que tiene menor varianza "
            "que el boosting en muestras pequeñas y es robusto a las colas extremas de los ratios del boletín. "
            "Contrasta si la ganancia de XGBoost viene del boosting secuencial o simplemente de usar árboles."),
        lineal=False,
        estimador=lambda p: RandomForestClassifier(**p),
        fijos=dict(n_estimators=500, random_state=SEMILLA, n_jobs=4),
        espacio=dict(max_depth=[3, 5, 8, 12, None], min_samples_leaf=[1, 3, 5, 10, 20, 40],
                     max_features=["sqrt", 0.3, 0.5, 0.8], alfa_peso=ALFA),
        n_busqueda=25,
    ),
    "mlp": DefinicionModelo(
        clave="mlp",
        nombre="Red neuronal (MLP)",
        justificacion=(
            "Perceptrón multicapa: el enfoque neuronal que pide el curso. Aprende combinaciones no lineales de las "
            "variables sin suponer árboles ni linealidad, con regularización L2 (alpha) y parada temprana para no "
            "sobreajustar los ~230 cambios. Usa el mismo preprocesamiento que el modelo lineal (imputación, recorte "
            "de colas y escalado), porque una red es sensible a la escala. Se prefirió a una LSTM porque cada par "
            "tiene a lo más 29 semestres y la historia ya entra como variables rezagadas."),
        lineal=True,
        estimador=lambda p: MLPClassifier(**p),
        fijos=dict(max_iter=400, early_stopping=True, validation_fraction=0.15, n_iter_no_change=15,
                   random_state=SEMILLA),
        espacio=dict(hidden_layer_sizes=[(16,), (32,), (64,), (32, 16), (64, 32)],
                     alpha=loguniform(1e-4, 3), learning_rate_init=loguniform(3e-4, 1e-2),
                     batch_size=[64, 128, 256], alfa_peso=ALFA),
        n_busqueda=25,
    ),
}
