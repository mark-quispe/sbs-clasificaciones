import unittest

import pandas as pd

from sbs_clasificaciones.periodos import (
    periodo_boletin_desde_archivo,
    periodo_semestral_desde_archivo,
    ventana_informacion,
)
from sbs_clasificaciones.texto import (
    codigo,
    fecha_en_etiqueta,
    normalizar_entidad,
    normalizar_etiqueta,
    tiene_sucursales_exterior,
)


class TestPeriodos(unittest.TestCase):
    def test_nombres_de_archivo(self):
        self.assertEqual(periodo_semestral_desde_archivo("Data/x/septiembre2025.xls"), pd.Period("2025-09", "M"))
        self.assertEqual(periodo_semestral_desde_archivo("marzo2012.xls"), pd.Period("2012-03", "M"))
        self.assertEqual(periodo_boletin_desde_archivo("BM-00101-jn2016.XLS"), pd.Period("2016-06", "M"))
        self.assertEqual(periodo_boletin_desde_archivo("BM-00101-jl2016.XLS"), pd.Period("2016-07", "M"))
        with self.assertRaises(ValueError):
            periodo_semestral_desde_archivo("junio2020.xls")

    def test_ventana_septiembre_2026(self):
        v = ventana_informacion(pd.Period("2026-09", "M"), rezago_boletin_meses=4)
        self.assertEqual(v.semestral_previo, pd.Period("2026-03", "M"))
        self.assertEqual(v.ultimo_boletin, pd.Period("2026-05", "M"))
        self.assertTrue(v.boletin_admisible(pd.Period("2026-05", "M")))
        self.assertFalse(v.boletin_admisible(pd.Period("2026-06", "M")))
        self.assertFalse(v.semestral_admisible(pd.Period("2026-09", "M")))

    def test_ventana_marzo_usa_noviembre_previo(self):
        v = ventana_informacion(pd.Period("2020-03", "M"), rezago_boletin_meses=4)
        self.assertEqual(v.semestral_previo, pd.Period("2019-09", "M"))
        self.assertEqual(v.ultimo_boletin, pd.Period("2019-11", "M"))

    def test_ventana_rechaza_mes_no_semestral(self):
        with self.assertRaises(ValueError):
            ventana_informacion(pd.Period("2026-06", "M"), 4)


class TestTexto(unittest.TestCase):
    def test_grafias_de_un_mismo_banco(self):
        for nombre in ("B. BBVA Perú*", "Banco BBVA Perú", "B. BBVA  Perú"):
            self.assertEqual(normalizar_entidad(nombre), "b. bbva peru")
        self.assertEqual(normalizar_entidad("Alfin Banco*** 1/"), "alfin banco")
        self.assertEqual(normalizar_entidad("Deutsche Bank Perù"), "deutsche bank peru")

    def test_sucursales_en_el_exterior(self):
        for nombre in ("Interbank \n(con sucursales en el exterior)",
                       "Interbank Perú con Sucursales en el Exterior",
                       "Total Banca Múltiple Incluye Sucursales en el Exterior"):
            self.assertTrue(tiene_sucursales_exterior(nombre))
            self.assertNotIn("sucursales", normalizar_entidad(nombre))
        self.assertEqual(normalizar_entidad("Total Banca Múltiple (con sucursales en el exterior) 1/"),
                         "total banca multiple")
        self.assertFalse(tiene_sucursales_exterior("Interbank"))

    def test_etiquetas(self):
        e = "Ratio de Capital Global (al 31/07/2025)"
        self.assertEqual(normalizar_etiqueta(e), "ratio de capital global")
        self.assertEqual(fecha_en_etiqueta(e), (2025, 7))
        self.assertIsNone(fecha_en_etiqueta("Provisiones / Créditos Atrasados"))
        self.assertEqual(codigo("Créditos Atrasados (criterio SBS)* / Créditos Directos"),
                         "creditos_atrasados_criterio_sbs_creditos_directos")
        # "S/." y "S/" producen el mismo código
        self.assertEqual(codigo("Créditos Directos / Personal ( S/. miles )"),
                         codigo("Créditos Directos / Personal ( S/ Miles )"))


if __name__ == "__main__":
    unittest.main()
