# Resumen funcional final — G5 Ventas y Postventas

**Borrador del 2026-12-12 para que cada responsable revise su sección.** Resume qué hace cada funcionalidad tal como quedó implementada y desplegada, con su API, sus integraciones y sus pruebas. El detalle está en `specs/` y en los acuerdos de `integraciones/`.

## 1. Visión general

G5 es el módulo de **Ventas y Postventa** de la plataforma de e-commerce de productos deportivos. Recibe los pedidos de los tres canales de venta, Marketplace (G1), Chatbot (G3) y Retail (G4), gestiona su ciclo de vida y atiende todo lo que pasa después de la entrega.

| Componente | Qué hace | Despliegue |
|---|---|---|
| **M1, `servicio-ventas`** | F1 (pedidos) y F2 (anulaciones). Coordina stock y cupones con Productos (G6), despachos con G2 y cobros con la pasarela simulada | Render: `g5-servicio-ventas.onrender.com` |
| **M2, `servicio-postventa`** | F3 (devoluciones y cambios), F4 (reembolsos), F5 (CSAT) y F6 (reclamos, dashboard y reportes) | Render: `g5-ventas-postventas-backend.onrender.com` |
| **`api-gateway`** | Entrada única para los otros grupos; valida el JWT de Seguridad (G7) | Render: `g5-api-gateway.onrender.com` |
| **`simulador-pasarela`** | Simula los cobros y extornos | Render |
| **Portal del Gestor y del cliente** | React con Mantine UI | Vercel: `g5-ventas-postventas-frontend.vercel.app` |
| **Base de datos** | PostgreSQL con un esquema por servicio (`ventas` y `postventa`, sin JOINs cruzados) | Supabase |

**Cómo se comunican:** M1 publica los cambios del pedido (`pedido.pagado`, `pedido.anulado`, `pedido.entregado`) por un outbox (`ventas.outbox_evento`, cada 5 s, hasta 10 intentos). M2 los recibe en `POST /api/v2/eventos` y descarta duplicados. Seguridad (G7) emite los tokens: de usuario (roles `CLIENTE` y `ADMIN_VENTAS`) y de servicio por scopes.

**Estados del pedido:** `CREADO → PAGADO → EN_PREPARACION → DESPACHADO → ENTREGADO`, o `ANULADO`. Los pedidos de Retail nacen `PAGADO` y pasan a `ENTREGADO` en el mostrador.

### Responsables

| F | Funcionalidad | Servicio | Responsable |
|---|---|---|---|
| F1 | Gestión de pedidos | M1 | Michael |
| F2 | Anulación de pedidos | M1 | Luis Arroyo |
| F3 | Devoluciones y cambios | M2 | Joseph |
| F4 | Reembolsos y extornos | M2 | Luis Alejandro |
| F5 | Satisfacción (CSAT) | M2 | Johan |
| F6 | Libro de Reclamaciones, dashboard y reportes | M2 | Fabrizio |

### Estado de las integraciones (al 2026-12-12)

| Grupo | Qué se integra | Estado | Acuerdo |
|---|---|---|---|
| G1 Marketplace | Crea pedidos y anulaciones, cobra con el simulador compartido, recibe el webhook de estado de envío; devoluciones y reclamos del cliente | ✅ Probado en producción (11/12) | `ACUERDO_G1_MARKETPLACE.md` |
| G2 Despacho | M1 crea y cancela despachos; G2 avisa por webhook de eventos | ✅ Prueba conjunta de 5 casos (27/11) | `ACUERDO_G2_DESPACHO.md` |
| G3 Chatbot | Pedidos con pago propio, anulación por pago no completado, consultas, reclamos, devoluciones y CSAT | ✅ En uso en producción | `ACUERDO_G3_CHATBOT.md` |
| G4 Retail | Ventas de mostrador, búsqueda por documento, recojo en tienda y cambio de prenda (`CREDITO_CAMBIO`) | ✅ Alcance validado (10/12) | `ACUERDO_G4_RETAIL.md` |
| G6 Productos | Reserva, confirmación y liberación de stock, cupones y reintegros | ✅ En real desde el 10–11/12 | `ACUERDO_G6_PRODUCTOS.md` |
| G7 Seguridad | Login con OTP, JWT (JWKS) y tokens de servicio | ✅ Activo en M1, M2 y gateway | `ACUERDO_G7_SEGURIDAD.md` |

