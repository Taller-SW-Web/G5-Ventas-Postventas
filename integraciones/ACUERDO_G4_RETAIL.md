# Acuerdo con G4 — Retail / POS

Última actualización: **2026-12-09**.

> **Estado: base integrada y consultas verificadas; ampliación de cambio y stock pendiente de prueba conjunta.** Las cuatro consultas del 09/12 se ejecutaron desde el POS de G4 y se contrastaron con las trazas de nuestro gateway compartidas por Michael. Esto no acredita un cambio de prenda ejecutado ni movimientos reales de inventario en G6.

## Resumen

| Aspecto | Acuerdo / estado |
|---|---|
| Dirección | El backend de Retail consume la API de Ventas (M1). El token de servicio no se expone al navegador. |
| Entrada de G5 | `https://g5-api-gateway.onrender.com`; no usar directamente el servicio de Ventas para estas pruebas, porque se pierde la traza del gateway. |
| Autenticación | Token de servicio de G7, cliente `modulo-retail`, con los scopes de cada endpoint. |
| Venta en tienda | Se registra `PAGADO` y transiciona a `ENTREGADO` en la misma operación, sin Despacho. |
| Base probada | Efectivo, tarjeta POS, mixto, registro offline, idempotencia, ventas desde POS y retiro en tienda; evidencias históricas de noviembre, no repetidas íntegramente el 09/12. |
| Consultas del 09/12 | DNI, RUC y detalle permitido: `200`; detalle de un pedido Chatbot con delivery: `404`. Correlaciones verificadas en G5. |
| Stock y cambios | Contrato ampliado el 26/11: M1 reserva/confirma las prendas nuevas y M2 reintegra las devueltas. Validación real con G6 pendiente. |
| Entorno del cambio | Michael confirmó el 08/12 que la integración de G5 con Productos está simulada: no mueve stock real. El caso de cambio todavía no se ejecutó. |

## Qué consumimos de ellos

No consumimos endpoints de Retail. G4 registra sus ventas y consulta nuestros pedidos. La emisión del comprobante fiscal y su gestión en el POS son responsabilidad de G4.

## Qué consumen ellos de nosotros

Rutas relativas al gateway de G5; las rutas propias `/api/v1/retail/...` que aparecen en DevTools pertenecen al backend de G4, que adapta las solicitudes hacia G5.

| Endpoint de M1 | Scope de `modulo-retail` | Uso |
|---|---|---|
| `POST /api/v1/pedidos` | `ventas:pedidos:crear` | Venta de mostrador, venta offline y nuevo pedido de cambio con `CREDITO_CAMBIO`; requiere `Idempotency-Key`. |
| `GET /api/v1/pedidos?buscar={documento o código}` | `ventas:pedidos:buscar-documento` | Búsqueda por DNI/RUC exacto o código. Puede devolver varios pedidos del mismo documento. |
| `GET /api/v1/pedidos/{pedidoId}` | `ventas:pedidos:consultar` | Detalle de pedidos de canal Retail o con retiro en tienda. Otros pedidos responden `404 PEDIDO_NO_ENCONTRADO`. |
| `GET /api/v1/pedidos/pickup?tiendaId=...` | `ventas:pedidos:consultar` | Bandeja de retiro en tienda. |
| `POST /api/v1/pedidos/{pedidoId}/entrega-pickup` | `ventas:pedidos:estado` | Confirmación del retiro físico; pasa a `ENTREGADO`. |

Fuente del contrato: [API de Ventas](../specs/api/api-ventas.md), apartados 1.1, 1.3, 1.4c, 1.15 y 1.16. La búsqueda no habilita consultar pedidos ajenos al alcance de tienda. `400` por parámetros inválidos y `404` por detalle no accesible son resultados distintos; G4 informó que ajustará su backend para distinguirlos.

## Decisiones confirmadas

