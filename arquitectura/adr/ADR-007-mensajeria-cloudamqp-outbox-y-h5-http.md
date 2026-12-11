# ADR-007: Mensajería CloudAMQP + Outbox, integración HTTP H5 con G6 y observabilidad H6

- **Estado:** Aceptado (vigente en producción)
- **Fecha:** 2026-12-11

## Contexto
Durante la evolución de Hito 4 a Hito 6 se consolidaron tres decisiones de infraestructura: (a) entrega confiable de eventos entre M1 y M2, (b) integración con Productos y Ofertas (G6) tras su cambio de arquitectura en Hito 5, y (c) observabilidad en producción.

## Decisión
1. **Eventos M1 → M2 con Transactional Outbox (HTTP activo en producción; CloudAMQP/RabbitMQ implementado en H5 y desactivado en este cierre):** M1 persiste eventos en `ventas.outbox_evento` dentro de la transacción local y M2 garantiza idempotencia con `postventa.evento_recibido`. El transporte es conmutable mediante `EVENTOS_ASINCRONOS` (uno u otro, sin respaldo automático):
   - En producción **`EVENTOS_ASINCRONOS` no está configurada en Render** (toma el valor por defecto `false` de `application.yml`), enviando eventos por HTTP a `POST /api/v2/eventos`.
   - El transporte por RabbitMQ/CloudAMQP (`PublicadorEventosRabbit` / `ConsumidorEventosPedido`) quedó implementado y probado en Hito 5, pero se mantiene apagado a propósito para el cierre.
2. **Integración con G6 vía HTTP H5 con polling durable:** aunque inicialmente se evaluó conexión directa al broker RabbitMQ de G6, en Hito 5 se consolidó la integración real por HTTPS contra el APIM de G6 (`ProductosClient`, `CuponesClient` y `SeguimientoProductos` para polling durable de reservas/consumos asíncronos), además de disponibilidad/reintegros desde M2 y evidencia de cupón (`1.17`) expuesta por M1. En producción opera en modo real (`INTEGRACION_SIMULADA=false`, `CUPONES_SIMULADO=false`).
3. **Observabilidad H6 con Prometheus y Grafana Cloud:** los cuatro servicios de backend exponen `/actuator/prometheus` protegido con `MetricasBasicAuthFilter` (HTTP Basic Auth) para scraping desde Grafana Cloud, complementado con `X-Correlation-Id` de extremo a extremo.

## Consecuencias
- Los fallos temporales de red o reinicios en Render no pierden eventos entre M1 y M2 (`ventas.outbox_evento`) ni webhooks H-05 hacia Marketplace (`ventas.notificacion_envio`).
- Activar RabbitMQ en el futuro no requiere cambios de código: basta con configurar `EVENTOS_ASINCRONOS=true` y `EVENTOS_RABBITMQ_URL` en M1 y M2.
- La integración en vivo con G6 opera sobre el Azure APIM de Productos (`apim-g6-productos-chile.azure-api.net`) manteniendo la capacidad de conmutar a modo simulado únicamente para pruebas locales o aisladas.
