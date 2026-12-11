# ADR-004: Fuente de verdad de contratos API y verificación automatizada OpenAPI

- **Estado:** Aceptado (vigente en producción)
- **Fecha:** 2026-10-26

## Contexto
Durante la fase de integraciones con seis módulos externos (G1, G2, G3, G4, G6 y G7), los endpoints evolucionaron rápidamente (pickup `1.15`/`1.16`, búsqueda por DNI `1.4c`, evidencia de cupón `1.17`, webhook de Despacho `1.5`, KPIs `1.14`), generando riesgo de divergencia entre la documentación y los controladores reales.

## Decisión
Se establecen los archivos OpenAPI del repositorio de backend (`ventas.yaml` y `postventa.yaml`) y el código de los controladores como fuente verificable de contratos, validados automáticamente en CI mediante `ContratoOpenApiTest`.

## Justificación
1. `ContratoOpenApiTest` falla en el pipeline si un controlador cambia rutas, parámetros o códigos de respuesta sin alinear su contrato OpenAPI.
2. Evita publicar documentación de arquitectura basada en supuestos desactualizados.

## Consecuencias
- El pipeline de CI (`mvn verify`) protege la estabilidad de los contratos consumidos por G1, G2, G3, G4 y G6 en cada Pull Request hacia `main`.
