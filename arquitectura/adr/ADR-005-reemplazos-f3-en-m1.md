# ADR-005: Ejecución de cambios (F3) mediante órdenes de reemplazo en M1

- **Estado:** Aceptado (vigente en producción)
- **Fecha:** 2026-10-16

## Contexto
Al aprobar un `CAMBIO` en Postventa (F3), era necesario reservar nuevo stock en Productos (G6) y enviar la prenda de reemplazo al cliente vía Despacho (G2). Si M2 coordinaba directamente con G2 y G6, se duplicaría la lógica logística y se requerirían nuevos scopes de reserva para `modulo-postventa`.

## Decisión
Cuando el Gestor aprueba un `CAMBIO`, M2 invoca `POST /api/v1/pedidos/reemplazos` (`1.11`, scope `ventas:pedidos:reemplazar`) en M1. M1 crea un pedido de `tipo = REEMPLAZO` (sin cobro, vinculado a `id_pedido_origen` y `devolucion_id`), reserva stock con su flujo habitual de G6 y lo despacha por el flujo estándar de F1 con G2.

## Justificación
1. **M2 nunca invoca a Despacho (G2)** ni necesita permisos de reserva/consumo de stock en G6.
2. Despacho trata el envío de reemplazo exactamente igual que una venta normal.
3. Si G6 rechaza la reserva del reemplazo, M1 anula el pedido (`SISTEMA_PRODUCTOS`) y emite `pedido.anulado` con `devolucionId`, permitiendo que M2 regrese la devolución a `EN_EVALUACION`. Al entregarse, `pedido.entregado` con `devolucionId` cierra el lado logístico del cambio.

## Consecuencias
- Se añadieron las columnas `tipo`, `id_pedido_origen` y `devolucion_id` en `ventas.pedido`, y transiciones exclusivas para `REEMPLAZO` (`CREADO → EN_PREPARACION` y `EN_PREPARACION → ANULADO` por `SISTEMA_PRODUCTOS`).
