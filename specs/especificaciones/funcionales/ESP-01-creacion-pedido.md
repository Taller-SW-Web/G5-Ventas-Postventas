# ESP-01 — Creación de pedido

## 1. Identificación

| Campo              | Detalle                          |
| ------------------ | --------------------------------- |
| **Código**          | ESP-01                            |
| **Nombre**          | Creación de pedido                |
| **Funcionalidad**   | F1 — Ciclo de vida del pedido     |
| **Módulo**          | M1 — Ventas                      |
| **Responsable**     | Michael                           |
| **Tipo**            | Especificación funcional          |

---

## 2. Propósito

Definir el comportamiento para registrar un pedido nuevo a partir de la solicitud de un canal (Marketplace, Chatbot o Retail).

La especificación establece la estructura completa que debe traer la solicitud —incluyendo canal de origen, cupón aplicado (si existe), datos de envío, contacto y pago— las validaciones que se deben ejecutar antes de persistir, y el estado inicial del pedido.

---

## 3. Alcance

Esta especificación comprende:

* Recepción de la solicitud de creación desde un canal (A/B/C).
* Validación de la estructura completa: identificación del canal, ítems, cupón (opcional), datos de envío, datos de contacto y datos de pago.
* Consulta de precio/disponibilidad de cada ítem contra Productos y Ofertas (F).
* Validación y aplicación del cupón, si fue enviado.
* Persistencia del pedido con estado inicial `CREADO` (Marketplace y Chatbot) o `PAGADO` → `ENTREGADO` (Retail, acuerdo G4).
* Idempotencia de la creación con la cabecera `Idempotency-Key` (acuerdo H-02).
* Registro del primer historial de estado.

La confirmación del pago y las transiciones posteriores corresponden a **ESP-03**. La generación y publicación de eventos corresponde a **ESP-04**.

---

## 4. Actores y responsabilidades

| Actor                          | Responsabilidad                                                                         |
| ------------------------------- | ----------------------------------------------------------------------------------------- |
| **Canal (Marketplace/Chatbot/Retail)** | Envía la solicitud de creación con todos los bloques requeridos (canal, ítems, cupón, envío, contacto, pago). |
| **Cliente**                      | Es el titular del pedido; sus datos de contacto y envío se registran junto con la solicitud. |
| **M1 — Ventas**                 | Valida la solicitud completa, consulta dependencias y persiste el pedido.                 |
| **Productos y Ofertas (F)**      | Confirma precio y disponibilidad de cada ítem.                                            |
| **Seguridad (G)**                | Valida el token/rol del canal que origina la solicitud.                                   |

> **Nota:** el canal nunca escribe directamente sobre las tablas de M1; toda creación pasa por este endpoint.

---

## 5. Precondiciones

Antes de crear un pedido se debe cumplir lo siguiente:

1. El canal debe estar autenticado (token/rol válido emitido por Seguridad — G).
2. La solicitud debe incluir el bloque `canal` con su tipo y origen identificado.
3. La solicitud debe incluir al menos un ítem válido (producto y cantidad).
4. La solicitud debe incluir el bloque `envio` con una dirección de entrega válida.
5. La solicitud debe incluir el bloque `contacto` con al menos un medio de contacto del cliente.
6. El precio y la disponibilidad de cada ítem deben validarse contra Productos (F).
7. Si se envía el bloque `cupon`, el código debe existir y estar vigente.
8. La solicitud debe incluir una cabecera `Idempotency-Key` (UUID v4, máximo 128 caracteres) — ver sección 9, regla 11 (acuerdo H-02 con Marketplace).

---

## 6. Disparador

El proceso se inicia cuando un canal envía la solicitud de creación tras el checkout del cliente.

```text
Canal (A/B/C)
   │
   ▼
Arma la solicitud: canal, items, cupon, envio, contacto, pago
   │
   ▼
M1 valida estructura y dependencias
   │
   ▼
Se registra el pedido en estado CREADO
```

---

## 7. Flujo funcional

### 7.1 Flujo principal