**Pruebas automatizadas del backend:** 418 en M1, 330 en M2, 12 en el gateway y 49 en el simulador. El frontend tiene 66 pruebas (vitest). El CI corre las pruebas, CodeQL, npm audit y gitleaks antes de desplegar.

---

## F1 — Gestión de pedidos (M1, Michael)

### Qué hace
1. **Crear el pedido** desde cualquier canal (`POST /api/v1/pedidos`) con `Idempotency-Key` obligatoria: un reintento con la misma clave devuelve el mismo pedido. Guarda una foto fija del cliente y de los precios, y valida el bloque `contacto`.
2. **Stock y cupón en Productos (G6):** al crear, M1 reserva el stock (la reserva vence a los 15 min) y, si hay cupón, pide su consumo. El pago se habilita solo cuando el cupón queda `COMPLETED`. Al pagarse se confirma el consumo del stock. Si Productos rechaza o la reserva vence, el pedido se anula solo (actor `SISTEMA_PRODUCTOS`).
3. **Pago:** Marketplace cobra con el simulador compartido, que M1 llama solo; el Chatbot hace su propia simulación y avisa por el webhook 1.2; Retail llega ya cobrado y el pedido nace `PAGADO`.
4. **Preparación y despacho:** el Gestor pasa el pedido a `EN_PREPARACION` (1.12) y marca "paquete sellado" (1.13), que crea el despacho en G2. G2 avisa los avances por su webhook (1.5), que lleva el pedido a `DESPACHADO` y `ENTREGADO` y actualiza la fecha estimada.
5. **Consultas:** detalle con historial y actores (1.3), bandeja del Gestor con filtros y tarjetas por estado (1.4), "Mis pedidos" del cliente (1.4b) y búsqueda por DNI, RUC o código para Retail (1.4c).
6. **Retail:** recojo en tienda (bandeja 1.15 y entrega en mostrador 1.16) y cambio de prenda con `CREDITO_CAMBIO`, que M1 valida contra el pedido de origen.
7. **Avisos a otros:** eventos a M2 por el outbox y webhook de estado de envío a Marketplace (1.10).
8. **KPIs** de ventas para el dashboard (1.14).

### API (`api-ventas.md` 1.14.0)
| Endpoint | Uso | Quién lo llama |
|---|---|---|
| `POST /api/v1/pedidos` | Crear pedido (1.1) | Canales, con token de servicio |
| `POST /api/v1/pedidos/{id}/pagos/notificacion` | Confirmar el pago (1.2) | Pasarela o Chatbot (`ventas:pagos:webhook`) |
| `GET /api/v1/pedidos/{id}`, `GET /api/v1/pedidos`, `GET /api/v1/pedidos/me` | Consultas (1.3, 1.4, 1.4b) | Gestor, cliente, canales |
| `POST /api/v1/integraciones/despachos/eventos` | Eventos de despacho (1.5) | G2 |
| `POST /api/v1/pedidos/{id}/preparacion` y `/despacho` | Preparación y paquete sellado (1.12, 1.13) | Gestor |
| `GET /api/v1/pedidos/kpis` | KPIs del dashboard (1.14) | Portal |
| `GET /api/v1/pedidos/pickup`, `POST /api/v1/pedidos/{id}/entrega-pickup` | Recojo en tienda (1.15, 1.16) | Retail |
| `POST /api/v1/pedidos/reemplazos` | Orden de reemplazo de un cambio (1.11) | M2 |

### Evidencia
- Primer pedido con stock real en G6: `PED-2026-00149` (NIK-PITCH-05, 30 → 29).
- Cupón real: `PED-2026-00159` (ENTRENA5, `COMPLETED` en 4.68 s).
- Despacho: prueba conjunta con G2 del 27/11, 5 casos.
- **Pruebas:** 256 del dominio de pedidos y 112 de las integraciones de M1.

---

## F2 — Anulación de pedidos (M1, Luis Arroyo)

