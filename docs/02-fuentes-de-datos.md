# 02 · Fuentes de datos

Cada fuente documentada con su endpoint, sus unidades, su huso horario y —lo
más importante— **sus trampas**. Todas fueron verificadas contra el servicio
real; ninguna se documenta de oído.

Latencias medidas en operación, no estimadas.

```
Fuente                  Variables                    Latencia real
I_SACRIFICIOS  (SEMAR)  viento, racha, dir, temp,
                        humedad, presión              30-60 min
VERACRUZ_SMN   (SMN)    viento, racha, dir, temp,
                        humedad, presión, radiación   10-15 min
VERA_UNAM      (UNAM)   nivel del mar (radar y
                        flotador) + meteo completo    12-15 min
VERA_IOC       (UNESCO) nivel del mar                 17 min / 2-3 h
mediport       (ASIPONA) estado de navegación          por evento
Windy          (ECMWF)  previsión 72 h                 paso 3 h
Náutide        (WWO)    previsión 14 días              respaldo
```

---

## 1. SMN SIVEA — estaciones SMN y SEMAR

**Portal:** <https://smn.conagua.gob.mx/tools/GUI/sivea_v3/sivea.php>
**Base de la API:** `https://smn.conagua.gob.mx/tools/GUI/sivea_v3/php/`
**Huso de origen:** hora local del puerto (CST, UTC-6)

### 1.1 Observación viva

```
getViento.php?per=T1          viento y dirección
getVientoRacha.php?per=T1     racha y dirección de racha
getTemperatura.php?per=T1
getHumedad.php?per=T1
getPresion.php?per=T1
getRadiacion.php?per=T1
getTodasEstaciones.php        catálogo de estaciones
```

`per` fija la ventana: `T30` = últimos 30 min, `T1` = última hora,
`T2` = máximo de 24 h, `T3` = mínimo de 24 h, `T4` = promedio de 24 h.

Devuelve JSON con `estacion_m`, `nombre_estacion`, `fecha_local`, `fecha_utc`,
`velocidad` y `direccion`.

### 1.2 Reporte por estación

```
getReporteEstacion.php?tipo=1&nombre_estacion=ISLA%20SACRIFICIOS
```

`tipo`: `1` = 24 h, `2` = una semana, `3` = 90 días. Devuelve CSV.

### Trampas

> **El orden de las columnas cambia entre estaciones.** Sacrificios trae
> dirección y rapidez de viento primero; Veracruz trae temperatura,
> precipitación, humedad, presión y radiación antes del viento. Un parser que
> asuma índices fijos lee `22` (que es temperatura) como dirección y `65` (que
> es humedad) como velocidad. **Se mapea por nombre de encabezado, siempre.**
> Hay una prueba que lo blinda: `tests/test_parseo.py`.

> **El nombre debe ser el completo.** `nombre_estacion=ISLA SACRIFICIOS`
> funciona; `I_SACRIFICIOS` responde "No se encontró la estación".

> **Falla de forma intermitente.** Los endpoints han devuelto `[]` o `500`
> durante algunos minutos. Se reintenta; no es un bloqueo permanente.

> **SIVEA no publica altura de ola.** Son estaciones meteorológicas. El oleaje
> no está aquí.

### Estaciones de Veracruz

```
I_SACRIFICIOS  Isla Sacrificios   SEMAR  OCEANOGRAFICA  19.176389, -96.091667
LAGUNA_VERDE   Laguna Verde       SEMAR  OCEANOGRAFICA  19.049194, -95.970833
A_LIZARDO      Antón Lizardo      SEMAR  OCEANOGRAFICA  19.106274, -96.635111
VERACRUZ       Veracruz (ESMA)    SMN    METEOROLOGICA  19.142836, -96.110933
TUXPAN         Tuxpan             SMN    METEOROLOGICA  20.959833, -97.417347
```

---

## 2. UNAM — Servicio Mareográfico Nacional (IGEF)

**Página:** <https://www.mareografico.unam.mx/estaciones/?estacion=1>
**Base de datos crudos:** `https://www.mareografico.unam.mx/estaciones/grdata/`
**Huso de origen:** **UTC** (a diferencia del SMN)

```
data-1_metros.csv           nivel del mar (radar promedio y flotador)
data-1_metrosxsegundo.csv   viento y racha (m/s)
data-1_grados.csv           dirección de viento (grados)
data-1_hectopascales.csv    presión (hPa)
data-1_porcentaje.csv       humedad relativa (%)
data-1_gradoscelsius.csv    temperatura (°C)
data-1_volts.csv            voltaje de batería
```

