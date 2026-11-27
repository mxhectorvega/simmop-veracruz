# 07 · Publicación

El tablero se publica a internet mediante **Cloudflare Tunnel**. No se abre
ningún puerto en el router: el conector establece la conexión saliente y
Cloudflare enruta por nombre de host.

```
Internet ──▶ Cloudflare ──▶ túnel (saliente) ──▶ OPNsense ──▶ 10.0.0.21:8796
```

---

## 1. Ingress del túnel

El túnel sostiene todas las publicaciones del homelab. Añadir una entrada
**reemplaza la configuración completa**, así que el procedimiento correcto es
leer, modificar con una aserción y escribir.

```bash
set -a; . /opt/data/.cloudflare_creds; set +a
ACC=$CF_ACCOUNT_ID
TID=11732d88-d95d-4823-af38-d0a647e57716

# 1. Leer y respaldar
curl -s -H "Authorization: Bearer $CF_API_TOKEN" \
  "https://api.cloudflare.com/client/v4/accounts/$ACC/cfd_tunnel/$TID/configurations" \
  -o "ingress-backup-$(date +%Y%m%d-%H%M%S).json"
```

La entrada que corresponde a este sistema:

```json
{ "hostname": "met.mxhectorvega.qzz.io", "service": "http://10.0.0.21:8796" }
```

Debe quedar **antes** del catch-all final (`http_status:404`).

> **El PUT reemplaza la configuración entera.** Un script que reemplace "todo lo
> que apunte a la IP vieja" reescribe reglas que no estabas mirando, y la API lo
> acepta sin protestar. Armar el cambio contando coincidencias y abortar si no
> son exactamente las esperadas.

---

## 2. DNS

```
Tipo     CNAME
Nombre   met
Destino  11732d88-d95d-4823-af38-d0a647e57716.cfargotunnel.com
Proxy    activado (naranja)
TTL      automático
```

Con el proxy activado, el tráfico pasa por Cloudflare y el túnel. Un CNAME sin
proxy apuntaría a la IP pública y se saltaría el túnel por completo.

---

## 3. Verificación desde el borde

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://met.mxhectorvega.qzz.io/
curl -sI https://met.mxhectorvega.qzz.io/ | head -5
curl -s https://met.mxhectorvega.qzz.io/salud
```

Esperado: `200`, `server: cloudflare`, y el JSON de salud.

Verificar también el favicon y el escudo:

```bash
curl -sI https://met.mxhectorvega.qzz.io/assets/favicon.svg | grep -i content-type
# content-type: image/svg+xml
```

> Un `502` inmediatamente después de recrear el contenedor es normal: la
> primera pasada de ingesta es síncrona y tarda unos 20 segundos. Esperar 40 s
> antes de diagnosticar.

---

## 4. Proteger con Cloudflare Access (opcional)

El tablero quedó **abierto**. Los datos que publica son públicos de origen
(SMN, UNAM, IOC, ASIPONA), así que el riesgo es bajo, pero se puede restringir
a correos autorizados.

```bash
# 1. Crear la aplicación
curl -s -X POST -H "Authorization: Bearer $CF_API_TOKEN" \
  -H "Content-Type: application/json" \
  "https://api.cloudflare.com/client/v4/accounts/$ACC/access/apps" \
  -d '{"name":"SIMMOP Veracruz","domain":"met.mxhectorvega.qzz.io",
       "type":"self_hosted","session_duration":"24h"}'

# 2. Crear la política (sin política, la aplicación NO protege nada)
curl -s -X POST -H "Authorization: Bearer $CF_API_TOKEN" \
  -H "Content-Type: application/json" \
  "https://api.cloudflare.com/client/v4/accounts/$ACC/access/apps/$AID/policies" \
  -d '{"name":"COMUNIDAD PORTUARIA","decision":"allow",
       "include":[{"email_domain":{"domain":"semar.gob.mx"}}]}'
```

Verificación:

```bash
curl -sI https://met.mxhectorvega.qzz.io/ | grep -i www-authenticate
# www-authenticate: Cloudflare-Access
```

> **Una aplicación de Access sin políticas no protege nada.** Es el fallo
> silencioso más común. Verificar siempre por la cabecera `www-authenticate`,
> no por la existencia de la aplicación.

> **Access solo protege HTTP.** Este servicio es HTTP, así que aplica.

---

## 5. Actualizar la publicación

Al cambiar el puerto o mover el servicio de host, hay que editar la regla de
ingress y verificar de nuevo desde el borde. El respaldo del JSON previo es el
rollback completo, no solo de la línea que se tocó.

---

## 6. Datos de la publicación

```
Zona      mxhectorvega.qzz.io
Hostname  met.mxhectorvega.qzz.io
Ingress   http://10.0.0.21:8796
Túnel     server-amd (conector: plugin os-cloudflared de OPNsense)
Access    no configurado (abierto)
```
