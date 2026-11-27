# Historial de cambios

Todos los cambios relevantes de este proyecto se documentan en este archivo.

El formato sigue [Keep a Changelog 1.1.0](https://keepachangelog.com/es-ES/1.1.0/)
y el versionado sigue [Semantic Versioning 2.0.0](https://semver.org/lang/es/).

## [Sin publicar]

### Por hacer
- Sensor de oleaje propio: la medición en sitio sigue sin existir.
- Acceso formal a la API del Centro de Control y Procesamiento de Datos de
  SEMAR, para el nivel del mar sin depender de scraping.
- Umbrales de semáforo de riesgo, formalizados con la Capitanía.

## [1.0.0] — 2026-11-27

Primera versión en producción. Reestructuración completa del prototipo en un
paquete instalable, con documentación y pruebas.

### Añadido
- Paquete `simmop` con módulos separados: configuración, unidades, calidad,
  almacén, colector, reporte y servidor web.
- Una fuente por módulo en `simmop.fuentes`, con contrato común de ingesta.
- Interfaz de línea de comandos `python -m simmop` con las órdenes
  `collect`, `serve`, `run` y `report`.
- **Control de calidad**: validación por rango físico de cada variable. Los
  valores imposibles se descartan y quedan registrados en `ingest_log`.
- **Oleaje real desde Windy**: descubrimiento del *minifest* de cada modelo y
  del endpoint de pronóstico puntual `ecmwf-wam`, que sí entrega altura de ola
  significativa, periodo y dirección.
- Previsión de 72 h horarias con interpolación de la serie de 3 h del modelo.
- Punto marino para viento y oleaje, y punto de puerto para temperatura,
  humedad y presión (medido: el punto de tierra subestima el viento).
- Tablero con tema claro/oscuro según el sistema y escudo institucional.
- Favicon generado a partir del escudo de la Capitanía.
- 41 pruebas unitarias: unidades, calidad, parseo de fuentes y almacén.
- Documentación en `docs/`: arquitectura, fuentes, modelo de datos, normas,
  calidad, operación, publicación y glosario.
- Archivos de estándar: `LICENSE` (MIT), `CHANGELOG`, `CONTRIBUTING`,
  `CODE_OF_CONDUCT`, `SECURITY`, `CITATION.cff`, `.editorconfig`,
  `.gitattributes`, `pyproject.toml` y `Makefile`.

### Cambiado
- **Estructura**: de cinco scripts sueltos en la raíz a un paquete bajo `src/`.
- **Contenedor**: la imagen ya no monta el código; ahora monta solo `./data`.
  Se ejecuta sin privilegios, con sistema de archivos de solo lectura y todas
  las capacidades retiradas.
- **Reporte**: encabezado institucional corregido (`Secretaría de Marina`, no
  `SECRETARÍA DE MARINA`) y pie reordenado (reportó, dirección, correo).
- **Unidades**: el nudo se escribe `nudos` en el reporte institucional y `kn`
  en tablas y tarjetas. Se abandonó `kt`, que es la variante de aviación de la
  OACI, por no corresponder al ámbito marítimo.

### Corregido
- **Media vectorial**: el redondeo podía devolver `360.0` en vez de `0.0` por
  error de punto flotante (350° y 10° daban 359.9999999999999). Se normaliza.
- **Parseo del CSV del SMN**: el orden de las columnas cambia entre estaciones;
  se mapea por nombre de encabezado, nunca por índice.
- **Presión corrupta**: una celda vacía del reporte del SMN llegaba como `0` y
  arrastraba la media. Ahora se descarta y se registra.
- **Mezcla dentada en la previsión**: las horas intermedias del modelo de 3 h
  se rellenaban con otra fuente, produciendo discontinuidades. Ahora se
  interpola la serie del propio modelo.
- **Punto de viento equivocado**: se usaba el punto de la ciudad, que entrega
  1–7 km/h donde el punto marino entrega 22–35 km/h.

### Notas
- Sin dependencias externas: solo biblioteca estándar de Python 3.11+.
- Sin licencia de terceros que arrastrar: todo el código es propio.

[Sin publicar]: https://github.com/mxhectorvega/simmop-veracruz/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/mxhectorvega/simmop-veracruz/releases/tag/v1.0.0
