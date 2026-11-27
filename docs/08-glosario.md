# 08 · Glosario

Términos meteorológicos, oceanográficos y marítimos que usa el sistema, en el
orden en que aparecen.

---

## Fenómenos

**Norte**
Viento fuerte del norte o noroeste que irrumpe sobre el Golfo de México entre
octubre y mayo, empujado por un frente frío que baja desde Estados Unidos. Es
el fenómeno que más cierres de puerto provoca en Veracruz: el viento se
encañona por la costa y levanta oleaje de 2 a 5 m. En el sistema se reconoce
por viento sostenido de N/NNO por encima de 40 km/h con rachas de 50 o más, y
oleaje al alza.

**Mar de fondo (swell)**
Olas generadas por viento en una zona lejana, que viajan y llegan sin viento
local que las sostenga. Llegan con periodo largo (más de 8 s) y pueden
alcanzar la dársena aunque en tierra no sople nada. En el sistema es la
variable `swell_m`.

**Mar picado**
Mar con olas cortas y empinadas, generadas por viento local. Periodo corto.
Más incómodo para embarcaciones menores que el mar de fondo de la misma altura.

**Racha (gust)**
Máximo instantáneo de velocidad del viento en un intervalo. Supera siempre al
promedio; en el sistema se registra como `racha_kmh` y es la variable que más
pesa para decidir.

---

## Instrumentos y mediciones

**Anemómetro**
Instrumento que mide la velocidad del viento. Por norma se sitúa a 10 m sobre
el terreno (WMO-No. 8, Vol. I, Cap. 5).

**Veleta**
Instrumento que mide la dirección del viento. Reporta la dirección **de donde
sopla**, relativa al norte verdadero.

**EMA** — *Estación Meteorológica Automática*
Estación que mide, registra y transmite automáticamente variables
meteorológicas. Mide viento, presión, temperatura, humedad, radiación y
precipitación. **No mide oleaje.**

**ESMA** — *Estación Sinóptica Meteorológica Automática*
Como la EMA, pero además genera el mensaje sinóptico codificado conforme a los
lineamientos de la OMM (WMO-No. 306).

**Mareógrafo**
Instrumento que mide el nivel del mar de forma continua. El de Veracruz usa dos
sensores redundantes: radar y flotador.

**Boya direccional de oleaje**
Boya que mide altura, periodo y dirección del oleaje. Las del puerto —modelo
Datawell DWR, red RENEOM del IMT— están fuera de servicio.

**Altura significativa de ola (Hs)**
Promedio del tercio más alto de las olas medidas en un intervalo de 20 minutos
(WMO-No. 8, Vol. I, Cap. 5). No es la ola mayor ni la media: es el tercio
superior promediado. Es la cifra que se reporta por convención.

**Periodo de ola**
Tiempo entre crestas consecutivas al pasar por un punto fijo. Periodo largo
(≥ 8 s) indica mar de fondo; corto (≤ 6 s), mar picado local.

**Rosa de los vientos de 16 puntos**
División del horizonte en 16 sectores de 22.5°: N, NNE, NE, ENE, E, ESE, SE,
SSE, S, SSO, SO, OSO, O, ONO, NO, NNO.

---

## Operación portuaria

**Navegación mayor**
Navegación de embarcaciones mayores de 500 TRB (toneladas de registro bruto).

**Navegación menor**
Navegación de embarcaciones menores de 500 TRB: pesca ribereña, turismo,
deportivas, lanchas de servicio.

**TRB** — *Tonelaje de Registro Bruto*
Medida del volumen interior total de un buque.

**Bahía Norte y Bahía Sur**
Las dos zonas de navegación del puerto de Veracruz. El estado oficial se
declara por separado para cada una y para cada tipo de navegación.

**Dársena**
Zona abrigada del puerto donde atracan las embarcaciones. Está protegida por
rompeolas, así que su oleaje es bastante menor que el de mar abierto.

