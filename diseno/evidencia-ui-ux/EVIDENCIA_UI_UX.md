# Evidencia de interfaz y experiencia de usuario mejorada
Punto 6 de la entrega final. Última actualización: **2026-12-12**.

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
Parte de Johan, documentada con ayuda de Fabrizio el 2026-12-12. Igual que en la parte A, "antes" es el wireframe del Hito 1 en Figma y "después" es la app desplegada en Vercel con datos reales, capturada el 2026-12-12 a 1440 × 900. En las capturas se tapan el documento, el correo, el teléfono y el identificador del usuario.

### B.1 Pedidos — tarjetas que filtran y detalle rápido con la regla de anulación
| Antes (wireframe W02) | Después |
|---|---|
| ![](capturas/pedidos-antes.png) | ![](capturas/pedidos-despues.png) |

![Panel de detalle rápido con el aviso de anulación no disponible](capturas/pedidos-panel-despues.png)

- **Problema:** en el wireframe, las cinco tarjetas de resumen (Total, Pendientes, Pagados, Despachados, Entregados) solo mostraban cifras: no se podían usar para filtrar, faltaban los estados "Creado", "En preparación" y "Anulado", y "Pendientes" no correspondía a ningún estado oficial. El panel de detalle rápido siempre ofrecía "Iniciar anulación", aunque el pedido ya no se pudiera anular.
- **Mejora** ([propuesta 02](../mockups/propuestas-ux-ui/propuesta-02-kpi-filtros-pedidos.md)):
  - Siete tarjetas, una por cada estado oficial del pedido más el total.
  - Al hacer clic en una tarjeta se filtra la tabla por ese estado, y la tarjeta activa queda marcada (`aria-pressed`).
  - El buscador acepta código, cliente o documento.
  - Al seleccionar una fila, el panel de detalle rápido muestra el resumen y el botón "Ver detalle completo". Si el pedido ya salió a reparto o se entregó, el panel no ofrece anular y explica por qué: "Anulación no disponible… continúa por postventa".
- **Heurística de Nielsen:** H1, *visibilidad del estado del sistema*, porque cada estado tiene su cifra y su filtro a la vista. H5, *prevención de errores*, porque la acción de anular solo aparece cuando la regla de F2 la permite.
- **Implementado en:** [`27aa115`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/27aa115) (bandeja con filtros y tarjetas, mockup 02), [`8e7325a`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/8e7325a) (panel de detalle rápido) y [`c7e4d18`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/c7e4d18) (tarjetas alineadas a los estados oficiales de F1).

### B.2 Detalle del pedido — recorrido con fechas, trazabilidad y acciones según el estado
| Antes (wireframe W03) | Después |
|---|---|
| ![](capturas/detalle-pedido-antes.png) | ![](capturas/detalle-pedido-despues.png) |

- **Problema:** en el wireframe, el historial marcaba el estado actual pero sin fechas, y la trazabilidad decía "Gestor / Administrador" para todo. Los datos de contacto del cliente no aparecían, y el pago y el despacho eran texto fijo.
- **Mejora:**
  - El historial muestra la fecha y la hora de cada estado alcanzado, destaca en naranja el actual con la etiqueta "Estado actual" y deja en gris los que faltan.
  - "Notas / trazabilidad" muestra el actor real del último cambio (por ejemplo, "Pasarela de pagos — Confirmación de cobro exitoso"), tomado del `historial_estado`.
  - "Datos del pedido" incluye documento, correo, teléfono y dirección de entrega. El bloque de despacho muestra la modalidad (domicilio o recojo) y la referencia.
  - Las acciones disponibles dependen del estado ("Pasar a preparación" e "Iniciar anulación" en `PAGADO`).
- **Heurística de Nielsen:** H1, *visibilidad del estado del sistema*, y H2, *relación con el mundo real*, porque el Gestor ve quién movió el pedido y cuándo, con nombres que entiende ("Pasarela de pagos" en vez de `PASARELA_PAGOS`).
- **Implementado en:** [`ecad0cf`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/ecad0cf) (detalle con historial y acciones, mockup 03) y [`8a5a81d`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/8a5a81d) (correcciones del Hito 4).

### B.3 Anulaciones — autorización y resultado separados
| Antes (wireframe W04) | Después |
|---|---|
| ![](capturas/anulaciones-antes.png) | ![](capturas/anulaciones-despues.png) |

