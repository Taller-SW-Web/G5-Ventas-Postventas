# Mapa de Comunicación entre Módulos (Integraciones Reales)

Esta vista documenta el contrato real de integración entre el **Módulo D (Grupo 5)** y los otros seis módulos de la plataforma, reflejando exactamente lo que está implementado en el código de M1, M2 y Frontend al `2026-12-11`.

![Mapa de Comunicación entre Módulos — Grupo 5](diagramas/c4-05-comunicacion-modulos.svg)

Archivo editable: [c4-05-comunicacion-modulos.drawio](drawio/c4-05-comunicacion-modulos.drawio)

---

## 1. Matriz de integraciones entrantes (otros módulos → G5)

| Origen | Endpoints consumidos en G5 | Autenticación y permisos reales | Estado |
|---|---|---|---|
| **G1 — Marketplace** | `POST /api/v1/pedidos` (`1.1`)<br>`GET /api/v1/pedidos/{id}` (`1.3`)<br>`GET /api/v1/pedidos/me` (`1.4b`, `desde`/`hasta`, `incluirItems`)<br>`POST /api/v2/csat` (`2.7`) | S2S `modulo-marketplace` (`ventas:pedidos:crear`, `ventas:pedidos:consultar`) para `1.1`/`1.3`; JWT de usuario (`CLIENTE`) para `1.4b` y `2.7`. | Integrado y verificado |
| **G2 — Despacho** | `POST /api/v1/integraciones/despachos/eventos` (`1.5`, 7 tipos de evento) | S2S `modulo-despacho` con scope `ventas:pedidos:estado` (`aud: api-ventas`). Deduplicado por `G2:<idEvento>`, responde siempre `200 OK`. | Integrado y verificado (27/11) |
| **G3 — Chatbot** | `POST /api/v1/pedidos` (`1.1`)<br>`POST /api/v1/pagos/notificacion` (`1.2`)<br>`GET /api/v1/pedidos/{id}` (`1.3`)<br>`GET /api/v1/pedidos/me` (`1.4b`)<br>`POST /api/v1/pedidos/{id}/anulaciones` (`1.7`)<br>F3–F6 en `/api/v2/**` | S2S `modulo-chatbot` (`ventas:pedidos:crear`, `ventas:pagos:webhook`, `ventas:pedidos:anular`, `ventas:pedidos:consultar` solo para reconciliación `409`). JWT de usuario (`CLIENTE`) para `1.3`, `1.4b` y todo F3–F6 (Opción A). | Integrado y verificado (26–27/11) |
| **G4 — Retail (POS)** | `POST /api/v1/pedidos` (`1.1`, canal `RETAIL`, `comprobanteReferencia`, `CREDITO_CAMBIO`)<br>`GET /api/v1/pedidos/{id}` (`1.3`, acotado a `RETAIL`/pickup)<br>`GET /api/v1/pedidos?buscar=` (`1.4c`)<br>`GET /api/v1/pedidos/pickup?tiendaId=` (`1.15`)<br>`POST /api/v1/pedidos/{id}/entrega-pickup` (`1.16`) | S2S `modulo-retail` con scopes `ventas:pedidos:crear`, `ventas:pedidos:consultar`, `ventas:pedidos:buscar-documento` y `ventas:pedidos:estado` (`aud: api-ventas`). | Integrado y verificado |
| **G6 — Productos (`promotions-svc`)** | `GET /api/v1/pedidos/{id}/evidencia-cupon` (`1.17`) | S2S `promotions-svc` con scope `ventas:pedidos:evidencia-cupon:leer` (`aud: api-ventas`). | Integrado y verificado |

---

## 2. Matriz de integraciones salientes (G5 → otros módulos)

| Destino | Operaciones invocadas por G5 | Autenticación y mecanismo real | Estado |
|---|---|---|---|
| **G7 — Seguridad** | `POST /api/v1/auth/login`, `/otp/solicitar`, `/otp/verificar`, `/refresh` (Frontend)<br>`GET /api/v1/auth/.well-known/jwks.json` (Gateway, M1, M2)<br>`POST /seguridad/v1/auth/token` (M1, M2 vía Azure APIM; Pasarela directo) | Frontend sin secreto (flujo usuario + refresh); Backend valida JWKS RS256; M1 y M2 solicitan `client_credentials` vía **Azure APIM de G7** (`Ocp-Apim-Subscription-Key`). | Integrado y verificado |
| **G2 — Despacho** | `POST /api/v1/despachos` (desde `1.13`, guarda `fechaProgramada` como `fechaEstimadaEntrega`)<br>`POST /api/v1/despachos/pedidos/{id}/cancelacion` (`motivo: PEDIDO_ANULADO`, maneja `409 Conflict`) | S2S `modulo-ventas` (`aud: api-despacho`, `despachos:crear`, `despachos:cancelar`) con `Idempotency-Key`. | Integrado y verificado (27/11) |
| **G1 — Marketplace** | Webhook H-05 `ShipmentStatusUpdated` v1.0.0 (`EnvioNotificacionesScheduler`, outbox `ventas.notificacion_envio`) | Header configurable (`MARKETPLACE_WEBHOOK_HEADER` / `TOKEN`, o Bearer G7 si aplica) + `X-Correlation-Id`. | Integrado y verificado |
| **G6 — Productos y Ofertas** | **M1 (HTTP H5):** reserva/confirmación/liberación de inventario, consulta de operación (`SeguimientoProductos` polling durable) y validación/consumo/liberación de cupones.<br>**M2:** `GET /api/v1/inventario/disponibilidad`, `POST /api/v1/inventario/reintegros` (recepción física F3 y `cambioTienda` de Retail). | S2S `modulo-ventas` y `modulo-postventa` (`aud: api-productos`, `inventario:*`, `cupones:*`) hacia `apim-g6-productos-chile.azure-api.net` (`INTEGRACION_SIMULADA=false`, `CUPONES_SIMULADO=false`). | Integrado y verificado |

---

## 3. Reglas clave de interoperabilidad

- **Audiencia contenida en lista (`aud`):** G7 emite `aud` como arreglo con todas las APIs de los scopes concedidos al cliente. M1 exige que `api-ventas` esté **contenida** en `aud` y M2 que `api-postventa` esté **contenida** en `aud`.
- **Resiliencia en webhooks y eventos:**
  - Los envíos salientes de M1 hacia G1 (H-05) y hacia M2 (`outbox_evento` y `solicitud_reembolso`) son persistidos en base de datos y reintentados por *schedulers* dedicados.
  - Los eventos entrantes de G2 (`1.5`) se deduplican en `ventas.evento_recibido` con clave `G2:<idEvento>`, de modo que reintentos de Despacho son idempotentes.
- **Separación de pagos por canal:** Marketplace usa `simulador-pasarela` invocado por M1; Chatbot ejecuta su propio simulador y notifica `1.2`; Retail cobra en el POS físico y envía el pedido ya pagado y entregado en `1.1`.
