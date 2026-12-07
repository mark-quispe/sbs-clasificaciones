"""Pruebas del modelado: ausencia de fuga temporal, modelo ordinal y métricas."""

import unittest

import numpy as np
import pandas as pd
from scipy.optimize import approx_fprime

from sbs_clasificaciones.evaluacion import metricas
from sbs_clasificaciones.evaluacion.validacion import particion
from sbs_clasificaciones.modelos.catalogo import pesos_clase
from sbs_clasificaciones.modelos.ordinal import RegresionLogisticaOrdinal
from sbs_clasificaciones.variables import financieras, historial
from sbs_clasificaciones.variables.historial import BAJA, MANTIENE, SUBE

P = lambda s: pd.Period(s, "M")


def calificaciones_sinteticas() -> pd.DataFrame:
    filas = []
    periodos = historial.periodos_semestrales(P("2018-03"), P("2021-03"))
    niveles = {("E1", "C1"): [2, 2, 3, 3, 4, 4, 4], ("E1", "C2"): [2, 2, 2, 3, 3, 3, 3],
               ("E2", "C1"): [5, 5, 5, 4, 4, 4, 4]}
    for (ent, cla), serie in niveles.items():
        for p, n in zip(periodos, serie):
            filas.append({"periodo": p, "entidad": ent, "clasificadora": cla, "tipo_entidad": "Banco",
                          "categoria": "X", "nivel": float(n), "cambio": "mantiene"})
    return pd.DataFrame(filas)


class TestSinFugaTemporal(unittest.TestCase):
    def test_historial_no_depende_del_futuro(self):
        cal = calificaciones_sinteticas()
        objetivo = P("2020-03")
        base = historial.construir(cal, [objetivo])
        alterado = cal.copy()
        futuro = alterado["periodo"] >= objetivo
        alterado.loc[futuro, "nivel"] = 11.0                 # cambia el objetivo y todo lo posterior
        nuevo = historial.construir(alterado, [objetivo])
        variables = ["nivel_previo", "delta_1", "delta_2", "delta_3_semestres", "cambios_ultimos_3",
                     "semestres_sin_cambio", "antiguedad_par", "nivel_otras", "dif_vs_otras",
                     "delta_otras_1", "tasa_cambio_clasificadora", "pct_bajas_sistema"]
        pd.testing.assert_frame_equal(base[variables], nuevo[variables])
        self.assertFalse(base["movimiento"].equals(nuevo["movimiento"]))   # el objetivo sí cambia

    def test_variables_concretas(self):
        df = historial.construir(calificaciones_sinteticas(), [P("2020-03")]).set_index(["entidad", "clasificadora"])
        e1c1 = df.loc[("E1", "C1")]
        # B = 2019-09: niveles 2,2,3,3 hasta B -> objetivo 2020-03 = 3
        self.assertEqual(e1c1["nivel_previo"], 3)
        self.assertEqual(e1c1["delta_1"], 0)
        self.assertEqual(e1c1["delta_2"], 1)
        self.assertEqual(e1c1["semestres_sin_cambio"], 1)
        self.assertEqual(e1c1["nivel_otras"], 3)            # C2 en 2019-09
        self.assertEqual(e1c1["movimiento"], BAJA)          # 3 -> 4 (nivel mayor = peor)
        self.assertEqual(df.loc[("E2", "C1"), "movimiento"], MANTIENE)

    def test_boletin_usa_solo_el_corte(self):
        ind = pd.DataFrame({
            "periodo": [P("2020-05"), P("2020-11"), P("2020-11")],
            "entidad": ["E1", "E1", "__SISTEMA_BANCA_MULTIPLE__"],
            "variable": [financieras.INDICADORES["roe"]] * 3, "valor": [10.0, 99.0, 12.0],
        })
        bal = pd.DataFrame(columns=["periodo", "entidad", "variable", "moneda", "valor"])
        f = financieras.construir(ind, bal, [P("2020-05")])
        self.assertEqual(f.loc[f["entidad"] == "E1", "roe"].tolist(), [10.0])

    def test_particion_walk_forward(self):
        df = pd.DataFrame({"periodo": [P("2019-03"), P("2019-09"), P("2020-03"), P("2020-09")],
                           "uso": ["entrenamiento"] * 4})
        train, test = particion(df, P("2020-03"))
        self.assertEqual(train["periodo"].max(), P("2019-09"))
        self.assertEqual(test["periodo"].unique().tolist(), [P("2020-03")])


class TestOrdinal(unittest.TestCase):
    def test_gradiente_analitico(self):
        rng = np.random.default_rng(1)
        X = rng.normal(size=(200, 3))
        y = np.digitize(X @ np.array([1.0, -0.5, 0.2]) + rng.logistic(size=200), [-1, 1.5])
        w = rng.uniform(0.5, 2.0, size=200)
        modelo = RegresionLogisticaOrdinal()
        params = np.array([0.3, -0.2, 0.1, -0.8, np.log(2.0)])
        args = (X, y, w, 3, 0.5)
        _, analitico = modelo._objetivo(params, *args)
        numerico = approx_fprime(params, lambda p: modelo._objetivo(p, *args)[0], 1e-6)
        np.testing.assert_allclose(analitico, numerico, rtol=1e-4, atol=1e-3)

    def test_recupera_signos(self):
        rng = np.random.default_rng(0)
        X = rng.normal(size=(800, 3))
        y = np.digitize(X @ np.array([1.5, -1.0, 0.0]) + rng.logistic(size=800), [-1.5, 1.5])
        m = RegresionLogisticaOrdinal(C=100).fit(X, y)
        self.assertGreater(m.coef_[0], 1.0)
        self.assertLess(m.coef_[1], -0.6)
        self.assertLess(abs(m.coef_[2]), 0.3)
        np.testing.assert_allclose(m.predict_proba(X).sum(axis=1), 1.0)


class TestMetricas(unittest.TestCase):
    def test_persistencia_no_detecta_cambios(self):
        y = np.array([BAJA, MANTIENE, MANTIENE, SUBE])
        pred = np.full(4, MANTIENE)
        m = metricas.calcular(y, pred, None, np.array([3, 3, 3, 3]), np.array([4, 3, 3, 2]))
        self.assertEqual(m["deteccion_cambios"], 0.0)
        self.assertEqual(m["exactitud_categoria"], 0.5)
        self.assertAlmostEqual(m["f1_macro"], (2 / 3) / 3)

    def test_nivel_predicho(self):
        np.testing.assert_array_equal(metricas.nivel_predicho(np.array([0, 5, 12]), np.array([SUBE, BAJA, BAJA])),
                                      [0, 6, 12])

    def test_pesos_clase(self):
        y = np.array([0, 1, 1, 1, 1, 1, 2])
        self.assertTrue(np.allclose(pesos_clase(y, 0.0), 1.0))
        w = pesos_clase(y, 1.0)
        self.assertAlmostEqual(w[y == 0].sum(), w[y == 1].sum())


if __name__ == "__main__":
    unittest.main()
