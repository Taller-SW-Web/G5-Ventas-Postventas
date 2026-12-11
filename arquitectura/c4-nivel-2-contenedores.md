# C4 Nivel 2 — Diagrama de Contenedores

Esta vista abre el límite del **Módulo D** para mostrar los cinco contenedores de aplicación, los dos esquemas de base de datos, el almacenamiento de evidencias y el broker de mensajería que soportan la operación en producción.

![C4 Nivel 2 — Contenedores del Módulo D](diagramas/c4-02-contenedores.svg)

Archivo editable: [c4-02-contenedores.drawio](drawio/c4-02-contenedores.drawio)

---

## 1. Catálogo de contenedores

| Contenedor | Tecnología | Despliegue | Responsabilidad principal |
|---|---|---|---|
| **Frontend Web (SPA)** | React 19, TypeScript, Vite, Mantine UI | Vercel | Portal del Gestor (`/admin/*`) y Vista Cliente (`/mis-pedidos`). Gestiona login/2FA y renovación automática de sesión (`POST /api/v1/auth/refresh` ante `401`). |
| **API Gateway** | Spring Cloud Gateway (Java 21) | Render (`g5-api-gateway`) | Punto de entrada único para el navegador. Aplica CORS, genera/propaga `X-Correlation-Id`, valida firma/emisor/vigencia del JWT contra JWKS de G7 (`SEGURIDAD_HABILITADA=true`) y enruta `/api/v1/**` a M1 y `/api/v2/**` a M2. |
| **M1 — Servicio Ventas** | Spring Boot 3, Java 21, Flyway/JPA | Render (`g5-servicio-ventas`) | Dueño de F1 (ciclo de vida del pedido, reemplazos, pickup, KPIs) y F2 (anulaciones). Valida JWT (`aud: api-ventas`, roles y scopes), orquesta pagos con Pasarela, coordina Despacho (G2) y Productos (G6), y publica eventos de dominio vía Outbox. |
| **M2 — Servicio Postventa** | Spring Boot 3, Java 21, JPA | Render (`g5-ventas-postventas-backend`) | Dueño de F3 (devoluciones y cambios), F4 (reembolsos), F5 (CSAT) y F6 (reclamos y dashboard). Valida JWT (`aud: api-postventa`), consume eventos de M1 con deduplicación, gestiona evidencias en Storage, solicita reemplazos a M1 y reembolsos a Pasarela. |
| **Simulador Pasarela** | Spring Boot 3, Java 21 (stateless) | Render (`g5-simulador-pasarela`) | Procesa cobros simulados del canal Marketplace y notifica el resultado a `POST /api/v1/pagos/notificacion` usando su token de servicio (`simulador-pasarela`); procesa solicitudes idempotentes de reembolso desde M2. |
| **PostgreSQL — `ventas`** | PostgreSQL 15 (Supabase) | Supabase | Almacén exclusivo de M1: `pedido`, `detalle_pedido`, `pago`, `historial_estado`, `anulacion`, `outbox_evento`, `evento_recibido`, `notificacion_envio`, `solicitud_reembolso`. |
| **PostgreSQL — `postventa`** | PostgreSQL 15 (Supabase) | Supabase | Almacén exclusivo de M2: `pedido_resumen`, `devolucion`, `evidencia_devolucion`, `reembolso`, `calificacion_csat`, `reclamo`, `evento_recibido`. |
| **Supabase Storage** | Object Storage privado | Supabase | Bucket `evidencias` para fotografías adjuntas a devoluciones F3; M2 sube archivos vía API con `service_role` y entrega URLs firmadas temporales. |
| **CloudAMQP (RabbitMQ)** | AMQP 0-9-1 sobre TLS | Implementado (H5), no activado en prod | Broker implementado y probado en Hito 5 para transportar eventos de dominio (`pedido.pagado`, `pedido.entregado`, `pedido.anulado`) entre M1 y M2; permanece desactivado en este cierre (`EVENTOS_ASINCRONOS=false`). |

---

## 2. Reglas de comunicación interna

- **M1 → M2 (eventos de dominio por HTTP):** M1 escribe el evento en `ventas.outbox_evento` dentro de la misma transacción del negocio. Con `EVENTOS_ASINCRONOS=false` (configuración activa en producción), el scheduler de M1 envía los eventos por HTTP a `POST /api/v2/eventos` y M2 registra el `eventoId` en `postventa.evento_recibido` para garantizar idempotencia. *(El transporte por RabbitMQ/CloudAMQP está implementado en código y probado en H5, pero apagado a propósito; es uno u otro, sin respaldo automático).*
- **M1 → M2 (síncrono / reintento):** cuando una anulación F2 requiere reembolso, M1 registra la intención en `ventas.solicitud_reembolso` y `ReembolsoPendienteScheduler` invoca `POST /api/v2/reembolsos` con `X-Idempotency-Key` hasta confirmar recepción.
- **M2 → M1 (síncrono):** M2 consulta `GET /api/v1/pedidos/{id}` cuando requiere detalle actualizado y llama a `POST /api/v1/pedidos/reemplazos` (scope `ventas:pedidos:reemplazar`) al aprobar un `CAMBIO` en F3.
- **Acceso vía Gateway vs. S2S directo:** el navegador (Frontend), **G1 (Marketplace)** y **G4 (Retail)** ingresan por `g5-api-gateway.onrender.com`. En cambio, **G3 (Chatbot)**, **G2 (Despacho)** y **G6 (Productos — `promotions-svc`, evidencia de cupón `1.17`)** llaman directamente a las URLs de M1 y M2; la seguridad no se relaja porque M1 y M2 ejecutan la verificación completa de JWT, audiencia, roles y scopes.
