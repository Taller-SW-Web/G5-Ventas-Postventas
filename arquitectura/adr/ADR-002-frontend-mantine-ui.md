# ADR-002: Adopción de Mantine UI como librería de interfaz del Frontend

- **Estado:** Aceptado (vigente en producción)
- **Fecha:** 2026-10-10

## Contexto
Existían menciones tempranas a Tailwind CSS en diagramas preliminares, pero el equipo de Frontend requería un kit de componentes accesibles, consistentes y productivos para tablas, modales, formularios administrativos, notificaciones y gráficos del Portal del Gestor y la Vista Cliente.

## Decisión
El Frontend SPA (`React + TypeScript + Vite`) utiliza **Mantine UI** como sistema de diseño y librería principal de componentes, descartando Tailwind CSS.

## Justificación
1. Provee componentes accesibles de fábrica (modales con manejo de foco, etiquetas ARIA, tablas, selectores de fecha y formularios), lo que permitió alcanzar **100 en Accesibilidad (Lighthouse)** en producción.
2. Acelera la construcción de vistas densas de operación administrativa (bandejas de pedidos, devoluciones, reembolsos, reclamos y dashboard).

## Consecuencias
- Todo el código de UI en `G5-Ventas-Postventas-Frontend` sigue las convenciones de Mantine UI y queda alineado con `specs/stack-frontend.md`.
