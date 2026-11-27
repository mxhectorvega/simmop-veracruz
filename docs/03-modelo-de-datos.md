# 03 · Modelo de datos

Motor: **SQLite** en modo WAL. Sin servidor, sin configuración, un solo
archivo: `data/meteo.db`.

Esquema completo en [`sql/schema.sql`](../sql/schema.sql).

---

## Convenciones generales

| Aspecto | Convención | Norma |
|---|---|---|
| Marcas de tiempo | UTC, `YYYY-MM-DD HH:MM:SS` | RFC 3339 §4.1 y §5.6 |
| Coordenadas | grados decimales, WGS 84 | EPSG:4326 / ISO 19111 |
| Codificación | UTF-8 | RFC 3629 |
| Unidades | en la columna `unidad`, por fila | BIPM / ISO 80000-3 |
| Nombres | en español cuando nombran conceptos del dominio | — |

Las unidades van **en cada fila**, no en el esquema: la misma columna `valor`
puede llevar km/h, m/s, hPa o metros, y quien lee necesita saberlo sin
consultar el catálogo.

---

## `stations` — catálogo

```sql
id TEXT PRIMARY KEY      -- clave interna: I_SACRIFICIOS, VERA_UNAM, WINDY_MAR
nombre TEXT NOT NULL
red TEXT NOT NULL        -- SEMAR, SMN, UNAM, IOC, MODELO
tipo TEXT                -- METEOROLOGICA, OCEANOGRAFICA, MAREOGRAFICA, FORECAST
lat REAL                 -- grados decimales, EPSG:4326
lon REAL
altitud_m REAL
activo INTEGER DEFAULT 1
```

`tipo = 'FORECAST'` marca las estaciones que **no miden**: son puntos de
modelo. La distinción importa: un dato de una estación `FORECAST` es un
pronóstico, no una observación.

---

## `obs` — observaciones

```sql
id          INTEGER PRIMARY KEY AUTOINCREMENT
station_id  TEXT NOT NULL REFERENCES stations(id)
variable    TEXT NOT NULL
ts_obs_utc  TEXT NOT NULL     -- instante de la medición
valor       REAL
unidad      TEXT
fuente      TEXT NOT NULL     -- endpoint exacto de origen
ts_ingesta  TEXT NOT NULL     -- instante de la captura
latencia_s  INTEGER           -- ts_ingesta - ts_obs_utc
UNIQUE(station_id, variable, ts_obs_utc, fuente)
```

### Invariantes

1. **`ts_obs_utc ≤ ts_ingesta`** siempre. La latencia nunca es negativa.
2. **La clave única es la que da idempotencia.** Insertar tres veces la misma
   observación deja una sola fila. Por eso la ingesta puede correr cada cinco
   minutos sin riesgo.
3. **`fuente` identifica el endpoint, no el proveedor.** `sivea:getViento:T1`
   y `reporte:I_SACRIFICIOS` son la misma estación por caminos distintos; se
   conservan ambos porque tienen latencias distintas.
4. **Todo valor pasó la validación de rango** (`calidad.validar`). Lo que no la
   pasó no está en la tabla: está en `ingest_log`.

### Variables

```
viento_kmh            racha_kmh             dir_viento_deg
dir_racha_deg         viento_ms             racha_ms
temp_c                humedad_pct           presion_hpa
precip_mm             radiacion_wm2         nubosidad_pct
nivel_mar_m           nivel_mar_flotador_m
```

Índices: `(station_id, variable, ts_obs_utc DESC)` y `(ts_obs_utc DESC)`.

---

## `port_status` — estado oficial de navegación

```sql
id          INTEGER PRIMARY KEY AUTOINCREMENT
ts_utc      TEXT NOT NULL     -- instante del cambio de estado
bahia       TEXT NOT NULL     -- NORTE, SUR
navegacion  TEXT NOT NULL     -- MENOR, MAYOR
estado      TEXT NOT NULL     -- Abierto, Cerrado
ts_ingesta  TEXT NOT NULL
fuente      TEXT NOT NULL
UNIQUE(bahia, navegacion, ts_utc, fuente)
```

