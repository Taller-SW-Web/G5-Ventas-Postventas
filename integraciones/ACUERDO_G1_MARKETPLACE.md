# Acuerdo con G1 — Marketplace (Canal A)

Confirmado con el equipo de Marketplace (PO: Jim). **Última actualización:** 2026-12-11 (integración probada y verificada en producción).

- **Entrada a G5:** `https://g5-api-gateway.onrender.com` (validación JWT activa en Gateway desde `2026-12-09`; registra `consumidor=servicio:modulo-marketplace`).
- **Webhook saliente hacia G1:** `https://g1-marketplace-backend.onrender.com/api/v1/webhooks/ventas/envios` (`MARKETPLACE_SIMULADO=false` en producción).
- **Autenticación G1 → G5:** Token de servicio de Seguridad (G7) con `client_id = modulo-marketplace` (audiencias `api-ventas` / `api-postventa`) y **token de usuario** (rol `CLIENTE`) para vistas y acciones del cliente.
- **Scopes concedidos a `modulo-marketplace`:** `ventas:pedidos:crear`, `ventas:pedidos:anular`, `postventa:devoluciones:escribir`, `postventa:reclamos:escribir`. *(No tiene `ventas:pedidos:consultar`: nunca consulta pedidos con token de servicio, siempre con el del cliente).*

---

## 1. Qué consumimos de ellos (Webhook H-05)

M1 (`servicio-ventas`) envía a Marketplace el webhook de actualización de estado de envío únicamente para pedidos del canal `MARKETPLACE` (no aplica a `ANULADO`, `DESPACHO_ASIGNADO` ni órdenes de reemplazo F3):

| Evento recibido de Despacho (G2) | Cambio de estado en M1 | `publicStatus` enviado a G1 |
|---|---|---|
| `DESPACHO_EN_CAMINO` | `EN_PREPARACION → DESPACHADO` | `DESPACHADO` |
| `DESPACHO_ENTREGADO` | `DESPACHADO → ENTREGADO` | `ENTREGADO` |
| `DESPACHO_REPROGRAMADO` | Sin cambio de estado; actualiza fecha estimada | Estado actual (normalmente `DESPACHADO`) |

- **Tipo de evento real (`eventType`):** **`ShipmentStatusUpdated`** (versión `1.0.0`; sustituye la denominación preliminar `pedidos.envio.estado_actualizado`).
- **Payload:** `{ eventId, eventType, version, timestamp, emitter: "modulo-ventas", data: { orderId, publicStatus, trackingNumber, estimatedDeliveryDate } }`. Sin datos sensibles ni dirección; `trackingNumber` corresponde a `idDespacho` de G2 (puede ser `null`) y `estimatedDeliveryDate` va en formato `YYYY-MM-DD` o `null`.
- **Autenticación del webhook (acuerdo `2026-11-22`):** M1 envía el token propio de Marketplace (`MARKETPLACE_WEBHOOK_TOKEN`) en la cabecera configurada (`MARKETPLACE_WEBHOOK_HEADER`, por defecto `Authorization` con prefijo `Bearer `). Si la variable estuviera vacía, M1 utiliza el token de servicio de `modulo-ventas` emitido por G7.
- **Entrega, trazabilidad y reintentos:**
  - Outbox transaccional en `ventas.notificacion_envio` (`EnvioNotificacionesScheduler` revisa cada **5 s**, hasta 50 por vuelta y máximo **10 intentos**).
  - Mantiene el **mismo `eventId`** en todos los reintentos para que G1 deduplique de forma idempotente, y genera un **`X-Correlation-Id` nuevo por intento** (`g5-h05-<uuid>`).
  - Manejo de respuesta: `2xx` marca enviado (`ACEPTADO`); `400`/`409`/`422` se marca `RECHAZADO` sin reintento; `5xx`/`401`/`403`/`404` o caída reintenta en la siguiente vuelta.

---

## 2. Qué consumen ellos de nosotros

