# ADR-001: Ubicación de F2 (Anulación de pedidos) en M1 (`servicio-ventas`)

- **Estado:** Aceptado (vigente en producción)
- **Fecha:** 2026-10-10

## Contexto
En borradores iniciales se debatió si la funcionalidad de anulaciones (F2) debía residir en el microservicio de Postventa (M2) o en el microservicio de Ventas (M1).

## Decisión
F2 pertenece íntegramente a **M1 (`servicio-ventas`)**, y su persistencia vive en la tabla `ventas.anulacion`.

## Justificación
1. Una anulación ocurre antes de la entrega (`CREADO`, `PAGADO` o `EN_PREPARACION`) y modifica directamente la máquina de estados del pedido (`ventas.pedido` y `ventas.historial_estado`).
2. M1 es el dueño de las integraciones con Despacho (G2) para cancelar despachos y con Productos (G6) para liberar stock/cupón.
3. Cuando la anulación involucra un pedido ya pagado, M1 delega únicamente el reembolso a M2 mediante `ventas.solicitud_reembolso` y `POST /api/v2/reembolsos` con `X-Idempotency-Key`.

## Consecuencias
- Se eliminan transacciones distribuidas para cambiar el estado del pedido durante una anulación.
- Todos los endpoints `/api/v1/pedidos/{id}/anulaciones/**` se enrutan a M1.