Guarda **el instante del cambio**, no el de la consulta. Por eso el tablero
puede mostrar "Bahía Norte cerrada desde el 24/11 a las 11:00, hace 2 días":
la antigüedad es información operativa, no ruido.

Cuatro combinaciones posibles: {NORTE, SUR} × {MENOR, MAYOR}.

---

## `forecast` — pronóstico de modelos

```sql
id          INTEGER PRIMARY KEY AUTOINCREMENT
modelo      TEXT NOT NULL     -- windy, windy_wave, nautide_wwa
station_id  TEXT REFERENCES stations(id)
ts_valido   TEXT NOT NULL     -- hora a la que aplica el pronóstico
variable    TEXT NOT NULL
valor       REAL
texto       TEXT              -- p. ej. cielo: "Parcialmente nublado"
unidad      TEXT
ts_ingesta  TEXT NOT NULL
UNIQUE(modelo, station_id, ts_valido, variable)
```

`ts_valido` es **futuro** por definición: es la hora a la que aplica el
pronóstico, no la hora en que se obtuvo. `ts_ingesta` es cuándo se obtuvo, y
permite saber de qué corrida del modelo viene.

`texto` existe para las variables cualitativas: la descripción del cielo en
español que publica Náutide no cabe en un `REAL`.

Modelos registrados:

| `modelo` | Origen | Contenido |
|---|---|---|
| `windy` | Windy `ecmwf-hres` | meteorología |
| `windy_wave` | Windy `ecmwf-wam` | oleaje |
| `nautide_wwa` | Náutide / WWO | respaldo y descripción del cielo |

---

## `ingest_log` — bitácora

```sql
id      INTEGER PRIMARY KEY AUTOINCREMENT
ts_utc  TEXT NOT NULL
fuente  TEXT NOT NULL
ok      INTEGER NOT NULL     -- 1 = éxito, 0 = fallo o descarte
filas   INTEGER
detalle TEXT
```

Aquí queda todo lo que no llegó a las tablas: fuentes caídas, respuestas
inesperadas y **valores descartados por el control de calidad**, con el motivo.
La fuente `calidad/rango` es la que registra los descartes.

Sin esta tabla, un descarte sería silencioso, y un descarte silencioso es un
dato que desaparece sin que nadie lo note.

---

## Relaciones

```
stations ──┬── obs            (1:N, una fila por variable e instante)
           └── forecast       (1:N, una fila por variable y hora válida)

port_status                    (independiente: no cuelga de stations)
ingest_log                     (independiente: bitácora de salud)
```

`port_status` e `ingest_log` no referencian a `stations` a propósito: el estado
del puerto es un hecho administrativo y la bitácora registra fuentes que pueden
no corresponder a ninguna estación del catálogo.

---

## Retención

| Tabla | Ventana | Motivo |
|---|---|---|
| `obs` | 30 días | Permite comparar contra el mismo periodo del mes anterior |
| `forecast` | 24 h hacia atrás | Un pronóstico ya pasado solo sirve para evaluar al modelo |
| `ingest_log` | 30 días | Historial de salud de las fuentes |

La purga corre al final de cada pasada. El crecimiento se estabiliza en unos
pocos megabytes.

---

## Consultas de referencia

Última lectura de una estación:

```sql
SELECT ts_obs_utc, valor, unidad, fuente
FROM obs
WHERE station_id = ? AND variable = ?
ORDER BY ts_obs_utc DESC LIMIT 1;
```

Estado actual del puerto:

```sql
SELECT bahia, navegacion, estado, ts_utc
FROM port_status p
WHERE ts_utc = (SELECT MAX(ts_utc) FROM port_status
                WHERE bahia = p.bahia AND navegacion = p.navegacion);
```

Latencia real por fuente (últimas 24 h):

```sql
SELECT fuente, COUNT(*), MIN(latencia_s), MAX(latencia_s)
FROM obs
WHERE ts_obs_utc > datetime('now', '-24 hours')
GROUP BY fuente ORDER BY MIN(latencia_s);
```

Salud de las fuentes en la última hora:

```sql
SELECT fuente, ok, filas, detalle
FROM ingest_log
WHERE ts_utc > datetime('now', '-1 hour')
ORDER BY id DESC;
```