1. El canal arma la solicitud de creación con los bloques `canal`, `items`, `cupon` (opcional), `envio`, `contacto` y `pago`.
2. El sistema valida que el canal esté autenticado y su token sea válido, y que envíe la cabecera `Idempotency-Key`. Si esa clave ya creó un pedido con el mismo cuerpo, devuelve ese pedido (`200`) sin crear otro.
3. El sistema valida que el bloque `canal` identifique correctamente el origen (Marketplace, Chatbot o Retail).
4. El sistema valida que existan uno o más ítems, cada uno con producto y cantidad válidos.
5. El sistema consulta a Productos (F) el precio y disponibilidad de cada ítem, y solicita la reserva de stock con `POST /api/v1/inventario/reservas` (acuerdo con Productos, 2026-10-11 — ver `integraciones/ACUERDO_G6_PRODUCTOS.md`). La respuesta `202 Accepted` solo confirma que el comando fue admitido, no que la reserva ya se concretó; el resultado definitivo llega después de forma asíncrona. **También para `RETAIL`** (acuerdo G4/G6 del 2026-11-26, sustituye R9): M1 solicita la reserva y confirma el consumo al recibir el resultado favorable. La admisión de la petición no demuestra reserva completada. Si el rechazo llega después, la venta de tienda no se anula automáticamente; se registra para revisión, según API 1.1.
6. Si se incluyó el bloque `cupon`, el sistema valida su vigencia y calcula el descuento aplicable.
7. El sistema valida que el bloque `envio` incluya una dirección de entrega existente — excepto para `RETAIL`, donde `envio` es opcional y en su lugar se valida `tiendaId` (ver regla 13).
8. El sistema valida que el bloque `contacto` incluya al menos un medio de contacto.
9. El sistema registra el bloque `pago` como referencia del medio de pago declarado (sin procesar el cobro — ver ESP-03).
10. El sistema calcula subtotal, descuento (si hubo cupón) y total.
11. El sistema persiste el pedido con estado inicial `CREADO` y guarda la `Idempotency-Key`.
12. El sistema registra el primer historial de estado (`null → CREADO`, actor `CANAL_CHATBOT` para Chatbot o `CLIENTE` para Marketplace).
12.1. Marketplace: después de registrar el pedido, M1 pide el cobro al simulador de pasarela. El resultado llega por 1.2 (ver ESP-03).
13. El sistema devuelve al canal la confirmación con el identificador del pedido.
14. Si el canal no construye su propia simulación de pago (ej. Marketplace), inmediatamente después M1 invoca al simulador de pasarela compartido para iniciar el cobro simulado — el canal no interviene en este paso ni recibe su respuesta directamente. Si el canal sí construye su propia simulación (ej. Chatbot), este paso no aplica: es el propio canal quien notificará el resultado directamente (ver regla 12). Si el canal es Retail, este paso tampoco aplica: el pedido ya nació `PAGADO` y transicionó a `ENTREGADO` en los pasos 11-12b, no hay nada que notificar después (ver regla 13). En los casos de Marketplace y Chatbot, el resultado llega de forma asíncrona vía la notificación de pago (ver ESP-03, actor `PASARELA_PAGOS`).

### 7.1.1 Variante Retail (acuerdo G4)

1. Retail envía la venta ya cobrada en el POS, con `envio.tiendaId` en lugar de dirección y los datos del cobro (`metodoPago` `EFECTIVO`, `TARJETA_POS`, `MIXTO` o `CREDITO_CAMBIO`, `referenciaOperacion`, montos de `MIXTO`).
2. M1 solicita reserva de stock en Productos y confirma el consumo al llegar su resultado favorable; Retail no descuenta las mismas unidades por su cuenta (acuerdo del 26/11, sustituye R9). Si Productos no admite la reserva se aplica el error y reintento de API 1.1. El ID real de la operación no acredita que G6 ya la haya confirmado.
3. El pedido se persiste en `PAGADO` (pago `CONFIRMADO`) y, en la misma operación, pasa a `ENTREGADO` (actor `CLIENTE`, motivo `ENTREGA_INMEDIATA_EN_TIENDA`).
4. Si la venta se registró sin conexión, `fechaVenta` (UTC, máximo 72 horas antes) se usa como fecha del pedido y del historial `PAGADO → ENTREGADO`. El historial `null → PAGADO` siempre registra la hora real de la llamada (RNF-03).

