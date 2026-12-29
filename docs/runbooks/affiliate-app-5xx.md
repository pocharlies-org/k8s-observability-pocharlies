# Runbook · AffiliateApp5xxResponses (SKIRM-899)

La app de afiliados (`affiliate.skirmshop.es`, Deployment `skirmshop/affiliate-app`)
ha devuelto al menos una respuesta 5xx en los últimos 5 minutos. La alerta lleva
la etiqueta `route` con la ruta normalizada (`/portal/referrals`,
`/api/v1/products/:handle`, `/r/:trackingCode`, …).

Origen de la serie: el servidor de la app (`server.js`, `app/lib/http-metrics.mjs`)
cuenta cada respuesta en `affiliate_app_http_5xx_total{route}` y la sirve en el
mismo `GET /metrics` que ya scrapea `VMServiceScrape monitoring/affiliate-app`
(`manifests/affiliate-scrape.yaml`, job `affiliate-app`, SKIRM-903). No incluye
`/health`, `/healthz` ni `/metrics`: si el probe falla, la alerta es
`AffiliateAppPublicDown` o `AffiliateAppNotReady`, no ésta.

## Qué mirar primero

1. **Logs de `error_boundary` de la ruta afectada** (la app registra
   `error_boundary.response` con status/status_text/data y
   `error_boundary.exception` con stack):

   ```sh
   kubectl -n skirmshop logs deploy/affiliate-app --since=15m \
     | grep -E 'error_boundary' \
     | jq -c 'select(.event | startswith("error_boundary"))'
   ```

   Cruza la ruta `route` de la alerta con los campos del log. Si hay una
   excepción (Prisma `P20xx`, timeout de Shopify/Valkey, columna inexistente
   tras una migración), esa es la causa.

2. **¿Está sano `/health` y están los pods Ready?** Si `/health` no es 200 o
   hay pods no-Ready, el incidente es de disponibilidad
   (`AffiliateAppPublicDown` / `AffiliateAppNotReady`) y el 5xx es su síntoma.

3. **Despliegue reciente**: `kubectl -n skirmshop rollout history deploy/affiliate-app`
   y el pin vigente en `k8s-shopify-affiliate-pocharlies`. Un 5xx concentrado en
   una ruta tras un deploy apunta a migración o código nuevo.

4. **Ruta concreta**: `/portal/referrals` y demás páginas del portal cargan por
   `db()` (Prisma, contexto de tienda). Un fallo de datos (columna, constraint,
   conexión) se ve en el log y en `pg_stat_activity`/`postgres-shared`.

## Resolución

`increase(...[5m]) > 0` mantiene la alerta disparada mientras el 5xx esté en la
ventana de 5 min y se resuelve sola cuando deja de haber errores. No se silencia
para siempre: si es recurrente, el arreglo va en `skirmshop-affiliate-api`
(PR con la clave del ticket) y el pin/release en `k8s-shopify-affiliate-pocharlies`.

## No duplica

`AffiliateAppPublicDown`, `AffiliateAppHealthLatencyHigh`, `AffiliateAppOOMKilled`,
`AffiliateAppMemoryHigh`, `AffiliateAppRestartSpike` y `AffiliateAppNotReady`
vigilan el probe, memoria, reinicios y OOM. Ésta vigila el código HTTP de cada
ruta de la app, que puede fallar con todo lo demás en verde (P2035 del
22-12-2026 en `/portal/referrals`).
