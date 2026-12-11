# Arquitectura Final — Módulo D: Ventas y Postventa (Grupo 5)

**Versión:** 2.0 (Hito 6 — cierre de integraciones y despliegue en producción)  
**Fecha:** 2026-12-11  
**Alcance:** Estado real implementado y desplegado de los repositorios `G5-Ventas-Postventas` (specs), `G5-Ventas-Postventas-Backend` (`f50f42e`) y `G5-Ventas-Postventas-Frontend` (`305c809`).

---

## 1. Resumen

El Módulo D (Ventas y Postventa) centraliza el ciclo de vida completo de los pedidos omnicanal y los procesos posteriores a la entrega de la plataforma de e-commerce deportivo:

- **Microservicio M1 (`servicio-ventas`, esquema `ventas`):** gestión y máquina de estados del pedido (F1), pagos y webhooks de cobro, órdenes de reemplazo por cambio, bandeja y confirmación de recojo en tienda (*pickup*), y anulaciones con o sin autorización del Gestor (F2).
- **Microservicio M2 (`servicio-postventa`, esquema `postventa`):** devoluciones y cambios con recepción física y evidencias (F3), reembolsos idempotentes (F4), encuestas de satisfacción CSAT (F5), Libro de Reclamaciones y dashboard operativo (F6).
- **Soporte de plataforma:** `api-gateway` (enrutamiento del navegador, CORS, trazabilidad `X-Correlation-Id` y validación JWT RS256), `simulador-pasarela` (cobro simulado para Marketplace y reembolsos F4) y `frontend` SPA en React + TypeScript + Mantine UI (Portal del Gestor y Vista Cliente).

La arquitectura sigue el patrón **Database-per-Service** sobre PostgreSQL (Supabase) con dos esquemas estrictamente aislados (`ventas` y `postventa`, sin claves foráneas ni `JOIN` cruzados). La comunicación de eventos entre M1 y M2 usa el patrón **Transactional Outbox** (`ventas.outbox_evento` → HTTP `POST /api/v2/eventos` → `postventa.evento_recibido`, con `EVENTOS_ASINCRONOS=false` en producción; el transporte por RabbitMQ/CloudAMQP quedó implementado y probado en Hito 5, pero no activado para este cierre) y llamadas HTTP autenticadas S2S cuando la operación exige respuesta inmediata (solicitud de reembolso y orden de reemplazo).

---

## 2. Índice de vistas y documentos

Todos los diagramas son SVG ortogonales generados de forma reproducible desde [`fuentes/generar_diagramas.py`](fuentes/generar_diagramas.py) para evitar cruces desordenados y mantener consistencia visual entre niveles.

| Vista | Documento | Diagrama | Qué responde |
|---|---|---|---|
| C4 Nivel 1 — Contexto | [`c4-nivel-1-contexto.md`](c4-nivel-1-contexto.md) | [`diagramas/c4-01-contexto.svg`](diagramas/c4-01-contexto.svg) | Quién usa el módulo y con qué sistemas externos interactúa. |
| C4 Nivel 2 — Contenedores | [`c4-nivel-2-contenedores.md`](c4-nivel-2-contenedores.md) | [`diagramas/c4-02-contenedores.svg`](diagramas/c4-02-contenedores.svg) | Servicios desplegados, protocolos, almacenes de datos y frontera de seguridad. |
| C4 Nivel 3 — Componentes (M1 y M2) | [`c4-nivel-3-componentes.md`](c4-nivel-3-componentes.md) | [`diagramas/c4-03a-componentes-m1.svg`](diagramas/c4-03a-componentes-m1.svg)<br>[`diagramas/c4-03b-componentes-m2.svg`](diagramas/c4-03b-componentes-m2.svg) | Paquetes, controladores, servicios, repositorios, schedulers y clientes externos reales. |
| Despliegue e Infraestructura (H6) | [`c4-despliegue-h6.md`](c4-despliegue-h6.md) | [`diagramas/c4-04-despliegue-h6.svg`](diagramas/c4-04-despliegue-h6.svg) | Topología real en Vercel, Render, Supabase, CloudAMQP, Azure APIM y Grafana Cloud. |
| Mapa de Comunicación entre Módulos | [`comunicacion-modulos.md`](comunicacion-modulos.md) | [`diagramas/c4-05-comunicacion-modulos.svg`](diagramas/c4-05-comunicacion-modulos.svg) | Matriz exacta de endpoints, direcciones, tokens, scopes y estado real con G1, G2, G3, G4, G6 y G7. |
| Decisiones Arquitectónicas (ADRs) | [`adr/README.md`](adr/README.md) | — | Registro de 7 decisiones cerradas y vigentes (`ADR-001` a `ADR-007`). |