**Cambio de mostrador (acuerdo 26/11):** además de los medios de pago de una venta normal, `pago.metodoPago` admite `CREDITO_CAMBIO`, con `montoCreditoCambio`, `pedidoOrigenId` e `itemsDevueltos`; el crédito más efectivo y tarjeta suma el total. El origen existe, está entregado y contiene los SKU/cantidades devueltos. Los campos, reglas y códigos exactos están en [API de Ventas, 1.1](../../api/api-ventas.md). M2 procesa el evento de entrega con `datos.cambioTienda` para reintegrar lo devuelto; no es el reemplazo de F3 que se despacha por G2.

La tabla de campos y reglas de Retail previa al 26/11 se lee con esta ampliación; no limita los medios de pago a los tres iniciales. La cobertura probada del cierre del 10/12 está en el [acuerdo G4](../../../integraciones/ACUERDO_G4_RETAIL.md): no se declara inventario real confirmado en G6.

### 7.2 Flujos alternativos

<details>
<summary><strong>A. Falta un bloque obligatorio (canal, items, envio o contacto)</strong></summary>

1. El sistema valida la estructura completa de la solicitud.
2. Detecta que falta el bloque `canal`, `items`, `envio` o `contacto`.
3. Rechaza la solicitud indicando qué bloque falta.
4. El pedido no se persiste.

</details>

<details>
<summary><strong>B. Ítem sin disponibilidad</strong></summary>

1. El sistema consulta disponibilidad a Productos (F) para cada ítem.
2. Detecta que al menos uno no tiene stock disponible.
3. Rechaza la solicitud completa — no se persiste el pedido ni siquiera con los ítems que sí tenían stock.
4. Informa al canal cuál ítem no está disponible.

</details>

<details>
<summary><strong>C. Cupón inválido o vencido</strong></summary>

1. El sistema recibe el bloque `cupon` con un código.
2. Valida su existencia y vigencia.
3. Si el cupón no existe o está vencido, rechaza la solicitud e informa el motivo.
4. El pedido no se persiste con un descuento inválido.

</details>

<details>
<summary><strong>D. Error durante el registro</strong></summary>

1. El sistema valida todos los bloques recibidos.
2. Si ocurre un error durante la persistencia o comunicación con una dependencia, no debe generarse un pedido incompleto.
3. El sistema informa que no fue posible registrar el pedido.
4. El canal puede reintentar la solicitud.

</details>

---

## 8. Datos

### 8.1 Datos de entrada

| Bloque       | Campo             | Tipo                  | Obligatorio | Descripción                                                    |
| ------------ | ------------------ | ---------------------- | :---------: | ---------------------------------------------------------------- |
| `canal`      | `tipo`              | Enumeración             |      Sí     | `MARKETPLACE` \| `CHATBOT` \| `RETAIL`.                           |
| `canal`      | `origenId`          | Texto                   |      Sí     | Identificador del canal/sesión que origina la solicitud.         |
| `items[]`    | `productoId`        | UUID / identificador    |      Sí     | Producto solicitado.                                              |
| `items[]`    | `cantidad`          | Entero                  |      Sí     | Cantidad solicitada (> 0).                                        |
| `cupon`      | `codigo`            | Texto                   |      No     | Código de cupón aplicado, si existe.                              |
| `envio`      | `direccionId`       | UUID / identificador    | Sí, salvo `RETAIL` | Dirección de entrega registrada del cliente. Para `RETAIL` el bloque `envio` es opcional (regla 13). |
| `envio`      | `tipoEntrega`       | Enumeración             |      No     | `DOMICILIO` \| `RECOJO_TIENDA` (por defecto `DOMICILIO`).         |
| `envio`      | `tiendaId`          | Texto                   | Sí, solo `RETAIL` | Código de la tienda donde ocurrió la venta (ej. `TIENDA-MIRAFLORES`). Reemplaza a `direccionId` para este canal — el cliente se lleva el producto en el momento, nunca hay envío a domicilio (confirmado 2026-10-12 con G4). |
| `contacto`   | `telefono`          | Texto                   | Condicional | Al menos uno entre `telefono` y `email` es obligatorio.          |
| `contacto`   | `email`             | Texto                   | Condicional | Al menos uno entre `telefono` y `email` es obligatorio.          |
| `pago`       | `metodo`            | Enumeración             |      Sí     | Medio de pago declarado por el cliente (referencia, no procesamiento). Para `RETAIL`: `EFECTIVO` \| `TARJETA_POS` \| `MIXTO` \| `CREDITO_CAMBIO` (ampliación 26/11). |
| `pago`       | `referencia`        | Texto                   |      No     | Referencia externa del medio de pago, si aplica.                 |
| `pago`       | `referenciaOperacion` | Texto                 | Sí, si `RETAIL` con `TARJETA_POS` o `MIXTO`, o `CREDITO_CAMBIO` con `montoTarjeta` > 0 | Número de voucher del POS. No se guarda código de autorización ni últimos 4 dígitos — el arqueo queda del lado de Retail. |
| `pago`       | `montoEfectivo` / `montoTarjeta` | Decimal     | Sí, solo si `metodo: MIXTO` | Desglose del pago combinado en una venta `RETAIL`.               |
| `pago`       | `fechaVenta`        | Fecha/hora (UTC, ISO-8601) | No (solo `RETAIL`, venta sin conexión) | Fecha real de la venta, hasta 72 h atrás (regla 13), ej. `2026-10-11T14:20:00Z`. No reemplaza el `fechaHora` de trazabilidad (RNF-03), que siempre registra el momento real de la llamada. |

