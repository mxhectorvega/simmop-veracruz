# Política de seguridad

## Alcance

Este sistema recibe datos de portales públicos y publica un tablero. Su
superficie de riesgo es acotada, pero no nula: el tablero puede quedar expuesto
a internet y la base contiene series operativas.

## Cómo reportar una vulnerabilidad

**No abras un *issue* público.** Escribe a **mxhectorvega@gmail.com** con:

- descripción del problema y su impacto;
- pasos para reproducirlo;
- versión afectada (`python -m simmop --version`);
- cualquier propuesta de mitigación.

Acuse de recibo en 72 horas. Si el reporte es válido, se publica un parche y se
te acredita, salvo que prefieras lo contrario.

## Modelo de amenazas

| Activo | Riesgo | Mitigación en el proyecto |
|---|---|---|
| Tablero web | Exposición pública de datos operativos | Se publica por Cloudflare Tunnel; se puede proteger con Access |
| Base de datos | Lectura de series históricas | No se versiona; vive en `./data`, fuera del repositorio |
| Credenciales | Fuga de llaves de API | Se leen de archivos modo 600 fuera del árbol del proyecto; `.gitignore` los bloquea |
| Contenedor | Escalada de privilegios | Sin privilegios, `read_only`, `cap_drop: ALL`, `no-new-privileges` |
| Dependencias | Cadena de suministro | **Cero dependencias de ejecución**: solo biblioteca estándar |
| Entrada de datos | Envenenamiento de la serie | Validación por rango físico; los descartes quedan registrados |

## Prácticas del proyecto

- **Sin dependencias de ejecución.** No hay `requirements.txt` que comprometer.
  Toda la lógica usa `urllib`, `sqlite3`, `json`, `csv` y `http.server`.
- **Sin credenciales en el repositorio.** Ninguna fuente obligatoria requiere
  llave: las siete funcionan sin autenticación.
- **Contenedor sin privilegios.** El proceso corre como usuario sin shell, con
  el sistema de archivos de solo lectura y todas las capacidades retiradas.
- **Sin ejecución remota.** El sistema solo hace peticiones HTTP salientes y
  sirve contenido estático y generado; no acepta código ni rutas del cliente.
  El servidor web no lee archivos arbitrarios: solo sirve desde `assets/`,
  filtrando por `os.path.basename`.
- **Publicación explícita.** Nada se expone a internet por defecto; la
  publicación se configura aparte y se documenta en
  [`docs/07-publicacion.md`](docs/07-publicacion.md).

## Fuera de alcance

- La disponibilidad de los portales de terceros (SMN, UNAM, IOC, ASIPONA,
  Windy, Náutide). Si un proveedor cambia su formato o cae, el sistema lo
  registra en `ingest_log`, pero no puede garantizar su servicio.
- La veracidad de los datos de origen. El sistema valida coherencia física, no
  calibración de sensores.
- Las decisiones de apertura y cierre de puerto, que son de la Capitanía.

## Versiones soportadas

Se da mantenimiento a la versión mayor vigente. Al momento de escribir: `1.x`.
