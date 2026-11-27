# 04 · Normas y estándares

Este documento declara **qué norma rige cada decisión** del sistema. No es un
adorno: es la justificación técnica de por qué las cosas se hacen como se
hacen, y la referencia para revisar si un cambio las respeta.

Criterio de cita: se nombra el documento, su número y la **sección** cuando se
verificó su texto. Una mención sin sección es una mención, no una cita. Cuando
no se pudo verificar la sección exacta, se dice.

---

## 1. Observación meteorológica

### WMO-No. 8 — *Guide to Instruments and Methods of Observation*
Organización Meteorológica Mundial, edición 2023.

Es la referencia autoritativa de instrumentación y métodos de observación
dentro del Sistema Mundial Integrado de Observación (WIGOS).

| Lo que tomamos | Dónde |
|---|---|
| La dirección del viento se reporta como la dirección **de donde sopla**, relativa al norte verdadero | Vol. I, Cap. 5 |
| El viento se promedia sobre **2 o 10 minutos**; para uso sinóptico, 10 minutos | Vol. I, Cap. 5, §5.8.2 |
| La velocidad del viento se mide a **10 m** sobre el terreno (definición internacional de "viento en superficie") | Vol. I, Cap. 5 |
| **Los promedios se calculan sobre componentes cartesianas**, no sobre el ángulo | Vol. I, **Parte III, Cap. 2, §2.6** |
| Rango operativo: velocidad 0–75 m/s; dirección 0–360° con resolución de 1° | Vol. I, Cap. 5 (tabla de requisitos) |
| La altura de ola significativa se promedia sobre 20 minutos | Vol. I, Cap. 5 |
| Rango operativo de ola significativa: 0–50 m, resolución 0.1 m | Vol. I, Cap. 5 |

**Consecuencia directa en el código.** El punto §2.6 es la razón por la que
`unidades.media_vectorial()` promedia `cos` y `sin` y no grados. Promediar 350°
y 10° aritméticamente da 180° — el rumbo opuesto al real. La prueba
`test_caso_del_norte` blinda ese caso.

Los límites de `config.RANGOS` para viento y oleaje salen de la tabla de
requisitos del Cap. 5.

---

## 2. Unidades y magnitudes

### BIPM — *The International System of Units (SI)*, 9.ª edición
Bureau International des Poids et Mesures.

| Lo que tomamos | Dónde |
|---|---|
| El nudo: 1 kn = 1852/3600 m/s exactos | **Tabla 8** |
| El símbolo habitual del nudo es **`kn`** | **Tabla 8, nota (f)** |
| La milla náutica: 1 M = 1852 m exactos | Tabla 8 |
| El kelvin y la escala Celsius: T(°C) = T(K) − 273.15 | §2.3.1 |
| El hectopascal es 100 Pa, y equivale al milibar | §3 (unidades derivadas) |

Cita textual de la Tabla 8, nota (f):

> "El nudo se define como una milla náutica por hora. No hay símbolo acordado a
> nivel internacional, pero se usa habitualmente el símbolo **kn**."

### ISO 80000-3 — *Quantities and units — Part 3: Space and time*
International Organization for Standardization.

| Lo que tomamos | Dónde |
|---|---|
| Símbolo del nudo: **`kn`** | Tabla de unidades de velocidad |
| 1 ft = 0.3048 m exactos | Tabla de unidades de longitud |

**Consecuencia directa.** El símbolo que usa el sistema es `kn`. **No se usa
`kt`**: esa es la forma que recomienda la OACI para aviación (Anexo 5 al
Convenio de Aviación Civil Internacional) y además coincide con el símbolo SI
de la kilotonelada. En un contexto marítimo, `kt` es incorrecto.

En español la unidad se llama **nudo** (plural nudos). El reporte institucional
usa la palabra; las tablas y tarjetas usan el símbolo `kn`.

### OACI — *Annex 5 to the Convention on International Civil Aviation*
Se cita únicamente para explicar por qué **no** se usa `kt`: es su
recomendación para aviación, no para el ámbito marítimo.

