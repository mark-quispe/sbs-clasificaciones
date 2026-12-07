"""Regresión logística ordinal (odds proporcionales) con penalización L2.

    P(y <= k | x) = sigmoide(t_k - x·beta),   t_1 < t_2 < ... < t_{K-1}

Un beta positivo desplaza la probabilidad hacia las clases altas (aquí:
baja < mantiene < sube). Los umbrales se parametrizan como
t_1 = a, t_k = t_{k-1} + exp(b_k) para garantizar el orden.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from sklearn.base import BaseEstimator, ClassifierMixin


class RegresionLogisticaOrdinal(ClassifierMixin, BaseEstimator):
    def __init__(self, C: float = 1.0, max_iter: int = 500):
        self.C = C
        self.max_iter = max_iter

    @staticmethod
    def _umbrales(theta: np.ndarray) -> np.ndarray:
        return theta[0] + np.concatenate([[0.0], np.cumsum(np.exp(theta[1:]))])

    def _probas(self, eta: np.ndarray, t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        z = t[None, :] - eta[:, None]                          # (n, K-1)
        F = np.hstack([np.zeros((len(eta), 1)), expit(z), np.ones((len(eta), 1))])
        return np.diff(F, axis=1), F

    def _objetivo(self, params, X, y_idx, w, K, lam):
        """-log verosimilitud ponderada + L2, y su gradiente analítico."""
        n, d = X.shape
        beta, theta = params[:d], params[d:]
        p, F = self._probas(X @ beta, self._umbrales(theta))
        p_y = np.clip(p[np.arange(n), y_idx], 1e-12, None)
        perdida = -np.sum(w * np.log(p_y)) + 0.5 * lam * beta @ beta
        # f = F(1-F) en el umbral superior e inferior de la clase observada.
        dens = F * (1 - F)                                      # (n, K+1), cero en los extremos
        f_sup, f_inf = dens[np.arange(n), y_idx + 1], dens[np.arange(n), y_idx]
        g_eta = -(f_sup - f_inf) / p_y                           # d log p / d eta
        grad_beta = -(X.T @ (w * g_eta)) + lam * beta
        g_t = np.zeros(K - 1)                                    # d(-loglik)/d t_k
        for k in range(K - 1):
            sup = y_idx == k                                     # t_k es umbral superior de la clase k
            inf = y_idx == k + 1                                 # ... e inferior de la clase k+1
            g_t[k] = -(np.sum(w[sup] * dens[sup, k + 1] / p_y[sup])
                       - np.sum(w[inf] * dens[inf, k + 1] / p_y[inf]))
        # Regla de la cadena hacia (a, b_2..b_{K-1})
        grad_theta = np.zeros_like(theta)
        grad_theta[0] = g_t.sum()
        for m in range(1, len(theta)):
            grad_theta[m] = np.exp(theta[m]) * g_t[m:].sum()
        return perdida, np.concatenate([grad_beta, grad_theta])

    def fit(self, X, y, sample_weight=None):
        X = np.asarray(X, dtype=float)
        self.classes_ = np.unique(y)
        y_idx = np.searchsorted(self.classes_, y)
        n, d = X.shape
        K = len(self.classes_)
        w = np.ones(n) if sample_weight is None else np.asarray(sample_weight, dtype=float)
        frec = np.bincount(y_idx, weights=w, minlength=K) / w.sum()
        acum = np.clip(np.cumsum(frec)[:-1], 1e-4, 1 - 1e-4)
        t0 = np.log(acum / (1 - acum))
        theta0 = np.concatenate([[t0[0]], np.log(np.maximum(np.diff(t0), 1e-3))])
        x0 = np.concatenate([np.zeros(d), theta0])
        res = minimize(self._objetivo, x0, args=(X, y_idx, w, K, 1.0 / self.C), jac=True,
                       method="L-BFGS-B", options={"maxiter": self.max_iter})
        self.coef_ = res.x[:d]
        self.umbrales_ = self._umbrales(res.x[d:])
        self.convergio_ = bool(res.success)
        self.n_features_in_ = d
        return self

    def decision_function(self, X):
        return np.asarray(X, dtype=float) @ self.coef_

    def predict_proba(self, X):
        p, _ = self._probas(self.decision_function(X), self.umbrales_)
        return np.clip(p, 0.0, 1.0)

    def predict(self, X):
        return self.classes_[np.argmax(self.predict_proba(X), axis=1)]