### Qué hace
1. **Anulación directa** en `CREADO` o `PAGADO`, con motivo tipificado obligatorio. La pide el cliente desde su canal o el canal mismo, por ejemplo el Chatbot con `PAGO_NO_COMPLETADO`.
2. **Anulación con autorización** en `EN_PREPARACION`: queda `PENDIENTE_AUTORIZACION` (respuesta 202) hasta que el Gestor la aprueba o la rechaza desde su bandeja. Si la rechaza, el pedido conserva su estado.
3. **Bloqueo** en `DESPACHADO` y `ENTREGADO` (`409`): desde ahí corresponde una devolución (F3).
4. **Efectos:** libera el stock en Productos, cancela el despacho en G2 si existía y, si el pedido estaba pagado, origina **un solo** reembolso en M2 (F4).
5. Si G2 responde que el despacho ya salió (`409`, `EN_CAMINO`), la anulación queda `RECHAZADA` con motivo `PEDIDO_EN_CAMINO` y el pedido sigue `DESPACHADO`.

### API
| Endpoint | Uso | Quién lo llama |
|---|---|---|
| `POST /api/v1/pedidos/{id}/anulaciones` | Solicitar anulación (1.7) | Canales (`ventas:pedidos:anular`) o Gestor |
| `GET /api/v1/pedidos/anulaciones` | Bandeja de anulaciones (1.8) | Gestor |
| `PATCH /api/v1/pedidos/{id}/anulaciones/{anulacionId}` | Aprobar o rechazar (1.9) | Gestor |

### Evidencia
- Anulaciones automáticas del Chatbot por `PAGO_NO_COMPLETADO` (pedidos `00135` a `00144`, 09/12).
- La bandeja del portal muestra 36 solicitudes, con autorización y resultado separados.
- **Pruebas:** 33 del dominio de anulaciones.

---

## F3 — Devoluciones y cambios (M2, Joseph)

### Qué hace
1. **Registro del expediente** (`DEV-AAAA-NNNN`) sobre un pedido `ENTREGADO` dentro de los **7 días** desde la entrega. El tipo es devolución o cambio, con motivo tipificado y evidencia (fotos o archivos).
2. **Quién lo registra:** el cliente con su token (solo sobre sus pedidos) o un canal con el scope `postventa:devoluciones:escribir`.
3. **Evaluación del Gestor:** `SOLICITADA → EN_EVALUACION → APROBADA / RECHAZADA → COMPLETADA`. El rechazo exige un fundamento.
4. **Recepción física:** el Gestor confirma que recibió el producto (2.5b). Eso dispara el reintegro del stock en Productos, con `Idempotency-Key`.
5. **Derivación:** una devolución aprobada origina el reembolso en F4; un cambio pide a M1 una orden de reemplazo sin cobro (1.11), que se despacha como cualquier pedido.
6. **Cambio en tienda (Retail):** cuando M1 publica `pedido.entregado` con `datos.cambioTienda`, M2 pide solo el reintegro de las prendas devueltas, sin aprobación en el portal.

### API (`api-postventas.md` 1.6.0)
| Endpoint | Uso | Quién lo llama |
|---|---|---|
| `POST /api/v2/devoluciones/evidencias/upload` | Subir evidencia (2.1) | Cliente o canal |
| `POST /api/v2/devoluciones` | Registrar expediente (2.2) | Cliente o canal |
| `GET /api/v2/devoluciones/{id}`, `GET /api/v2/devoluciones`, `GET /api/v2/devoluciones/me` | Consultas (2.3, 2.4, 2.4b) | Gestor y cliente |
| `PATCH /api/v2/devoluciones/{id}/resolucion` | Aprobar o rechazar (2.5) | Gestor |
| `PATCH /api/v2/devoluciones/{id}/recepcion` | Confirmar recepción física (2.5b) | Gestor |

### Evidencia
- Devoluciones registradas desde el Chatbot (G3): `DEV-2026-0029` y `DEV-2026-0030`.
- Reintegro real del cambio en tienda `CAMB-2026-000003` (`PED-2026-00160` → `00161`): G6 confirmó ADI-ENT22-AZU-M +1 (21 → 22) el 11/12, operación `e4dc2b3f…` de `modulo-postventa`.
- **Pruebas:** 93 del dominio de devoluciones.

---

## F4 — Reembolsos y extornos (M2, Luis Alejandro)

