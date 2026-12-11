# ADR-003: Aislamiento Database-per-Service entre esquemas `ventas` y `postventa`

- **Estado:** Aceptado (vigente en producción)
- **Fecha:** 2026-10-10

## Contexto
Ambos microservicios comparten la instancia gestionada de PostgreSQL en Supabase por restricción de infraestructura del proyecto, pero RNF-07 exige desacople real entre Ventas (M1) y Postventa (M2).

## Decisión
Cada microservicio opera sobre su propio esquema exclusivo (`ventas` para M1, `postventa` para M2). Se prohíben claves foráneas entre esquemas, vistas compartidas y `JOIN` cruzados.

## Justificación
1. Permite evolucionar el modelo de datos y desplegar M1 y M2 de forma independiente.
2. M2 mantiene un snapshot local (`postventa.pedido_resumen`) alimentado por eventos de M1 (`pedido.pagado`, `pedido.entregado`, `pedido.anulado`) y consulta `GET /api/v1/pedidos/{id}` cuando necesita detalle completo.

## Consecuencias
- Las evidencias fotográficas de devoluciones F3 se almacenan fuera de PostgreSQL, en el bucket privado `evidencias` de Supabase Storage, guardando solo metadatos y referencias en `postventa.evidencia_devolucion`.
- La consistencia entre M1 y M2 es eventual para proyecciones y garantizada mediante Transactional Outbox + tabla de deduplicación `postventa.evento_recibido`.
