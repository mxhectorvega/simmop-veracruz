# 05 · Calidad de datos

## 1. Por qué existe este documento

Un sistema que decide si un puerto abre no puede permitirse un número
silenciosamente equivocado. El control de calidad de este proyecto no nace de
una buena práctica abstracta: nace de **un fallo real encontrado en
producción**.

### El caso

El reporte CSV del SMN entregó, en una sola fila, `Presión Atmosférica = 0`
entre valores buenos de 1021 y 1024 hPa. Una celda vacía que el proveedor
serializó como cero.

Sin filtro, ese `0` entra a la media aritmética de tres estaciones y la
arrastra: la presión reportada habría caído a ~680 hPa, un valor imposible que
además se habría visto creíble en pantalla.

El filtro lo descartó y lo dejó registrado:

```
calidad/rango: VERACRUZ_SMN/presion_hpa=0.0 (reporte:VERACRUZ_SMN)
```

---

## 2. Validación por rango físico

Cada variable tiene un rango plausible declarado en `config.RANGOS`. Todo valor
fuera de rango se descarta antes de persistir.

| Variable | Rango | Unidad | Origen del límite |
|---|---|---|---|
| `viento_kmh` | 0 – 250 | km/h | WMO-No. 8, Vol. I, Cap. 5 (0–75 m/s) |
| `racha_kmh` | 0 – 350 | km/h | WMO-No. 8 (la racha excede al viento medio) |
| `viento_ms` | 0 – 70 | m/s | WMO-No. 8 |
| `racha_ms` | 0 – 100 | m/s | WMO-No. 8 |
| `dir_viento_deg` | 0 – 360 | ° | WMO-No. 8, resolución 1° |
| `dir_racha_deg` | 0 – 360 | ° | WMO-No. 8 |
| `temp_c` | −10 – 55 | °C | Clima del Golfo de México |
| `humedad_pct` | 0 – 100 | % | Definición de humedad relativa |
| `presion_hpa` | 900 – 1100 | hPa | Rango barométrico a nivel del mar |
| `precip_mm` | 0 – 500 | mm | Máximo pluviométrico en el intervalo |
| `radiacion_wm2` | 0 – 1400 | W/m² | Constante solar en superficie |
| `nivel_mar_m` | −2 – 6 | m | Rango mareal con sobreelevación de tormenta |
| `nivel_mar_flotador_m` | −2 – 6 | m | Igual |
| `ola_sig_m` | 0 – 20 | m | WMO-No. 8, Cap. 5 (0–50 m, acotado al litoral) |
| `swell_m` | 0 – 20 | m | Igual |
| `periodo_s` | 0 – 30 | s | Periodo de ola en aguas someras |
| `dir_ola_deg` | 0 – 360 | ° | Convención de dirección |
| `nubosidad_pct` | 0 – 100 | % | Definición de cobertura nubosa |

Una variable **sin rango declarado no se filtra**. No se inventa un límite para
lo que no se conoce. Hay una prueba (`test_todas_las_variables_tienen_rango`)
que verifica que toda variable realmente usada tenga su rango declarado.

---

## 3. Trazabilidad de los descartes

Lo descartado no desaparece: se registra en `ingest_log` con la fuente
`calidad/rango`, indicando estación, variable, valor y endpoint de origen.

```sql
SELECT ts_utc, filas, detalle
FROM ingest_log
WHERE fuente = 'calidad/rango'
ORDER BY id DESC LIMIT 10;
```

Sin esto, un descarte sería indistinguible de "no hubo dato", y esa diferencia
importa: una fuente que falla se arregla; una que manda basura se reporta al
proveedor.

---

## 4. Frescura y latencia

La latencia se **mide**, no se estima: `latencia_s = ts_ingesta − ts_obs_utc`,
calculada en el momento de insertar.

Una observación solo cuenta como vigente si su antigüedad no supera
`MAX_EDAD_OBS_S` (180 minutos). Pasado ese umbral, la estación deja de contar
para la media y el sistema busca la siguiente en orden de prioridad.

Consulta de latencia real:

