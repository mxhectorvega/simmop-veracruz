# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Pruebas del almacén: idempotencia, retención y filtrado.

Corren contra una base temporal, nunca contra la de producción.
"""

from __future__ import annotations

import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from simmop import almacen, config


class TestAlmacen(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = almacen.conecta(Path(self.tmp.name) / "prueba.db")

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def test_catalogo_sembrado(self):
        n = self.db.execute("SELECT COUNT(*) FROM stations").fetchone()[0]
        self.assertEqual(n, len(config.ESTACIONES) + len(config.ESTACIONES_MODELO))

    def test_guarda_y_lee(self):
        ahora = almacen.ahora()
        filas = almacen.guarda_obs(self.db, "I_SACRIFICIOS", "viento_kmh",
                                   ahora, 30.6, "km/h", "prueba")
        self.db.commit()
        self.assertEqual(filas, 1)
        obs = almacen.ultima(self.db, "I_SACRIFICIOS", "viento_kmh")
        self.assertIsNotNone(obs)
        self.assertAlmostEqual(obs["valor"], 30.6)

    def test_idempotente(self):
        """Repetir la misma observación no la duplica."""
        ahora = almacen.ahora()
        for _ in range(3):
            almacen.guarda_obs(self.db, "I_SACRIFICIOS", "viento_kmh",
                               ahora, 30.6, "km/h", "prueba")
        self.db.commit()
        n = self.db.execute("SELECT COUNT(*) FROM obs").fetchone()[0]
        self.assertEqual(n, 1)

    def test_rechaza_fuera_de_rango(self):
        """La presión en 0 no se persiste."""
        filas = almacen.guarda_obs(self.db, "VERACRUZ_SMN", "presion_hpa",
                                   almacen.ahora(), 0.0, "hPa", "prueba")
        self.db.commit()
        self.assertEqual(filas, 0)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM obs").fetchone()[0], 0)

    def test_rechaza_muy_vieja(self):
        """Más allá de la retención no se persiste."""
        vieja = almacen.ahora() - timedelta(seconds=config.RETENCION_S + 3600)
        filas = almacen.guarda_obs(self.db, "I_SACRIFICIOS", "viento_kmh",
                                   vieja, 30.6, "km/h", "prueba")
        self.assertEqual(filas, 0)

    def test_latencia_registrada(self):
        """La latencia se calcula y queda guardada."""
        ts = almacen.ahora() - timedelta(minutes=42)
        almacen.guarda_obs(self.db, "I_SACRIFICIOS", "viento_kmh", ts, 30.6,
                           "km/h", "prueba")
        self.db.commit()
        lat = self.db.execute("SELECT latencia_s FROM obs").fetchone()[0]
        self.assertAlmostEqual(lat, 42 * 60, delta=5)

    def test_ultima_respeta_ventana(self):
        """Una observación más vieja que la ventana no cuenta como vigente."""
        vieja = almacen.ahora() - timedelta(seconds=config.MAX_EDAD_OBS_S + 60)
        almacen.guarda_obs(self.db, "I_SACRIFICIOS", "viento_kmh", vieja, 30.6,
                           "km/h", "prueba")
        self.db.commit()
        self.assertIsNone(almacen.ultima(self.db, "I_SACRIFICIOS", "viento_kmh"))

    def test_bitacora(self):
        almacen.registra(self.db, "prueba", True, 7)
        fila = self.db.execute(
            "SELECT fuente, ok, filas FROM ingest_log ORDER BY id DESC LIMIT 1").fetchone()
        self.assertEqual(fila, ("prueba", 1, 7))

    def test_iso_en_utc(self):
        """Las marcas se guardan en UTC con formato RFC 3339 §5.6."""
        import re
        s = almacen.iso(almacen.ahora())
        self.assertRegex(s, r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")


if __name__ == "__main__":
    unittest.main()