| # | Qué se acordó | Referencia |
|---|---|---|
| R1 | Código único por pedido con formato `PED-YYYY-NNNNN`, común a todos los canales. | API 1.1 |
| R2 | Los identificadores de cliente y vendedor son UUID de Seguridad, no identificadores propios de Retail. | API 1.1; acuerdo G7 |
| R3 | Retail declara el cobro ya realizado en el POS: `EFECTIVO`, `TARJETA_POS` o `MIXTO`. Tarjeta y mixto requieren referencia de operación; el desglose mixto suma el total. `CREDITO_CAMBIO` se incorpora por R13. No se procesa el cobro Retail mediante `pagos/notificacion`. | API 1.1 |
| R4 | El pedido pasa por `PAGADO` y queda `ENTREGADO` en la misma operación. Actor `CLIENTE`, motivo `ENTREGA_INMEDIATA_EN_TIENDA`; no participa Despacho. Se publica el evento de entrega. | API 1.1; ESP-03 |
| R5 | No se exige dirección de domicilio para la venta de mostrador; sí `envio.tiendaId`. | API 1.1 |
| R6 | Boleta/factura, correlativo, IGV, QR y notas de crédito/vales fiscales corresponden a Retail. G5 registra el pedido y sus datos de pago; no emite el comprobante fiscal. Una devolución de dinero usa F3/F4 de Postventa. | Acuerdo original 12/10 |
| R7 | Una venta por llamada, con clave de idempotencia estable en los reintentos. Las ventas offline se registran individualmente al reconectar. Misma clave y contenido: mismo pedido; no generar una clave nueva por cada reintento. | API 1.1 |
| R8 | `pago.fechaVenta` es opcional para offline: UTC ISO-8601, no futura y con un máximo de 72 horas. Conserva la hora de la venta en la entrega; no sustituye la hora real de registro del pago. | API 1.1 |
| R9 | **Sustituida por el acuerdo del 26/11:** M1 reserva y confirma stock en Productos también para ventas `RETAIL`, incluidas las offline. La regla antigua que atribuía el descuento directo al POS y eximía a M1 deja de ser la regla vigente de creación. Si Productos no admite la reserva, `503 PRODUCTOS_NO_DISPONIBLE`, sin guardar pedido ni consumir la clave; se reintenta con la misma clave. Si el rechazo llega después, no se anula automáticamente la venta de tienda: se registra para revisión con G4/G6. | API 1.1, versión 1.12.0 |
| R10 | `LISTO_PARA_RECOJO` no es un estado persistido del pedido ni un subestado de G2. Se usa en la proyección de la bandeja pickup de Ventas; el retiro se resuelve sin Despacho. | API 1.15/1.16; acuerdo G2 actualizado |
| R11 | `pago.comprobanteReferencia` conserva opcionalmente la referencia del comprobante emitido por Retail como metadato informativo. No transfiere su emisión fiscal a G5. | API 1.1 |
| R12 | Retail consulta la bandeja pickup y confirma el retiro con los scopes de la tabla anterior. El historial registra `CLIENTE` / `RETIRO_EN_TIENDA_CONFIRMADO`. | API 1.15/1.16 |
| R13 | El cambio en mostrador crea una venta `RETAIL` nueva, también si es de igual valor, con método `CREDITO_CAMBIO`. M1 publica `pedido.entregado` con `datos.cambioTienda` y M2 solicita el reintegro de las prendas devueltas. El identificador de operación es fijo por pedido para evitar reintegros duplicados. | API 1.1, acuerdo 26/11 |
| R14 | La búsqueda por documento/código requiere `ventas:pedidos:buscar-documento`; el detalle requiere `ventas:pedidos:consultar`. El alcance es canal Retail o retiro en tienda. El detalle de un pedido Chatbot con delivery responde `404` para no revelar su existencia a Retail. | API 1.3 y 1.4c; pruebas 09/12 |
| R15 | La comunicación para las pruebas pasa por el gateway y conserva `X-Correlation-Id`. G4 corrigió su URL base y redesplegó el 09/12: antes apuntaba directamente a M1. | Coordinación y trazas 09/12 |

### Datos del cambio de prenda

Los campos siguientes van dentro de `pago` en `POST /api/v1/pedidos`:

- `metodoPago: CREDITO_CAMBIO`.
- `pedidoOrigenId`: código de un pedido existente y `ENTREGADO`.
- `itemsDevueltos`: lista de SKU y cantidad pertenecientes al pedido original, sin superar las unidades compradas.
- `montoCreditoCambio`: mayor que cero; se contrasta con lo pagado por las prendas devueltas.
- `montoCreditoCambio + montoEfectivo + montoTarjeta = total`.
- Si hay diferencia con tarjeta, incluir `referenciaOperacion`.