- **Problema:** en el wireframe, una sola columna "Autorización" mezclaba si hacía falta el Gestor ("No requerida", "Pendiente", "Aprobada") con el resultado, y no se veía si la anulación ya se había ejecutado. Las acciones quedaban en un bloque suelto, debajo de la tabla.
- **Mejora:**
  - Dos columnas con badges de color: **Autorización** (Aprobada, Pendiente, Rechazada) y **Solicitud** (Ejecutada, Pendiente, Rechazada), que sigue a `anulacion.estado`.
  - Pedido y fecha van en una sola columna, y el cliente aparece con su canal debajo.
  - El botón "Iniciar anulación" está arriba a la derecha, separado de los filtros.
  - La paginación muestra el total de solicitudes ("Mostrando 1–5 de 36").
- **Heurística de Nielsen:** H1, *visibilidad del estado del sistema*, porque el Gestor distingue de un vistazo las solicitudes que esperan su aprobación (solo las de `EN_PREPARACION`) de las que ya se ejecutaron.
- **Implementado en:** [`ff8ebe8`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/ff8ebe8) (estado dinámico en la bandeja) y [`26337a4`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/26337a4) (filtros y selección).

### B.4 Devoluciones y cambios — estados con color y búsqueda por código
| Antes (wireframe W05) | Después |
|---|---|
| ![](capturas/devoluciones-antes.png) | ![](capturas/devoluciones-despues.png) |

- **Problema:** el wireframe ya marcaba el estado con color en una franja lateral, pero esa franja no tenía leyenda. Además, el filtro de canal no servía para el flujo del Gestor.
- **Mejora:**
  - Cada estado oficial de `devolucion.estado` tiene su badge de color con texto: Solicitada, En evaluación, Aprobada, Rechazada y Completada.
  - El buscador indica el formato que acepta ("DEV-2026-0042 o PED-2026-00981"). Los filtros quedan en Estado y Tipo (devolución o cambio).
  - Código y fecha van en una sola columna, y "Revisar" abre el expediente con su evidencia y las acciones según el estado.
- **Heurística de Nielsen:** H6, *reconocer antes que recordar*, porque el estado se lee en palabras además del color. H2, *relación con el mundo real*, porque el ejemplo del buscador muestra el código que tiene el cliente.
- **Implementado en:** [`da155ed`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/da155ed) (paneles del expediente y evidencia), [`d823e29`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/d823e29) (resolución de devolución y cambio) y [`70f646a`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/70f646a) (conexión con la API real).

### B.5 Ingreso, Mis pedidos y pantallas comunes
| Ingreso | Mis pedidos (cliente, sin compras) |
|---|---|
| ![](capturas/ingresar-despues.png) | ![](capturas/mis-pedidos-despues.png) |

| Página no encontrada | Acceso denegado |
|---|---|
| ![](capturas/no-encontrado-despues.png) | ![](capturas/acceso-denegado-despues.png) |

No hay "antes" en Figma: estas pantallas no tenían wireframe en el Hito 1.

- **Problema:** al principio se entraba pegando el token de Seguridad a mano. Un cliente no tenía dónde ver sus compras, y cualquier error o ruta inexistente dejaba la pantalla en blanco.
- **Mejora:**
  - **Ingreso:** correo y contraseña contra Seguridad (G7). Las cuentas `ADMIN_VENTAS` piden un código OTP que llega al correo, y la sesión se renueva sola con el `refreshToken`.
  - **Mis pedidos:** listado propio del cliente (`GET /pedidos/me`), protegido por rol. Si no tiene compras, explica por qué está vacío y en qué canales puede comprar.
  - **Pantallas comunes:** el componente `EstadoCarga` muestra cargando, vacío o error con el botón "Reintentar". Además hay una página no encontrada con salida al Dashboard y una de acceso denegado que dice qué rol hace falta.
- **Heurística de Nielsen:** H9, *ayudar a reconocer y recuperarse de errores*, porque cada error dice qué pasó y ofrece una salida. H7, *flexibilidad y eficiencia*, porque la sesión se renueva sin volver a ingresar.
- **Implementado en:** [`c4e09fc`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/c4e09fc) y [`b29ad0f`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/b29ad0f) (ingreso con OTP), [`4677a50`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/4677a50) (renovación de sesión), [`f489b66`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/f489b66) y [`dbe5f29`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/dbe5f29) (Mis pedidos), [`6714e4f`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/6714e4f) (`EstadoCarga`) y [`1025370`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/1025370) (acceso denegado).

