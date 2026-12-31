# Runbook · Avisos de revenue de afiliados (SKIRM-903)

Alertas de la VMRule `affiliate-revenue` (`manifests/rules.yaml`, grupo
`affiliate-app.revenue`). Las dos son `warning`, `area: revenue`,
`component: affiliate`, y Keep las agrupa en el incidente `Afiliados: <alertname>`
(regla de correlación `affiliate-revenue`).

Métricas que las alimentan (`manifests/affiliate-scrape.yaml`, job
`affiliate-app`, ns `skirmshop`, `/metrics` de `affiliate.skirmshop.es`):

- `affiliate_attribution_failures_total{event,shop}` — contador en proceso de
  `attribution.no_unconverted_click` y `attribution.tc_not_found`
  (`app/services/commission/order-attribution.server.ts`).
- `affiliate_clicks_last_72h{shop}` y `affiliate_commissions_last_72h{shop}` —
  gauges calculadas de Postgres en cada scrape.

## AffiliateAttributionFailure (`event` = `tc_not_found` o `no_unconverted_click`)

Un pedido con `_sk_aff_tc` no se pudo atribuir:

1. `tc_not_found`: el código del carrito no existe en `AffiliateLink`. Enlace
   caducado, borrado o manipulado. Buscar el `tracking_code` en los logs de la
   app (`attribution.tc_not_found`) y en el panel de administración
   (`/app/links`).
2. `no_unconverted_click`: el enlace existe pero no había ningún
   `AffiliateClick` sin convertir dentro de la ventana de atribución del
   afiliado. Revisar si el clic no se registró (`/r/<code>` caído) o si la
   ventana expiró.

Si los eventos son de pruebas internas (tienda `ymimst-yh`), no hay acción.

## AffiliateNoConversions

En las últimas 72 h hay clics y cero comisiones creadas, sostenido 1 h. La
tienda de pruebas interna `ymimst-yh.myshopify.com` está excluida en la regla
(INFRA-2484); las tiendas reales siguen avisando igual. Este es el patrón del
incidente del 21-11 (ventas que llegan sin código ni evento de atribución):

1. Ver en `affiliate.skirmshop.es/app` (Resumen / Analíticas) clics y comisiones
   de los últimos días y si hay pedidos en Shopify sin `_sk_aff_tc`.
2. Comprobar que la app está registrando clics y que el webhook `orders/create`
   responde (logs de `affiliate-app`, `attribution.`).
3. Comparar con el mismo periodo de la semana anterior: tráfico normal sin
   compra no es incidente; una caída súbita a cero comisiones con clics
   constantes sí lo es.

Logs: `kubectl -n skirmshop logs deploy/affiliate-app | grep attribution`.