### 8.2 Datos de salida

Cuando el pedido se registra correctamente, el sistema devuelve información que permite identificarlo y consultarlo.

| Campo             | Descripción                                            |
| ------------------ | --------------------------------------------------------- |
| `pedidoId`          | Identificador único del pedido.                            |
| `codigo`            | Código legible del pedido.                                 |
| `estado`            | Estado actual. Inicialmente `CREADO`, salvo `RETAIL` (regla 13), que inicia y queda directo en `ENTREGADO` (pasando por `PAGADO` en la misma operación). |
| `subtotal`          | Suma de los ítems antes de descuento.                       |
| `descuento`         | Monto de descuento aplicado por el cupón, si corresponde.  |
| `total`             | Monto final del pedido.                                     |
| `fechaCreacion`     | Fecha y hora de creación.                                    |

Ejemplo de respuesta:

```json
{
  "pedidoId": "PED-000789",
  "codigo": "PED-000789",
  "estado": "CREADO",
  "subtotal": 150.00,
  "descuento": 15.00,
  "total": 135.00,
  "fechaCreacion": "2026-09-22T15:30:00Z"
}
```

### 8.3 Datos persistidos

El pedido debe conservar como mínimo:

* Identificador del pedido y código.
* Bloque `canal` (tipo y origen).
* Ítems con precio unitario al momento de la venta (snapshot).
* Bloque `cupon` aplicado, si existe, con el descuento calculado.
* Bloque `envio` (dirección y tipo de entrega).
* Bloque `contacto` (teléfono y/o email).
* Bloque `pago` (método y referencia declarados; además `fechaVenta` si el canal es `RETAIL`).
* Estado actual y fecha de creación.

---

## 9. Reglas de negocio

