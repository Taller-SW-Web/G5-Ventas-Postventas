# C4 Nivel 3 — Diagramas de Componentes (M1 y M2)

Ambos microservicios siguen una arquitectura interna en **cuatro capas**: entrada HTTP/AMQP (controladores y seguridad), servicios de dominio y reglas de negocio, trabajos programados (*schedulers*) e infraestructura de salida (repositorios JPA, clientes HTTP externos y mensajería).

---

## 1. Componentes de M1 — Servicio Ventas (`servicio-ventas`)

![C4 Nivel 3 — Componentes de M1 Servicio Ventas](diagramas/c4-03a-componentes-m1.svg)

Archivo editable: [c4-03a-componentes-m1.drawio](drawio/c4-03a-componentes-m1.drawio)

### 1.1 Capa de entrada y seguridad

| Componente | Clases principales | Responsabilidad |
|---|---|---|
| **Controladores REST** | `PedidoController`, `PagoController`, `AnulacionController`, `DespachoEventoController` | Exponen los contratos `1.1` a `1.17` bajo `/api/v1/**`: creación de pedidos, webhook de pagos, consulta/listado/búsqueda por DNI, pickup (`1.15`/`1.16`), reemplazos (`1.11`), preparación/despacho (`1.12`/`1.13`), KPIs (`1.14`), evidencia de cupón (`1.17`), anulaciones y webhook de Despacho (`1.5`). |
| **Seguridad y observabilidad** | `SecurityConfig`, `JwtAudienciaValidator`, `MetricasBasicAuthFilter`, `CorrelationIdFilter`, `GlobalExceptionHandler` | Validación JWT RS256 contra JWKS de G7 (`aud` contiene `api-ventas`, roles `CLIENTE`/`ADMIN_VENTAS` y 8 scopes de servicio), protección Basic Auth de `/actuator/prometheus`, trazabilidad `X-Correlation-Id` y respuestas RFC/JSON uniformes (`400`/`401`/`403`/`404`/`409`). |

### 1.2 Servicios de dominio

| Componente | Clases principales | Responsabilidad |
|---|---|---|
| **Creación y validación** | `CrearPedidoService`, `ValidadorPedido`, `PedidoService` | Valida canal, ítems, cupón y modalidad de entrega (`DOMICILIO` vs `RECOJO_TIENDA` vs venta presencial `RETAIL` con `comprobanteReferencia` y `CREDITO_CAMBIO`). Persiste el pedido y registra el estado inicial. |
| **Máquina de estados y pickup** | `TransicionEstadoService`, `DespachoService`, `DespachoEventoService`, `ReemplazoService` | Controla las transiciones permitidas (`CREADO`, `PAGADO`, `EN_PREPARACION`, `EN_CAMINO`, `ENTREGADO`, `ANULADO`), crea despachos en G2 guardando `fechaProgramada`, procesa los 7 eventos de G2 con deduplicación `G2:<idEvento>`, gestiona la bandeja/entrega *pickup* y crea órdenes `REEMPLAZO` pedidas por M2. |
| **Pagos y anulaciones** | `PagoService`, `AnulacionService`, `KpisPedidoService` | Procesa `1.2` (`APROBADO` → `CONFIRMADO`), ejecuta anulaciones directas o sujetas a autorización del Gestor, coordina la cancelación del despacho en G2 (tratando `409 Conflict` como rechazo de negocio) y calcula KPIs agregados para el dashboard (`1.14`). |

### 1.3 Schedulers y salida

| Componente | Clases principales | Responsabilidad |
|---|---|---|
| **Procesos en segundo plano** | `EnvioEventosScheduler`, `EnvioNotificacionesScheduler`, `ReembolsoPendienteScheduler`, `SeguimientoProductos` | Envían eventos de `ventas.outbox_evento` hacia M2 por HTTP `POST /api/v2/eventos` (`EVENTOS_ASINCRONOS=false`; publicador RabbitMQ implementado en H5 y desactivado en prod), entregan el webhook H-05 (`ShipmentStatusUpdated`) a G1 Marketplace con reintentos, reenvían solicitudes de reembolso pendientes a M2 y consultan operaciones asíncronas de stock en G6 (H5). |
| **Clientes externos y persistencia** | `TokenServicio`, `DespachoClient`, `ProductosClient`, `CuponesClient`, `PasarelaClient`, `PostventaClient`, `MarketplaceWebhookClient`, repositorios JPA | `TokenServicio` obtiene y cachea el JWT M2M de `modulo-ventas` vía Azure APIM de G7. Cada cliente encapsula el contrato HTTP de su sistema externo y los repositorios persisten exclusivamente en el esquema `ventas`. |

