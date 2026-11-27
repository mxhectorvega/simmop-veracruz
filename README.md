# SIMMOP Veracruz

**Sistema de Monitoreo Meteorológico y Operativo Portuario**

Ingesta, normalización y reporte de las condiciones meteorológicas y
oceanográficas del puerto de Veracruz, para sustentar la decisión de **abrir o
cerrar el puerto** a la navegación menor y mayor.

> Capitanía de Puerto Regional en Veracruz — Departamento de Meteorología
> Secretaría de Marina · Autoridad Marítima Nacional

[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Dependencias: ninguna](https://img.shields.io/badge/dependencias-ninguna-success.svg)](#instalación)
[![Datos: RFC 3339 · ISO 8601](https://img.shields.io/badge/datos-RFC%203339%20%C2%B7%20ISO%2086001-informational.svg)](docs/04-normas-y-estandares.md)

---

## El problema

El puerto de Veracruz decide cada día si abre o cierra a la navegación. Esa
decisión depende de viento, racha, oleaje y nivel del mar. En la práctica:

- las boyas de oleaje de la Autoridad Portuaria están fuera de servicio;
- el tablero oficial muestra `EN MANTENIMIENTO` con todos los sensores en `0`;
- los datos vivos están dispersos en cinco portales, en husos y formatos
  distintos, y ninguno entrega una serie lista para decidir.

Este sistema integra esas fuentes en una sola base local, normaliza todo a UTC,
valida cada lectura contra rangos físicos y produce el reporte institucional.

## Qué hace

| | |
|---|---|
| **Ingesta** | 7 fuentes públicas cada 5 minutos: SMN, UNAM, IOC/UNESCO, ASIPONA, Windy y Náutide |
| **Normalización** | todo a UTC (RFC 3339), con latencia medida por observación |
| **Control de calidad** | rangos físicos por variable; lo inválido se descarta y se registra |
| **Consolidación** | media aritmética de 3 estaciones; dirección por media **vectorial** |
| **Previsión** | 72 h horarias desde Windy (ECMWF HRES + WAM), con respaldo Náutide |
| **Reporte** | formato institucional de la Capitanía, listo para copiar |
| **Tablero** | web, responsive, tema claro/oscuro según el sistema, WCAG 2.2 AA |

## Estado verificado

```
Fuente                Variables              Latencia real medida
VERACRUZ_SMN (SMN)    viento/racha/temp/...  10-15 min
VERA_UNAM (mareógr.)  nivel mar + meteo      12-15 min
VERA_IOC (UNESCO)     nivel del mar          17 min / 2-3 h
I_SACRIFICIOS (SEMAR) viento/racha/temp/...  30-60 min
mediport (ASIPONA)    estado navegación      por evento
WINDY (ECMWF)         pronóstico 72 h        paso 3 h, interpolado a 1 h
```

**Oleaje medido en sitio: no existe.** Ninguna estación meteorológica del SMN
mide olas y la boya del IMT está fuera de servicio. Para altura de ola el
sistema reporta **modelo** (ECMWF WAM) y lo declara como tal en el tablero y en
el reporte. No se presenta un modelo como si fuera una medición.

## Instalación

Sin dependencias externas: solo la biblioteca estándar de Python 3.11 o superior.

```bash
git clone https://github.com/mxhectorvega/simmop-veracruz.git
cd simmop-veracruz

export PYTHONPATH=src
python -m simmop collect     # una pasada de ingesta
python -m simmop report      # reporte institucional
python -m simmop serve       # tablero en http://localhost:8796
```

### Contenedor (producción)

```bash
docker compose up -d
docker logs -f simmop
```

Arranca con ingesta continua y tablero. El directorio del proyecto se monta en
`/app`, así que editar el código y reiniciar basta, sin reconstruir la imagen.

### Pruebas

```bash
export PYTHONPATH=src
python -m unittest discover -s tests -v     # 41 pruebas
```

## Uso

```
python -m simmop collect [--loop] [-v]   ingesta (una pasada o continua)
python -m simmop serve                   tablero web
python -m simmop run                     ingesta continua + tablero
python -m simmop report [--json]         reporte institucional / consolidado
python -m simmop --version               versión
```

Rutas del tablero:

| Ruta | Contenido |
|---|---|
| `/` | tablero completo, autorefresco cada 60 s |
| `/api/estado.json` | consolidado + previsión de 72 h en JSON |
| `/reporte.txt` | reporte institucional en texto plano |
| `/salud` | sonda de salud |

## Arquitectura

```
        FUENTES HTTP                   INGESTA                    ALMACÉN
 ┌──────────────────────────┐   ┌───────────────────┐   ┌────────────────────┐
 │ SMN SIVEA   (JSON/CSV)   │   │  collector.pasada │   │ SQLite (WAL)       │
 │ UNAM mareógrafo (CSV)    │──▶│  ─ una fuente     │──▶│  stations · obs    │
 │ IOC/UNESCO  (JSON)       │   │    no tumba a las │   │  port_status       │
 │ MEDIPORT    (JSON)       │   │    demás          │   │  forecast          │
 │ Windy       (JSON)       │   │  ─ normaliza UTC  │   │  ingest_log        │
 │ Náutide     (JSON)       │   │  ─ valida rangos  │   └────────────────────┘
 └──────────────────────────┘   └───────────────────┘             │
                                                                  ▼
                                         ┌────────────────────────────────────┐
                                         │ reporte · webapp                   │
                                         │  · consolidado (media + vectorial) │
                                         │  · reporte institucional           │
                                         │  · tablero web                     │
                                         └────────────────────────────────────┘
```

Principios de diseño:

1. **Todo en UTC.** El huso local (UTC-6) se aplica solo al renderizar.
2. **Trazabilidad total.** Cada fila guarda la fuente exacta, el instante de la
   medición y el de captura; la latencia se calcula, no se supone.
3. **Idempotencia.** La clave única (estación, variable, instante, fuente) hace
   que repetir una pasada no duplique nada.
4. **Aislamiento por fuente.** La caída de un proveedor no detiene la ingesta.
5. **Medición ≠ modelo.** Nunca se mezclan en una misma cifra, y cada bloque
   declara su origen.

Detalle completo en [`docs/01-arquitectura.md`](docs/01-arquitectura.md).

## Estructura

```
simmop-veracruz/
├── src/simmop/                  código del sistema
│   ├── config.py                constantes, catálogo, rangos, preferencias
│   ├── unidades.py              conversiones y media vectorial
│   ├── calidad.py               validación por rango físico
│   ├── almacen.py               SQLite: esquema, ingesta, consultas
│   ├── collector.py             orquestador de la ingesta
│   ├── reporte.py               consolidación y reporte institucional
│   ├── webapp.py                servidor HTTP y plantilla del tablero
│   ├── __main__.py              interfaz de línea de comandos
│   └── fuentes/                 un módulo por proveedor
├── sql/schema.sql               esquema de la base
├── docs/                        documentación
├── tests/                       41 pruebas unitarias
├── scripts/                     utilidades (favicon, watchdog de cron)
├── assets/                      escudo y favicons
└── deploy/                      systemd y Cloudflare
```

## Documentación

| Documento | Contenido |
|---|---|
| [01 · Arquitectura](docs/01-arquitectura.md) | diseño, flujo de datos, decisiones |
| [02 · Fuentes de datos](docs/02-fuentes-de-datos.md) | cada endpoint, con sus trampas |
| [03 · Modelo de datos](docs/03-modelo-de-datos.md) | tablas, claves, invariantes |
| [04 · Normas y estándares](docs/04-normas-y-estandares.md) | qué norma rige cada decisión |
| [05 · Calidad de datos](docs/05-calidad-de-datos.md) | rangos, descartes, latencia |
| [06 · Operación](docs/06-operacion.md) | despliegue, diagnóstico, respaldo |
| [07 · Publicación](docs/07-publicacion.md) | Cloudflare Tunnel y DNS |
| [08 · Glosario](docs/08-glosario.md) | términos meteorológicos y marítimos |

## Aviso importante

Este sistema **informa**; no decide. El criterio de apertura y cierre del puerto
es facultad exclusiva de la Capitanía de Puerto. El software no sustituye la
observación directa ni el juicio del personal de guardia, y sus salidas deben
leerse junto con los avisos oficiales del SMN, de la Capitanía y de Protección
Civil.

## Licencia

MIT — ver [LICENSE](LICENSE). La licencia cubre el software.

Los datos son de terceros y conservan su titularidad; la atribución de cada
fuente está en [NOTICE](NOTICE).

---

Hecho en Veracruz, Ver. · Secretaría de Marina · Autoridad Marítima Nacional
