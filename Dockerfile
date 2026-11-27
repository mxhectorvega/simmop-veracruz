# SIMMOP Veracruz — imagen de ejecución
# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
#
# Imagen mínima: el sistema solo usa la biblioteca estándar, así que no hay
# capa de dependencias. Se fija la versión mayor de Python para que la imagen
# sea reproducible.

FROM python:3.12-slim

LABEL org.opencontainers.image.title="SIMMOP Veracruz" \
      org.opencontainers.image.description="Sistema de Monitoreo Meteorológico y Operativo Portuario — Puerto de Veracruz" \
      org.opencontainers.image.authors="Héctor Vega <mxhectorvega@gmail.com>" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.source="https://github.com/mxhectorvega/simmop-veracruz" \
      org.opencontainers.image.version="1.0.0"

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    TZ=America/Mexico_City \
    SIMMOP_PORT=8796 \
    SIMMOP_INTERVALO_S=300 \
    PYTHONPATH=/app/src

WORKDIR /app

# Solo el código y el esquema: la documentación y las pruebas no van a la imagen.
COPY src/ /app/src/
COPY sql/ /app/sql/
COPY assets/ /app/assets/

# Usuario sin privilegios. El contenedor no necesita root para nada.
RUN useradd --create-home --shell /usr/sbin/nologin simmop \
 && mkdir -p /app/data \
 && chown -R simmop:simmop /app
USER simmop

EXPOSE 8796

HEALTHCHECK --interval=60s --timeout=10s --start-period=30s --retries=3 \
    CMD python3 -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8796/salud',timeout=5)"

CMD ["python3", "-m", "simmop", "run"]