G4 informó el 08/12 que su POS limita el cambio a siete días desde la compra y necesita el comprobante correspondiente. No se afirma que esa validación esté implementada igual en M1. Se descartó usar el antiguo `PED-2026-00076` para demostrar el recorrido completo desde el POS: supera el plazo y G4 podría no tener una boleta local de esa venta enviada directamente por API. Se acordó preparar una venta nueva desde el POS.

**Limitación del entorno:** Michael confirmó que G5 usa Productos en modo simulado para esta preparación. Un log `[simulado]` no acredita reintegro ni consumo real en G6. No se adjunta un resultado de cambio porque todavía no se envió la solicitud.

## Pruebas y evidencias

### Pruebas históricas de noviembre

Resumen de las evidencias previas aportadas por el equipo y verificaciones de Johan; esta tabla no significa que se hayan repetido estos casos el 09/12.

| Caso | Referencia | Evidencia disponible |
|---|---|---|
| Efectivo | `PED-2026-00076`, S/129,90 | Registro Retail entregado e historial de entrega inmediata. |
| Tarjeta POS | `PED-2026-00077`, S/129,90 | Pago `TARJETA_POS` y referencia de voucher. |
| Mixto | `PED-2026-00078`, S/129,90 | S/50,00 efectivo + S/79,90 tarjeta. |
| Offline | `PED-2026-00079` | Hora original de entrega anterior al registro de la venta. |
| POS real e idempotencia | Pruebas anteriores reportadas por el equipo; pedidos `00081`/`00082` para POS | Registros y reporte histórico. Una fila en base, por sí sola, no demuestra la respuesta HTTP de un reintento. |
| Retiro en tienda | `PED-2026-90008`, canal Marketplace, S/129,90 | Estado `ENTREGADO`, modalidad de recojo y movimiento `RETIRO_EN_TIENDA_CONFIRMADO` en portal/base. No es una venta de canal Retail. |

### Prueba conjunta de consultas del 09/12/2026

Recorrido reportado por G4: POS → backend de Retail (token de `modulo-retail`) → gateway de G5 → M1. Los collages de G4 muestran el primer tramo; las trazas de `g5-api-gateway` compartidas por Michael confirman las llamadas a G5 con los mismos identificadores. No se incluyen tokens ni documentos completos.

| Caso | Endpoint G5 | Resultado contrastado | Hora UTC del gateway | Tiempo | X-Correlation-Id |
|---|---|---|---|---|---|
| Búsqueda por DNI ficticio terminado en 33 | `GET /api/v1/pedidos?buscar={DNI}` | `200`; `PED-2026-00101`, Retail, entregado, S/129,90 | `2026-12-09T05:48:19.757Z` | 179 ms | `2bfb646a-4e65-490c-8a56-7cb5bd4c2f7a` |
| Búsqueda por RUC ficticio terminado en 67 | `GET /api/v1/pedidos?buscar={RUC}` | `200`; `00105` (S/79,90) y `00102` (S/129,90), ambos Retail entregados | `2026-12-09T05:53:28.099Z` | 241 ms | `1c198b5f-0966-4986-8bdb-9671548a29a7` |
| Detalle autorizado | `GET /api/v1/pedidos/PED-2026-00101` | `200`; efectivo confirmado, 1 × `CAM-PERU-M-BLANC`, S/129,90, historial `PAGADO → ENTREGADO` | `2026-12-09T05:54:29.828Z` | 424 ms | `abbad1b8-5a60-4d5f-85a7-00f3741edb89` |
| Detalle fuera del alcance de Retail | `GET /api/v1/pedidos/PED-2026-00097` | `404`, no `400`; pedido Chatbot con delivery oculto para Retail | `2026-12-09T05:55:36.518Z` | 310 ms | `a7c4915c-4a42-4dd7-a4f3-64931155394e` |

En Lima las llamadas ocurrieron el **09/12 entre 00:48 y 00:55**. Supabase confirmó que `00102` y `00105` tienen el mismo RUC de prueba y son pedidos Retail con entrega en tienda: que la búsqueda devuelva dos es correcto.

