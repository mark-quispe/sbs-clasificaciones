"""Parser de tablas "por empresa bancaria" sobre grillas sintéticas que
reproducen los casos difíciles observados en los boletines reales."""

import datetime as dt
import unittest

import numpy as np
import pandas as pd

from sbs_clasificaciones.entidades import ResolutorEntidades, preferir_con_sucursales
from sbs_clasificaciones.fuentes.boletin import fecha_corte_hoja, leer_tabla_por_entidad, titulo_hoja


def grilla(filas: dict[int, dict[int, object]], n_filas: int, n_cols: int) -> pd.DataFrame:
    g = pd.DataFrame(np.full((n_filas, n_cols), np.nan, dtype=object))
    for i, celdas in filas.items():
        for c, v in celdas.items():
            g.iat[i, c] = v
    return g


TITULO_IND = "Indicadores Financieros por Empresa Bancaria"
TITULO_BAL = "Balance General por Empresa Bancaria"


def grilla_indicadores() -> pd.DataFrame:
    # Dos bloques horizontales: etiquetas en col 0 y col 3; cabecera de GNB en dos líneas.
    return grilla({
        0: {0: "Volver al Índice"},
        1: {0: TITULO_IND, 3: TITULO_IND},
        2: {0: dt.datetime(2025, 8, 31), 3: dt.datetime(2025, 8, 31)},
        5: {1: "B. Uno", 2: "B. GNB", 4: "Mibanco", 5: "Total Banca Múltiple"},
        6: {2: "HSBC Bank Perú"},
        8: {0: "SOLVENCIA", 3: "SOLVENCIA"},
        9: {0: "Ratio de Capital Global (al 31/07/2025)", 1: 15.0, 2: 14.0,
            3: "Ratio de Capital Global (al 31/07/2025)", 4: 12.0, 5: 13.0},
        10: {0: "Provisiones / Créditos Atrasados", 1: 150.0, 2: "-",
             3: "Provisiones / Créditos Atrasados", 4: 0, 5: 160.0},
        12: {0: "Nota: la definición de los indicadores...", 3: "Nota: la definición..."},
    }, 13, 6)


def grilla_balance() -> pd.DataFrame:
    # Bancos con sub-columnas MN/ME/TOTAL, dos bloques horizontales (col 0 y col 4)
    # y dos bloques verticales (Activo / Pasivo). "Disponible" (fila 11) viene sin
    # sangría bajo RENDIMIENTOS POR COBRAR, como en la fuente real.
    filas = {
        1: {0: TITULO_BAL, 4: TITULO_BAL},
        5: {0: "Activo", 1: "Banco Uno", 4: "Activo", 5: "Banco Dos"},
        6: {1: "MN", 2: "ME", 3: "TOTAL", 5: "MN", 6: "ME", 7: "TOTAL"},
        14: {0: TITULO_BAL, 4: TITULO_BAL},
        16: {0: "Pasivo", 1: "Banco Uno", 4: "Pasivo", 5: "Banco de Dos"},
        17: {1: "MN", 2: "ME", 3: "TOTAL", 5: "MN", 6: "ME", 7: "TOTAL"},
    }
    cuentas = {8: "DISPONIBLE", 9: "   Caja", 10: "RENDIMIENTOS POR COBRAR", 11: "Disponible",
               12: "    Fondos Interbancarios", 18: "OBLIGACIONES CON EL PÚBLICO"}
    for i, etq in cuentas.items():
        filas[i] = {0: etq, 1: i * 1.0, 2: i * 2.0, 3: i * 3.0, 4: etq, 5: i * 10.0, 6: i * 20.0, 7: i * 30.0}
    return grilla(filas, 19, 8)


