"""Pruebas de integración sobre archivos reales de Data/ (se omiten si no están)."""

import unittest

from sbs_clasificaciones.config import cargar_config
from sbs_clasificaciones.entidades import SISTEMA_BANCA_MULTIPLE, ResolutorEntidades
from sbs_clasificaciones.fuentes import boletin, semestral
from sbs_clasificaciones.fuentes.formato import HTML, XLS_BIFF, XLSX, detectar_formato

CFG = cargar_config()
SEM_2026 = CFG.rutas.semestrales / "2026" / "marzo2026.xls"
BOL_BIFF = CFG.rutas.boletines / "2016" / "BM-00101-ab2016.XLS"
BOL_XLSX = CFG.rutas.boletines / "2026" / "BM-00101-my2026.XLS"


@unittest.skipUnless(SEM_2026.exists() and BOL_BIFF.exists() and BOL_XLSX.exists(), "Data/ no disponible")
class TestFuentesReales(unittest.TestCase):
    def test_formato_real(self):
        self.assertEqual(detectar_formato(SEM_2026), HTML)
        self.assertEqual(detectar_formato(BOL_BIFF), XLS_BIFF)
        self.assertEqual(detectar_formato(BOL_XLSX), XLSX)

    def test_reporte_semestral(self):
        df, cabecera = semestral.leer_reporte(SEM_2026)
        self.assertEqual(cabecera[:2], ["Tipo de Entidad", "Entidad"])
        self.assertEqual(len(cabecera), 8)
        self.assertEqual(df["entidad"].nunique(), 79)
        self.assertTrue(set(df["categoria"]) <= set(CFG.categorias) | set(CFG.especiales))
        self.assertTrue(set(df["cambio"]) <= {"sube", "baja", "mantiene"})

    def test_boletines_ambos_formatos_mapean_todos_los_bancos(self):
        resolutor = ResolutorEntidades.desde_csv(CFG.rutas.alias_entidades)
        for ruta in (BOL_BIFF, BOL_XLSX):
            grillas = boletin.leer_libro(ruta)
            cat = boletin.catalogar_libro(ruta, grillas)
            hoja = boletin.buscar_hoja(cat, CFG.hojas_boletin["indicadores"])
            t = resolutor.aplicar(boletin.leer_tabla_por_entidad(grillas[hoja]))
            self.assertFalse(t["entidad"].isna().any(), t.loc[t["entidad"].isna(), "entidad_original"].unique())
            self.assertIn(SISTEMA_BANCA_MULTIPLE, set(t["entidad"]))
            self.assertGreaterEqual(t["entidad"].nunique(), 17)
            self.assertFalse(t.duplicated(["entidad", "etiqueta"]).any())


if __name__ == "__main__":
    unittest.main()
