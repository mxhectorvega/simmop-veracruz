# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Pruebas del control de calidad.

El caso que originó el filtro está tomado de producción: el reporte CSV del
SMN entregó una fila con `Presión Atmosférica = 0` entre valores buenos. Sin
filtro, ese 0 entra a la media aritmética y la arrastra.
"""

from __future__ import annotations

import unittest

from simmop.calidad import Bitacora, validar
from simmop import config


class TestValidar(unittest.TestCase):
    def test_presion_cero_se_rechaza(self):
        """El caso real: celda vacía serializada como 0."""
        self.assertFalse(validar("presion_hpa", 0))
        self.assertFalse(validar("presion_hpa", 0.0))

    def test_presion_valida(self):
        self.assertTrue(validar("presion_hpa", 1022.4))
        self.assertTrue(validar("presion_hpa", 900))
        self.assertTrue(validar("presion_hpa", 1100))

    def test_viento(self):
        self.assertTrue(validar("viento_kmh", 0))
        self.assertTrue(validar("viento_kmh", 120))
        self.assertFalse(validar("viento_kmh", 300))
        self.assertFalse(validar("viento_kmh", -1))

    def test_direccion(self):
        self.assertTrue(validar("dir_viento_deg", 0))
        self.assertTrue(validar("dir_viento_deg", 360))
        self.assertFalse(validar("dir_viento_deg", 400))

    def test_humedad(self):
        self.assertTrue(validar("humedad_pct", 0))
        self.assertTrue(validar("humedad_pct", 100))
        self.assertFalse(validar("humedad_pct", 101))

    def test_variable_sin_rango_no_se_filtra(self):
        """Una variable no declarada se acepta: no se inventa un límite."""
        self.assertTrue(validar("variable_desconocida", 12345))

    def test_no_numerico(self):
        self.assertFalse(validar("temp_c", "n/d"))
        self.assertFalse(validar("temp_c", None))

    def test_todas_las_variables_tienen_rango(self):
        """Toda variable que el sistema persiste debe tener rango declarado."""
        usadas = {
            "viento_kmh", "racha_kmh", "viento_ms", "racha_ms",
            "dir_viento_deg", "dir_racha_deg", "temp_c", "humedad_pct",
            "presion_hpa", "precip_mm", "radiacion_wm2", "nivel_mar_m",
            "nivel_mar_flotador_m", "ola_sig_m", "swell_m", "periodo_s",
            "dir_ola_deg", "nubosidad_pct",
        }
        faltantes = usadas - set(config.RANGOS)
        self.assertFalse(faltantes, f"sin rango declarado: {sorted(faltantes)}")


class TestBitacora(unittest.TestCase):
    def test_acumula_y_resume(self):
        b = Bitacora()
        b.anota("VERACRUZ_SMN", "presion_hpa", 0.0, "reporte:VERACRUZ_SMN",
                "2026-11-26 21:10:00", "fuera de rango fisico 900-1100")
        self.assertEqual(len(b), 1)
        self.assertIn("VERACRUZ_SMN/presion_hpa=0", b.resumen())

    def test_limpia(self):
        b = Bitacora()
        b.anota("X", "temp_c", 99, "f", "t", "m")
        b.limpia()
        self.assertEqual(len(b), 0)


if __name__ == "__main__":
    unittest.main()