El número identifica la estación: `1` = Veracruz. Otras (`2` = Acapulco, etc.)
siguen el mismo patrón.

### Trampas

> **No existen** `data-1_milimetros.csv`, `data-1_decibeles.csv` ni
> `data-1_adimensional.csv`: responden 404. No se piden.

> **Los timestamps vienen en UTC.** Confundirlos con hora local desplaza la
> serie seis horas.

> **El datum del nivel del mar no es el mismo que el del IOC.** Son
> referencias verticales distintas; sus series no se mezclan ni se comparan
> directamente.

Este mareógrafo además reporta meteorología completa, así que es la segunda
fuente meteorológica viva junto al puerto, independiente del tablero de la
Autoridad Portuaria.

---

## 3. IOC/UNESCO — Sea Level Station Monitoring Facility (GLOSS)

**Página:** <https://www.ioc-sealevelmonitoring.org/station.php?code=vera>
**Datos:** `https://www.ioc-sealevelmonitoring.org/service.php?query=data&code=vera&format=json&period=1`
**Huso de origen:** UTC

```
vera   sensor de radar     latencia 2-3 h
vera2  sensor de flotador  latencia ~15 min
```

`vera` está en 19.192061, -96.123553.

### Trampas

> **Los dos sensores tienen latencias muy distintas.** Para nivel del mar
> fresco se usa `vera2`; `vera` sirve para contraste y respaldo.

> **`slevel` es altura sobre el datum propio de la estación**, no sobre el
> nivel medio del mar. No se compara con otros mareógrafos.

---

## 4. ASIPONA Veracruz — tablero MEDIPORT

**Tablero:** <https://www.mediport.com.mx/tableroOperativo/TablerosPublicos/meteorologico.aspx>
**Webmethods:** `https://www.mediport.com.mx/tableroOperativo/Tableros/Inicio.aspx/{método}`
**Huso de origen:** hora local del puerto (CST)

Se llaman por `POST` con `Content-Type: application/json` y cuerpo
`{"pNidApi":1}`.

```
estadoPuerto        estado oficial de navegación  ← fuente autoritativa
metereologico       sensores del tablero          (caídos)
meteorologicoBahia  boyas de oleaje del IMT       (caídas)
```

`estadoPuerto` devuelve cuatro filas — Menor y Mayor × Bahía Norte y Sur — con
`TIPO`, `ESTADO`, `FECHA` y `HORA`.

### Trampas

> **El apex `mediport.com.mx` no tiene registro A.** Resuelve `NOERROR` sin
> respuesta. Hay que usar `www.mediport.com.mx`.

> **`FECHA` trae un relleno inútil en la hora.** Viene como
> `26/11/2026 12:00:00 a. m.` siempre. La hora real del cambio está en
> `HORA`, sin huso, en hora local. Se toma la fecha de `FECHA` y la hora de
> `HORA`.

> **`0` en los sensores significa sensor caído, no calma.** El tablero lleva
> desde 2025 con todos sus sensores en cero. `estadoPuerto` sí sigue vivo.

> **El rótulo `EN MANTENIMIENTO` es de los sensores, no del estado.** No
> confundir uno con otro.

---

## 5. Windy — previsión numérica sin llave

**API oficial:** `https://api.windy.com/api/point-forecast/v2` — **exige llave**
**API interna (la que se usa):** `https://node.windy.com`
**Huso de origen:** UTC (marcas en milisegundos desde la época)

### 5.1 Cómo se descubren las rutas

Cada modelo publica un *minifest* con la URL real de su pronóstico puntual:

```
GET https://node.windy.com/metadata/v1.0/forecast/{modelo}/minifest.json
  → urls.pointForecast = https://node.windy.com/forecast/point/{modelo}/v2.9
```

Y de ahí:

```
GET https://node.windy.com/forecast/point/{modelo}/v2.9/{lat}/{lon}
```

### 5.2 Modelos

| Modelo | Contenido | `hasWaves` |
|---|---|---|
| `ecmwf-hres` | meteorología | `false` |
| `ecmwf-wam` | **oleaje** (WAM del ECMWF) | `true` |

`data{}` trae arreglos por hora (paso 3 h, 15 días): `temp` (K), `wind` (m/s),
`gust` (m/s), `windDir` (grados), `rh` (%), `pressure` (Pa), `cbase` (m), y en
WAM además `waves`, `wavesDir`, `wavesPeriod`, `wavesPower`, `swell`,
`swell1/2/3`.

### Trampas

> **El punto de tierra subestima el viento.** En 19.18/-96.11 (ciudad,
> elevación de modelo 11 m) ECMWF entrega 1–7 km/h; en 19.20/-96.05 (agua,
> elevación 1 m) entrega 22–35 km/h, que es lo que la web de Windy muestra.
> **Viento y oleaje van al punto marino; temperatura, humedad y presión al
> punto de puerto.**