| Endpoint | Token / Permiso | Propósito y reglas acordadas |
|---|---|---|
| `POST /api/v1/pedidos` (`1.1`) | Servicio (`ventas:pedidos:crear`) | Crea pedido en `CREADO` con canal `MARKETPLACE`. Exige `Idempotency-Key` (UUID v4) y valida que el `canal` coincida con el `client_id` del token (`modulo-marketplace`). |
| `GET /api/v1/pedidos/{id}` (`1.3`) | Cliente (`CLIENTE`) | Detalle del pedido y *polling* tras el checkout (otro cliente → `404`). Incluye `pago` (`estado`, `subtotal`, `descuentoCupon`, `costoEnvio`, `codigoCupon`), `envio.fechaEstimadaEntrega` (poblada desde `fechaProgramada` al crear el despacho y actualizada en `DESPACHO_ASIGNADO`/`DESPACHO_REPROGRAMADO`) e `historial`. |
| `GET /api/v1/pedidos/me` (`1.4b`) | Cliente (`CLIENTE`) | "Mis pedidos" (H-03, H-06): filtros `estado`, `desde`, `hasta` (`YYYY-MM-DD`, hora de Lima; `400 RANGO_FECHAS_INVALIDO` si `desde > hasta`), paginación `page`/`pageSize` (máx. 50) y parámetro opcional **`incluirItems=true`** para incluir líneas de detalle. |
| `POST /api/v1/pedidos/{id}/anulaciones` (`1.7`) | Servicio (`ventas:pedidos:anular`) | Anulación solicitada por el cliente desde Marketplace. |
| `POST /api/v2/devoluciones` / `POST /api/v2/reclamos` | Servicio (`postventa:*:escribir`) o Cliente | Registro de devoluciones/cambios (solo pedidos `ENTREGADO`, máx. 1 devolución activa por pedido) y Libro de Reclamaciones. |
| `POST /api/v2/csat` (`2.7`) | Cliente (`CLIENTE`) | Encuesta CSAT (H-04): escala `1` / `3` / `5`. Valida titularidad (`403`), estado `ENTREGADO` (`422 ORDER_NOT_DELIVERED`) y unicidad por pedido (`409 CSAT_ALREADY_SUBMITTED`). |
| `GET /api/v2/devoluciones/me`, `GET /api/v2/reclamos/me` | Cliente (`CLIENTE`) | Historial de devoluciones y reclamos del cliente. |

> **Pagos (homologación simulada):** Marketplace **no** invoca la pasarela ni `POST /api/v1/pagos/notificacion` (`1.2`). M1 orquesta el cobro contra `simulador-pasarela` inmediatamente tras crear el pedido: si aprueba pasa a `PAGADO`; si rechaza (`PASARELA_RECHAZAR_MONTOS=*`) M1 anula directo (`PAGO_NO_COMPLETADO`) y libera stock.

---

## 3. Decisiones confirmadas