Los tiempos son observaciones de cuatro peticiones individuales; no son una prueba de carga ni acreditan capacidad o percentiles de rendimiento. Las trazas compartidas identifican al consumidor por IP; no prueban que se esté aplicando una cuota por `client_id`.

### Material de respaldo y alcance de cada evidencia

- Cuatro collages de G4: POS, respuesta HTTP de su backend y correlación; recibidos en la coordinación de la prueba.
- Consulta de Supabase: dos pedidos Retail asociados al mismo RUC ficticio.
- Cuatro trazas del gateway: transcripción compartida por Michael con IP ocultas, HTTP, duración e identificadores coincidentes. **Confirmación textual recibida; captura original de Render solicitada y pendiente de adjuntar.**
- Las primeras llamadas reportadas a las 04:55–04:56 UTC no se encontraron en el gateway; G4 confirmó que su backend apuntaba directamente a M1. Para acreditar el paso por gateway se usa la repetición de las 05:48–05:55 UTC.
- No se han incorporado estas imágenes al repositorio con esta actualización. La carpeta local y Canva son soportes externos; no se inventan enlaces ni adjuntos. Tampoco se declara firmada un acta nueva.

## Pendientes

1. Adjuntar la captura de Render de las cuatro trazas ya confirmadas; no repetir las llamadas solo para obtenerla.
2. G4 debe recuperar el acceso a catálogo/precios/disponibilidad de G6 en su APIM nuevo. Bloqueo informado por Mihael el 08/12; no se ha verificado independientemente aquí el estado del despliegue de G6.
3. Crear una venta nueva de prueba desde el POS, dentro del plazo de cambio y con su comprobante; revisar SKU, precios y cantidades actuales antes del envío.
4. Ejecutar el cambio `CREDITO_CAMBIO`, verificar el pedido nuevo y el reintegro simulado en los logs de M2. Reintentar con la misma clave y contenido para comprobar que no duplica pedido ni reintegro.
5. Realizar la prueba conjunta con G6 para acreditar reserva, confirmación y reintegro reales de stock, incluidas ventas offline según el contrato ampliado. El estado `ENTREGADO` y un log simulado no bastan.
6. G4 informó que distinguirá `400` de `404` en su backend; falta confirmar ese ajuste. No impide dar por contrastado el `404` original de G5 en esta prueba.
7. Alinear los documentos relacionados que aún conserven la R9 antigua (ESP-01, F1, acuerdo G6 y resumen AGENTS), y contrastar el contrato de G4 sobre comprobantes y responsabilidades. Esta actualización modifica solo este acuerdo; no declara verificados esos otros documentos.

## Historial

- 2026-10-10: Consulta inicial a G4 con ocho preguntas.
- 2026-10-12: Se acuerdan pagos declarados por POS, entrega inmediata, tienda obligatoria, registro offline e idempotencia; emisión fiscal a cargo de G4. La R9 original atribuía el stock al POS.
- 2026-10-13: G2 aclara que `LISTO_PARA_RECOJO` no es un estado suyo.
- 2026-11-05: Se cierra pickup mediante bandeja y confirmación de entrega en Ventas (R12).
- 2026-11-20: Pruebas base de Retail y retiro en tienda; evidencias históricas del equipo.
- 2026-11-26: API v1.12.0 amplía el acuerdo: stock Retail gestionado por M1, cambio con `CREDITO_CAMBIO` y búsqueda por documento. Sustituye R9.
- 2026-11-27: G4 reporta búsquedas por código, DNI y RUC correctas; se prepara un cambio por API sin enviarlo.
- 2026-12-08: Se revisa `00076` sin cambios vinculados. G4 propone una venta nueva por plazo del POS y comprobante; informa bloqueo de catálogo G6. Michael confirma Productos simulado de nuestro lado.
- 2026-12-09: G4 cambia su URL base de M1 directo al gateway, redespliega y repite cuatro consultas. Michael comparte las cuatro trazas coincidentes (`200`, `200`, `200`, `404`). Se actualiza el acuerdo separando resultados probados, evidencia pendiente de adjuntar y validación real de inventario aún pendiente.
