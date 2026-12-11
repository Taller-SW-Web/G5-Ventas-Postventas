# ADR-007: Mensajería CloudAMQP + Outbox, integración HTTP H5 con G6 y observabilidad H6

- **Estado:** Aceptado (vigente en producción)
- **Fecha:** 2026-12-10

## Contexto
Durante la evolución de Hito 4 a Hito 6 se consolidaron tres decisiones de infraestructura: (a) entrega confiable de eventos entre M1 y M2, (b) integración con Productos y Ofertas (G6) tras su cambio de arquitectura en Hito 5, y (c) observabilidad en producción.

## Decisión
1. **M1 → M2 con Transactional Outbox + CloudAMQP (RabbitMQ):** M1 persiste eventos en `ventas.outbox_evento` dentro de la transacción local; `OutboxPublicadorScheduler` los publica a CloudAMQP (con respaldo HTTP a `POST /api/v2/eventos`) y M2 garantiza idempotencia con `postventa.evento_recibido`.
2. **Integración con G6 vía HTTP H5 con polling durable:** aunque inicialmente se evaluó conexión directa al broker RabbitMQ de G6, en Hito 5 se consolidó la integración real por HTTPS contra el APIM de G6 (`ProductosClient`, `CuponesClient` y `SeguimientoProductos` para polling durable de reservas/consumos asíncronos), además de disponibilidad/reintegros desde M2 y evidencia de cupón (`1.17`) expuesta por M1. En producción opera en modo real (`INTEGRACION_SIMULADA=false`, `CUPONES_SIMULADO=false`).
3. **Observabilidad H6 con Prometheus y Grafana Cloud:** los cuatro servicios de backend exponen `/actuator/prometheus` protegido con `MetricasBasicAuthFilter` (HTTP Basic Auth) para scraping desde Grafana Cloud, complementado con `X-Correlation-Id` de extremo a extremo.

## Consecuencias
- Los fallos temporales de red o reinicios en Render no pierden eventos entre M1 y M2 ni webhooks H-05 hacia Marketplace (`ventas.notificacion_envio`).
- La integración en vivo con G6 opera sobre el Azure APIM de Productos (`apim-g6-productos-chile.azure-api.net`) manteniendo la capacidad de conmutar a modo simulado únicamente para pruebas locales o aisladas.
