# FUNCIONALIDAD 1: Ciclo de vida del pedido

**Responsable:** Michael  
**Estado:** En especificación  
**Actor principal:** Canales A/B/C (Marketplace, Chatbot, Retail) y Gestor  
**Microservicio:** M1 — Ventas  
**Lineamiento del curso:** "Todos los canales gestionan el ciclo de vida del pedido en este módulo" (Módulo D — Ventas y Postventa)

## 1. Contexto

El Módulo D (Ventas y Postventa) recibe pedidos desde tres canales distintos — Marketplace (A), Chatbot (B) y Retail (C) — que llegan a él de forma indirecta, sin acceso al panel del Gestor. F1 es el núcleo transaccional del módulo: es la única funcionalidad autorizada a crear, leer y modificar el estado de un pedido, y **M1 es su dueño exclusivo** (M2 nunca actualiza las tablas de pedido directamente; solo puede solicitarle cambios a M1 por API).

Esta funcionalidad opera sobre sus propias tablas de pedido, detalle de pedido, pago e historial de estados. No decide anulaciones (F2), devoluciones (F3), reembolsos (F4), calificaciones (F5) ni reclamos (F6) — esas funcionalidades le solicitan transiciones de estado a F1, pero la lógica y la validación de cada transición vive únicamente aquí.

## 2. Propósito

Registrar y controlar el pedido desde que un canal lo crea hasta que llega a un estado final, garantizando que las transiciones de estado sean siempre válidas y auditables, y notificando mediante eventos a los módulos que dependen de esos cambios.

## 3. Alcance

Esta funcionalidad incluye:

- Creación del pedido a partir de una solicitud de un canal (A/B/C), con snapshot estructurado de `canal`, datos de `contacto`, ítems, `cupon`, datos de `envio` y condiciones de `pago`.
- Consulta del pedido por identificador y por cliente (listado con filtros).
- Aplicación de las transiciones de estado permitidas por la máquina de estados:
  
  ```
               [CREADO] ──────(Fallo/Timeout: PAGO_NO_COMPLETADO)─────► [ANULADO]
                  │                                                        ▲
                  ▼ (Pago confirmado)                                      │
               [PAGADO] ──────────(Anulación F2: directa)──────────────────┤
                  │                                                        │
                  ▼                                                        │
           [EN_PREPARACION] ───(Anulación F2: requiere Gestor)─────────────┘
                  │
                  ▼
            [DESPACHADO] ──────(Entrega fallida / Logística E)────────► [ANULADO]
                  │
                  ▼
            [ENTREGADO] ───────(Post-entrega: Deriva a F3 Devolución)
  ```

  Retail (canal C) es la única excepción, tanto al punto de entrada como al recorrido completo: como el cobro ya ocurrió físicamente en el POS antes de la llamada y el cliente se lleva el producto en el momento, el pedido se persiste directo en `PAGADO` y transiciona a `ENTREGADO` en la misma operación — un atajo `PAGADO → ENTREGADO` que no pasa por `CREADO`, `EN_PREPARACION`, `DESPACHADO` ni por Despacho (ver CA-01c y CA-01d, confirmado 2026-10-12 con G4 — `integraciones/ACUERDO_G4_RETAIL.md`).

- Registro de cada cambio de estado en un historial auditable (actor, motivo, fecha/hora en UTC).
- Publicación de eventos de dominio (`pedido creado`, `pedido pagado`, `pedido anulado`, `pedido entregado`) para que otros módulos reaccionen sin acoplamiento síncrono.

Esta funcionalidad **no incluye**: carrito/checkout de los canales (responsabilidad de A/B/C), ni la operación logística del despacho en sí (responsabilidad del módulo externo Despacho y Entrega — ver sección 9).

## 4. Precondiciones, dependencias y resultados

### 4.1. Precondiciones