### Qué hace
1. **Solo dos orígenes pueden devolver dinero:** una anulación de un pedido pagado (F2) o una devolución aprobada (F3). Cualquier otro origen se rechaza (`ORIGEN_NO_ELEGIBLE`).
2. **Idempotencia obligatoria:** `X-Idempotency-Key`, de hasta 100 caracteres. Un reintento con la misma clave devuelve el mismo resultado; la misma clave con datos distintos da `409`; un origen ya reembolsado no se paga dos veces (`ORIGEN_YA_REEMBOLSADO`).
3. **Control del monto:** total o parcial, positivo y con dos decimales como máximo. Nunca supera lo pagado ni lo ya comprometido (`SALDO_INSUFICIENTE`).
4. **Extorno en la pasarela simulada:** el resultado queda `EXITOSO`, `FALLIDO` o `PENDIENTE`, con cada intento registrado. El Gestor puede reintentar uno fallido sin crear otro reembolso.
5. **Bandeja del Gestor** con el origen diferenciado por color y el detalle de cada reembolso.

### API
| Endpoint | Uso | Quién lo llama |
|---|---|---|
| `POST /api/v2/reembolsos` | Procesar reembolso (2.6) | M1 (anulaciones) y M2 (devoluciones) |
| `GET /api/v2/reembolsos` | Bandeja (2.6b) | Gestor |
| `GET /api/v2/reembolsos/{id}` | Detalle e intentos (2.6c) | Gestor |

### Evidencia
- En producción, M1 envía los reembolsos de las anulaciones pagadas a M2 con su token de servicio ("Reintento de reembolsos: 2 enviados a M2", 05/11).
- **Pruebas:** 31 del dominio de reembolsos.

---

## F5 — Satisfacción del cliente, CSAT (M2, Johan)

### Qué hace
1. **Calificación de 1 a 5** con comentario opcional, sobre un pedido `ENTREGADO` del propio cliente. El cliente sale del JWT, no del cuerpo de la solicitud.
2. **Una sola calificación por pedido:** una segunda no se guarda.
3. **No toca el pedido:** una calificación baja no cambia su estado ni abre un reclamo.
4. **Resultados:** el Gestor consulta las calificaciones por periodo y canal, y el CSAT promedio alimenta el dashboard y los reportes de F6.

### API
| Endpoint | Uso | Quién lo llama |
|---|---|---|
| `POST /api/v2/csat` | Registrar calificación (2.7) | Canales, con el token del cliente |
| `GET /api/v2/csat` | Bandeja de calificaciones (2.7b) | Gestor |

### Evidencia
- 6 calificaciones registradas desde el Chatbot (G3) al 10/12.
- **Pruebas:** 27 del dominio de calificaciones.

### Límites conocidos
- La encuesta la muestra el canal después de la entrega. G5 no envía la encuesta por correo ni por llamada.

---

## F6 — Libro de Reclamaciones, dashboard y reportes (M2, Fabrizio)

### Qué hace
1. **Registro del reclamo o la queja.** Lo registra el cliente desde cualquier canal (Marketplace, Chatbot o Retail). El sistema le da un código `REC-AAAA-NNNN`, lo puede vincular a un pedido y calcula la fecha límite legal: 15 días hábiles, de lunes a viernes, sin contar el día del registro.
2. **Motivos tipificados.** Hay cinco: incumplimiento del plazo de entrega, producto defectuoso o incorrecto, cobro indebido, atención inadecuada e incumplimiento de garantía.
3. **Atención por el Gestor.** El reclamo pasa de `REGISTRADO` a `EN_PROCESO` y luego a `ATENDIDO`, o a `DERIVADO` si va a mediación externa. Para cerrarlo, la respuesta al cliente es obligatoria. Se guardan la fecha y hora en UTC y si se cumplió el plazo.
4. **Consulta del cliente.** Ve sus reclamos con su sesión (`/reclamos/me`) o consulta uno con el código de seguimiento.
5. **Formato del reclamo.** El Gestor abre la hoja del reclamo y la imprime o la guarda como PDF desde el navegador.
6. **Control del plazo.** Cada reclamo muestra si está en plazo, por vencer o vencido. La pantalla de atención prioritaria junta los reclamos y devoluciones más urgentes.
7. **Dashboard.** Ventas, ticket promedio, venta por canal y tendencia diaria (desde `GET /api/v1/pedidos/kpis` de M1), junto con devoluciones, reembolsos, CSAT y reclamos pendientes (desde `GET /api/v2/dashboard/metricas` de M2). Se filtra por periodo y canal, y compara con el periodo anterior.
8. **Agregados por eventos.** M2 actualiza sus contadores al recibir los eventos de M1 (`pedido.pagado`, `pedido.anulado` y `pedido.entregado`). El dashboard no recorre toda la base en cada consulta.
9. **Reportes.** El Gestor filtra por periodo y canal y descarga un CSV con los mismos indicadores que ve. La parte de calificaciones (F5) es de Johan.