> **La vía `fragment` no sirve oleaje.** `forecast/fragment/{modelo}/v3.0/…`
> con `include=meteogram,sounding` devuelve menos parámetros y nunca olas.
> Para ola, el *point forecast* con `ecmwf-wam`.

> **No todos los modelos existen en la vía `point`.** `gfsWave`, `iconWave`,
> `ecmwf-wam` en la vía `fragment`, `ww3` y `waves` responden "Model not
> found". Los premium devuelven 401.

> **Paso de 3 h.** Para una tabla horaria hay que interpolar; no rellenar hora
> por hora con otra fuente.

> **Unidades del origen:** K, m/s y Pa. Convertir antes de guardar.

### Con llave (opcional)

Si existe `/opt/data/.windy_creds` (modo 600) con `WINDY_KEY=…`, se puede usar
además la API oficial, que sí entrega oleaje por `gfsWave`/`iconWave`. No es
necesario: la vía sin llave ya cubre la meteorología y el oleaje.

---

## 6. Náutide / World Weather Online

**Origen:** <https://tablademareas.com/mx/veracruz/veracruz>
**API:** `https://io-s2.nautide.com/v003/wcache`
**Huso de origen:** hora local del puerto (CST)

Parámetros de la estación de Veracruz: `c=mx63`, `l=19.18851`,
`g=-96.11494`, `x=Mjg4OQ==`, `u=%2Fmx%2Fveracruz%2Fveracruz`.

### Dos puntos, no intercambiables

- `data` — zona costera / ciudad (19.18851, -96.11494): viento, rachas,
  temperatura, presión, humedad, nubosidad y **descripción del cielo en
  español**.
- `data2` — punto marino (19.46, -96.31): altura significativa, mar de fondo,
  periodo y temperatura del agua.

### Trampas

> **Los valores no están en el HTML.** La página los pinta por JavaScript; un
> `curl` de la página devuelve `-` en viento, temperatura, presión, humedad y
> oleaje. La serie real está en la API.

> **`hourly[].time` viene como hora × 100** (`'0'`, `'100'` … `'2300'`), no
> como `'6'`.

> **`res[]` usa otras unidades que `hourly[]`.** En el resumen diario `t1/t2`
> van en °F, `v1/v2` en mph y `o1/o2` en metros. Mezclarlos produce números
> absurdos.

> **`visibility` topa en 10 km.** Es el techo del proveedor, no un cálculo.

Se usa como respaldo de Windy y como única fuente de la descripción del cielo
en texto.

---

## 7. Oleaje medido en sitio: no existe

Estado verificado:

- las boyas de oleaje del IMT (RENEOM) en Bahía Norte y Sur están fuera de
  servicio, y `meteo.puertodeveracruz.com.mx` ya no resuelve;
- lo más cercano activo es la boya NOAA NDBC 42055, en la Bahía de Campeche, a
  unos 337 km — no representa la dársena;
- ninguna estación meteorológica del SMN mide olas.

Por lo tanto, **la altura de ola que muestra el sistema es modelo** (ECMWF WAM)
y así se declara en el tablero y en el reporte. No se presenta un modelo como
si fuera una medición.

---

## 8. Dispersión entre estaciones: es real

Medición del 26–27 de noviembre de 2026, mismas horas, cuatro estaciones de la
zona:

```
Hora UTC   LagunaVerde  Sacrificios  AntónLiz.  VERACRUZ | Windy HRES
26 15:00    314° 18.7   305° 22.5   334° 37.8  335° 12.6 | 350° 34.7
26 18:00    327° 20.2   314° 28.9   346° 36.2  343° 15.1 | 354° 34.8
26 21:00    314° 23.2   318° 35.9   354° 41.9  351° 19.1 | 359° 31.5
27 00:00    336° 16.0   318° 39.7   354° 43.3  354° 21.6 |   9° 28.0
27 03:00    312° 23.4   306° 26.9   345° 39.3  341° 16.9 |  21° 27.6
```

La dispersión **entre las estaciones reales** es de 29° a 40° en dirección y de
hasta 30 km/h en velocidad. La diferencia entre Sacrificios y el modelo
(~40–75°) es del mismo tamaño que la diferencia entre Sacrificios y Antón
Lizardo.

Conclusión: la costa y el arrecife desvían el viento localmente, y un modelo de
9 km de rejilla no puede resolverlo. **No es un error de unidades ni de
captura.** Para decidir manda la medición; el modelo sirve para ver lo que
viene.