---

## 3. Reglas y fronteras de arquitectura vigentes

1. **Aislamiento de datos (RNF-07):** `servicio-ventas` accede únicamente al esquema `ventas` y `servicio-postventa` únicamente al esquema `postventa`. Los snapshots de datos de pedido que M2 necesita se replican por eventos (`pedido.pagado`, `pedido.entregado`, `pedido.anulado`) o se consultan vía HTTP (`GET /api/v1/pedidos/{id}`).
2. **F2 pertenece a M1:** las anulaciones (`ventas.anulacion`) y su autorización administrativa se resuelven en `servicio-ventas`, porque modifican la máquina de estados del pedido y coordinan la cancelación del despacho (G2) y la liberación de stock (G6).
3. **Los cambios (F3) no acoplan M2 con Despacho:** cuando el Gestor aprueba un `CAMBIO` en M2, `servicio-postventa` invoca `POST /api/v1/pedidos/reemplazos` en M1. M1 crea un pedido de `tipo = REEMPLAZO` sin cobro, reserva stock en G6 y gestiona el despacho con G2 por el flujo estándar. M2 nunca invoca a G2.
4. **Doble vía de acceso (API Gateway vs. S2S directo):** el frontend, **G1 (Marketplace)** y **G4 (Retail)** consumen siempre a través de `g5-api-gateway.onrender.com` (donde además se ejecutaron las pruebas OWASP). En cambio, **G3 (Chatbot)**, **G2 (Despacho)** y **G6 (Productos — `promotions-svc`, evidencia de cupón `1.17`)** llaman directamente a las URLs de M1 y M2; M1 y M2 ejecutan validación JWT completa (firma RS256 contra JWKS de G7, `iss`, `exp`, `aud` contenida, `roles` y `scope`).
5. **Trazabilidad e idempotencia (RNF-03, RNF-08):** toda transición guarda `actor`, `motivo` y timestamp UTC ISO-8601 en `ventas.historial_estado`. Los reembolsos exigen `X-Idempotency-Key` y las creaciones/webhooks soportan `Idempotency-Key` o deduplicación por `idEvento` en `evento_recibido`.
6. **Observabilidad Hito 6:** los cuatro servicios de backend exponen `/actuator/prometheus` protegido con HTTP Basic Auth (`MetricasBasicAuthFilter`) para recolección por Grafana Cloud, y propagan `X-Correlation-Id` en peticiones y webhooks salientes.

---

## 4. Estado real de despliegue e integraciones (2026-12-11)

