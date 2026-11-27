# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Pruebas de parseo de las fuentes.

El caso crítico: **el orden de las columnas del CSV del SMN cambia entre
estaciones**. Veracruz trae temperatura, precipitación y humedad primero;
Sacrificios trae dirección y rapidez de viento primero. Un parser que asuma
índices fijos lee 22 °C como "dirección 22°" y 65 % de humedad como
"65 km/h" — exactamente el error que se cometió y que estas pruebas blindan.
"""

from __future__ import annotations

import unittest

from simmop.fuentes.mediport import REFERER  # noqa: F401  (importa el módulo)
from simmop.fuentes.smn_sivea import _clasifica

#: Encabezado real de Isla Sacrificios (viento primero).
CABECERA_SACRIFICIOS = [
    "Fecha Local", "Fecha UTC",
    "Dirección del Viento (grados)", "Dirección de ráfaga (grados)",
    "Rapidez de viento (km/h)", "Rapidez de ráfaga (km/h)",
    "Temperatura del Aire (°C)", "Humedad relativa (%)",
    "Presión Atmosférica (hpa)", "Precipitación (mm)",
]

#: Encabezado real de Veracruz ESMA (temperatura y humedad primero).
CABECERA_VERACRUZ = [
    "Fecha Local", "Fecha UTC",
    "Temperatura del Aire (°C)", "Precipitación (mm)",
    "Humedad relativa (%)", "Presión Atmosférica (hpa)",
    "Radiación Solar (W/m²)", "Dirección del Viento (grados)",
    "Rapidez de viento (km/h)", "Dirección de ráfaga (grados)",
    "Rapidez de ráfaga (km/h)",
]


class TestClasificacionColumnas(unittest.TestCase):
    def test_sacrificios(self):
        """Con viento primero, el índice 4 debe ser velocidad de viento."""
        mapeo = {c: _clasifica(c) for c in CABECERA_SACRIFICIOS}
        self.assertEqual(mapeo["Rapidez de viento (km/h)"], ("viento_kmh", "km/h"))
        self.assertEqual(mapeo["Dirección del Viento (grados)"], ("dir_viento_deg", "deg"))
        self.assertEqual(mapeo["Temperatura del Aire (°C)"], ("temp_c", "C"))

    def test_veracruz(self):
        """Con temperatura primero, el índice 2 NO es dirección."""
        mapeo = {c: _clasifica(c) for c in CABECERA_VERACRUZ}
        self.assertEqual(mapeo["Temperatura del Aire (°C)"], ("temp_c", "C"))
        self.assertEqual(mapeo["Humedad relativa (%)"], ("humedad_pct", "%"))
        self.assertEqual(mapeo["Rapidez de viento (km/h)"], ("viento_kmh", "km/h"))

    def test_direccion_no_se_confunde_con_racha(self):
        """'dirección de ráfaga' no debe clasificarse como dirección de viento."""
        self.assertEqual(_clasifica("Dirección de ráfaga (grados)"),
                         ("dir_racha_deg", "deg"))
        self.assertEqual(_clasifica("Rapidez de ráfaga (km/h)"),
                         ("racha_kmh", "km/h"))

    def test_columnas_ignoradas(self):
        self.assertIsNone(_clasifica("Fecha Local"))
        self.assertIsNone(_clasifica("Fecha UTC"))

    def test_mismo_mapeo_en_columnas_compartidas(self):
        """Una misma columna se clasifica igual sin importar el orden del CSV."""
        a = {c: _clasifica(c) for c in CABECERA_SACRIFICIOS if _clasifica(c)}
        b = {c: _clasifica(c) for c in CABECERA_VERACRUZ if _clasifica(c)}
        comunes = set(a) & set(b)
        self.assertTrue(comunes, "no hay columnas en común")
        for columna in comunes:
            self.assertEqual(a[columna], b[columna], f"discrepa en '{columna}'")

    def test_veracruz_trae_radiacion_y_sacrificios_no(self):
        """Las estaciones no reportan el mismo conjunto de variables."""
        a = {c for c in CABECERA_SACRIFICIOS if _clasifica(c)}
        b = {c for c in CABECERA_VERACRUZ if _clasifica(c)}
        self.assertIn("Radiación Solar (W/m²)", b)
        self.assertNotIn("Radiación Solar (W/m²)", a)


class TestLecturaPorIndiceVsNombre(unittest.TestCase):
    """Demuestra el error que se evita."""

    FILA_SACRIFICIOS = ["2026-11-26 19:45:00", "2026-11-27 01:45:00",
                        "310.0", "312.0", "30.6", "38.9",
                        "21.6", "77", "1022.6", "0"]
    FILA_VERACRUZ = ["2026-11-26 20:30:00", "2026-11-27 02:30:00",
                     "20.7", "0", "70", "1021.5", "",
                     "335.0", "13.68", "28.0", "29.16"]

    def _por_nombre(self, cabecera, fila, columna):
        variable = _clasifica(columna)
        self.assertIsNotNone(variable, f"columna no clasificada: {columna}")
        return float(fila[cabecera.index(columna)])

    def test_sacrificios_por_nombre(self):
        self.assertEqual(self._por_nombre(CABECERA_SACRIFICIOS,
                                          self.FILA_SACRIFICIOS,
                                          "Rapidez de viento (km/h)"), 30.6)
        self.assertEqual(self._por_nombre(CABECERA_SACRIFICIOS,
                                          self.FILA_SACRIFICIOS,
                                          "Dirección del Viento (grados)"), 310.0)

    def test_veracruz_por_nombre(self):
        self.assertEqual(self._por_nombre(CABECERA_VERACRUZ, self.FILA_VERACRUZ,
                                          "Rapidez de viento (km/h)"), 13.68)
        self.assertEqual(self._por_nombre(CABECERA_VERACRUZ, self.FILA_VERACRUZ,
                                          "Dirección del Viento (grados)"), 335.0)

    def test_el_indice_fijo_mentiria(self):
        """Leer por índice en Veracruz devuelve 20.7 (temperatura), no 335 (dirección)."""
        self.assertEqual(float(self.FILA_VERACRUZ[2]), 20.7)   # temperatura, no dirección
        self.assertEqual(self._por_nombre(CABECERA_VERACRUZ, self.FILA_VERACRUZ,
                                          "Dirección del Viento (grados)"), 335.0)


if __name__ == "__main__":
    unittest.main()