| # | Fecha | Qué se acordó | Dónde quedó documentado |
|---|---|---|---|
| H-02 | 2026-10-10 | `POST /api/v1/pedidos` exige `Idempotency-Key` (UUID v4): mismo titular + clave + payload devuelve `200`; payload distinto → `409 IDEMPOTENCY_KEY_REUSED`; error de validación no persiste la clave. | `api-ventas.md` 1.1; `ESP-01` |
| H-03 | 2026-10-10 | `GET /api/v1/pedidos/me` con identidad del JWT (`sub`), paginación `page`/`pageSize` y respuesta `{ items, total, page, pageSize }`. | `api-ventas.md` 1.4b; `ESP-02` |
| H-04 | 2026-10-10 | `POST /api/v2/csat` con escala `1`/`3`/`5` y validaciones `403`/`422`/`409`. | `api-postventas.md` 2.7; `ESP-11` |
| H-05 | 2026-10-10 | Webhook saliente hacia Marketplace con deduplicación por `eventId`, sin datos sensibles y con `orderId` en formato `PED-YYYY-NNNNN`. | `api-ventas.md` 1.10 |
| — | 2026-10-10 | Homologación del pago simulado orquestada por M1; Marketplace solo crea el pedido y consulta estado (`1.3`/`1.4b`). | `api-ventas.md` 1.1, 1.2; `F1` |
| H-06 | 2026-11-02 | Filtros `desde`/`hasta` (`YYYY-MM-DD`, hora de Lima) en `GET /api/v1/pedidos/me`. | `api-ventas.md` 1.4b |
| — | 2026-11-22 | Autenticación del webhook H-05 mediante token propio de Marketplace (`MARKETPLACE_WEBHOOK_TOKEN` / `MARKETPLACE_WEBHOOK_HEADER`). | Backend M1 (`MarketplaceWebhookClient`) |
| — | 2026-12-03 | Prueba conjunta en producción de checkout aprobado y rechazado (`PED-2026-00111` y `PED-2026-00115`). | Evidencias en producción |
| — | 2026-12-06/08 | Parámetro opcional `incluirItems=true` en `/pedidos/me` (PR #90) y desglose de `pago` en `1.3` (PR #91). | Backend M1 |
| — | 2026-12-09 | `envio.fechaEstimadaEntrega` desde la creación del despacho (`fechaProgramada`, PR #93) y `X-Correlation-Id` por intento en H-05 (`g5-h05-<uuid>`, PR #88). | Backend M1 |

---

## 4. Evidencias verificadas en producción

| Escenario | Pedido / Evento | Resultado verificado |
|---|---|---|
| Checkout aprobado (03/12) | `PED-2026-00111` | `CREADO → PAGADO`, Gateway `201`, reserva y confirmación de stock. |
| Checkout rechazado (03/12) | `PED-2026-00115` | `CREADO → ANULADO` (`PAGO_NO_COMPLETADO`) con regla de rechazo en pasarela. |
| Webhook H-05 completo (04/12) | `PED-2026-00109` | Avisos `DESPACHADO` y `ENTREGADO` aceptados por G1 tras eventos reales de G2. |
| Reintento e idempotencia H-05 | `eventId: 7912cb54…` | Reenvío con mismo `eventId`: G1 confirmó deduplicación (una sola fila). |
| Fecha estimada en avisos (09/12) | `PED-2026-00134` | Avisos `DESPACHADO` con `estimatedDeliveryDate` actualizada (`2026-12-09` → `2026-12-10`). |
| Pedido con Gateway protegido (09/12) | `PED-2026-00131` | Gateway `201` con `consumidor=servicio:modulo-marketplace` (usado en informe OWASP). |
| Encuesta CSAT | `PED-2026-00129` | Registro correcto en M2 (`POST /api/v2/csat`). |

---

## 5. Pendientes menores de seguimiento

- **V-017 (seguimiento entregado en QA):** pendiente coordinar sellado y eventos de entrega con G2 para los pedidos `PAGADO` de QA de Marketplace (`PED-2026-00116` / `PED-2026-00125`).
- **Validación de distrito en checkout (lado G1):** para evitar rechazos `422 SIN_COBERTURA` al crear el despacho en G2.
- Confirmar cierre de revisiones menores del lado de G1 (`#298`, `F-029`, `T-V01`, `C-001`/`C-002`).

---

## 6. Historial

- **2026-12-11:** Actualización integral del acuerdo con la operación real en producción (Gateway autenticado, scopes de `modulo-marketplace`, `ShipmentStatusUpdated`, token propio de Marketplace en H-05, `X-Correlation-Id`, `incluirItems`, desglose de `pago`, `fechaEstimadaEntrega` y evidencias verificadas).
- **2026-11-02:** Acuerdo H-06 (filtros `desde`/`hasta` en `/pedidos/me`).
- **2026-10-10:** Acuerdos iniciales H-02 a H-05 y homologación del pago simulado.
