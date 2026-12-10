# Acuerdo con G3 — Chatbot
Confirmado con el equipo de Chatbot (contacto: Nikol). Responsable de G5: Fabrizio (@FABROX-debug). Última actualización: **2026-12-10**. Registrado en su repo como acuerdo **A15** (issue #9 de `Taller-SW-Web/G3-Chatbot-specs`, PR de sus specs [#12](https://github.com/Taller-SW-Web/G3-Chatbot-specs/pull/12)) y ampliado por los issues #65 a #72 de este repositorio y por la evidencia **A18** de G3.

> **Estado: ✅ INTEGRADO.** El contrato está implementado en `servicio-ventas` (M1) y `servicio-postventa` (M2). G3 lo probó contra producción el 2026-11-22 (los cinco motivos de reclamo y CSAT, A18) y el 2026-11-26 (checkout, pago, reclamo, devolución y consultas, ver [Prueba conjunta](#prueba-conjunta-2026-11-26)), y siguió creando pedidos reales el 2026-12-09 (ver [Evidencia en producción](#evidencia-en-producción-2026-12-10)). Backend#85 quedó cerrado con `ventas.yaml` 1.11.0. Los issues #68 y #72 se respondieron el 2026-12-10 y esperan que G3 los cierre. Ver [Pendiente](#pendiente).

## Resumen
| Aspecto | Valor |
|---|---|
| Dirección | Unidireccional: Chatbot consume M1 y M2. Nosotros no llamamos a G3 ni le enviamos webhooks (G3-8) |
| URL base | Directas de M1 (`https://g5-servicio-ventas.onrender.com`) y M2 (`https://g5-ventas-postventas-backend.onrender.com`), no el gateway, por el challenge de Cloudflare (G3-10) |
| Autenticación | Tokens de Seguridad (G7). **Servicio** `modulo-chatbot` (audiencia `api-ventas`) para crear, pagar, anular y leer en conciliación; **token del cliente** (rol `CLIENTE`) para todo lo que ve el cliente y para devoluciones, reclamos, evidencias y CSAT |
| Contrato canónico | `ventas.yaml` **v1.11.0** (M1; G3 fijó la 1.10.0, la 1.11.0 solo agrega campos y aclara 1.3) y `postventa.yaml` **v1.6.0** (M2), publicados en `/openapi/*.yaml` de cada servicio (G3-9) |
| Pago | El Chatbot cobra con su propio `PaymentSimulator` y notifica 1.2; no usa el simulador compartido (G3-1, `AGENTS.md` punto 8) |
| Cambios de estado posteriores | Por consulta (`GET /pedidos/{id}`, `/pedidos/me`), sin webhooks ni eventos (G3-8, G3-14) |
| Idempotencia | `Idempotency-Key` en `POST /pedidos`; en anulaciones, devoluciones y reclamos la resuelve el BFF de G3 (G3-13) |
| Prueba conjunta | 2026-11-26, 5 casos, todos correctos; 2026-11-22, motivos de reclamo y CSAT (A18) |

## Qué consumimos de ellos
Nada. Chatbot es quien consume nuestras APIs (M1 y M2).

## Qué consumen ellos de nosotros
### M1 — Ventas (`g5-servicio-ventas.onrender.com`)
| Endpoint | Token / scope | Cuándo lo usan |
|---|---|---|
| `POST /api/v1/pedidos` (1.1) | Servicio, `ventas:pedidos:crear` | Al confirmar el checkout. Lleva `Idempotency-Key`; el pedido de canal `CHATBOT` nace `CREADO`. |
| `POST /api/v1/pedidos/{id}/pagos/notificacion` (1.2) | Servicio, `ventas:pagos:webhook` | Después de cobrar con su simulador, desde su outbox. Leen siempre `nuevoEstado` de la respuesta (G3-14). |
| `POST /api/v1/pedidos/{id}/anulaciones` (1.7) | Servicio, `ventas:pedidos:anular` | Pago fallido o checkout expirado, con motivo `PAGO_NO_COMPLETADO`. |
| `GET /api/v1/pedidos/{id}` (1.3) | **Cliente** (rol `CLIENTE`, solo los suyos) | Detalle que se le muestra al cliente (G3-6). |
| `GET /api/v1/pedidos/{id}` (1.3) | Servicio, `ventas:pedidos:consultar` | **Solo** para conciliar un `409 PEDIDO_NO_ANULABLE` en su outbox; nunca para mostrar datos al cliente (G3-12). |
| `GET /api/v1/pedidos/me` (1.4b) | Cliente | "Mis pedidos", con `page`, `pageSize` y los filtros `estado`, `desde`, `hasta` (G3-2, G3-7). |

### M2 — Postventa (`g5-ventas-postventas-backend.onrender.com`)
| Endpoint | Token / scope | Cuándo lo usan |
|---|---|---|
| `POST /api/v2/devoluciones/evidencias/upload` | Cliente | Sube la foto o el PDF antes de crear la devolución (G3-15). |
| `POST /api/v2/devoluciones` (2.2) | Cliente | Registro de devolución. M2 valida que el pedido exista y sea del `sub` (G3-11). |
| `GET /api/v2/devoluciones/me` (2.4b) | Cliente | "Mis devoluciones", con `pagina` (desde 0), `tamano` y los filtros `estado`, `tipo` (G3-4). |
| `GET /api/v2/devoluciones/{id}` (2.3) | Cliente | Detalle de una devolución (G3-6). |
| `POST /api/v2/reclamos` (2.8) | Cliente | Libro de Reclamaciones; queda ligado al `sub` del token (G3-11, G3-16). |
| `GET /api/v2/reclamos/me` (2.10b) | Cliente | "Mis reclamos", con `pagina`, `tamano` y el filtro `estado` (G3-4). |
| `GET /api/v2/reclamos/{codigoSeguimiento}` (2.9) | Cliente | Seguimiento de un reclamo (G3-6). |
| `POST /api/v2/csat` (2.7) | Cliente | Calificación 1/3/5 de un pedido `ENTREGADO` (G3-3). |

No usan `postventa:devoluciones:escribir` ni `postventa:reclamos:escribir`: con el token del cliente no hacen falta (G3-11).

### Qué pasa con un pedido de Chatbot en M1
| Situación | Efecto en Ventas | Cómo se entera el Chatbot |
|---|---|---|
| Se crea el pedido (1.1) | `CREADO`, actor `CANAL_CHATBOT`; M1 pide la reserva de stock a Productos | Respuesta `201` |
| Pago `APROBADO` (1.2) | `CREADO → PAGADO`, actor `PASARELA_PAGOS` | `nuevoEstado: PAGADO` |
| Pago `RECHAZADO` (1.2) | `CREADO → ANULADO` (`PAGO_NO_COMPLETADO`) | `nuevoEstado: ANULADO` |
| Pago `APROBADO` sobre un pedido ya `ANULADO` | Sigue `ANULADO`; el pago queda `CONFIRMADO` y se pide el reembolso a M2 (`COBRO_TRAS_ANULACION`) | `200` con `nuevoEstado: ANULADO` (G3-14) |
| Productos rechaza la reserva antes del pago | `CREADO → ANULADO` (`STOCK_NO_DISPONIBLE`), actor `SISTEMA_PRODUCTOS` | Consulta 1.3 / 1.4b (< 2 s, G3-14) |
| Productos rechaza la reserva o el cupón **después** del pago | `PAGADO → ANULADO` (`STOCK_NO_DISPONIBLE`, `CUPON_RECHAZADO` o `RESERVA_EXPIRADA`) + reembolso automático en M2 | Consulta 1.3 / 1.4b (G3-17) |
| La reserva llega después del pago | Se confirma el consumo; el pedido sigue `PAGADO` | Sin cambio visible |
| Despacho y entrega | Igual que cualquier pedido (`ACUERDO_G2_DESPACHO.md`) | Consulta bajo demanda; sin aviso H-05 (G3-8) |

## Decisiones confirmadas
| # | Qué se acordó | Dónde quedó documentado |
|---|---|---|
| G3-1 | **Notificación de pago (1.2) con su propio simulador:** Chatbot procesa el cobro con su `PaymentSimulator` y notifica `1.2` directo, `client_id` `modulo-chatbot`, scope `ventas:pagos:webhook` (acordado en A10). **Concedido por Seguridad (G7) el 2026-11-22**, junto con `ventas:pedidos:crear` y `ventas:pedidos:anular`, y probado en producción el 2026-11-26 (caso CP-02). Formato de prueba (issue #68): `transaccionId` único de hasta 100 caracteres, `resultado` `APROBADO`/`RECHAZADO`, `monto` igual al `total` del pedido, `moneda` `PEN`/`USD`, `ultimosCuatroDigitos` estrictamente `\d{4}` (si no lo tienen, lo omiten; no se aceptan `null` ni `"••••"`). | `AGENTS.md` sección 2 punto 8; `api-ventas.md` 1.1/1.2; issue #68 |
| G3-2 | **`/pedidos/me` en vez del listado administrativo:** cambiaron su proxy de `GET /pedidos?clienteId=` a `GET /pedidos/me`, reenviando el token del cliente (rol `CLIENTE`), no el de servicio del canal. | `api-ventas.md` 1.4b |
| G3-3 | **CSAT:** `POST /api/v2/csat` con token del cliente, `sub` validado contra el dueño del pedido (`403` si no coincide; el BFF de G3 lo muestra como `404` para no revelar si el pedido existe). Escala `1`/`3`/`5` (mismo acuerdo H-04 que Marketplace), tres caritas. Se ofrece en el detalle de un pedido `ENTREGADO`. Errores: `422 ORDER_NOT_DELIVERED` si el pedido no está entregado y `409 CSAT_ALREADY_SUBMITTED` si ya se calificó (probados en A18, EV-06/07). | `api-postventas.md` 2.7; `ACUERDO_G1_MARKETPLACE.md` H-04 |
| G3-4 | **`/devoluciones/me` y `/reclamos/me`** en vez de los listados administrativos, mismo patrón que `/pedidos/me`: token del cliente, sin `clienteId` en la URL. Paginación de M2: `pagina` (desde 0) y `tamano`; la de M1 es `page` (desde 1) y `pageSize`. | `api-postventas.md` 2.4b, 2.10b |
| G3-5 | **A1–A14 de su registro interno** (`docs/contratos-integracion.md` sección 6): A8, A9, A13 y A14 coinciden con nuestras specs (A8 actualizado por el cambio a `/me`). Se dan por cerrados con este acuerdo. | Consulta, punto 4 |
| G3-6 | **Detalle por identificador** (`GET /pedidos/{id}`, `GET /reclamos/{codigoSeguimiento}`, `GET /devoluciones/{id}`): los tres con token del cliente para mostrar datos al cliente. La única lectura con token de servicio es la de conciliación (G3-12). | `api-ventas.md` 1.3; `api-postventas.md` 2.3, 2.9 |
| G3-7 | **Listado de pedidos sin miniaturas ni dirección:** `/pedidos/me` mantiene su formato reducido (acuerdo H-03 con Marketplace); Chatbot pide el detalle de cada pedido cuando necesita más datos. | `api-ventas.md` 1.4b |
| G3-8 | No necesitan el webhook de estado de envío (H-05, exclusivo de Marketplace): consultan bajo demanda. `Idempotency-Key` implementado en `POST /pedidos`. Reglas de documento (DNI/RUC/CE/PASAPORTE) y anulación directa por `PAGO_NO_COMPLETADO` (F2 §1.7) ya coinciden. | `NotificadorEnvios.java` |
| G3-9 | **Versión canónica del contrato (issue #65, 2026-11-22):** `ventas.yaml` v1.10.0 (v1.11.0 desde el 2026-12-09, solo cambios aditivos) y `postventa.yaml` v1.6.0, servidos en `/openapi/ventas.yaml` y `/openapi/postventa.yaml` de cada servicio y validados contra los controladores en CI (`ContratoOpenApiTest`). `api-contract.md` es solo el índice. G3 genera sus DTOs desde esos OpenAPI; si cambia la versión, abrirán un issue nuevo. | Issue #65 |
| G3-10 | **URL directas de M1 y M2, no el gateway (issue #66, 2026-11-22):** el WAF de Cloudflare frente al gateway respondía `429` con `Cf-Mitigated: challenge` al backend del Chatbot. M1 y M2 validan los JWT de G7 directamente (servicio y cliente). Health: `/actuator/health` en cada uno. Los servicios de Render Free se duermen tras ~15 min; el primer request tarda 40–120 s, así que G3 usa **timeout de 180 s** hacia hosts de Render (5 s en local). El rate limit del gateway (300/120/60 por minuto) no aplica a las URL directas. | Issues #66 y #72 |
| G3-11 | **Token del cliente para F3/F6, opción A (issue #67, 2026-11-22):** `POST /devoluciones`, `POST /reclamos` y la carga de evidencias usan el token del cliente. M2 guarda el `sub` en `id_cliente`, así que todo aparece en los `/me`. En devoluciones, M2 consulta a M1 y responde `404 PEDIDO_NO_ENCONTRADO` o `403 ACCESO_DENEGADO`. En reclamos, `pedidoId` es opcional y M2 solo valida el formato `PED-AAAA-NNNNN` (`400 CODIGO_INVALIDO`); la pertenencia del pedido la valida el BFF de G3. Audiencias: M1 valida `api-ventas`, M2 valida `api-postventa` (que esté **contenida** en `aud`). | Issue #67 |
| G3-12 | **Lectura con token de servicio para conciliar:** si `POST .../anulaciones` responde `409 PEDIDO_NO_ANULABLE` (por ejemplo, porque Productos ya lo anuló por stock), el outbox de G3 lee `GET /api/v1/pedidos/{id}` con el token de `modulo-chatbot` y scope `ventas:pedidos:consultar`. Si el pedido está `ANULADO`, da la tarea por cumplida. G7 concedió el scope y la lectura respondió `200` el 2026-11-27 23:01 UTC (`X-Correlation-Id` `a7c3edba-94db-405f-85ff-316eed5f3957`). No se usa para mostrar datos al cliente. | Issue #70; `SecurityConfig.java`; Backend#85 (abierto) |
| G3-13 | **Idempotencia en el BFF de G3 (issue #70, 2026-11-22):** anulaciones, ver G3-12. Devoluciones: M2 no permite dos devoluciones activas sobre el mismo pedido (`409 DEVOLUCION_EN_CURSO`) y G3 guarda su `return_ref`. Reclamos: G3 detecta duplicados con su `claim_ref`. M2 no implementa `Idempotency-Key` en estos `POST`. | Issue #70 |
| G3-14 | **Cambios de estado después de responder (issue #71, 2026-11-22):** (1) si Productos rechaza la reserva después del `201`, M1 anula el pedido en menos de 2 s tras recibir el mensaje de RabbitMQ; G3 lo ve consultando 1.3 o 1.4b. (2) Si notifican un pago `APROBADO` sobre un pedido ya `ANULADO`, la respuesta es `200` con `nuevoEstado: ANULADO`: el chat **no confirma la compra** y avisa del reembolso automático. El reembolso lo ve el Gestor en `GET /api/v2/reembolsos`; el cliente ve el pedido `ANULADO`. | Issue #71; `NotificacionPagoService.java` |
| G3-15 | **Evidencias (issues #67 y #69):** `POST /api/v2/devoluciones/evidencias/upload` con token del cliente. `jpeg`, `png` y `webp` se clasifican como `IMAGEN`; `pdf`, como `DOCUMENTO`. | Issue #69 |
| G3-16 | **Catálogos de motivos, opción 2 (issue #69, 2026-11-22):** M2 mantiene su catálogo cerrado y G3 traduce. Devolución: `PRODUCTO_DEFECTUOSO`, `PRODUCTO_DANADO` y `PRODUCTO_INCORRECTO` exigen evidencia (`400 EVIDENCIA_REQUERIDA` si falta); `OTRO` no la exige y cubre talla incorrecta y arrepentimiento, con el detalle en `descripcion`. Reclamo: solo `INCUMPLIMIENTO_PLAZO_ENTREGA`, `PRODUCTO_DEFECTUOSO_O_INCORRECTO`, `COBRO_INDEBIDO_O_NO_RECONOCIDO`, `ATENCION_INADECUADA`, `INCUMPLIMIENTO_GARANTIA` (sin `OTRO`); se elige el más cercano y se explica en `detalle`. | Issue #69; A18 de G3 |
| G3-17 | **Chatbot cobra antes de que Productos confirme el stock:** si la reserva llega después del pago, M1 confirma el consumo y el pedido sigue `PAGADO`. Si Productos rechaza la reserva, el consumo o el cupón con el pedido ya `PAGADO`, M1 lo anula (`STOCK_NO_DISPONIBLE`, `RESERVA_EXPIRADA` o `CUPON_RECHAZADO`, actor `SISTEMA_PRODUCTOS`) y pide el reembolso a M2 sin Gestor. | `AGENTS.md` punto 5; `MensajesProductosService.java` |

## Prueba conjunta (2026-11-26)
Corrida de G3 contra G5 real (26/11 21:10–21:29 Lima), con token de cliente y token de servicio `modulo-chatbot`, producto `ADI-IE7261-NEG-40` y pago simulado. Resultado **conforme**: sin duplicados, sin cargos reales y con montos consistentes.
| Caso | Flujo | Resultado |
|---|---|---|
| CP-01 — Checkout idempotente | Corte del cliente a los ~2 s y reintento con la misma `Idempotency-Key` | ✅ Un solo pedido, **PED-2026-00095**, total 189.90 |
| CP-02 — Pago simulado | Cobro en el chat → outbox → `POST .../pagos/notificacion` | ✅ PED-2026-00095 en `PAGADO` |
| CP-03 — Reclamo | `POST /reclamos` sobre PED-2026-90203, `PRODUCTO_DEFECTUOSO_O_INCORRECTO` | ✅ **REC-2026-0015**, `REGISTRADO`, canal `CHATBOT` |
| CP-04 — Devolución | `POST /devoluciones` sobre el mismo pedido, con evidencia | ✅ **DEV-2026-0030** registrada |
| Consultas | `GET /reclamos/me` y `GET /devoluciones/me` con token del cliente | ✅ `200` con los registros creados |

**Antes (2026-11-22, A18 de G3):** los cinco motivos de reclamo (REC-2026-0009 a REC-2026-0013), CSAT `201`/`409`/`422` y la devolución DEV-2026-0028 sobre PED-2026-90201. Los `409` y `400 PLAZO_VENCIDO` de los pedidos 90101/90102 eran datos de prueba ya usados, no fallos del canal.

**Después (2026-11-27):** lectura de conciliación con token de servicio sobre PED-2026-00100, `200` (G3-12).

Evidencia del lado de G3: `docs/evidencia-integracion-g5.md` y `docs/contratos-integracion.md` §2.10 de `Taller-SW-Web/G3-Chatbot-specs`.

## Evidencia en producción (2026-12-10)
Capturas de nuestro lado, tomadas con sesión de Gestor y en modo de solo lectura. Las del 26/11 tienen los mismos códigos que registra G3 en su `docs/evidencia-integracion-g5.md`. En las de G3 del 09/12 se taparon el correo y el teléfono reales del cliente.

| Qué muestra | Captura |
|---|---|
| El chequeo de dependencias de G3 ve a G5 Ventas (`sales`) y Postventa (`postventa`) `up` en modo `http` (respuesta `401` sin token, como corresponde) | [g3-health-dependencias.png](evidencia-g3/g3-health-dependencias.png) |
| Bandeja de pedidos filtrada por canal Chatbot: 49 pedidos, con los creados por G3 el 09/12 | [pedidos-canal-chatbot.png](evidencia-g3/pedidos-canal-chatbot.png) |
| CP-01/CP-02: `PED-2026-00095`, canal Chatbot, `CREADO → PAGADO`, pago confirmado, actor "Pasarela de pagos" | [pedido-chatbot-PED-2026-00095.png](evidencia-g3/pedido-chatbot-PED-2026-00095.png) |
| CP-03: `REC-2026-0015`, tipo/canal "Reclamo · Chatbot", en plazo | [reclamo-chatbot-REC-2026-0015.png](evidencia-g3/reclamo-chatbot-REC-2026-0015.png) |
| CP-04: `DEV-2026-0030`, canal Chatbot, con evidencia adjunta | [devolucion-chatbot-DEV-2026-0030.png](evidencia-g3/devolucion-chatbot-DEV-2026-0030.png) |
| Compra de G3 del 09/12: `PED-2026-00139`, `CREADO → PAGADO` en 2 minutos | [pedido-chatbot-PED-2026-00139.png](evidencia-g3/pedido-chatbot-PED-2026-00139.png) |
| Anulación automática del Chatbot del 09/12: `PED-2026-00144`, `CREADO → ANULADO`, responsable "Chatbot", motivo `PAGO_NO_COMPLETADO` (G3-13) | [pedido-chatbot-PED-2026-00144.png](evidencia-g3/pedido-chatbot-PED-2026-00144.png) |

## Pendiente
- **Issue #68 (respondido el 2026-12-10, esperando a G3):** se informó qué estados cubre cada cuenta de prueba (la A cubre 5 de 6; la B, `ENTREGADO` y `PAGADO`), cómo conseguir pedidos nuevos sin script de seed y que `INTEGRACION_SIMULADA` sigue en `true` (Productos simulado). Falta que G3 confirme cuál es el `clienteId` de su cuenta B: `PED-2026-90203` tiene uno distinto (`1abe38d1…`) del de 90201 y 90202 (`5068e541…`).
- **Issue #72 (respondido el 2026-12-10, esperando a G3):** contacto por WhatsApp con el responsable de G5, prueba de confirmación propuesta para el 10/12, reporte de errores con código, hora UTC y endpoint (M1 y M2 no guardan el `X-Correlation-Id` en los logs), y freeze de M1 y M2 desde que esa prueba salga bien hasta la demo.
- ~~G5-Ventas-Postventas-Backend#85~~ — **cerrado el 2026-12-09:** Backend#94 corrige la descripción de `consultarPedido` y sube `ventas.yaml` a 1.11.0 (desplegado), y `api-ventas.md` pasa a 1.14.0.
- **PED-2026-00083 (resuelto):** pedido del Chatbot que quedó `CREADO` desde el 2026-11-24 sin pagarse ni anularse. El Gestor (Michael) lo anuló el 2026-12-09. El mismo día G3 anuló solo `PED-2026-00144` con `PAGO_NO_COMPLETADO`, así que su outbox ya hace la anulación; se les preguntó en #68 por qué falló con el 00083.
- **Revisar con el equipo:** `AGENTS.md` punto 5 dice que un cupón rechazado sobre un pedido `PAGADO` no se anula y queda para revisión del Gestor, pero `MensajesProductosService` sí lo anula y pide el reembolso (G3-17). Hay que decidir cuál manda y alinear el otro.
- ~~Confirmación de Seguridad (G7) de los grants `ventas:pagos:webhook` y `ventas:pedidos:anular` en producción~~ — **hecho:** concedidos el 2026-11-22 y usados en la prueba del 2026-11-26.

## Historial
- 2026-10-10: Se envía `integraciones/CONSULTA_G3_CHATBOT.md` con 5 preguntas (credencial de pago, `/pedidos/me`, CSAT, A1–A14, `/devoluciones/me` y `/reclamos/me`).
- 2026-10-12: Chatbot responde los 5 puntos; se confirma el token del cliente para los `/me` y CSAT, y se corrige la escala de CSAT a tres caritas → `1`/`3`/`5`.
- 2026-10-12: Chatbot pregunta por el token de los detalles por ID y por los campos del listado de pedidos. Se confirma el patrón `/me` para los tres detalles y se recomienda pedir el detalle en vez de ampliar `/pedidos/me`.
- 2026-10-12: Chatbot aplica los cambios (PR #12) y lo registra como acuerdo A15. Acuerdo cerrado.
- 2026-11-22: A pedido de G3 (issue #67), G3-1 deja de decir "ya concedido desde A10". Se responden los issues #65 (versión canónica), #66 (URL directas y cold start), #67 (opción A, token del cliente para F3/F6), #68 (datos de prueba), #69 (catálogos de motivos y evidencias), #70 (idempotencia en el BFF) y #71 (cambios de estado asíncronos). G7 concede `ventas:pedidos:crear`, `ventas:pagos:webhook` y `ventas:pedidos:anular`. G3 corre A18: cinco motivos de reclamo y CSAT.
- 2026-11-24: G3 acepta y cierra los issues #65, #66, #67, #69, #70 y #71.
- 2026-11-26: Prueba conjunta en producción, 5 casos correctos (ver [Prueba conjunta](#prueba-conjunta-2026-11-26)). G3 actualiza #68 y #72 con lo que falta.
- 2026-11-27: G7 concede `ventas:pedidos:consultar` a `modulo-chatbot`; la lectura de conciliación responde `200`. G3 abre Backend#85 para que `ventas.yaml` lo refleje.
- 2026-12-09: Se actualiza este documento con el formato de `ACUERDO_G2_DESPACHO.md` y con todo lo acordado en los issues #65 a #72 que no estaba en el contrato (G3-9 a G3-17).
- 2026-12-09: Revisión en producción: M1 y M2 `UP`; el chequeo de dependencias de G3 ve G5 Ventas y Postventa `up` en modo real; 44 pedidos `CHATBOT` en todos los estados, 12 reclamos `CHATBOT` y 6 CSAT. `postventa.yaml` coincide con el que fijó G3; `ventas.yaml` solo tiene cambios aditivos (sin subir la versión 1.10.0). Se corrige Backend#85.
- 2026-12-09: Michael confirma `INTEGRACION_SIMULADA=true` (Productos simulado) y anula `PED-2026-00083`. `ventas.yaml` pasa a 1.11.0 y `api-ventas.md` a 1.14.0.
- 2026-12-09: G3 crea pedidos nuevos por el Chatbot (`PED-2026-00135` a `00144`): pagados y anulados automáticamente con `PAGO_NO_COMPLETADO`.
- 2026-12-10: Fabrizio pasa a ser el responsable de G5 para el Chatbot. Se responden los issues #68 y #72 y se agrega la [evidencia en producción](#evidencia-en-producción-2026-12-10).
