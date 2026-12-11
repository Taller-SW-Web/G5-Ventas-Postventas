# Arquitectura de Despliegue e Infraestructura (Hito 6)

Esta vista documenta la topología real en la nube del Módulo D, los servicios gestionados que consume, el pipeline de CI/CD con versionado semántico automático y la pila de observabilidad de Hito 6.

![Arquitectura de Despliegue Hito 6 — Módulo D](diagramas/c4-04-despliegue-h6.svg)

Archivo editable: [c4-04-despliegue-h6.drawio](drawio/c4-04-despliegue-h6.drawio)

---

## 1. Topología de producción

| Nodo / Proveedor | Servicio / Recurso | URL / Identificador real | Rol operativo |
|---|---|---|---|
| **Vercel** | Frontend SPA | Desplegado desde `G5-Ventas-Postventas-Frontend` | Sirve el bundle React + Mantine UI por HTTPS/CDN, aplica cabeceras de seguridad OWASP (`vercel.json`) y enruta API al Gateway de G5 y autenticación a G7. |
| **Render (Docker)** | `g5-api-gateway` | `https://g5-api-gateway.onrender.com` | Gateway del navegador, G1 (Marketplace) y G4 (Retail); valida JWT contra JWKS de G7 (`SEGURIDAD_HABILITADA=true`). |
| **Render (Docker)** | `g5-servicio-ventas` | `https://g5-servicio-ventas.onrender.com` | Microservicio M1 (Ventas: F1, F2); recibe tráfico del Gateway y llamadas directas de G3 (Chatbot), G2 (Despacho) y G6 (`promotions-svc`, `1.17`). |
| **Render (Docker)** | `g5-ventas-postventas-backend` | `https://g5-ventas-postventas-backend.onrender.com` | Microservicio M2 (Postventa: F3–F6); recibe tráfico del Gateway, llamadas directas de G3 y eventos HTTP de M1 (`POST /api/v2/eventos`). |
| **Render (Docker)** | `g5-simulador-pasarela` | `https://g5-simulador-pasarela.onrender.com` | Simulador de cobros Marketplace y reembolsos F4 (sin base de datos). |
| **Supabase** | PostgreSQL 15 | Esquemas `ventas` y `postventa` | Persistencia relacional aislada por servicio (Database-per-Service) sobre TLS. |
| **Supabase** | Storage | Bucket privado `evidencias` | Imágenes adjuntas de devoluciones F3 servidas mediante URLs firmadas. |
| **CloudAMQP** | RabbitMQ gestionado | Implementado (H5), no activado en prod | Transporte asíncrono implementado y probado en Hito 5; desactivado en este cierre (`EVENTOS_ASINCRONOS=false`), por lo que M1 envía eventos a M2 vía HTTP `POST /api/v2/eventos`. |
| **Azure APIM (G7)** | Puerta M2M de Seguridad | `https://g7-seguridad-apim.azure-api.net/seguridad/v1/auth/token` | Emisión de tokens `client_credentials` para `modulo-ventas` y `modulo-postventa` con clave de suscripción `Ocp-Apim-Subscription-Key`. |
| **Grafana Cloud** | Prometheus / Dashboards | Scrape de `/actuator/prometheus` | Recolección periódica de métricas JVM, HTTP y negocio desde los 4 servicios Render vía Basic Auth. |

---

## 2. Variables de entorno críticas en producción

| Variable | Servicios donde aplica | Propósito |
|---|---|---|
| `SEGURIDAD_HABILITADA` | Gateway, M1, M2 | `true` en los tres servicios. Activa validación RS256 contra `SECURITY_JWKS_URL` y `SECURITY_ISSUER` de G7. |
| `SECURITY_TOKEN_URL` | M1, M2, Pasarela | En M1 y M2 apunta al **Azure APIM de G7**; en `simulador-pasarela` apunta a la URL directa de G7. |
| `SECURITY_APIM_KEY` | M1, M2 | Clave de suscripción enviada en `Ocp-Apim-Subscription-Key` hacia Azure APIM de G7. |
| `SECURITY_CLIENT_ID` / `SECURITY_CLIENT_SECRET` | M1 | Credenciales de `modulo-ventas`. |
| `POSTVENTA_CLIENT_SECRET` | M2 | Secreto del cliente `modulo-postventa`. |
| `PASARELA_SIMULADA` / `PASARELA_URL` | M1, M2 | `false` y URL de `g5-simulador-pasarela.onrender.com`. |
| `DESPACHO_SIMULADO` / `DESPACHO_URL` | M1 | `false` y URL de producción de G2 Despacho. |
| `INTEGRACION_SIMULADA` / `CUPONES_SIMULADO` | M1, M2 | En `false` en M1 y M2 (real desde 2026-12-11) para operar en vivo contra G6 Productos (`apim-g6-productos-chile.azure-api.net`). |
| `EVENTOS_ASINCRONOS` | M1, M2 | **No está configurada en Render** (toma el valor por defecto `false` de `application.yml`): envía eventos M1 → M2 por HTTP (`POST /api/v2/eventos`). Con `true` conmuta al broker RabbitMQ/CloudAMQP implementado en H5 (sin respaldo automático). |
| `MARKETPLACE_WEBHOOK_URL` / `TOKEN` / `HEADER` | M1 | Destino y autenticación del webhook H-05 (`ShipmentStatusUpdated`) hacia G1 Marketplace. |
| `METRICAS_USER` / `METRICAS_PASSWORD` | Gateway, M1, M2, Pasarela | Credenciales Basic Auth exigidas por `MetricasBasicAuthFilter` en `/actuator/prometheus`. |

---

## 3. Pipeline de CI/CD y versionado

El backend ejecuta un flujo automatizado en GitHub Actions (`CI Backend`):

1. **Pruebas en paralelo (4 módulos):** `mvn -B -pl <modulo> -am verify` sobre `servicio-ventas`, `servicio-postventa`, `api-gateway` y `simulador-pasarela`, incluyendo pruebas de contrato OpenAPI (`ContratoOpenApiTest`).
2. **Construcción de imágenes Docker (4 módulos):** verifica el mismo `Dockerfile` que construye Render para cada servicio.
3. **Barrera `CI backend verde`:** impide desplegar o versionar si falla cualquier módulo (incluye opción manual `simular_error` para pruebas académicas de bloqueo).
4. **Despliegue automático en Render:** activado sobre `main` (`After CI Checks Pass` nativo de Render y soporte por Deploy Hooks).
5. **Smoke test en producción:** verifica `/actuator/health = UP` y que las rutas protegidas respondan `401` sin token en M1 y M2.
6. **Versionado semántico automático:** calcula la siguiente versión SemVer a partir de *Conventional Commits* (`feat` → minor, `fix`/`perf`/`refactor` → patch, `!`/`BREAKING CHANGE` → major) y crea el tag + GitHub Release solo si el *smoke test* pasó en verde.
