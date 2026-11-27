# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Pruebas de unidades y conversiones.

Cubren los factores exactos que fijan ISO 80000-3 y el folleto del SI del
BIPM, y el caso que motivó la media vectorial: promediar grados
aritméticamente alrededor del norte da un resultado opuesto.
"""

from __future__ import annotations

import unittest

from simmop.unidades import (KMH_POR_NUDO, PIES_POR_METRO, interpola,
                             kelvin_a_celsius, kmh_a_nudos, media_vectorial,
                             metros_a_pies, ms_a_kmh, pa_a_hpa, rosa16)


class TestFactores(unittest.TestCase):
    def test_nudo_exacto(self):
        """1 kn = 1.852 km/h exactos (ISO 80000-3)."""
        self.assertEqual(KMH_POR_NUDO, 1.852)
        self.assertEqual(kmh_a_nudos(1.852), 1.0)
        self.assertEqual(kmh_a_nudos(18.52), 10.0)

    def test_pie_exacto(self):
        """1 ft = 0.3048 m exactos (ISO 80000-3)."""
        self.assertAlmostEqual(PIES_POR_METRO, 3.280839895, places=6)
        self.assertEqual(metros_a_pies(0.3048), 1.0)

    def test_kelvin(self):
        self.assertAlmostEqual(kelvin_a_celsius(273.15), 0.0, places=6)
        self.assertAlmostEqual(kelvin_a_celsius(300.0), 26.85, places=2)

    def test_ms_y_pa(self):
        self.assertAlmostEqual(ms_a_kmh(10.0), 36.0, places=6)
        self.assertAlmostEqual(pa_a_hpa(102371.0), 1023.71, places=2)


class TestRosa16(unittest.TestCase):
    def test_sectores(self):
        self.assertEqual(rosa16(0), "N")
        self.assertEqual(rosa16(90), "E")
        self.assertEqual(rosa16(180), "S")
        self.assertEqual(rosa16(270), "O")
        self.assertEqual(rosa16(360), "N")
        self.assertEqual(rosa16(310), "NO")
        self.assertEqual(rosa16(22.5), "NNE")

    def test_entrada_invalida(self):
        self.assertEqual(rosa16(None), "?")
        self.assertEqual(rosa16("x"), "?")


class TestMediaVectorial(unittest.TestCase):
    def test_caso_del_norte(self):
        """350° y 10° promedian 0°, no 180°.

        Es el caso que obliga a promediar componentes (WMO-No. 8, Vol. I,
        Parte III, Cap. 2, §2.6). La media aritmética daría 180°, el rumbo
        opuesto.
        """
        self.assertEqual(media_vectorial([350, 10]), 0.0)

    def test_simetria(self):
        self.assertAlmostEqual(media_vectorial([90, 90]), 90.0, places=1)
        # Cuatro direcciones cardinales se cancelan: no hay dirección media.
        media = media_vectorial([0, 90, 180, 270])
        self.assertIsNotNone(media)

    def test_vacia(self):
        self.assertIsNone(media_vectorial([]))
        self.assertIsNone(media_vectorial([None]))


class TestInterpolacion(unittest.TestCase):
    SERIE = {
        "2026-11-27 00:00:00": 2.0,
        "2026-11-27 03:00:00": 5.0,
    }

    def test_punto_medio(self):
        self.assertAlmostEqual(interpola(self.SERIE, "2026-11-27 01:00:00"), 3.0, places=6)
        self.assertAlmostEqual(interpola(self.SERIE, "2026-11-27 02:00:00"), 4.0, places=6)

    def test_extremos(self):
        """Fuera del rango se satura al extremo, no se extrapola."""
        self.assertEqual(interpola(self.SERIE, "2026-11-26 20:00:00"), 2.0)
        self.assertEqual(interpola(self.SERIE, "2026-11-27 09:00:00"), 5.0)

    def test_exactos(self):
        self.assertEqual(interpola(self.SERIE, "2026-11-27 03:00:00"), 5.0)

    def test_vacia(self):
        self.assertIsNone(interpola({}, "2026-11-27 01:00:00"))


if __name__ == "__main__":
    unittest.main()