```sql
SELECT fuente, COUNT(*), MIN(latencia_s), MAX(latencia_s)
FROM obs
WHERE ts_obs_utc > datetime('now', '-24 hours')
GROUP BY fuente ORDER BY MIN(latencia_s);
```

Latencias medidas en operación:

```
VERACRUZ_SMN    10-15 min
VERA_UNAM       12-15 min
VERA_IOC        17 min (flotador) / 2-3 h (radar)
I_SACRIFICIOS   30-60 min
```

**Sacrificios transmite de forma irregular**, y a veces acumula 100 minutos sin
reportar. Por eso la tarjeta de viento muestra la antigüedad de la lectura:
"lectura más reciente hace 16 min". Sin ese dato, una lectura de hace dos horas
parecería actual.

---

## 5. Auditoría de las series

Se verifican cuatro propiedades sobre los datos almacenados.

### 5.1 ¿El sensor está pegado?

Se comparan las últimas lecturas consecutivas. Valores idénticos durante horas
indican sensor congelado.

```
03:45  24.6      03:15  29.7      02:45  25.3
03:30  27.0      03:00  26.9
```

Variación normal. El sensor está vivo.

### 5.2 ¿Hay saltos bruscos?

Se mide la diferencia entre lecturas consecutivas. En 24 h de Sacrificios, el
salto máximo fue de **5.6 km/h** — coherente con la variabilidad real del
viento.

### 5.3 ¿La dirección es coherente con la velocidad?

Una dirección que salta 180° mientras la velocidad se mantiene estable sugiere
veleta averiada.

```
03:45  303°      03:15  308°      02:45  304°
03:30  307°      03:00  306°
```

Rango de 5° en una hora. Coherente.

### 5.4 ¿Hay valores imposibles?

Consulta de rangos efectivos sobre las últimas 24 h, por variable. Cualquier
valor fuera de rango aquí significa que el filtro no está actuando.

---

## 6. Lo que el control de calidad **no** hace

- **No calibra sensores.** Valida coherencia física, no exactitud instrumental.
  Un anemómetro descalibrado que entrega 30 km/h cuando hay 40 pasa el filtro.
- **No detecta sesgo sistemático.** Si una estación siempre mide 15 % de más,
  el sistema lo reporta como está.
- **No corrige.** Descarta o acepta; nunca ajusta un valor para que "cuadre".
- **No cruza fuentes para validar.** Eso lo hace el operador: el tablero
  muestra los valores individuales, no solo la media.

---

## 7. La dispersión entre estaciones no es un error

Medición del 26–27 de noviembre de 2026, cuatro estaciones de la zona, mismas
horas:

```
Hora UTC   LagunaVerde  Sacrificios  AntónLiz.  VERACRUZ
26 15:00    314° 18.7   305° 22.5   334° 37.8  335° 12.6
26 21:00    314° 23.2   318° 35.9   354° 41.9  351° 19.1
27 03:00    312° 23.4   306° 26.9   345° 39.3  341° 16.9
```

Dispersión entre estaciones reales: **29° a 40°** en dirección y hasta
**30 km/h** en velocidad, con vientos de 12.6 a 43.3 km/h.

Causa: la costa y el arrecife desvían el viento localmente. Un modelo de 9 km
de rejilla no puede resolver eso, y estaciones separadas 40 km tampoco miden lo
mismo.

**Consecuencia operativa:** la media de tres estaciones es un consenso, no una
verdad. Para decidir manda la estación más cercana a la infraestructura
—Sacrificios— y el sistema muestra los valores individuales para que el
operador lo juzgue.

---

## 8. Resumen

| Propiedad | Cómo se garantiza |
|---|---|
| Valores en rango físico | `calidad.validar` + `config.RANGOS` |
| Descartes auditables | `ingest_log`, fuente `calidad/rango` |
| Latencia conocida | `latencia_s` calculada por fila |
| Frescura | `MAX_EDAD_OBS_S`, con la antigüedad visible en el tablero |
| Sin duplicados | Clave única en `obs` |
| Fallos de fuente visibles | `ingest_log`, con el error literal |
| Medición ≠ modelo | Campos y tablas separados; el origen se declara en pantalla |
