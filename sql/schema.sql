-- SIMMOP Veracruz — esquema de datos
-- SPDX-License-Identifier: MIT
-- SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
--
-- SQLite con WAL. Una sola base local, sin servidor.
-- Marcas de tiempo en UTC, formato ISO 8601 / RFC 3339 §5.6 (segundos).
-- Coordenadas en EPSG:4326 (WGS 84), grados decimales.

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- Catálogo de estaciones. `tipo` distingue medición de modelo.
CREATE TABLE IF NOT EXISTS stations (
  id        TEXT PRIMARY KEY,        -- clave interna (I_SACRIFICIOS, WINDY_MAR, ...)
  nombre    TEXT NOT NULL,
  red       TEXT NOT NULL,           -- SEMAR, SMN, UNAM, IOC, MODELO
  tipo      TEXT,                    -- METEOROLOGICA, OCEANOGRAFICA, MAREOGRAFICA, FORECAST
  lat       REAL,                    -- grados decimales, EPSG:4326
  lon       REAL,
  altitud_m REAL,
  activo    INTEGER NOT NULL DEFAULT 1
);

-- Observaciones: una fila por variable y medición.
-- La clave única hace la ingesta idempotente y `fuente` guarda el endpoint
-- exacto, para que la latencia y el origen sean auditables.
CREATE TABLE IF NOT EXISTS obs (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  station_id TEXT NOT NULL REFERENCES stations(id),
  variable   TEXT NOT NULL,
  ts_obs_utc TEXT NOT NULL,          -- instante de la medición (UTC)
  valor      REAL,
  unidad     TEXT,
  fuente     TEXT NOT NULL,          -- endpoint exacto de origen
  ts_ingesta TEXT NOT NULL,          -- instante de captura (UTC)
  latencia_s INTEGER,                -- ts_ingesta - ts_obs_utc
  UNIQUE(station_id, variable, ts_obs_utc, fuente)
);
CREATE INDEX IF NOT EXISTS idx_obs_est_var_ts ON obs(station_id, variable, ts_obs_utc DESC);
CREATE INDEX IF NOT EXISTS idx_obs_ts ON obs(ts_obs_utc DESC);

-- Estado oficial de navegación publicado por la Autoridad Portuaria.
CREATE TABLE IF NOT EXISTS port_status (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  ts_utc     TEXT NOT NULL,          -- instante del cambio de estado
  bahia      TEXT NOT NULL,          -- NORTE, SUR
  navegacion TEXT NOT NULL,          -- MENOR, MAYOR
  estado     TEXT NOT NULL,          -- Abierto, Cerrado
  ts_ingesta TEXT NOT NULL,
  fuente     TEXT NOT NULL,
  UNIQUE(bahia, navegacion, ts_utc, fuente)
);

-- Pronóstico de modelos numéricos (no es medición).
CREATE TABLE IF NOT EXISTS forecast (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  modelo     TEXT NOT NULL,          -- windy, windy_wave, nautide_wwa
  station_id TEXT REFERENCES stations(id),
  ts_valido  TEXT NOT NULL,          -- hora a la que aplica el pronóstico (UTC)
  variable   TEXT NOT NULL,
  valor      REAL,
  texto      TEXT,                   -- p. ej. cielo: "Parcialmente nublado"
  unidad     TEXT,
  ts_ingesta TEXT NOT NULL,
  UNIQUE(modelo, station_id, ts_valido, variable)
);
CREATE INDEX IF NOT EXISTS idx_fc_ts ON forecast(ts_valido);
CREATE INDEX IF NOT EXISTS idx_fc_var ON forecast(variable, station_id, ts_valido);

-- Bitácora de ingesta: salud de cada fuente y descartes de control de calidad.
CREATE TABLE IF NOT EXISTS ingest_log (
  id      INTEGER PRIMARY KEY AUTOINCREMENT,
  ts_utc  TEXT NOT NULL,
  fuente  TEXT NOT NULL,
  ok      INTEGER NOT NULL,          -- 1 = éxito, 0 = fallo o descarte
  filas   INTEGER,
  detalle TEXT
);
CREATE INDEX IF NOT EXISTS idx_log_ts ON ingest_log(ts_utc DESC);
