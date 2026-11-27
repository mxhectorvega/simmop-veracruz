# SIMMOP Veracruz — tareas de desarrollo
# SPDX-License-Identifier: MIT
#
# Atajos para las operaciones de todos los días. Ninguno requiere
# dependencias externas salvo `ruff`/`mypy`, que son opcionales.

SHELL := /bin/bash
export PYTHONPATH := src
PY := python3
IMAGEN := simmop-veracruz
CONTENEDOR := simmop
PUERTO := 8796

.DEFAULT_GOAL := ayuda
.PHONY: ayuda instalar pruebas lint tipos collect serve run reporte limpiar \
        docker-construir docker-arriba docker-abajo docker-logs docker-reiniciar

ayuda:  ## Muestra esta ayuda
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

instalar:  ## Instala el paquete en modo editable
	$(PY) -m pip install -e ".[dev]"

pruebas:  ## Corre la suite de pruebas
	$(PY) -m unittest discover -s tests -v

lint:  ## Revisa el estilo con ruff
	ruff check src tests

tipos:  ## Revisa los tipos con mypy
	mypy src

collect:  ## Una pasada de ingesta
	$(PY) -m simmop collect -v

serve:  ## Tablero web en primer plano
	$(PY) -m simmop serve

run:  ## Ingesta continua + tablero (modo contenedor)
	$(PY) -m simmop run

reporte:  ## Reporte institucional en texto plano
	$(PY) -m simmop report

limpiar:  ## Borra cachés y artefactos de construcción
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf build dist *.egg-info .pytest_cache .ruff_cache .mypy_cache

docker-construir:  ## Construye la imagen
	docker build -t $(IMAGEN):latest .

docker-arriba:  ## Levanta el contenedor
	docker compose up -d

docker-abajo:  ## Detiene y retira el contenedor
	docker compose down

docker-logs:  ## Sigue la bitácora de ingesta
	docker logs -f $(CONTENEDOR)

docker-reiniciar:  ## Reinicia el contenedor (recarga el código montado)
	docker restart $(CONTENEDOR)
