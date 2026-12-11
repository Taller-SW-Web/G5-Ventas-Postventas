# ADR-006: Seguridad JWT RS256 (JWKS), acceso S2S directo y Azure APIM de G7

- **Estado:** Aceptado (vigente en producción)
- **Fecha:** 2026-12-09

## Contexto
El Módulo D atiende dos perfiles de tráfico distintos: navegadores humanos (Frontend en Vercel) y llamadas servidor a servidor (G1, G2, G3, G4, G6). Además, Seguridad (G7) expuso una pasarela Azure APIM para la emisión de tokens `client_credentials` entre microservicios y exigió validación JWT también en el API Gateway.

## Decisión
1. **Validación RS256 contra JWKS de G7:** activada (`SEGURIDAD_HABILITADA=true`) en `api-gateway` (firma, emisor y vigencia) y en M1/M2 (firma, emisor, vigencia, `aud` contenida en lista, roles `CLIENTE`/`ADMIN_VENTAS` y scopes exactos por endpoint).
2. **Acceso vía Gateway (Frontend, G1, G4) vs. S2S directo (G3, G2, G6):** el Frontend, **G1 (Marketplace)** y **G4 (Retail)** consumen a través de `g5-api-gateway.onrender.com` (donde también se ejecutaron las pruebas OWASP). En cambio, **G3 (Chatbot)**, **G2 (Despacho)** y **G6 (Productos — `promotions-svc`, evidencia de cupón `1.17`)** invocan directamente a `g5-servicio-ventas.onrender.com` y `g5-ventas-postventas-backend.onrender.com`, manteniendo validación JWT completa en cada microservicio.
3. **Emisión de tokens M2M vía Azure APIM de G7:** `TokenServicio` en M1 (`modulo-ventas`) y M2 (`modulo-postventa`) consume `https://g7-seguridad-apim.azure-api.net/seguridad/v1/auth/token` enviando `Ocp-Apim-Subscription-Key` (`SECURITY_APIM_KEY`) y cacheando el token 1 hora en memoria para respetar el límite de 30 req/min.
4. **Renovación transparente en Frontend:** el SPA llama directamente a G7 (`/auth/login`, `/auth/otp/*`, `/auth/refresh`) e intercepta respuestas `401` para renovar la sesión en segundo plano sin expulsar al usuario.

## Consecuencias
- Ningún endpoint de negocio ni de métricas queda expuesto sin autenticación en producción.
- `simulador-pasarela` mantiene la URL directa de G7 para su token de servicio, al no requerir clave de APIM.
