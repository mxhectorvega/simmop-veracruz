# 06 · Operación

## 1. Requisitos

- **Python 3.11 o superior.** Sin dependencias externas: solo biblioteca
  estándar.
- Un lugar donde escribir la base (por defecto `./data`, o `SIMMOP_DATA`).
- Salida a internet hacia los portales de las fuentes.

No requiere GPU, ni base de datos externa, ni servicios de terceros. Consumo
medido en producción: menos de 100 MB de memoria y menos del 1 % de un núcleo.

---

## 2. Instalación

### 2.1 Directa (desarrollo)

```bash
git clone https://github.com/mxhectorvega/simmop-veracruz.git
cd simmop-veracruz
export PYTHONPATH=src

python -m simmop collect -v   # una pasada de ingesta
python -m simmop report       # reporte institucional
python -m simmop serve        # tablero en http://localhost:8796
```

### 2.2 Contenedor (producción)

```bash
docker compose up -d --build
docker compose logs -f
```

El contenedor corre como usuario sin privilegios, con el sistema de archivos de
solo lectura y todas las capacidades retiradas. Solo `./data` es escribible.

```
simmop    10.0.0.21:8796->8796/tcp    healthy
```

---

## 3. Variables de entorno

| Variable | Por defecto | Descripción |
|---|---|---|
| `SIMMOP_PORT` | `8796` | Puerto del tablero |
| `SIMMOP_INTERVALO_S` | `300` | Cadencia de la ingesta, en segundos |
| `SIMMOP_DATA` | `./data` | Directorio de la base |
| `TZ` | `America/Mexico_City` | Huso para el renderizado (la base siempre es UTC) |

---

## 4. Órdenes

```
python -m simmop collect [--loop] [-v]   ingesta: una pasada o continua
python -m simmop serve                   tablero web (bloqueante)
python -m simmop run                     ingesta continua + tablero
python -m simmop report [--json]         reporte institucional o consolidado
python -m simmop --version               versión
```

`run` es lo que ejecuta el contenedor: hace una pasada síncrona, lanza el bucle
de ingesta en un hilo y sirve el tablero en primer plano.

---

## 5. Rutas del tablero

| Ruta | Contenido | Tipo |
|---|---|---|
| `/` | tablero completo, autorefresco cada 60 s | `text/html` |
| `/api/estado.json` | consolidado + previsión de 72 h | `application/json` |
| `/reporte.txt` | reporte institucional en texto plano | `text/plain` |
| `/salud` | sonda de salud | `application/json` |
| `/assets/<archivo>` | escudo y favicons | imagen |

---

## 6. Despliegue con systemd

Alternativa al contenedor, para instalar directo en el servidor.

`deploy/systemd/simmop.service`:

```ini
[Unit]
Description=SIMMOP Veracruz — monitoreo meteorológico y operativo portuario
Documentation=https://github.com/mxhectorvega/simmop-veracruz
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=simmop
Group=simmop
WorkingDirectory=/opt/simmop
Environment=PYTHONPATH=/opt/simmop/src
Environment=SIMMOP_DATA=/var/lib/simmop
Environment=SIMMOP_PORT=8796
Environment=SIMMOP_INTERVALO_S=300
Environment=TZ=America/Mexico_City
ExecStart=/usr/bin/python3 -m simmop run

Restart=always
RestartSec=10

# Endurecimiento
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/lib/simmop
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectControlGroups=true
RestrictAddressFamilies=AF_INET AF_INET6
RestrictNamespaces=true
LockPersonality=true
MemoryDenyWriteExecute=true

[Install]
WantedBy=multi-user.target
```

```bash
sudo useradd --system --home /opt/simmop --shell /usr/sbin/nologin simmop
sudo mkdir -p /opt/simmop /var/lib/simmop
sudo chown -R simmop:simmop /opt/simmop /var/lib/simmop
# copiar el proyecto en /opt/simmop
sudo cp deploy/systemd/simmop.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now simmop
systemctl status simmop
```

---

## 7. Diagnóstico

### 7.1 ¿Está vivo?

```bash
curl -s http://10.0.0.21:8796/salud
# {"ok": true, "version": "1.0.0"}
```

### 7.2 ¿La ingesta está corriendo?

```bash
docker logs --tail 20 simmop
# 2026-11-27 05:31:12 {"sivea": 0, "reporte_sivea": 0, "unam": 0, ...}
```

Un `0` es normal cuando no hay nada nuevo: la ingesta es idempotente y solo
cuenta filas realmente insertadas.

### 7.3 ¿Alguna fuente está caída?

```bash
sqlite3 data/meteo.db "
  SELECT fuente, ok, filas, detalle
  FROM ingest_log
  WHERE ts_utc > datetime('now','-1 hour') AND ok = 0
  ORDER BY id DESC;"
```

La fuente `calidad/rango` en esa lista **no es una caída**: es un descarte por
rango físico, que es el comportamiento correcto.

### 7.4 ¿Qué tan fresca es la lectura?

```bash
sqlite3 data/meteo.db "
  SELECT station_id, variable, ts_obs_utc, latencia_s
  FROM obs
  WHERE variable = 'viento_kmh'
  GROUP BY station_id HAVING ts_obs_utc = MAX(ts_obs_utc);"
```

### 7.5 ¿La base crece sin control?

```bash
du -h data/meteo.db
sqlite3 data/meteo.db "SELECT COUNT(*) FROM obs;"
```

La purga corre al final de cada pasada y mantiene 30 días de observaciones. El
tamaño se estabiliza en unos pocos megabytes.

### 7.6 Fallos frecuentes

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `sivea` devuelve `[]` o `500` | El SMN falla de forma intermitente | Reintentar; no es un bloqueo permanente |
| `unam` devuelve 404 en un archivo | Se pidió un CSV que no existe | Verificar que sea uno de los seis documentados |
| `windy` devuelve "Model not found" | Modelo o ruta mal escritos | Usar `ecmwf-hres` y `ecmwf-wam` por la vía `point` |
| `mediport` falla al resolver | Se usó el apex sin `www` | Usar `www.mediport.com.mx` |
| Presión en 0 en el reporte | Celda vacía del proveedor | Ya filtrada; revisar `calidad/rango` en la bitácora |
| Tablero en 502 por el túnel | El contenedor está arrancando | Esperar ~40 s: la primera pasada es síncrona |

---

## 8. Respaldo

La base es un archivo. El respaldo es una copia, y con WAL hay que hacerlo bien:

```bash
sqlite3 data/meteo.db ".backup '/ruta/respaldo/meteo-$(date +%F).db'"
```

`.backup` es seguro con la base en uso; copiar el archivo a mano con `cp`
puede perder las transacciones que están en el WAL.

Programado, por ejemplo diario a las 03:00:

```
0 3 * * * sqlite3 /opt/simmop/data/meteo.db ".backup '/var/backups/meteo-$(date +\%F).db'"
```

---

## 9. Actualización

```bash
git pull
docker compose up -d --build      # reconstruye y recrea
```

La base vive en `./data`, fuera de la imagen, así que no se toca. Si el cambio
incluye una migración de esquema, se aplica al abrir la base
(`almacen.conecta()` ejecuta el esquema de forma idempotente).

---

## 10. Pruebas

```bash
export PYTHONPATH=src
python -m unittest discover -s tests -v      # 41 pruebas
make pruebas                                 # atajo
```

Las pruebas usan una base temporal y **nunca** tocan la de producción.