### API (contrato `postventa.yaml` 1.6.0)
| Endpoint | Uso | Quién lo llama |
|---|---|---|
| `POST /api/v2/reclamos` | Registrar reclamo o queja | Canales, con el token del cliente |
| `GET /api/v2/reclamos/me` | Reclamos del cliente | Canales, con el token del cliente |
| `GET /api/v2/reclamos/{codigoSeguimiento}` | Consultar un reclamo | Cliente o Gestor |
| `GET /api/v2/reclamos` | Bandeja con filtros de estado, canal y plazo | Gestor |
| `PATCH /api/v2/reclamos/{reclamoId}/respuesta` | Responder y cerrar | Gestor |
| `GET /api/v2/dashboard/metricas` | Métricas de postventa del periodo | Gestor |

### Pruebas y calidad
- **Backend:** 50 pruebas de reclamos (servicio, controlador y cálculo de plazo) y 24 del dashboard y los agregados.
- **Frontend:** pruebas del formato del reclamo, de las métricas del dashboard y del CSV de reportes.
- **Accesibilidad:** Lighthouse dio 100 en las 5 pantallas de Postventa, en local y en producción. Antes daban entre 85 y 96. Detalle en `diseno/evidencia-ui-ux/EVIDENCIA_UI_UX.md`, sección A.8.

### Límites conocidos
- El cálculo de días hábiles no descuenta los feriados de Perú.
- El CSV se genera en el navegador con los datos ya cargados; no hay exportación desde el servidor.

## Anexo — Integración con Chatbot (G3)

**Estado: ✅ Integrado y en uso en producción.** Acuerdo en `integraciones/ACUERDO_G3_CHATBOT.md`. Contratos vigentes: `ventas.yaml` 1.11.0, `postventa.yaml` 1.6.0 y `api-ventas.md` 1.14.0.

### Qué usa el Chatbot de G5
| Flujo | Endpoint | Credencial |
|---|---|---|
| Crear pedido (idempotente) | `POST /api/v1/pedidos` | Token de servicio `modulo-chatbot` |
| Confirmar el pago simulado del chat | `POST /api/v1/pedidos/{pedidoId}/pagos/notificacion` | `modulo-chatbot`, scope `ventas:pagos:webhook` |
| Anular si no se completa el pago | `POST /api/v1/pedidos/{pedidoId}/anulaciones` (motivo `PAGO_NO_COMPLETADO`) | `modulo-chatbot`, scope `ventas:pedidos:anular` |
| Consultar pedidos del cliente | `GET /api/v1/pedidos/me` y `GET /api/v1/pedidos/{pedidoId}` | Token del cliente |
| Reclamos, devoluciones y CSAT | `POST /api/v2/reclamos`, `/devoluciones` y `/csat`; reclamos y devoluciones también con `/me` | Token del cliente |

El Chatbot hace su propia simulación de pago y avisa a M1 con su credencial; no usa el simulador compartido (ADR-0014 de G3).

### Evidencia
- **Prueba conjunta del 26/11 en producción:** compra idempotente (`PED-2026-00095`), pago, reclamo (`REC-2026-0015`), devolución (`DEV-2026-0030`) y consultas. Todo conforme.
- **Uso real del 09/12:** G3 creó `PED-2026-00135` a `00144`. Unos se pagaron y otros los anuló el Chatbot solo con `PAGO_NO_COMPLETADO`.
- **Totales al 10/12:** 49 pedidos del canal Chatbot en todos los estados, 12 reclamos y 6 calificaciones CSAT.
- **Chequeo de G3:** su `/health/dependencies` ve a G5 Ventas y Postventa `up` en modo real.
- **Capturas:** `integraciones/evidencia-g3/` (7 capturas).

### Qué se cerró en la auditoría final (09 y 10/12)
- Backend#85: `ventas.yaml` 1.11.0 aclara que `modulo-chatbot` puede leer un pedido solo para conciliar (Backend#94).
- Se pasaron al contrato los acuerdos de los issues #65 a #72 que solo estaban en los issues (G3-9 a G3-17).
- Se respondieron los issues #68 (datos de prueba) y #72 (canal, prueba y freeze).
- `PED-2026-00083`, que había quedado `CREADO` desde el 24/11, lo anuló el Gestor.
