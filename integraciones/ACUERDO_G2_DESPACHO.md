# Acuerdo con G2 — Despacho y Logística
Confirmado con el equipo de Despacho. Última actualización: **2026-12-08**.

> **Estado: ✅ CERRADO E INTEGRADO.** El contrato está completo, implementado en `servicio-ventas` y probado en producción con G2 en una prueba conjunta de 5 casos (2026-11-27). No quedan preguntas abiertas con Despacho ni tareas de implementación pendientes de nuestro lado.

## Resumen
| Aspecto | Valor |
|---|---|
| Dirección | Bidireccional: Ventas (M1) crea y cancela despachos en G2; G2 notifica a M1 cada evento logístico por webhook |
| Autenticación | Tokens de servicio de Seguridad (G7): `modulo-ventas` → `despachos:crear`, `despachos:cancelar`; `modulo-despacho` → `ventas:pedidos:estado` |
| Disparo del despacho | Botón **"Paquete sellado"** del Gestor (D1) |
| Eventos que cambian el estado del pedido | `DESPACHO_EN_CAMINO`, `DESPACHO_ENTREGADO`, `DESPACHO_DEVUELTO_A_ORIGEN` (y `DESPACHO_REPROGRAMADO` actualiza la fecha estimada) |
| Idempotencia | `Idempotency-Key` hacia G2 (D9); `idEvento` de G2 hacia nosotros (D15) |
| Aviso a Marketplace | EN_CAMINO, ENTREGADO y REPROGRAMADO generan el aviso H-05 a G1 (D16) |
| Prueba conjunta | 2026-11-27, 5 casos, todos correctos (ver [Prueba conjunta](#prueba-conjunta-2026-11-27)) |

## Qué consumimos de ellos
| Endpoint de G2 | Scope (`modulo-ventas`) | Cuándo lo usamos |
|---|---|---|
| `POST /api/v1/despachos` | `despachos:crear` | Al pulsar el Gestor **"Paquete sellado"**: el paquete está físicamente preparado y sellado (no apenas el pedido pasa a `EN_PREPARACION`). Uno por pedido: si ya existía responde `200`, así que reintentar es seguro. |
| `POST /api/v1/despachos/pedidos/{idPedido}/cancelacion` | `despachos:cancelar` | Al aprobarse una anulación (F2) sobre un pedido con despacho ya creado. `409` = el paquete ya salió (D8). |
| `GET /api/v1/seguimientos/pedidos/{idPedido}` | `seguimientos:leer` | No lo usamos: el seguimiento lo consultan los canales directo con Despacho. |

## Qué consumen ellos de nosotros
| Endpoint de M1 | Scope (`modulo-despacho`) | Descripción |
|---|---|---|
| `POST /api/v1/integraciones/despachos/eventos` | `ventas:pedidos:estado` | Webhook genérico donde Despacho nos notifica cada evento del ciclo logístico (`api-ventas.md` 1.5). Responde siempre `2xx` salvo token o cuerpo inválidos (D14). |

### Efecto de cada evento en el pedido
| Evento de G2 | Efecto en Ventas | ¿Aviso a Marketplace (H-05)? |
|---|---|---|
| `DESPACHO_ASIGNADO` | Guarda `datos.fechaProgramada` en `pedido.fecha_estimada_entrega` (D18); el estado no cambia | No |
| `DESPACHO_EN_CAMINO` | `EN_PREPARACION → DESPACHADO` | **Sí** |
| `DESPACHO_ENTREGADO` | `DESPACHADO → ENTREGADO` | **Sí** |
| `DESPACHO_REPROGRAMADO` | Actualiza `pedido.fecha_estimada_entrega` con `datos.nuevaFechaProgramada`; el estado no cambia | **Sí** |
| `DESPACHO_FALLIDO` | Solo se registra; G2 hace como máximo 2 intentos de entrega | No |
| `DESPACHO_DEVUELTO_A_ORIGEN` | `DESPACHADO → ANULADO` (motivo `ENTREGA_FALLIDA_DEFINITIVA`) + solicitud de reembolso a M2 | No |
| `DESPACHO_CANCELADO` | Acuse idempotente de una cancelación que pedimos nosotros; no reabre nada | No |

El actor del historial es siempre `SISTEMA_LOGISTICA` (ESP-03).

## Decisiones confirmadas
| # | Qué se acordó | Dónde quedó documentado |
|---|---|---|
| D1 | **Momento del disparo de `POST /api/v1/despachos`:** cuando el paquete está físicamente preparado y sellado, listo para entrega, no apenas `EN_PREPARACION`. Si se llamara antes, Despacho lo coloca en `PENDIENTE_ASIGNACION` y correría el riesgo de asignarse a ruta un paquete aún no armado. **Señal interna (2026-10-16):** dos botones separados del Gestor: "Iniciar preparación" (`PAGADO → EN_PREPARACION`) y "Paquete sellado" (recién ahí se llama a Despacho). | `api-ventas.md` 1.12/1.13 |
| D2 | **Webhook genérico de eventos** (`POST /api/v1/integraciones/despachos/eventos`), reemplaza el `PATCH .../estado` y `POST .../eventos-logistica` anteriores. Mapeo de los 7 tipos de evento confirmado tal cual lo propusimos (ver tabla [Efecto de cada evento](#efecto-de-cada-evento-en-el-pedido)). | `api-ventas.md` 1.5 |
| D3 | **`DESPACHO_REPROGRAMADO` no se ignora:** trae `datos.nuevaFechaProgramada` y actualiza la fecha estimada de entrega en el portal y en los canales. **Implementado:** columna `pedido.fecha_estimada_entrega` creada en Supabase; probado el 2026-11-27 (PED-2026-90012). | `api-ventas.md` 1.5; `EventoDespachoService.java` |
| D4 | **`DESPACHO_CANCELADO`** es el acuse idempotente de que una cancelación que nosotros solicitamos ya se aplicó en Despacho; no reabre nada si ya estaba `ANULADO` de nuestro lado. | `api-ventas.md` 1.5 |
| D5 | **`guiaRemision` se retira** de nuestros contratos: Despacho no emite ni gestiona guías de remisión. `datos.motivoCierre` de `DESPACHO_DEVUELTO_A_ORIGEN` (ej. `MAXIMO_INTENTOS_ALCANZADO`, `ANULACION_SOLICITADA_POR_VENTAS`, `PAQUETE_DANADO`) basta para la auditoría de la anulación y el reembolso. | `api-ventas.md` 1.5 |
| D6 | **Ruta del webhook:** `/api/v1/integraciones/despachos/eventos`, tal cual la propusimos. | `api-ventas.md` 1.5 |
| D7 | **Scope del token:** reusamos `ventas:pedidos:estado`, ya concedido a `modulo-despacho`. No pedimos el `despachos:eventos:recibir` que propuso Despacho: ya estaba concedido, es semánticamente correcto y evita otro registro con Seguridad (G7). | `api-ventas.md` 1.5; `AGENTS.md` sección 2 punto 13 |
| D8 | **`409 Conflict` al cancelar un despacho ya `EN_CAMINO`** (la cancelación llega después de que el repartidor salió): no se reintenta; la anulación queda `RECHAZADA` con motivo `PEDIDO_EN_CAMINO` y el pedido sigue `DESPACHADO`. Si luego se entrega, el cliente usa devolución (F3). Si el cliente lo rechaza en puerta y G2 lo marca `DESPACHO_FALLIDO`, Ventas vuelve a pedir la cancelación: G2 responde `202`, registra `pedidoAnulado=true` y cierra como `DEVUELTO_A_ORIGEN`. **Probado el 2026-11-27** (PED-2026-00098). | ESP-06 CA-06; `AnulacionService.java` |
| D9 | **`Idempotency-Key: <UUID-v4>`** (máximo 128 caracteres), obligatoria en `POST /api/v1/despachos` y en la cancelación; fija por pedido. Misma convención H-02 vigente con Marketplace. | `api-ventas.md` 1.5; `DespachoClient.java` |
| D10 | **Campo del código de despacho en la respuesta:** `idDespacho` (confirmado 2026-10-16). | `api-ventas.md` 1.13; `DespachoClient.java` |
| D11 | **Campos obligatorios del destino:** solo `direccion` y `distrito`. `referencia`, `departamento` y `provincia` son opcionales. | `api-ventas.md` 1.13 |
| D12 | **Formato de error de Despacho:** `application/problem+json` con un campo `code` propio. Clasificamos sus errores por `status` + `code`, nunca por el texto del mensaje. | `api-ventas.md` 1.13; `DespachoClient.java` |
| D13 | **Sin cobertura:** si el distrito del destino no está en la cobertura de G2, responde `422 DESP_ERROR_SIN_COBERTURA`. No se crea el despacho, el pedido sigue `EN_PREPARACION` y el Gestor ve el mensaje "Despacho no tiene cobertura para el destino". Se corrige el distrito y se vuelve a sellar. Visto en producción el 2026-12-03 (PED-2026-00109, distrito inválido). | `DespachoClient.java` |
| D14 | **El webhook siempre responde `2xx`** salvo token o cuerpo inválidos (acuerdo 2026-11-18), porque G2 reintenta todo lo que no sea `2xx` (5 reintentos en ~16 min, luego `ENVIO_FALLIDO`). Evento atrasado (el pedido ya está igual o más adelante): `200` sin retroceder el estado. `ENTREGADO` antes que `EN_CAMINO` (desorden por reintentos): se aplican los dos pasos. Pedido desconocido o estado que no admite el evento: `200` "ignorado" con log `WARN`. | `EventoDespachoService.java` |
| D15 | **Idempotencia del webhook por `idEvento`:** un evento repetido (mismo `idEvento`) responde `200` sin cambios. Se registra en `ventas.evento_recibido` con el prefijo `G2:` y origen `SISTEMA_LOGISTICA`. | `EventoDespachoService.java` |
| D16 | **Relación con Marketplace (H-05):** `DESPACHO_EN_CAMINO`, `DESPACHO_ENTREGADO` y `DESPACHO_REPROGRAMADO` de pedidos `MARKETPLACE` generan el aviso `ShipmentStatusUpdated` hacia G1 (reintento con el mismo `eventId`). Despacho solo emite su evento una vez; el reintento hacia Marketplace es responsabilidad de Ventas. Las órdenes de reemplazo (F3) no se avisan a Marketplace. | `ACUERDO_G1_MARKETPLACE.md` H-05; `api-ventas.md` 1.10 |
| D17 | **Timeouts:** G2 pidió al menos 15 s porque su gateway tarda hasta 10 s; M1 usa 10 s de conexión y 20 s de lectura para todas sus llamadas HTTP. | `servicio-ventas/application.yml` |
| D18 | **Fecha estimada de entrega desde el inicio:** al crear el despacho se guarda `fechaProgramada` de la respuesta de `POST /despachos` en `pedido.fecha_estimada_entrega`; `DESPACHO_ASIGNADO` la actualiza con `datos.fechaProgramada` y `DESPACHO_REPROGRAMADO` con `datos.nuevaFechaProgramada` (D3). Así el portal y Marketplace (Mis pedidos y aviso H-05) muestran la fecha desde que el pedido sale. G2 no cambia nada: ya enviaba esos campos. Probado el 2026-12-09 (PED-2026-00134). | `DespachoPedidoService.java`; `EventoDespachoService.java`; `api-ventas.md` 1.3 y 1.5 |

## Prueba conjunta (2026-11-27)
Prueba manual con G2 en producción (Render), con tokens reales de Seguridad. Los 5 casos salieron como se esperaba:
| Caso | Pedido | Flujo | Resultado |
|---|---|---|---|
| A — Entrega | PED-2026-00099 | `EN_CAMINO` → `ENTREGADO` | ✅ Pedido `ENTREGADO` |
| B — Reprogramación | PED-2026-90012 | `EN_CAMINO` → `REPROGRAMADO` | ✅ Sigue `DESPACHADO`; cambió `fecha_estimada_entrega` |
| C — Entrega fallida definitiva | PED-2026-90010 | `EN_CAMINO` → `FALLIDO` → `DEVUELTO_A_ORIGEN` | ✅ `ANULADO` (`ENTREGA_FALLIDA_DEFINITIVA`) + reembolso automático **REEM-00023** |
| D1 — Cancelación antes de salir | PED-2026-90011 | Gestor aprueba la anulación → `POST .../cancelacion` → `DESPACHO_CANCELADO` | ✅ `ANULADO` + reembolso **REEM-00024** |
| D2 — Cancelación tarde | PED-2026-00098 | Anulación con el paquete ya en camino → `409` | ✅ Anulación `RECHAZADA` (`PEDIDO_EN_CAMINO`), sigue `DESPACHADO` |

**Seguimiento del caso D2:** después de la prueba, G2 envió `DESPACHO_DEVUELTO_A_ORIGEN` para el 00098 (2026-11-27, 23:20 Lima). Ventas lo anuló y pidió el reembolso, que quedó **ENVIADO (REEM-00025)** el 2026-11-28. El comportamiento es el esperado por D8.

**Pruebas posteriores con Marketplace (cadena Ventas → Despacho → G1):** PED-2026-90013 (2026-11-27) y PED-2026-00109 (2026-12-04) llegaron a `ENTREGADO` por eventos reales de G2, y sus avisos H-05 se entregaron a Marketplace.

## Pendiente
Nada. El acuerdo está cerrado y todas las tareas de implementación están terminadas:
- ~~Agregar `pedido.fecha_estimada_entrega` al modelo de datos (D3)~~ — **hecho** (columna en Supabase, probado con PED-2026-90012).
- ~~Implementar ESP-06 CA-06 (D8)~~ — **hecho** el 2026-10-16 y probado el 2026-11-27 (PED-2026-00098).
- ~~`LISTO_PARA_RECOJO` como sub-estado de Despacho (pregunta de Retail, `ACUERDO_G4_RETAIL.md` R10)~~ — **ya no aplica a G2:** el retiro en tienda se resolvió dentro de Ventas (bandeja de pickup 1.15 y entrega en mostrador 1.16, acuerdo con Retail 2026-11-05), sin pasar por Despacho.
- **Nota (2026-10-16, no requiere nada de G2):** el cambio de producto de F3 (`CAMBIO`) se resolvió con Productos (issue G6 #100) como una orden de reemplazo que M1 despacha por su flujo normal; Despacho la procesa igual que cualquier pedido.

## Historial
- 2026-10-10: Se envía `CONSULTA_G2_DESPACHO.md` con 6 preguntas (momento del disparo de `POST /despachos`, mapeo de eventos del webhook, suficiencia de `motivoCierre`, ruta y scope del webhook, manejo del `409 Conflict` en cancelación, convención de `Idempotency-Key`).
- 2026-10-12: Despacho responde las 6 preguntas (`RESPUESTA_COORDINACION_VENTAS_DESPACHO.md`). Confirman el webhook genérico completo, incluyendo que `DESPACHO_REPROGRAMADO` no se ignora y el manejo de negocio del `409 Conflict`; proponen un scope nuevo (`despachos:eventos:recibir`).
- 2026-10-13: Decidimos reusar `ventas:pedidos:estado` en vez de pedir el scope nuevo (D7). Se actualizan `api-ventas.md`, `guia-backend.md`, `ESP-06` (CA-06 nuevo) y `AGENTS.md`. Acuerdo cerrado; quedan solo tareas de implementación de nuestro lado.
- 2026-10-16: Se construye la señal de "paquete sellado" (D1) como dos botones del Gestor, y se confirman con G2 tres detalles: el campo `idDespacho` (D10), que solo `direccion`/`distrito` son obligatorios (D11) y el formato `problem+json` con `code` de sus errores (D12). La orden de reemplazo de un `CAMBIO` (F3) encaja en el mismo botón "Paquete sellado".
- 2026-10-16: Se construye D8 (`409 Conflict` al cancelar un despacho `EN_CAMINO`) en `AnulacionService`. ESP-06 CA-06 pasa de diseño a implementado.
- 2026-11-18: Se acuerda con G2 que el webhook responde siempre `2xx` salvo token o cuerpo inválidos, porque G2 reintenta todo lo demás (D14), y la idempotencia por `idEvento` (D15). G2 pide timeouts de al menos 15 s (D17).
- 2026-11-27: **Prueba conjunta con G2 en producción, 5 casos correctos** (A, B, C, D1 y D2; ver [Prueba conjunta](#prueba-conjunta-2026-11-27)). Ese mismo día, la cadena Ventas → Despacho → Marketplace se prueba con el PED-2026-90013, incluido el reintento del aviso H-05 (D16).
- 2026-11-28: El reembolso del 00098 (devuelto a origen después de la prueba D2) queda **ENVIADO** (REEM-00025).
- 2026-12-03: Primer `422 DESP_ERROR_SIN_COBERTURA` en producción (PED-2026-00109, distrito inválido). Se corrige el distrito y se vuelve a sellar (D13).
- 2026-12-04: El PED-2026-00109 llega a `ENTREGADO` por eventos reales de G2; sus avisos H-05 se entregan a Marketplace, ya con `X-Correlation-Id` por intento.
- 2026-12-08: Se actualiza este documento: acuerdo **cerrado e integrado**, sin pendientes.
- 2026-12-09: La fecha programada de G2 se usa como fecha estimada de entrega desde la creación del despacho y en `DESPACHO_ASIGNADO` (D18). Se activa la validación de token en el gateway de G5; para G2 no cambia nada (sigue con el token de `modulo-despacho`).