| Componente / Integración | Implementación en G5 | Estado en producción | Detalle operativo |
|---|---|---|---|
| **Frontend SPA (Vercel)** | 100 % | Operativo | React + Mantine UI, login/2FA/refresh con G7, interceptor automático de `401`, cabeceras OWASP en `vercel.json`, Accesibilidad Lighthouse 100. |
| **API Gateway (Render)** | 100 % | Operativo | `SEGURIDAD_HABILITADA=true` desde 2026-12-09 (valida firma/emisor/vigencia contra JWKS de G7); rutea `/api/v1/**` y `/api/v2/**`. |
| **M1 Ventas + M2 Postventa + Pasarela (Render)** | 100 % | Operativo | `SEGURIDAD_HABILITADA=true` en M1 y M2; PostgreSQL Supabase (`ventas` / `postventa`); Supabase Storage privado (`evidencias`); eventos M1 → M2 por HTTP (`POST /api/v2/eventos`; `EVENTOS_ASINCRONOS` no configurada en Render, por defecto `false`; RabbitMQ/CloudAMQP implementado en H5 y desactivado en prod). |
| **G7 — Seguridad** | 100 % | Integrado y verificado | JWKS RS256 en Gateway, M1 y M2; tokens M2M (`modulo-ventas`, `modulo-postventa`) obtenidos vía **Azure APIM de G7** (`Ocp-Apim-Subscription-Key`). |
| **G2 — Despacho y Logística** | 100 % | Integrado y verificado | Pruebas en producción cerradas (27/11, 5 escenarios): creación de despacho, captura de `fechaProgramada`, 7 eventos por webhook `1.5` y cancelación con manejo de `409 Conflict`. |
| **G3 — Chatbot** | 100 % | Integrado y verificado | Pruebas en producción cerradas (26–27/11): `1.1`, `1.2` (simulador propio), `1.3` (reconciliación `409`), `1.4b`, `1.7` y postventa F3–F6 con token de cliente. |
| **G4 — Retail (POS)** | 100 % | Integrado y verificado | Venta presencial `1.1` (`comprobanteReferencia`, `CREDITO_CAMBIO`), consulta `1.3`, búsqueda por DNI/RUC `1.4c`, bandeja pickup `1.15` y entrega pickup `1.16`. |
| **G1 — Marketplace** | 100 % | Integrado y verificado | `1.1`, `1.3` (totales + `fechaEstimadaEntrega`), `1.4b` (`desde`/`hasta`, `incluirItems`), `2.7` CSAT y webhook saliente H-05 (`ShipmentStatusUpdated` v1.0.0). |
| **G6 — Productos y Ofertas** | 100 % | Integrado y verificado | Cliente HTTP H5 (`ProductosClient`, `CuponesClient`, polling `SeguimientoProductos`) contra el APIM de G6 (`apim-g6-productos-chile.azure-api.net`), reintegro/disponibilidad en M2 y evidencia de cupón `1.17` verificados con `INTEGRACION_SIMULADA=false`. |
| **Observabilidad (Grafana Cloud)** | 100 % | Operativo | `/actuator/prometheus` activo en los 4 servicios con autenticación Basic Auth. |

---

## 5. Verificación rápida en producción

Los siguientes comandos permiten verificar el estado real de los servicios desplegados sin requerir credenciales privadas:

```bash
# 1. Salud de los 4 servicios en Render (esperado: {"status":"UP"})
curl -s https://g5-api-gateway.onrender.com/actuator/health
curl -s https://g5-servicio-ventas.onrender.com/actuator/health
curl -s https://g5-ventas-postventas-backend.onrender.com/actuator/health
curl -s https://g5-simulador-pasarela.onrender.com/actuator/health

# 2. Barrera de seguridad activa en Gateway, M1 y M2 (esperado: HTTP 401 sin token)
curl -s -o /dev/null -w "Gateway: %{http_code}\n" https://g5-api-gateway.onrender.com/api/v1/pedidos
curl -s -o /dev/null -w "M1 Ventas: %{http_code}\n" https://g5-servicio-ventas.onrender.com/api/v1/pedidos
curl -s -o /dev/null -w "M2 Postventa: %{http_code}\n" https://g5-ventas-postventas-backend.onrender.com/api/v2/devoluciones

# 3. Métricas Prometheus protegidas con Basic Auth (esperado: HTTP 401 sin credenciales)
curl -s -o /dev/null -w "M1 Prometheus: %{http_code}\n" https://g5-servicio-ventas.onrender.com/actuator/prometheus
```

---

## 6. Limitaciones conocidas y decisiones operativas honestas

1. **Validación previa de usuario activo en G7 (`GET /usuarios/{clienteId}`):** aunque se contempló en el acuerdo inicial A10, el backend de M1/M2 no realiza esa consulta HTTP adicional antes de anular o reembolsar; confía en la vigencia y firma del JWT emitido por G7.
2. **Plan gratuito de Render (*cold start*):** tras 15 minutos sin tráfico, los contenedores de Render entran en reposo y el primer request puede tardar entre 30 y 60 segundos; el pipeline de CI incluye reintentos de *smoke test* por este motivo.
3. **Límite de tasa en Azure APIM de G7:** la suscripción de G5 ante `g7-seguridad-apim.azure-api.net` tiene un tope de 30 req/min compartido entre M1 y M2. Para no alcanzarlo, `TokenServicio` cachea el token de servicio en memoria por 1 hora con renovación anticipada (margen de 60 s).