### B.6 Medición — Lighthouse (Accesibilidad), de 96 a 100
Medido el 2026-12-12 con Lighthouse 12, categoría Accesibilidad, preset *Desktop*. El "antes" es la app desplegada, con la sesión iniciada. El "después" es la rama con la corrección, compilada y servida en local contra la API de producción, con la misma sesión y los mismos datos.

| Pantalla | Ruta | Antes (producción) | Fallas que reportaba | Después (local) | Después (producción) |
|---|---|---|---|---|---|
| Pedidos | `/admin/pedidos` | 94 ([ver](capturas/lighthouse-pedidos.png)) | Contraste del selector de fechas, orden de encabezados | **100** ([ver](capturas/lighthouse-despues-pedidos.png)) | **100** ([ver](capturas/lighthouse-prod-pedidos.png)) |
| Detalle del pedido | `/admin/pedidos/{id}` | 94 ([ver](capturas/lighthouse-detalle-pedido.png)) | Contraste de "Iniciar anulación", orden de encabezados | **100** ([ver](capturas/lighthouse-despues-detalle-pedido.png)) | **100** ([ver](capturas/lighthouse-prod-detalle-pedido.png)) |
| Anulaciones | `/admin/anulaciones` | 94 ([ver](capturas/lighthouse-anulaciones.png)) | Contraste de "Iniciar anulación", orden de encabezados | **100** ([ver](capturas/lighthouse-despues-anulaciones.png)) | **100** ([ver](capturas/lighthouse-prod-anulaciones.png)) |
| Devoluciones y cambios | `/admin/postventa/devoluciones` | 98 ([ver](capturas/lighthouse-devoluciones.png)) | Orden de encabezados | **100** ([ver](capturas/lighthouse-despues-devoluciones.png)) | **100** ([ver](capturas/lighthouse-prod-devoluciones.png)) |
| Ingreso | `/ingresar` | 98 ([ver](capturas/lighthouse-ingresar.png)) | Sin elemento `<main>` | **100** ([ver](capturas/lighthouse-despues-ingresar.png)) | **100** ([ver](capturas/lighthouse-prod-ingresar.png)) |
| Mis pedidos | `/mis-pedidos` | 96 ([ver](capturas/lighthouse-mis-pedidos.png)) | Sin elemento `<main>` | **100** ([ver](capturas/lighthouse-despues-mis-pedidos.png)) | **100** ([ver](capturas/lighthouse-prod-mis-pedidos.png)) |
| Acceso denegado | `/acceso-denegado` | 96 ([ver](capturas/lighthouse-acceso-denegado.png)) | Sin elemento `<main>` | **100** ([ver](capturas/lighthouse-despues-acceso-denegado.png)) | **100** ([ver](capturas/lighthouse-prod-acceso-denegado.png)) |
| Página no encontrada | `/admin/<ruta inexistente>` | 100 ([ver](capturas/lighthouse-no-encontrado.png)) | — | **100** ([ver](capturas/lighthouse-despues-no-encontrado.png)) | **100** ([ver](capturas/lighthouse-prod-no-encontrado.png)) |

**Promedio de Ventas y cliente: de 96 a 100.**

- **Correcciones:**
  - Los títulos de sección pasan de `h3` a `h2`, con el mismo tamaño visual, como en A.8.
  - Los botones con borde ("Iniciar anulación") usan un naranja más oscuro para el texto: `orange.7` daba 3.04:1 sobre blanco y 2.79:1 sobre el fondo cloud. El borde conserva el color de acción.
  - El placeholder de los campos de Mantine usa el gris secundario `#6E695D`: el del selector de fechas daba 1.8:1.
  - Ingreso, Mis pedidos y Acceso denegado quedan dentro de `<main>`.
  - Mis pedidos ya no muestra el identificador interno del usuario en el subtítulo, y el botón de Acceso denegado dice "Ir a iniciar sesión" en vez de "Ingresar con mi token" (H2, *relación con el mundo real*).
- **Implementado en:** [Taller-SW-Web/G5-Ventas-Postventas-Frontend#35](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/pull/35), mezclado y desplegado en Vercel el 2026-12-12. Ese mismo día se repitió la medición sobre la app publicada, con la sesión iniciada: las ocho pantallas dan 100, igual que en local. Las capturas "después" de B.1 a B.5 son de la app publicada antes de esta corrección; el cambio visual se limita al tono del texto de los botones con borde y del placeholder. Lighthouse solo revisa lo que se puede detectar de forma automática: el orden del foco con teclado y el uso con lector de pantalla se revisan a mano.
