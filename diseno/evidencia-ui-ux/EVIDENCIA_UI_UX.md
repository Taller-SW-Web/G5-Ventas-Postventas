# Evidencia de interfaz y experiencia de usuario mejorada
Punto 6 de la entrega final. Última actualización: **2026-12-09**.

| Parte | Responsable | Pantallas |
|---|---|---|
| A. Postventa (M2) | Fabrizio | Reclamos, Reembolsos, Dashboard, Atención prioritaria, Calificaciones y reportes |
| B. Ventas (M1) y cliente | Johan | Pedidos, Ingreso con OTP, Mis pedidos, Detalle del pedido, Anulaciones, Devoluciones, pantallas de carga y error |

- **App desplegada:** <https://g5-ventas-postventas-frontend.vercel.app> (portal del Gestor en `/admin`, rol `ADMIN_VENTAS`).
- **Código:** `Taller-SW-Web/G5-Ventas-Postventas-Frontend`.
- **Diseño base ("antes"):** wireframes del Hito 1 en Figma ([archivo `Hito-01`](https://www.figma.com/design/6GzOHE5mfItYRTMFtHIPiU/Untitled)), descritos en `diseno/wireframes/`; mockups en `diseno/mockups/` y propuestas de mejora en `diseno/mockups/propuestas-ux-ui/`.
- **Guía visual aplicada:** `diseno/guia_ux_ui/` (paleta, contraste, tipografía, patrones y redacción de interfaz).

## Cómo se documenta cada mejora
Cada mejora sigue esta plantilla. Las capturas van en `capturas/` con el nombre `<pantalla>-antes.png` y `<pantalla>-despues.png`.

```markdown
### X.N <Pantalla> — <mejora en una línea>
| Antes | Después |
|---|---|
| ![](capturas/<pantalla>-antes.png) | ![](capturas/<pantalla>-despues.png) |

- **Problema:** qué le costaba al usuario.
- **Mejora:** qué cambió en la pantalla.
- **Heurística de Nielsen:** cuál resuelve y por qué.
- **Implementado en:** commit o PR (enlace).
```

**Medición:** al final de cada parte va una tabla con el puntaje de **Accesibilidad** de Lighthouse por pantalla. Para obtenerlo: Chrome → F12 → pestaña *Lighthouse* → modo *Navigation*, dispositivo *Desktop*, solo la categoría *Accessibility* → *Analyze page load*. Guarden también la captura del resultado.

---

## A. Postventa (M2) — Fabrizio
"Antes" es el wireframe del Hito 1 en Figma. "Después" es la app desplegada en Vercel con datos reales, capturada el 2026-12-09 a 1440 × 900.

### A.1 Reclamos — semáforo de plazo con cuenta regresiva
| Antes (wireframe W06) | Después |
|---|---|
| ![](capturas/reclamos-antes.png) | ![](capturas/reclamos-despues.png) |

![Detalle del reclamo con el plazo en días hábiles](capturas/reclamos-detalle-despues.png)

- **Problema:** en el wireframe, la columna "SLA" solo decía "2 días", "1 día" o "-", sin color y sin decir si eso era holgado o urgente. Además, el filtro "Estado" mezclaba el ciclo del reclamo con la urgencia (PENDIENTE, EN ATENCIÓN, VENCIDO), así que no se podía filtrar "los que vencen pronto". El Gestor tenía que abrir cada reclamo para ver la fecha límite, que en el Libro de Reclamaciones tiene peso legal.
- **Mejora** ([propuesta 01](../mockups/propuestas-ux-ui/propuesta-01-sla-reclamos.md)):
  - La bandeja muestra el tiempo exacto dentro del badge: "Quedan 7 días", "Vence hoy", "Vencido (+5 días)" o "Atendido".
  - El color cambia según la urgencia: verde en plazo, amarillo por vencer, rojo crítico y oscuro vencido.
  - El detalle muestra el plazo en días hábiles ("Quedan 7 días hábiles"), la fecha límite de respuesta y la línea de tiempo de atención.
  - Hay dos filtros separados, **Estado** (ciclo del reclamo) y **SLA** (urgencia).
  - El buscador acepta el código de reclamo, el pedido o el cliente.
- **Heurística de Nielsen:** H1, *visibilidad del estado del sistema*, porque el plazo se ve sin abrir el caso. H6, *reconocer antes que recordar*, porque el Gestor ya no calcula fechas de memoria.
- **Implementado en:** [`a047023`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/a047023) feat(f6): dashboard y reclamos (mockups 01 y 07). Las pruebas de los textos del plazo están en `src/pages/Reclamos/formato.test.ts` ([`14f993a`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/14f993a)).

### A.2 Reclamos — formato del Libro de Reclamaciones listo para imprimir
| Antes (wireframe W06) | Después |
|---|---|
| Solo había un botón "Generar PDF" en "Acciones disponibles", sin vista previa (ver la captura de A.1). | ![](capturas/reclamos-formato-despues.png) |

- **Problema:** para entregar la hoja de reclamación había que armarla aparte, y el Gestor no veía qué iba a recibir el consumidor antes de generarla.
- **Mejora:** el detalle abre el **Formato del reclamo**, una vista previa de la hoja del Libro de Reclamaciones con código de seguimiento, consumidor, documento, canal, motivo, fechas, estado, detalle y respuesta visible al cliente. Se imprime con un botón. Usa etiquetas del negocio ("Producto defectuoso o incorrecto" en lugar de `PRODUCTO_DEFECTUOSO_O_INCORRECTO`) y fechas en formato `DD/MM/AAAA`. El detalle también muestra una tarjeta con los archivos adjuntos.
- **Heurística de Nielsen:** H2, *relación entre el sistema y el mundo real*, porque se usan palabras del negocio y no códigos internos. H5, *prevención de errores*, porque se revisa antes de imprimir.
- **Implementado en:** [`308dc3e`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/308dc3e) (etiquetas, fecha e impresión) y [`f2fe080`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/f2fe080) (tarjeta de archivos).

### A.3 Reembolsos — origen diferenciado por color y acciones confirmadas
| Antes (wireframe W07) | Después |
|---|---|
| ![](capturas/reembolsos-antes.png) | ![](capturas/reembolsos-despues.png) |

![Detalle del reembolso con trazabilidad y clave idempotente](capturas/reembolsos-detalle-despues.png)

- **Problema:** en el wireframe, la columna "Origen" era texto gris igual al resto ("Anulación (F2)", "Postventa (F3)", "Ajuste manual"), así que el Gestor tenía que leer fila por fila para separar anulaciones de devoluciones al cuadrar caja. Además, "Ajuste manual" no existe como origen en el negocio.
- **Mejora** ([propuesta 03](../mockups/propuestas-ux-ui/propuesta-03-origen-reembolsos.md)):
  - El origen va en una píldora de color: **Anulación** en naranja y **Devolución** en azul. Solo existen esos dos orígenes, como manda F4.
  - Hay un filtro por origen.
  - El detalle agrega un bloque de **Trazabilidad** (cliente, canal, método de pago y clave idempotente) y la referencia de pago de la pasarela.
  - Autorizar, ejecutar y reintentar piden confirmación en un modal que explica qué pasará. Por ejemplo: "se conservará la clave idempotente; no se creará un segundo reembolso".
- **Heurística de Nielsen:** H2, *relación con el mundo real*, porque se distinguen los dos orígenes del dinero. H5, *prevención de errores*, porque se confirma antes de mover dinero y se avisa que un reintento no duplica.
- **Implementado en:** [`b68799b`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/b68799b) (vista inicial con origen), [`66dec7b`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/66dec7b) (filtros y paginación) y [`4ceda8c`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/4ceda8c) (detalle e historial). Responsable de F4: Luis Alejandro.

### A.4 Dashboard — cada cifra explicada y atención prioritaria accionable
| Antes (wireframe W01) | Después |
|---|---|
| ![](capturas/dashboard-antes.png) | ![](capturas/dashboard-despues.png) |

- **Problema:** el wireframe ya tenía filtro de periodo y canal, tarjetas con variación y un panel "Alertas SLA". Pero las tarjetas eran cifras sueltas sin decir de dónde salían, y las alertas usaban puntos grises ("Próximo a vencer", "Vencido", "En plazo") que se distinguían solo por el tono.
- **Mejora:**
  - Cada tarjeta lleva una etiqueta de categoría (INGRESOS, PROMEDIO, ANULACIONES…) y un pie que explica la cifra. Por ejemplo: "27 pedidos vendidos" o "Anulados sobre pedidos creados en el periodo".
  - Se indica el periodo exacto y la hora de corte ("datos consolidados al 09/12/2026 13:55").
  - El gráfico de tendencia resalta el pico y la variación del periodo.
  - El panel **Atención prioritaria** resume cuántos casos hay por tipo (reclamos, devoluciones, cambios) y usa badges de color. "Ver" y "Ver todas" abren la bandeja ya filtrada, y "Atrás" devuelve al Dashboard.
  - Los periodos sin datos lo dicen ("Sin ventas en el periodo") en vez de mostrar un gráfico vacío.
- **Heurística de Nielsen:** H1, *visibilidad del estado*, porque se ve el corte de datos y la tendencia. H7, *eficiencia*, porque se llega al caso urgente en un clic. H10, *ayuda y documentación*, porque cada cifra explica su cálculo.
- **Implementado en:** [`19e2c08`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/19e2c08) (rango de fechas e indicadores), [`4801598`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/4801598) (métricas por canal), [`8473371`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/8473371) y [`a7c873e`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/a7c873e) (panel de atención prioritaria), y [`6bb6d25`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/6bb6d25) (los indicadores salen de un endpoint de M1 en vez de paginar todos los pedidos, así que la pantalla carga más rápido).

### A.5 Atención prioritaria — una sola bandeja para lo urgente
| Antes | Después |
|---|---|
| No tenía wireframe propio: solo existía el panel "Alertas SLA" del Dashboard, con 3 filas y sin filtros (ver A.4). | ![](capturas/prioritarios-despues.png) |

- **Problema:** los reclamos por vencer y las devoluciones o cambios pendientes estaban en pantallas distintas, y el panel del Dashboard solo mostraba unos pocos.
- **Mejora:** una bandeja completa junta reclamos ordenados por SLA y devoluciones y cambios pendientes de evaluación. Tiene filtros por tipo, prioridad y situación, badges de situación ("Vencido", "Próximo a vencer") y de prioridad ("Alta"), y un botón que lleva a la pantalla donde se resuelve cada caso. Si un módulo no responde, la bandeja igual muestra lo que sí llegó, en vez de quedarse en blanco.
- **Heurística de Nielsen:** H1, *visibilidad del estado*, y H9, *ayudar a recuperarse de errores*, por la carga parcial con aviso.
- **Implementado en:** [`960a175`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/960a175) y [`0bd17e4`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/0bd17e4) (Joseph) y [`170a622`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/170a622) (enlace desde el Dashboard y coherencia de datos).

### A.6 Calificaciones y reportes — comparación legible y filtros visibles
| Antes (wireframe W08) | Después |
|---|---|
| ![](capturas/reportes-antes.png) | ![](capturas/reportes-despues.png) |

![Modal Comparar resultados](capturas/reportes-comparar-despues.png)

- **Problema:** el wireframe ya tenía los botones "Comparar" y "Exportar", pero no definía qué mostraban. Los filtros aplicados tampoco quedaban a la vista, así que al leer el reporte no se sabía qué periodo y canal se estaban viendo.
- **Mejora:**
  - Bajo los filtros se lee lo aplicado: "Mostrando Diciembre 2026 (01/12/2026 – 09/12/2026) · Todos los canales".
  - El modal **Comparar resultados** enfrenta el periodo elegido con el anterior de la misma duración. Indica las fechas de ambos, abre con una "lectura rápida" de tres cifras y sigue con una tabla de indicador, actual, anterior y variación.
  - El reporte se exporta a CSV (se abre en Excel).
  - La sección CSAT (Johan) usa los mismos filtros y avisa cuando la distribución no está disponible.
- **Heurística de Nielsen:** H6, *reconocer antes que recordar*, por los filtros visibles. H7, *eficiencia*, por la comparación y la exportación en un clic. H8, *diseño minimalista*, por la lectura rápida antes del detalle.
- **Implementado en:** [`c9a7fd1`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/c9a7fd1) (comparar y resumen), [`c83a265`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/c83a265) (exportar CSV) y [`5bd1eb5`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/5bd1eb5) y [`51de397`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/51de397) (CSAT, Johan).

### A.7 Medición — Lighthouse (Accesibilidad)
Medido el 2026-12-09 con Lighthouse en modo *Desktop*, con sesión de Gestor iniciada, sobre la app desplegada.

| Pantalla | Ruta | Puntaje | Fallas que reporta | Captura |
|---|---|---|---|---|
| Atención prioritaria | `/admin/postventa/prioritarios` | **96** / 100 | Contraste | [ver](capturas/lighthouse-prioritarios.png) |
| Dashboard | `/admin/dashboard` | **91** / 100 | Contraste, barras de progreso sin nombre, orden de encabezados | [ver](capturas/lighthouse-dashboard.png) |
| Calificaciones y reportes | `/admin/reportes` | **91** / 100 | Contraste, barras de progreso sin nombre, orden de encabezados | [ver](capturas/lighthouse-reportes.png) |
| Reclamos | `/admin/postventa/reclamos` | **88** / 100 | Contraste, botones de paginación sin nombre, orden de encabezados | [ver](capturas/lighthouse-reclamos.png) |
| Reembolsos | `/admin/postventa/reembolsos` | **85** / 100 | Contraste, botones de paginación sin nombre, un selector sin etiqueta | [ver](capturas/lighthouse-reembolsos.png) |

**Promedio de Postventa: 90 / 100.**

**Prácticas de accesibilidad ya presentes:** botones de solo ícono con `aria-label` (por ejemplo, "Volver a Postventa" o "Cerrar detalle"), filtros con etiqueta visible, íconos decorativos con `alt=""` y secciones con `aria-label`.

**Hallazgos** (de Lighthouse y de la revisión visual), corregidos en A.8:
1. **Contraste:** el botón naranja con texto blanco tiene una razón de 3.04:1, y los textos grises secundarios (`#868e96`) también quedan por debajo del 4.5:1 que pide WCAG AA. Se corrige oscureciendo el naranja de los botones y el gris secundario en el tema de Mantine.
2. **Botones de paginación sin nombre accesible** (flechas anterior y siguiente) en Reclamos y Reembolsos: Mantine permite pasar `getControlProps` con `aria-label`.
3. **Barras de progreso sin nombre** en Dashboard y Reportes: agregar `aria-label` a cada `Progress.Section`.
4. **Orden de encabezados:** hay un `h3` sin un `h2` antes en Reclamos, Dashboard y Reportes.
5. **Selector sin etiqueta asociada** en Reembolsos: un `Select` de Mantine queda sin `label` ni `aria-label` (Lighthouse, auditoría `label`).
6. **Texto pequeño en Reembolsos:** la píldora de origen usa letra de 8 px y la tabla de 10–11 px, por debajo de lo que pide `guia_ux_ui/tipografia.md` (14 px para información secundaria).
7. **Textos cortados en el Dashboard:** la variación de la tarjeta de anulaciones se muestra como "–..", y el badge "Próximo a vencer" del panel prioritario se corta en "Próximo...".

### A.8 Accesibilidad — de 90 a 100 en las cinco pantallas
- **Problema:** los 7 hallazgos de A.7. Lo más visible: el botón principal con texto blanco sobre naranja (3.04:1), el texto gris secundario por debajo de 4.5:1, flechas de paginación que el lector de pantalla anuncia solo como "botón", letra de 8 px en Reembolsos y badges cortados ("+2...", "Venc...", "Próxi...").
- **Mejora:**
  - **Tema de Mantine (todo el portal):**
    - El botón principal lleva texto ink sobre el naranja (5.82:1), como ya pedía `guia_ux_ui/combinaciones-contraste.md`.
    - El texto secundario usa ink.4 `#6E695D` (5.47:1).
    - Los badges y alertas claros oscurecen su texto.
    - Las flechas de paginación tienen `aria-label` ("Página anterior", "Página siguiente").
  - **Pantallas:**
    - Los títulos de sección pasan a `h2` (mismo tamaño visual).
    - Las barras de progreso y el selector de orden de Reembolsos tienen nombre accesible.
    - El texto de acento naranja usa `#C2410C` (5.18:1).
    - Los badges ya no se cortan: en Atención prioritaria del Dashboard, código y fecha van en una sola columna para que la tabla quepa.
    - Reembolsos sube la letra a un mínimo de 11 a 13 px y ajusta los anchos de columna.
- **Antes / Después:**

  | Antes | Después |
  |---|---|
  | ![Dashboard antes](capturas/a11y-antes-dashboard.png) | ![Dashboard después](capturas/a11y-despues-dashboard.png) |
  | ![Reembolsos antes](capturas/a11y-antes-reembolsos.png) | ![Reembolsos después](capturas/a11y-despues-reembolsos.png) |

- **Medición:** Lighthouse 12, categoría Accesibilidad, preset *Desktop*. Compilé `main` y la rama con la corrección contra las mismas respuestas de la API, grabadas de producción el 2026-12-09, para comparar con los mismos datos. El "antes" local da los mismos puntajes que la app desplegada (A.7).

  | Pantalla | Antes | Después (local) | Después (producción, 2026-12-10) |
  |---|---|---|---|
  | Atención prioritaria | 96 | **100** ([ver](capturas/lighthouse-despues-prioritarios.png)) | **100** ([ver](capturas/lighthouse-prod-prioritarios.png)) |
  | Dashboard | 91 | **100** ([ver](capturas/lighthouse-despues-dashboard.png)) | **100** ([ver](capturas/lighthouse-prod-dashboard.png)) |
  | Calificaciones y reportes | 91 | **100** ([ver](capturas/lighthouse-despues-reportes.png)) | **100** ([ver](capturas/lighthouse-prod-reportes.png)) |
  | Reclamos | 88 | **100** ([ver](capturas/lighthouse-despues-reclamos.png)) | **100** ([ver](capturas/lighthouse-prod-reclamos.png)) |
  | Reembolsos | 85 | **100** ([ver](capturas/lighthouse-despues-reembolsos.png)) | **100** ([ver](capturas/lighthouse-prod-reembolsos.png)) |

  **Promedio de Postventa: de 90 a 100.** Lighthouse solo revisa lo que se puede detectar de forma automática: el orden del foco con teclado y el uso con lector de pantalla se revisan a mano.
- **Implementado en:** [Taller-SW-Web/G5-Ventas-Postventas-Frontend#34](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/pull/34), mezclado y desplegado en Vercel el 2026-12-09. El 2026-12-10 se repitió la medición sobre la app publicada, con sesión de Gestor: las cinco pantallas dan 100, igual que en local.

---

## B. Ventas (M1) y cliente — Johan
Usar la misma plantilla. Sugerencias de mejoras a documentar:
- **B.1 Pedidos:** tarjetas de resumen que filtran la tabla con un clic ([propuesta 02](../mockups/propuestas-ux-ui/propuesta-02-kpi-filtros-pedidos.md)) y panel de detalle rápido con atajos a "Ver pedido" y "Anular". Wireframe "antes": W02 en el mismo archivo de Figma (`node-id=2-28`).
- **B.2 Ingreso:** pantalla rediseñada con verificación OTP para cuentas de administrador y renovación de sesión sin volver a ingresar (commits `c4e09fc`, `b29ad0f` y `69c1777`, de Luis).
- **B.3 Mis pedidos (cliente):** listado propio con control por rol (`f489b66`, `dbe5f29`).
- **B.4 Detalle del pedido, Anulaciones y Devoluciones:** wireframes W03 (`node-id=3-23`), W04 (`node-id=31-6`) y W05 (`node-id=48-210`).
- **B.5 Pantallas comunes:** cargando, vacío y error con botón "Reintentar" (`EstadoCarga`), acceso denegado y página no encontrada.
- **B.6 Medición:** tabla de Lighthouse igual a la de A.7.