### IHO — *Chart No. 1: Positions, Distances, Directions, Compass*
Organización Hidrográfica Internacional. Recomienda `kn` como símbolo del nudo,
en coincidencia con ISO y el BIPM.

---

## 3. Fecha y hora

### RFC 3339 — *Date and Time on the Internet: Timestamps*
IETF, julio de 2002.

| Lo que tomamos | Dónde |
|---|---|
| **UTC** como base de interoperabilidad | §4.1 |
| Perfil de formato de fecha y hora | **§5.6** (Internet Date/Time Format) |
| Componentes: `date-fullyear`, `date-month`, `date-mday`, `time-hour`, `time-minute`, `time-second` | §5.6 |

**Consecuencia directa.** La base guarda todas las marcas en UTC con formato
`YYYY-MM-DD HH:MM:SS`. El huso local se aplica solo al renderizar. Las fuentes
mezclan husos —el SMN publica en hora local, la UNAM y el IOC en UTC— y
convertir en la frontera de entrada es lo que evita desplazar una serie seis
horas.

### ISO 8601 — *Date and time — Representations for information interchange*
Parte 1: reglas básicas. RFC 3339 §5.6 es un perfil de ISO 8601, así que
cumplir el primero satisface al segundo en lo aplicable a marcas de tiempo.

### Ley de los Husos Horarios (México), DOF 28-10-2022
México abolió el horario de verano en 2022. La zona del puerto es UTC-6 fijo,
sin transición estacional. Por eso `config.CST` es un desplazamiento fijo y no
se modela horario de verano.

### EPSG:4326 / ISO 19111 — *Geographic information — Referencing by coordinates*
Coordenadas en WGS 84, grados decimales. Todas las coordenadas del catálogo de
estaciones están en este sistema.

---

## 4. Formatos de intercambio

| Formato | Norma | Uso en el sistema |
|---|---|---|
| JSON | **RFC 8259** | Respuestas de SMN SIVEA, IOC, MEDIPORT, Windy, Náutide; API del tablero |
| CSV | **RFC 4180** | Reportes del SMN y series del mareógrafo UNAM |
| HTTP/1.1 | **RFC 9110** (semántica) y **RFC 9112** (protocolo) | Todas las peticiones salientes y el servidor del tablero |
| UTF-8 | **RFC 3629** | Codificación de todo el texto |
| URI | **RFC 3986** | Construcción de endpoints y codificación de parámetros |

---

## 5. Ingeniería de software

| Norma | Qué rige |
|---|---|
| **Semantic Versioning 2.0.0** | Numeración de versiones (`MAYOR.MENOR.PARCHE`) |
| **Keep a Changelog 1.1.0** | Formato de `CHANGELOG.md` |
| **Conventional Commits 1.0.0** | Formato de los mensajes de commit |
| **SPDX 3.x** (lista de licencias) | Identificador `MIT` y cabeceras `SPDX-License-Identifier` |
| **REUSE** (recomendación de la FSFE) | Cabeceras SPDX en todos los archivos fuente |
| **PEP 8** | Estilo del código Python |
| **PEP 257** | Docstrings |
| **PEP 484** y **PEP 604** | Anotaciones de tipo |
| **PEP 621** | Metadatos del proyecto en `pyproject.toml` |
| **PEP 517 / 518** | Sistema de construcción |
| **ISO/IEC 25010** | Modelo de calidad de producto: los criterios de mantenibilidad y fiabilidad guían la separación en módulos |
| **ISO/IEC/IEEE 12207** | Procesos del ciclo de vida del software |
| **IEEE 754** | Aritmética de punto flotante (de ahí el caso 360.0 vs 0.0) |

---

## 6. Seguridad

| Norma | Qué rige |
|---|---|
| **ISO/IEC 27001 / 27002** | Control de acceso y gestión de secretos: credenciales fuera del repositorio, archivos modo 600 |
| **CIS Docker Benchmark** | Endurecimiento del contenedor: sin privilegios, `read_only`, `cap_drop: ALL`, `no-new-privileges` |
| **OWASP Top 10** | Prevención de traversal de ruta en el servidor de archivos estáticos (filtro por `basename`) |
| **RFC 9110 §15** | Códigos de estado HTTP correctos (`200`, `404`, `500`) |