- El canal que origina la solicitud debe estar identificado y autenticado (token/rol válido emitido por Seguridad — G).
- El pedido debe incluir al menos un ítem, con producto y cantidad válidos.
- Estructura obligatoria de payload de creación: debe contener los bloques `canal`, `contacto`, `envio`, `pago` y opcionalmente `cupon`.
- El precio y la disponibilidad de cada ítem deben validarse contra Productos (F) antes de confirmar la creación.
- Toda transición de estado solicitada debe corresponder a una arista existente en la máquina de estados; cualquier salto no dibujado se rechaza con `409 Conflict`.
- Las operaciones administrativas (consulta general, forzar un estado) requieren token JWT con rol `ADMIN_VENTAS` (catálogo cerrado de Seguridad — "Gestor" es solo el nombre que usamos en specs/interfaz, no un rol real del sistema; ver `AGENTS.md`).

### 4.2. Dependencias

| Dependencia | Responsabilidad |
|---|---|
| Seguridad y Usuarios (G) | Emitir el token JWT, validar rol y aportar datos de contacto del cliente. |
| Productos y Ofertas (F) | Confirmar precio/disponibilidad al crear el pedido y recibir aviso de movimientos de stock al anular. **También Retail:** desde el acuerdo del 26/11, M1 solicita reserva y confirma consumo tras el resultado favorable de Productos. Sustituye la R9 antigua; el POS no duplica ese descuento. La validación real de inventario se distingue del registro del pedido. |
| Despacho y Entrega (E) | Recibir `POST /api/v1/despachos` cuando el pedido está físicamente preparado y sellado (**no** apenas pasa a `EN_PREPARACION` — falta decidir qué señal de nuestro lado dispara esa llamada, ver `AGENTS.md` sección 4), y notificar los cambios por el webhook genérico de `api-ventas.md` 1.5 (`DESPACHO_EN_CAMINO` → `DESPACHADO`, `DESPACHO_ENTREGADO` → `ENTREGADO`, `DESPACHO_DEVUELTO_A_ORIGEN` → `ANULADO`). F1 **nunca** asigna repartidor, ruta ni zona — solo consume el evento. **Excepto Retail:** Despacho no participa en absoluto; F1 transiciona a `ENTREGADO` en la misma operación de creación (confirmado 2026-10-12 con G4). |
| Pasarela de Pagos (Externa) | Emitir la notificación de cobro exitoso (`CREADO → PAGADO`) o fallo, vía `1.2`. Quién la invoca depende del canal: para Marketplace, M1 invoca al simulador compartido inmediatamente tras crear el pedido; para Chatbot, su propio backend notifica `1.2` directamente con su propia simulación de pago; para Retail, no aplica — el cobro ya ocurrió en el POS antes de la creación, el pedido nace `PAGADO` y nunca se invoca `1.2` (ver `AGENTS.md` sección 2, punto 8). |
| Canales A/B/C | Crear y consultar pedidos; solicitar anulación directa de pedidos `CREADO` por abandono o timeout de pago. |
| F2 — Anulación de pedidos | Orquestar y solicitar a F1 la transición a `ANULADO` en estados pagados o en preparación. |
| F3 — Devoluciones y cambios | Consulta a F1 que el pedido esté `ENTREGADO` antes de aceptar una solicitud de devolución/cambio. Al aprobar un `CAMBIO`, le pide a F1 una **orden de reemplazo** (`POST /api/v1/pedidos/reemplazos`, 1.11, acuerdo con Productos issue G6 #100, 2026-10-16) — F1 crea un pedido nuevo sin cobro (`tipo: REEMPLAZO`), reserva el stock con el mismo mecanismo de 1.1 y lo despacha por su flujo normal; F3 ya no coordina directo con Despacho. F1 avisa el resultado con `pedido.anulado`/`pedido.entregado` (`datos.devolucionId`). |
| F5 — Calificación de experiencia | Se activa a partir del evento `pedido entregado` que publica F1. |
| F6 — Reclamos, dashboard y reportes | Consume los eventos de F1 (pagado, anulado, entregado) para actualizar sus agregados. |

### 4.3. Resultados

- Un pedido válido se guarda con identificador único, estado `CREADO` y su primer registro de historial.
- Cada transición válida actualiza el estado del pedido y agrega una entrada al historial con actor, motivo y fecha/hora en UTC.
- Cada transición relevante (pagado, anulado, entregado) publica un evento de dominio para los consumidores acordados.
- Una transición inválida no modifica el pedido ni genera evento.

## 5. Requisitos y criterios de aceptación automatizables

### RF-01. Creación del pedido

El sistema DEBE permitir crear un pedido a partir de una solicitud de un canal, validando la estructura obligatoria (`canal`, `contacto`, `envio`, `pago`, `items` y `cupon`), referencias y disponibilidad antes de persistir.

#### CA-01. Creación exitosa de un pedido con estructura completa

- **DADO** que un canal (Marketplace, Chatbot o Retail) envía un pedido con datos de `contacto`, ítems válidos, bloque de `envio`, condiciones de `pago` y cupón de descuento opcional.
- **CUANDO** se confirma la solicitud.
- **ENTONCES** el sistema consulta precio/disponibilidad a Productos (F), persiste el pedido con estado `CREADO`, calcula totales netos y registra el primer historial.

#### CA-01b. Disparo del cobro simulado tras la creación (canales sin simulación propia)

- **DADO** un pedido recién persistido en estado `CREADO`, creado por un canal que no construye su propia simulación de pago (ej. Marketplace), con la reserva de stock y el cupón (si aplica) ya confirmados.
- **CUANDO** el sistema termina de responder `201 Created` al canal.
- **ENTONCES** M1 invoca internamente al simulador de pasarela compartido para iniciar el cobro simulado — el canal que creó el pedido no participa en esta llamada ni la recibe; el resultado llega después mediante la notificación de la pasarela (ver CA-07).

> Un canal cuyo producto exige su propia experiencia de pago (ej. Chatbot, con su propio `PaymentSimulator`) no dispara este paso: su propio backend notifica `1.2` directamente, con su propia credencial de servicio, sin pasar por el simulador compartido.

#### CA-01c. Pedido Retail nace directo en PAGADO (cobro ya ocurrido en el POS)

- **DADO** una venta de mostrador donde el cliente ya pagó físicamente en el POS de la tienda.
- **CUANDO** Retail envía `POST /pedidos` con `canal.tipo: RETAIL`, los datos declarados del cobro en el bloque `pago` (`metodoPago`, `referenciaOperacion`, y `montoEfectivo`/`montoTarjeta` si es mixto) y `envio.tiendaId` en vez de dirección.
- **ENTONCES** el sistema persiste el pedido directo en estado `PAGADO` (no `CREADO`), registra el primer historial como `null → PAGADO` con actor del canal, no invoca al simulador de pasarela ni espera ninguna notificación de pago (`1.2`), y solicita la reserva/confirmación de stock en Productos según API 1.1 (acuerdo 26/11, sustituye R9). Que el pedido esté entregado no acredita la confirmación de G6.

#### CA-01d. Pedido Retail transiciona a ENTREGADO en la misma operación (confirmado 2026-10-12 con G4)

- **DADO** un pedido Retail recién persistido en `PAGADO` por CA-01c.
- **CUANDO** el sistema termina la operación de creación.
- **ENTONCES** transiciona el pedido a `ENTREGADO` en la misma operación (ver ESP-03, regla 8 y CA-04b), registra el segundo historial `PAGADO → ENTREGADO` con actor `CLIENTE` y motivo `ENTREGA_INMEDIATA_EN_TIENDA` — con `fechaHora` igual a la hora de la venta, o a `fechaVenta` si fue reconciliada después por falta de conexión —, sin que Despacho participe, y publica el evento `pedido entregado`. Desde este momento corre el plazo de 7 días de F3 (devoluciones) y se activa la encuesta CSAT de F5.

#### CA-02. Rechazo por datos incompletos

- **DADO** un pedido que carece de bloque de `contacto`, ítems, datos de `envio` o condiciones de `pago`.
- **CUANDO** se envía la solicitud de creación.
- **ENTONCES** el sistema responde `400 Bad Request` y no persiste el pedido.

#### CA-03. Rechazo por producto sin disponibilidad

- **DADO** un pedido que incluye un ítem sin stock disponible según Productos (F).
- **CUANDO** se confirma la solicitud.
- **ENTONCES** el sistema responde `409 Conflict` y no persiste el pedido.

### RF-02. Consulta del pedido

El sistema DEBE permitir consultar un pedido por identificador y listar pedidos de un cliente con filtro por estado.

#### CA-04. Consulta exitosa por identificador (Canales / Chatbot)

- **DADO** un pedido existente.
- **CUANDO** un canal (ej. Chatbot) o el Gestor consulta por su identificador (`pedidoId`).
- **ENTONCES** el sistema retorna `200 OK` con el detalle, el estado actual, totales, datos de contacto/envío y el historial de estados completo.

#### CA-05. Consulta de pedido inexistente

- **DADO** un identificador que no corresponde a ningún pedido.
- **CUANDO** se realiza la consulta.
- **ENTONCES** el sistema responde `404 Not Found`.

#### CA-06. Listado filtrado por cliente y estado

- **DADO** un cliente con varios pedidos en distintos estados.
- **CUANDO** un canal o cliente solicita el listado filtrando por `clienteId` y opcionalmente por `estado`.
- **ENTONCES** el sistema retorna solo los pedidos de ese cliente que cumplen con el filtro indicado.

### RF-03. Transición de estados según la máquina de estados

El sistema DEBE aplicar únicamente las transiciones dibujadas en la máquina de estados (`CREADO → PAGADO → EN_PREPARACION → DESPACHADO → ENTREGADO`, con ramas hacia `ANULADO`) y registrar cada cambio.

#### CA-07. Transición válida (pago confirmado)

- **DADO** un pedido en estado `CREADO`.
- **CUANDO** se recibe la notificación de pago exitoso desde la pasarela o webhook de pagos.
- **ENTONCES** el sistema transiciona el pedido a `PAGADO`, registra el historial con actor `PASARELA_PAGOS`, confirma el consumo de la reserva de stock con Productos (`POST /api/v1/inventario/reservas/{reservaId}/confirmar`, acuerdo 2026-10-11 — ver `integraciones/ACUERDO_G6_PRODUCTOS.md`) y publica el evento `pedido pagado`.

#### CA-07b. Transición directa a ANULADO (pago rechazado por la pasarela)

- **DADO** un pedido en estado `CREADO`.
- **CUANDO** se recibe la notificación de pago rechazado desde la pasarela (`resultado: RECHAZADO`).
- **ENTONCES** el sistema transiciona el pedido de forma directa a `ANULADO` con motivo `PAGO_NO_COMPLETADO`, sin requerir autorización del Gestor, registra el historial con actor `PASARELA_PAGOS`, libera la reserva de stock en Productos (`POST /api/v1/inventario/reservas/{reservaId}/liberar`) y, si se había aplicado cupón, publica `promotions.coupon.restoration.requested` para que Productos lo restaure (acuerdo con Productos, 2026-10-11 — ver `integraciones/ACUERDO_G6_PRODUCTOS.md`) — igual que en CA-12, pero disparado por la pasarela en vez del canal. No genera ninguna orden de reembolso hacia F4, porque nunca hubo pago confirmado.

#### CA-08. Transición inválida (salto de estado)

- **DADO** un pedido en estado `CREADO`.
- **CUANDO** se solicita la transición directa a `DESPACHADO`.
- **ENTONCES** el sistema responde `409 Conflict`, no modifica el pedido y no publica evento.

#### CA-09. Transición disparada por Despacho (E)

- **DADO** un pedido en estado `DESPACHADO`.
- **CUANDO** el módulo Despacho y Entrega notifica la entrega exitosa mediante su llamada a la API de F1.
- **ENTONCES** el sistema transiciona el pedido a `ENTREGADO`, registra el actor como "Despacho y Entrega" en el historial y publica el evento `pedido entregado`.

#### CA-10. Reintento de evento (idempotencia)

- **DADO** que el evento `pedido entregado` ya fue procesado para un pedido.
- **CUANDO** el mismo evento se reintenta (por ejemplo, por una falla de red del emisor).
- **ENTONCES** el sistema reconoce el reintento y no duplica la transición ni el historial.

#### CA-12. Anulación directa desde CREADO por abandono o fallo de pago (A9 / SPEC-15)

- **DADO** un pedido en estado `CREADO`.
- **CUANDO** el Canal (Chatbot / Web) envía la solicitud de anulación con motivo tipificado `PAGO_NO_COMPLETADO` tras agotarse el tiempo límite de espera (timeout) o producirse el rechazo definitivo del cobro.
- **ENTONCES** el sistema transiciona el pedido de forma directa a `ANULADO` sin requerir autorización ni intervención del rol Gestor, registra el historial con actor `CANAL_CHATBOT` y motivo `PAGO_NO_COMPLETADO`, libera la reserva de stock en Productos (`POST /api/v1/inventario/reservas/{reservaId}/liberar`) y, si se había aplicado cupón, publica `promotions.coupon.restoration.requested` para que Productos lo restaure, y no genera ninguna orden de reembolso hacia F4.

### RF-04. Historial y trazabilidad

El sistema DEBE registrar toda transición de estado con actor, motivo (cuando aplique) y fecha/hora.

#### CA-11. Historial completo y ordenado

- **DADO** un pedido que pasó por varias transiciones.
- **CUANDO** se consulta su detalle.
- **ENTONCES** el historial se retorna ordenado cronológicamente, con actor y fecha/hora de cada cambio en formato UTC.

## 6. Frontend

F1 no tiene una interfaz propia orientada al cliente (los canales A/B/C tienen las suyas); su superficie visible es la consola del Gestor dentro del panel del Módulo D:

| Elemento | Responsabilidad |
|---|---|
| Listado de pedidos | Tabla paginada con filtros por canal, cliente, estado y fecha; acceso al detalle. |
| Detalle del pedido | Datos completos (`contacto`, `cupon`, `envio`, `pago`), ítems, historial de estados y acciones disponibles según el estado actual. |
| Línea de tiempo de estados | Visualización del historial (`HistorialEstado`) en orden cronológico, con actor, motivo y timestamps UTC. |
| Retroalimentación | Mensajes claros ante transición inválida, pedido no encontrado o error de red. |

La interfaz debe impedir acciones que ya se sabe que son inválidas según el estado actual (por ejemplo, no mostrar "Despachar" si el pedido no está `PAGADO`), pero toda regla se revalida siempre en el backend.

## 7. Backend

| Componente lógico | Responsabilidad |
|---|---|
| Gestión de pedidos | CRUD de creación y consulta, con validación de estructura (`canal`, `contacto`, `envio`, `pago`, `cupon`). |
| Motor de máquina de estados | Validar y aplicar únicamente las transiciones permitidas; procesar la rama directa `CREADO → ANULADO` por `PAGO_NO_COMPLETADO` y rechazar cualquier salto no dibujado. |
| Servicio de historial | Registrar cada transición con actor, motivo y fecha/hora en UTC. |
| Publicador de eventos | Emitir `pedido creado`, `pedido pagado`, `pedido anulado` y `pedido entregado` a los consumidores acordados (M2, F5, F6). |
| Solicitante de cobro | Invocar al simulador de pasarela inmediatamente después de persistir el pedido en `CREADO` con la reserva confirmada, para iniciar el cobro simulado. |
| Consumidor de eventos externos | Recibir la notificación de entrega/fallo desde Despacho (E) y confirmación de cobro desde la pasarela de forma idempotente. |

Las rutas, cuerpos, respuestas y códigos específicos se centralizan en `specs/api-contract.md` (recurso `Pedido`).

## 8. Requisitos no funcionales

- **Rendimiento (RNF-01):** consulta de pedido en menos de 500 ms.
- **Seguridad (RNF-02):** endpoints protegidos con rol; se valida que el actor pueda acceder al pedido solicitado, no solo que esté autenticado.
- **Trazabilidad (RNF-03):** toda transición queda registrada con actor, fecha/hora y motivo cuando aplique.
- **Disponibilidad (RNF-05):** si Productos (F) no responde al crear el pedido, la operación se rechaza de forma controlada (`409 Conflict`) — nunca se asume disponibilidad por defecto.
- **Aislamiento (RNF-07):** M1 es el único que lee/escribe las tablas de pedido; M2 y los demás módulos solo acceden por API.
- **Idempotencia (RNF-08):** los eventos consumidos desde Despacho (E) o pasarelas de pago deben poder reintentarse sin duplicar la transición.

## 9. Fuera de alcance

- **Carrito y checkout:** corresponden a cada canal (A/B/C), no a F1.
- **Simulación/procesamiento bancario del pago:** el cálculo del resultado (aprobado/rechazado, con o sin latencia) ocurre dentro del simulador de pasarela; F1 solo solicita el cobro y recibe el webhook o notificación de resultado — no implementa lógica bancaria propia.
- **Asignación de repartidor, rutas y zonas de despacho:** corresponden al módulo externo Despacho y Entrega.
- **Decisión de anulación condicional, devolución, reembolso, calificación y reclamos:** cada uno tiene su propia funcionalidad (F2 a F6); F1 solo expone el endpoint de transición que ellas consumen.

## 10. Estrategia de verificación

| Criterios | Verificación automatizada | Nivel | Evidencia esperada |
|---|---|---|---|
| CA-01 a CA-03 | Crear pedidos válidos con payload completo (`contacto`, `envio`, `pago`), con datos incompletos y sin stock. | Unitaria e integración | Pedido `CREADO` con historial; `400`/`409` según corresponda. |
| CA-01c y CA-01d | Crear un pedido con `canal.tipo: RETAIL` y datos de cobro del POS, incluyendo una venta reconciliada offline con `fechaVenta`. | Unitaria e integración | Pedido persistido directo en `PAGADO` y luego `ENTREGADO` en la misma operación; dos historiales (`null → PAGADO`, `PAGADO → ENTREGADO` con actor `CLIENTE`); sin llamada a `1.2` ni a Despacho; con solicitud de reserva y confirmación de stock según el contrato del 26/11. Verificar la operación de G6 por separado del estado entregado del pedido. |
| CA-04 a CA-06 | Consultar por id existente/inexistente y listar filtrando por cliente/estado. | Integración | `200` con detalle completo; `404` para inexistente; listado correctamente filtrado. |
| CA-07 y CA-08 | Ejecutar una transición válida y una inválida (salto de estado). | Unitaria e integración | Transición aplicada con evento publicado; `409` sin cambios para la inválida. |
| CA-09 y CA-10 | Simular el evento de entrega de Despacho, incluyendo un reintento del mismo evento. | Integración | Transición a `ENTREGADO` una sola vez, sin duplicar historial ni evento. |
| CA-11 | Consultar el historial tras varias transiciones. | Integración | Historial ordenado cronológicamente con actor y fecha/hora UTC. |
| CA-12 | Simular cancelación por abandono en canal enviando `PAGO_NO_COMPLETADO` sobre pedido `CREADO`. | Integración | Transición directa a `ANULADO` sin generar aprobaciones para Gestor ni reembolso a F4. |

## 11. Criterio de completitud

La funcionalidad se considera completa cuando:

- Los criterios `CA-01` a `CA-12` (incluyendo `CA-01b`, `CA-01c` y `CA-01d`) están implementados y cuentan con pruebas automatizadas exitosas.
- El recorrido funcional completo (creación → pago → entrega) y las ramas alternas de anulación directa fueron verificadas de extremo a extremo.
- Ninguna transición fuera de la máquina de estados es posible, ni siquiera con permisos de `ADMIN`.
- El historial es consultable y completo para cualquier pedido.
- M2 y los demás módulos solo modifican el pedido a través del endpoint de transición de F1 — nunca escriben directamente sobre sus tablas.
- La evidencia de pruebas puede trazarse hacia cada criterio de aceptación.

## Actualización de integración Retail (10/12/2026)

El cambio comercial en tienda crea una venta con `CREDITO_CAMBIO` (API 1.1), diferente de la orden `REEMPLAZO` de F3. El cierre bilateral y las evidencias están en [ACUERDO_G4_RETAIL.md](../../integraciones/ACUERDO_G4_RETAIL.md). El caso 00157 acredita el registro del cambio; la confirmación/consumo y el reintegro reales en G6 quedan fuera de la cobertura de ese cierre.
