# 01 · Arquitectura

## 1. Objetivo

Producir, cada cinco minutos, una lectura consolidada y auditable de las
condiciones meteorológicas y oceanográficas del puerto de Veracruz, más una
previsión horaria a 72 horas, para sustentar la decisión de abrir o cerrar el
puerto a la navegación menor y mayor.

## 2. Restricciones de diseño

Las restricciones no son teóricas: salen del entorno real donde corre el
sistema.

| Restricción | Origen | Consecuencia en el diseño |
|---|---|---|
| Las boyas de oleaje del puerto están caídas | Hecho verificado | El oleaje solo puede ser modelo, y se declara como tal |
| El tablero oficial muestra sensores en `0` | Hecho verificado | `0` se trata como sensor caído, no como calma |
| Los portales no tienen API documentada | Hecho verificado | Endpoints descubiertos y verificados, documentados en `docs/02` |
| Ninguno garantiza disponibilidad | Hecho verificado | Aislamiento por fuente: una caída no detiene la ingesta |
| Cada portal usa su propio huso y formato | Hecho verificado | Normalización a UTC y validación por rango |
| La operación no puede depender de un `pip install` | Criterio operativo | Cero dependencias: solo biblioteca estándar |
| El personal de guardia usa el celular | Criterio de uso | Tablero responsive, sin tablas que se desborden |

## 3. Flujo de datos

```
┌─────────────────────────────────────────────────────────────────────┐
│  FUENTES (HTTP, sin autenticación)                                  │
│  SMN SIVEA · UNAM · IOC/UNESCO · MEDIPORT · Windy · Náutide         │
└───────────────────────────────┬─────────────────────────────────────┘
                                │  urllib (biblioteca estándar)
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│  INGESTA — simmop.collector.pasada()                                │
│  · recorre las fuentes en orden                                     │
│  · convierte cada marca a UTC                                       │
│  · valida contra rangos físicos (calidad.validar)                   │
│  · persiste con clave única (idempotente)                           │
│  · aísla fallos: una fuente caída no tumba la pasada                │
└───────────────────────────────┬─────────────────────────────────────┘
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│  ALMACÉN — SQLite en modo WAL                                       │
│  stations · obs · port_status · forecast · ingest_log               │
└───────────────────────────────┬─────────────────────────────────────┘
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PRESENTACIÓN                                                       │
│  · reporte.consolidado()  → media + media vectorial                 │
│  · reporte.reporte_texto()→ reporte institucional                   │
│  · reporte.pronostico_3dias() → 72 h interpoladas                   │
│  · webapp.render()        → tablero HTML                            │
└─────────────────────────────────────────────────────────────────────┘
```

## 4. Principios

### 4.1 Todo en UTC

La base guarda en UTC (RFC 3339 §5.1). Las fuentes mezclan husos: el SMN
publica en hora local del puerto, la UNAM y el IOC en UTC. Convertir en la
frontera de entrada y no volver a pensar en husos es lo que evita el error
clásico de correr una serie seis horas.

El huso local (`America/Mexico_City`, UTC-6) se aplica **solo al renderizar**.
México abolió el horario de verano en 2022, así que el desplazamiento es fijo y
no hay transición estacional que modelar.

### 4.2 Trazabilidad total

Cada fila de `obs` guarda:

- `fuente` — el endpoint exacto, no el nombre del proveedor;
- `ts_obs_utc` — el instante de la medición;
- `ts_ingesta` — el instante de la captura;
- `latencia_s` — la diferencia, calculada al insertar.

Con eso se puede responder "¿de dónde salió este número y qué tan viejo es?"
sin salir de la base.

### 4.3 Idempotencia

La clave única `(station_id, variable, ts_obs_utc, fuente)` permite correr la
ingesta cada cinco minutos sin duplicar nada. Repetir una pasada es seguro, y
por eso el contenedor puede reiniciarse en cualquier momento.

### 4.4 Aislamiento por fuente

Cada fuente se ejecuta en su propio `try`. Si una falla, se revierte solo su
transacción, se anota el error en `ingest_log` y las demás continúan. La caída
de Windy no impide que se registre el estado del puerto.