---

## 7. Accesibilidad y presentación

| Norma | Qué rige |
|---|---|
| **WCAG 2.2, nivel AA** | Contraste mínimo 4.5:1 en texto normal; información no transmitida solo por color; la página funciona sin JavaScript |
| **WAI-ARIA 1.2** | Uso de HTML semántico antes que ARIA; solo `role` y `alt` donde aportan |
| **RFC 4180** | Formato del reporte exportable |
| **Unicode CLDR** | Nombres de meses y días en español (`es-MX`) |

**Consecuencia directa.** El estado del puerto se muestra con texto
(`CERRADO` / `ABIERTO`) además del color del distintivo. Un daltónico de
rojo-verde —el 8 % de los hombres— lee el estado igual. El tablero respeta
`prefers-color-scheme` para no imponer un tema.

---

## 8. Dominio marítimo y portuario

| Norma | Qué rige |
|---|---|
| **WMO-No. 306** *Manual on Codes* | Referencia para la codificación de mensajes sinópticos; no se implementa, se cita como contexto de los códigos del SMN |
| **IOC/UNESCO GLOSS** | Red Global de Observación del Nivel del Mar, marco del servicio de monitoreo que se consume |
| **Ley de Puertos** (México) y **Reglamento** | Contexto institucional de la Capitanía de Puerto |
| **Ley de Navegación y Comercio Marítimos** | Contexto de la navegación menor y mayor |
| **Convenio SOLAS, Cap. V** | Contexto de los servicios meteorológicos para la navegación |

Estas normas de dominio se citan para situar el sistema. **El software no
implementa ni sustituye la facultad de la Capitanía** de declarar abierta o
cerrada la navegación.

---

## 9. Trazabilidad: cada decisión y su norma

| Decisión en el código | Norma que la respalda |
|---|---|
| Todo en UTC, formato `YYYY-MM-DD HH:MM:SS` | RFC 3339 §4.1 y §5.6 |
| Dirección = de donde sopla el viento | WMO-No. 8, Vol. I, Cap. 5 |
| Dirección por media **vectorial** | WMO-No. 8, Vol. I, Parte III, Cap. 2, §2.6 |
| Símbolo del nudo: `kn` | ISO 80000-3; BIPM Tabla 8 nota (f); IHO |
| 1 kn = 1.852 km/h; 1 ft = 0.3048 m | BIPM Tabla 8; ISO 80000-3 |
| Rango de viento 0–250 km/h | WMO-No. 8, Vol. I, Cap. 5 (0–75 m/s) |
| Rango de ola 0–20 m | WMO-No. 8, Vol. I, Cap. 5 (0–50 m, acotado al litoral) |
| Temperatura en °C, presión en hPa | BIPM §2.3.1 y §3 |
| Coordenadas en grados decimales | EPSG:4326 / ISO 19111 |
| JSON para la API, CSV para los reportes | RFC 8259; RFC 4180 |
| Estado del puerto se lee, no se infiere | Ley de Puertos; facultad de la Capitanía |
| Texto del estado además del color | WCAG 2.2, criterio 1.4.1 (Uso del color) |
| Contenedor sin privilegios | CIS Docker Benchmark |
| Cero dependencias de ejecución | ISO/IEC 25010 (fiabilidad, mantenibilidad) |

---

## 10. Lo que este sistema no pretende cumplir

- **No es un sistema certificado de observación meteorológica.** Consume datos
  de terceros; no opera instrumentos ni calibra sensores.
- **No implementa WMO-No. 306.** No genera mensajes sinópticos BUFR ni CREX.
- **No sustituye el criterio de la Capitanía.** Informa; no decide.
- **No es apto para navegación.** Los pronósticos son de un modelo numérico de
  rejilla gruesa, no de un servicio autorizado para planificación de derrota.

Cualquier afirmación de cumplimiento en este documento se limita a lo
explícitamente citado. Lo demás es referencia de contexto.