**Capitanía de Puerto**
Autoridad marítima local. Es quien **declara** si el puerto está abierto o
cerrado a la navegación. El sistema informa; la Capitanía decide.

**ASIPONA** — *Administración del Sistema Portuario Nacional*
Entidad que administra el puerto. Opera el tablero MEDIPORT.

**SEMAR** — *Secretaría de Marina*
Dependencia federal. Opera la red de estaciones oceanográficas y la red
mareográfica nacional.

---

## Organismos y redes

**SMN** — *Servicio Meteorológico Nacional*
Dependencia de CONAGUA. Opera la red de estaciones automáticas y el visor
SIVEA.

**SIVEA** — *Sistema de Información y Visualización de Estaciones Automáticas*
Visor del SMN donde se consultan las estaciones SMN y SEMAR en tiempo real.

**Servicio Mareográfico Nacional**
Del Instituto de Geofísica de la UNAM. Opera la red mareográfica nacional desde
1952.

**IOC/UNESCO — GLOSS**
*Global Sea Level Observing System*, de la Comisión Oceanográfica
Intergubernamental de la UNESCO. Réplica en línea el nivel del mar de estaciones
de todo el mundo.

**RENEOM**
*Red Nacional de Estaciones Oceanográficas y Meteorológicas*, del Instituto
Mexicano del Transporte. Opera boyas direccionales de oleaje; las del puerto
están fuera de servicio.

**IMT** — *Instituto Mexicano del Transporte*
Opera la red RENEOM.

**OPM** — *Organización Meteorológica Mundial* (OMM)
Organismo de la ONU que fija las normas de observación meteorológica. Su
*Guide to Instruments and Methods of Observation* (WMO-No. 8) es la referencia
del proyecto.

---

## Unidades

**Nudo**
Unidad de velocidad equivalente a una milla náutica por hora: 1 kn = 1.852
km/h exactos (BIPM, Tabla 8). En español la unidad se llama **nudo**; su
símbolo es **`kn`** (ISO 80000-3). No se usa `kt`: esa es la forma de aviación
de la OACI y coincide con el símbolo de la kilotonelada.

**Milla náutica**
1 M = 1852 m exactos (BIPM, Tabla 8).

**Pie**
1 ft = 0.3048 m exactos (ISO 80000-3). Se usa entre paréntesis junto al metro
por costumbre del sector.

**Hectopascal**
1 hPa = 100 Pa = 1 mbar. Es la unidad de presión atmosférica del sistema.

**UTC**
Tiempo Universal Coordinado. Base de todas las marcas del sistema (RFC 3339
§4.1).

**CST**
Hora local del puerto, UTC-6. México abolió el horario de verano en 2022, así
que el desplazamiento es fijo todo el año.

---

## Términos técnicos

**Media vectorial (circular)**
Promedio de direcciones calculado sobre componentes cartesianas. Es la única
forma correcta de promediar ángulos: 350° y 10° promedian 0°, no 180°
(WMO-No. 8, Vol. I, Parte III, Cap. 2, §2.6).

**Latencia**
Diferencia entre el instante en que se midió un dato y el instante en que el
sistema lo capturó. Se mide por fila, no se estima.

**Idempotencia**
Propiedad de una operación que puede repetirse sin cambiar el resultado. La
ingesta lo es gracias a la clave única de `obs`.

**WAL** — *Write-Ahead Logging*
Modo de SQLite que permite leer mientras se escribe. Es lo que hace seguro el
respaldo con `.backup`.

**Datum**
Referencia vertical a partir de la cual se mide una altura. Cada mareógrafo
tiene el suyo, y por eso sus series no se comparan directamente entre sí.

**Dispersión espacial**
Diferencia de medición entre estaciones de la misma zona. En Veracruz alcanza
40° en dirección y 30 km/h en velocidad, por efecto de la costa y el arrecife.
No es un error: es la realidad local que un modelo de rejilla gruesa no puede
resolver.