1. Todo pedido debe originarse desde un canal identificado (`MARKETPLACE`, `CHATBOT` o `RETAIL`).
2. Un pedido no puede crearse sin al menos un ítem válido.
3. El precio de cada ítem se fija (snapshot) al momento de la creación y no cambia si el catálogo se actualiza después.
4. Un pedido no puede crearse si algún ítem no tiene disponibilidad confirmada — no se permite creación parcial.
5. El bloque `envio` es obligatorio, con dirección de entrega válida, salvo en Retail, donde solo se exige `envio.tiendaId`.
6. El bloque `contacto` es obligatorio, con al menos un medio de contacto (teléfono o email).
7. El bloque `pago` se registra como referencia declarada por el cliente; el procesamiento del cobro no ocurre en esta especificación (ver ESP-03).
8. Si se envía un cupón, debe validarse su vigencia antes de aplicar el descuento; un cupón inválido rechaza toda la solicitud.
9. Todo pedido de Marketplace o Chatbot inicia en estado `CREADO`. La única excepción es Retail, que inicia en `PAGADO` y pasa a `ENTREGADO` en la misma operación (acuerdo G4).
10. El primer registro de historial se genera en la misma operación que la creación, nunca por separado.
11. La cabecera `Idempotency-Key` (UUID v4) es obligatoria. La misma clave con el mismo cuerpo devuelve el pedido ya creado; con otro cuerpo responde `409` (`IDEMPOTENCY_KEY_REUSED`). Una solicitud rechazada por validación no consume la clave.
12. **Rechazo asíncrono de Productos** (aprobado en equipo, 2026-10-12): la reserva de stock y el consumo de cupón se confirman después del `202 Accepted` inicial, por RabbitMQ (ver tema 1 y 2 de la guía de implementación del backend). Si Productos rechaza la reserva de stock, el pedido se anula automáticamente (`CREADO → ANULADO` o `PAGADO → ANULADO` si el canal ya cobró — ver ESP-03 regla 10, ESP-05 catálogo de motivos). Si Productos rechaza el cupón, el pedido se anula igual **solo si sigue en `CREADO`**; si ya está `PAGADO`, no se anula — se registra como inconsistencia visible para que el Gestor la revise, el pedido conserva su estado (mismo patrón que ESP-06, "Registro de inconsistencias").

---

## 10. Validaciones y errores

| Validación             | Condición                                         | Respuesta esperada |
| ------------------------ | ---------------------------------------------------- | --------------------- |
| Autenticación             | Canal no autenticado                                  | `401 Unauthorized`    |
| Bloque `canal` inválido   | Tipo de canal no reconocido o `origenId` ausente     | `400 Bad Request`     |
| Ítems vacíos              | `items` vacío o ausente                                | `400 Bad Request`     |
| Ítem sin disponibilidad   | Algún ítem sin stock según Productos (F)              | `409 Conflict`        |
| Bloque `envio` inválido   | `direccionId` ausente o inexistente                    | `400 Bad Request`     |
| Bloque `contacto` inválido| `telefono` y `email` ambos ausentes                    | `400 Bad Request`     |
| Cupón inválido            | Código de cupón inexistente o vencido                 | `409 Conflict`        |
| Sin `Idempotency-Key`     | Cabecera ausente o no es UUID v4                       | `400 Bad Request` (`CABECERA_FALTANTE`) |
| Clave repetida            | Misma `Idempotency-Key` con otro cuerpo                | `409 Conflict` (`IDEMPOTENCY_KEY_REUSED`) |
| Montos inconsistentes     | `subtotal` o `total` no cuadran con los ítems          | `400 Bad Request` (`MONTOS_INCONSISTENTES`) |
| Retail fuera de plazo     | `fechaVenta` futura o con más de 72 horas              | `400 Bad Request` (`FECHA_VENTA_FUERA_DE_RANGO`) |
| Error de dependencia      | Fallo al consultar Productos (F) o Seguridad (G)      | Error controlado según contrato API |

Los mensajes de error deben ser claros para el canal y no deben exponer información interna del sistema.

Ejemplo:

```json
{
  "error": "ITEM_SIN_DISPONIBILIDAD",
  "message": "No es posible crear el pedido porque uno o más productos no tienen stock disponible."
}
```

---

## 11. Estado y trazabilidad

### 11.1 Estado inicial

Todo pedido de Marketplace o Chatbot creado correctamente inicia en:

```text
CREADO
```

Un pedido Retail queda en `ENTREGADO` al terminar la creación (`null → PAGADO → ENTREGADO`).

El flujo posterior de transiciones se desarrolla en **ESP-03**.

### 11.2 Trazabilidad

El registro debe permitir identificar:

* Qué canal originó la solicitud.
* Qué ítems, cupón, envío, contacto y pago se declararon.
* Cuándo se creó el pedido.
* Qué precio tenía cada ítem al momento de la venta.

---

## 12. Integraciones y API

### Consulta de precio/disponibilidad

```text
M1 — Ventas
      │
      │ consulta precio/disponibilidad por item
      ▼
Productos y Ofertas (F)
      │
      │ precio + disponibilidad
      ▼
M1
```