### 4.5 Medición y modelo no se mezclan

Las tarjetas de tiempo real son **medición** (media de tres estaciones). El
panel de previsión es **modelo** (Windy ECMWF). Nunca se promedian entre sí, y
cada bloque declara su fuente en pantalla.

Esto es una decisión de honestidad operativa: quien decide necesita saber si un
número de 2.25 m de ola es una boya midiendo o un modelo calculando. No es lo
mismo.

## 5. Decisiones y su justificación

### 5.1 SQLite y no un motor cliente-servidor

El volumen es de decenas de miles de filas por día, un solo escritor y unos
pocos lectores. SQLite en modo WAL cubre eso sin proceso adicional, sin
configuración y sin punto de fallo extra. Un PostgreSQL sería infraestructura
sin beneficio.

### 5.2 Biblioteca estándar y no un framework web

`http.server` alcanza para cuatro rutas y una plantilla. Se evita la cadena de
dependencias, el ciclo de actualizaciones y la superficie de ataque. El sistema
debe arrancar en cualquier contenedor con Python 3.11+, y así lo hace.

### 5.3 Media aritmética para magnitudes, vectorial para direcciones

La velocidad, la temperatura, la humedad y la presión son magnitudes escalares:
su media aritmética tiene sentido. La dirección no: 350° y 10° no promedian
180°, promedian 0°. Promediar las componentes cartesianas es lo que exige
WMO-No. 8, Vol. I, Parte III, Cap. 2, §2.6.

### 5.4 Interpolar la serie del modelo en vez de rellenar con otra fuente

Los modelos entregan cada 3 h. Rellenar las horas intermedias con una fuente
distinta produce una serie dentada: 2.4 m a las 21:00, 0.9 m a las 22:00, 2.2 m
a las 00:00. Interpolar la propia serie del modelo da una curva coherente. La
otra fuente solo entra fuera del alcance temporal del modelo principal.

### 5.5 Punto marino para viento y oleaje, punto de puerto para temperatura

Medido, no supuesto: en el punto de tierra (19.18/-96.11, elevación de modelo
11 m) ECMWF entrega entre 1 y 7 km/h, mientras en el punto sobre el agua
(19.20/-96.05, elevación 1 m) entrega entre 22 y 35 km/h. El punto de tierra
subestima el viento porque está en tierra.

La temperatura va al revés: sobre el agua el modelo entrega temperatura de mar,
unos 2 °C más alta que la del puerto. Para el reporte, la del puerto.

### 5.6 El estado del puerto se lee, no se infiere

La pregunta "¿está abierto?" se responde con el webmethod `estadoPuerto` del
tablero de la Autoridad Portuaria, que publica el estado oficial con fecha y
hora del último cambio. No se deduce del oleaje ni del viento. Inferir una
decisión administrativa a partir de una medición física sería inventar
información.

## 6. Componentes

| Módulo | Responsabilidad |
|---|---|
| `config` | Constantes, catálogo de estaciones, rangos, preferencias de fuente |
| `unidades` | Conversiones exactas y media vectorial |
| `calidad` | Validación por rango físico y bitácora de descartes |
| `almacen` | Esquema, conexión, inserción idempotente, consultas |
| `collector` | Orquestación de la pasada, aislamiento de fallos |
| `fuentes/*` | Un módulo por proveedor, con contrato común |
| `reporte` | Consolidación, reporte institucional, previsión de 72 h |
| `webapp` | Servidor HTTP y plantilla del tablero |
| `__main__` | Interfaz de línea de comandos |

## 7. Lo que el sistema no hace

- **No decide.** Informa. La apertura y el cierre son facultad de la Capitanía.
- **No mide oleaje.** No existe sensor; reporta modelo y lo dice.
- **No garantiza a los proveedores.** Si el SMN cae, se registra; no se
  sustituye con datos inventados.
- **No calibra sensores.** Valida coherencia física, no exactitud instrumental.
- **No sustituye la observación directa** ni el juicio del personal de guardia.
