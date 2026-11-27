# Cómo contribuir

Gracias por el interés. Este es un sistema operativo: lo que se despliega lo
usa personal de guardia para decidir si el puerto abre. Las contribuciones se
evalúan con ese criterio.

## Antes de empezar

1. Lee [`docs/01-arquitectura.md`](docs/01-arquitectura.md) y
   [`docs/04-normas-y-estandares.md`](docs/04-normas-y-estandares.md).
2. Revisa [`CHANGELOG.md`](CHANGELOG.md) para saber qué cambió y por qué.

## Preparar el entorno

```bash
git clone https://github.com/mxhectorvega/simmop-veracruz.git
cd simmop-veracruz
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make pruebas
```

No hay dependencias de ejecución. `ruff` y `mypy` son opcionales.

## Reglas del proyecto

### 1. Cita la norma

Toda decisión técnica que dependa de un estándar debe citarlo con documento,
número y **sección**. "Cumple con la OMM" no es una cita; "WMO-No. 8, Vol. I,
Parte III, Cap. 2, §2.6" sí lo es.

Si el estándar no aplica al dominio, no se impone. Si la arquitectura ya
resolvió el asunto de otro modo, se documenta cómo se resolvió en lugar de
reproponer la norma.

### 2. Los datos no se inventan

Un campo vacío se reporta vacío. No se rellena con otra fuente, con memoria de
días pasados ni con una estimación razonable. Si una medición no existe —el
oleaje en sitio, por ejemplo— se dice que no existe y se declara la fuente
alterna como lo que es: un modelo.

### 3. Medición y modelo no se mezclan

Nunca en una misma cifra. Cada bloque declara su origen, y la interfaz lo
muestra.

### 4. Todo a UTC

La base guarda en UTC (RFC 3339 §5.1). El huso local se aplica solo al
renderizar.

### 5. Una fuente, un módulo

Cada proveedor vive en `src/simmop/fuentes/`, implementa
`ingesta(db, bitacora) -> int`, no lanza excepciones hacia arriba y registra el
endpoint exacto en la columna `fuente`.

## Flujo de trabajo

1. Abre un *issue* describiendo el problema antes de mandar código.
2. Crea una rama desde `main`: `fix/…`, `feat/…`, `docs/…`.
3. Escribe la prueba **antes** del arreglo. Si es un fallo de datos, incluye la
   respuesta real del proveedor como fixture.
4. Commits en [Conventional Commits 1.0.0](https://www.conventionalcommits.org/es/v1.0.0/):

```
feat(fuentes): agrega sensor de oleaje del IMT
fix(unidades): normaliza 360 a 0 en la media vectorial
docs(normas): cita la sección de WMO-No. 8 sobre promedios
```

5. Asegura que pasa todo:

```bash
make pruebas && make lint && make tipos
```

6. Abre el *pull request* explicando **qué norma o medición** respalda el
   cambio. Los PR sin justificación técnica se cierran.

## Estilo

- Español en comentarios, docstrings, documentación y mensajes de commit.
- Los identificadores del código en español cuando nombran conceptos del
  dominio (`viento_kmh`, `port_status`), en inglés cuando son convención del
  lenguaje.
- PEP 8, PEP 257, PEP 484. Línea máxima 100.
- Cada módulo lleva su docstring de cabecera explicando el porqué, no el qué.
- Cabeceras SPDX en todo archivo fuente:

```python
# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
```

## Qué no se acepta

- Dependencias nuevas sin justificación escrita. El sistema debe arrancar con
  la biblioteca estándar.
- Automatizaciones que oculten un fallo del proveedor. Si una fuente cae, se
  registra y se ve.
- Umbrales de apertura o cierre de puerto codificados. Esa decisión es de la
  Capitanía, no del software.
- Credenciales, tokens o rutas internas en el repositorio.

## Licencia de las contribuciones

Al contribuir aceptas que tu aportación se publique bajo la licencia MIT del
proyecto (licencia entrante = licencia saliente).