### Creación del pedido

```http
POST /api/pedidos
```

Con un cuerpo similar a:

```json
{
  "canal": { "tipo": "MARKETPLACE", "origenId": "web-mkt-01" },
  "items": [
    { "productoId": "PROD-001", "cantidad": 2 }
  ],
  "cupon": { "codigo": "BIENVENIDA10" },
  "envio": { "direccionId": "DIR-100", "tipoEntrega": "DOMICILIO" },
  "contacto": { "telefono": "+51999999999", "email": "cliente@correo.com" },
  "pago": { "metodo": "TARJETA", "referencia": "tok_abc123" }
}
```

> Las rutas, nombres de campos y estructuras definitivas deben mantenerse alineadas con `specs/api-contract.md`.

---

## 13. Criterios de aceptación

### CA-01 — Creación exitosa con todos los bloques

**DADO** que el Canal Marketplace envía un pedido con `canal`, `items`, `envio` y `contacto` válidos, sin cupón.

**CUANDO** se confirma la solicitud.

**ENTONCES** el sistema consulta precio/disponibilidad a Productos (F), persiste el pedido con estado `CREADO` y registra el primer historial.

---

### CA-02 — Rechazo por bloque obligatorio faltante

**DADO** un pedido sin el bloque `envio` o sin el bloque `contacto`.

**CUANDO** se envía la solicitud de creación.

**ENTONCES** el sistema responde `400 Bad Request` y no persiste el pedido.

---

### CA-03 — Rechazo por producto sin disponibilidad

**DADO** un pedido que incluye un ítem sin stock disponible según Productos (F).

**CUANDO** se confirma la solicitud.

**ENTONCES** el sistema responde `409 Conflict` y no persiste el pedido.

---

### CA-04 — Creación exitosa con cupón válido

**DADO** un pedido que incluye el bloque `cupon` con un código vigente.

**CUANDO** se confirma la solicitud.

**ENTONCES** el sistema aplica el descuento correspondiente y persiste el pedido con el `total` ya descontado.

---

### CA-05 — Rechazo por cupón inválido

**DADO** un pedido que incluye el bloque `cupon` con un código inexistente o vencido.

**CUANDO** se confirma la solicitud.

**ENTONCES** el sistema rechaza toda la solicitud con `409 Conflict`, sin crear el pedido.

---

### CA-06 — Reintento con la misma Idempotency-Key

**DADO** que un canal ya creó un pedido con una `Idempotency-Key`.

**CUANDO** reenvía la misma solicitud con la misma clave.

**ENTONCES** el sistema responde `200` con el mismo pedido y no crea otro. Si el cuerpo es distinto, responde `409` (`IDEMPOTENCY_KEY_REUSED`).

---

### CA-07 — Venta Retail

**DADO** una venta cobrada en el POS de una tienda.

**CUANDO** Retail la registra con `envio.tiendaId` y los datos del cobro.

**ENTONCES** el sistema crea el pedido sin reservar stock, lo deja en `ENTREGADO` con historial `null → PAGADO → ENTREGADO` y responde `201` con `estado: ENTREGADO`.

---

## 14. Trazabilidad

| Elemento                       | Referencia                                                    |
| --------------------------------- | ----------------------------------------------------------------- |
| **Funcionalidad**                 | F1 — Ciclo de vida del pedido                                       |
| **Especificación**                | ESP-01 — Creación de pedido                                        |
| **RNF relacionados**              | RNF-01 — Performance; RNF-02 — Seguridad                            |
| **Wireframe**                     | [`F1-ciclo-pedido.md`](../../diseno/wireframes/F1-ciclo-pedido.md) |
| **Contrato API**                  | [`api-contract.md`](../api-contract.md)                            |
| **Especificación relacionada**    | ESP-03 — Transiciones de estado e historial                        |

### Relación con F1

```text
F1 — Ciclo de vida del pedido
│
├── ESP-01 — Creación de pedido
├── ESP-02 — Consulta y listado de pedidos
├── ESP-03 — Transiciones de estado e historial
└── ESP-04 — Publicación de eventos
```