---

## 2. Componentes de M2 — Servicio Postventa (`servicio-postventa`)

![C4 Nivel 3 — Componentes de M2 Servicio Postventa](diagramas/c4-03b-componentes-m2.svg)

Archivo editable: [c4-03b-componentes-m2.drawio](drawio/c4-03b-componentes-m2.drawio)

### 2.1 Capa de entrada y seguridad

| Componente | Clases principales | Responsabilidad |
|---|---|---|
| **Controladores REST** | `DevolucionController`, `ReembolsoController`, `CsatController`, `ReclamoController`, `DashboardController`, `EventosInternosController` | Exponen los contratos `2.1` a `2.12` bajo `/api/v2/**` (devoluciones, evidencias, recepción física, reembolsos, CSAT, reclamos y métricas) más el receptor HTTP activo `POST /api/v2/eventos` para los eventos de M1. |
| **Consumidor AMQP y seguridad** | `ConsumidorEventosPedido`, `SecurityConfig`, `MetricasBasicAuthFilter`, `GlobalExceptionHandler` | `ConsumidorEventosPedido` (RabbitMQ/CloudAMQP) está implementado en código (H5) pero desactivado en producción (`EVENTOS_ASINCRONOS=false`); `SecurityConfig` valida JWT RS256 (`aud` contiene `api-postventa`) y protege `/actuator/prometheus` con Basic Auth. |

### 2.2 Servicios de dominio

| Componente | Clases principales | Responsabilidad |
|---|---|---|
| **Devoluciones y cambios (F3)** | `DevolucionService`, `EvidenciaService` | Valida elegibilidad de ventana (30 días), gestiona dictamen del Gestor (`APROBADA`/`RECHAZADA`), recepción física de prendas, reintegro de stock en G6, disparo de reembolso (si es devolución) o creación de orden de reemplazo en M1 (si es `CAMBIO`). |
| **Reembolsos, CSAT y Reclamos (F4–F6)** | `ReembolsoService`, `CsatService`, `ReclamoService`, `DashboardService` | Ejecuta reembolsos idempotentes (`X-Idempotency-Key`) contra `simulador-pasarela`, registra calificaciones CSAT (1 por pedido), administra el Libro de Reclamaciones con seguimiento de SLA y agrega métricas de postventa (`2.12`). |
| **Sincronización de eventos** | `ProcesadorEventosVentas` | Deduplica eventos en `postventa.evento_recibido`, mantiene el snapshot `postventa.pedido_resumen`, cierra/revierte cambios ante `pedido.entregado`/`pedido.anulado` con `devolucionId`, y dispara reintegro en G6 cuando llega un `cambioTienda` desde Retail. |

### 2.3 Salida y persistencia

| Componente | Clases principales | Responsabilidad |
|---|---|---|
| **Clientes externos** | `TokenServicio`, `VentasClient`, `PasarelaReembolsoClient`, `ProductosPostventaClient`, `SupabaseStorageClient` | `TokenServicio` gestiona el token M2M de `modulo-postventa` vía Azure APIM de G7; `VentasClient` llama a M1 (`GET /pedidos/{id}` y `POST /pedidos/reemplazos`); `ProductosPostventaClient` consulta disponibilidad y solicita reintegros en G6; `SupabaseStorageClient` opera el bucket privado `evidencias`. |
| **Repositorios JPA** | `DevolucionRepository`, `ReembolsoRepository`, `CsatRepository`, `ReclamoRepository`, `PedidoResumenRepository`, `EventoRecibidoRepository` | Persisten exclusivamente en el esquema `postventa` de PostgreSQL (Supabase). |