class TestTablaPorEntidad(unittest.TestCase):
    def test_titulo_y_fecha(self):
        g = grilla_indicadores()
        self.assertEqual(titulo_hoja(g), TITULO_IND)
        self.assertEqual(fecha_corte_hoja(g), pd.Timestamp("2025-08-31"))

    def test_indicadores_dos_bloques_y_cabecera_en_dos_lineas(self):
        t = leer_tabla_por_entidad(grilla_indicadores(), TITULO_IND)
        rcg = t[t["etiqueta"].str.startswith("Ratio")]
        self.assertEqual(sorted(rcg["entidad_original"]),
                         ["B. GNB HSBC Bank Perú", "B. Uno", "Mibanco", "Total Banca Múltiple"])
        self.assertEqual(set(rcg["seccion"]), {"SOLVENCIA"})
        self.assertTrue(rcg["moneda"].isna().all())
        # "-" no es un valor; el cero sí.
        prov = t[t["etiqueta"].str.startswith("Provisiones")].set_index("entidad_original")["valor"]
        self.assertNotIn("B. GNB HSBC Bank Perú", prov.index)
        self.assertEqual(prov["Mibanco"], 0.0)
        # Las notas al pie no generan registros.
        self.assertFalse(t["etiqueta"].str.startswith("Nota").any())

    def test_balance_monedas_bloques_y_rutas(self):
        t = leer_tabla_por_entidad(grilla_balance(), TITULO_BAL)
        self.assertEqual(set(t["bloque"]), {"Activo", "Pasivo"})
        self.assertEqual(set(t["moneda"]), {"MN", "ME", "TOTAL"})
        uno = t[(t["entidad_original"] == "Banco Uno") & (t["bloque"] == "Activo")]
        self.assertEqual(len(uno), 5 * 3)
        caja_total = uno[(uno["ruta_etiqueta"] == "DISPONIBLE > Caja") & (uno["moneda"] == "TOTAL")]["valor"]
        self.assertEqual(caja_total.tolist(), [27.0])
        self.assertEqual(
            sorted(uno["ruta_etiqueta"].unique()),
            ["DISPONIBLE", "DISPONIBLE > Caja", "RENDIMIENTOS POR COBRAR",
             "RENDIMIENTOS POR COBRAR > Disponible", "RENDIMIENTOS POR COBRAR > Fondos Interbancarios"])
        self.assertFalse(t.duplicated(["bloque", "ruta_etiqueta", "entidad_original", "moneda"]).any())
        # La cabecera del bloque Pasivo puede usar otra grafía del mismo banco.
        self.assertIn("Banco de Dos", set(t.loc[t["bloque"] == "Pasivo", "entidad_original"]))


class TestEntidades(unittest.TestCase):
    def test_resolutor(self):
        r = ResolutorEntidades({"b. continental": "BBVA", "b. bbva peru": "BBVA", "interbank": "INTERBANK"})
        self.assertEqual(r.resolver("Banco Continental"), "BBVA")
        self.assertEqual(r.resolver("B. BBVA Perú*"), "BBVA")
        self.assertEqual(r.resolver("Interbank Perú con Sucursales en el Exterior"), None)
        self.assertEqual(r.resolver("Interbank (con sucursales en el exterior)"), "INTERBANK")

    def test_preferir_con_sucursales_solo_descarta_gemelas(self):
        df = pd.DataFrame({
            "periodo": ["2020-01"] * 4, "id_entidad": ["BCP", "BCP", "X", "X"],
            "variable": ["v"] * 4, "moneda": ["TOTAL"] * 4,
            "con_sucursales": [True, False, False, False], "valor": [1.0, 2.0, 3.0, 4.0],
        })
        conservadas, descartadas = preferir_con_sucursales(df, ["periodo", "id_entidad", "variable", "moneda"])
        self.assertEqual(descartadas["valor"].tolist(), [2.0])
        # La colisión de X (sin gemela con sucursales) no se oculta: queda para la auditoría.
        self.assertEqual(conservadas["valor"].tolist(), [1.0, 3.0, 4.0])


if __name__ == "__main__":
    unittest.main()
